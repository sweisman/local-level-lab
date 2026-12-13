# SPDX-License-Identifier: AGPL-3.0-or-later
"""Measure the time/coordinate intersection and reduce sealed designs for generated controls."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from . import flight_local as local, flight_replay as replay
from .flight_review import DOC, stage
from .studies import recoverable

size=replay.size
checks=replay.checks
measured=replay.measured
INPUTS=dict(cases=size.CASES,selection=checks.SELECTION,contexts=checks.CONTEXTS,
            endpoints=replay.ENDPOINTS,prior=DOC+'path-controls-results.json')
TESTS=['test_bands','test_families','test_reduction','test_height_control',
       'test_reboot_resume_skips_sealed_and_preserves_charges']


def slow(x):
    """Orthogonal low-pass split, including DC, along the original epoch axis."""
    spectrum=np.fft.rfft(x,axis=0)
    spectrum[np.fft.rfftfreq(len(x))>1/60]=0
    return np.fft.irfft(spectrum,n=len(x),axis=0)


def family(name):
    if name in ('position_z','velocity_z','gravity_delta','time_offset'):
        return name
    for prefix in ('gyro_bias','accel_bias','gyro_gain','accel_gain','lever','globe'):
        if name.startswith(prefix+'_'):
            return prefix
    if name.startswith(('position_','velocity_','attitude_')):
        return 'other_start'
    raise ValueError('unassigned parameter '+name)


def traces(names,jac,shift):
    if len(names)!=len(shift) or len(set(names))!=len(names):
        raise ValueError('different parameters')
    vertical=slow(jac[2::3])*shift
    labels=[family(k) for k in names]
    return {key:vertical[:,[i for i,a in enumerate(labels) if a==key]].sum(axis=1)
            for key in sorted(set(labels))}|dict(total=vertical.sum(axis=1))


def match(base,actual,component):
    change=actual-base
    gain=base@base-actual@actual
    candidate=base+component
    predicted=base@base-candidate@candidate
    mismatch=np.linalg.norm(component-change)/max(np.linalg.norm(change),1e-15)
    relative=abs(predicted-gain)/max(abs(gain),1e-15)
    return dict(mismatch=float(mismatch),gain_error=float(relative),
                qualifies=bool(gain>0 and mismatch<=.1 and relative<=.1))


def reduce_design(white,physical,noise):
    rows=len(physical)//3
    if len(white)!=3*rows or physical.shape!=white.shape or noise.shape!=(3*rows,):
        raise ValueError('incomplete coordinate design')
    return dict(objective=np.linalg.qr(np.column_stack([white,noise]),mode='r').tolist(),
        axes=[(np.linalg.qr(physical[i::3],mode='r')/np.sqrt(rows)).tolist() for i in range(3)])


def controls(key,prior,values,times,gps,kernels,standard,point):
    seed=int(hashlib.sha256(('height-controls-v1/'+key).encode()).hexdigest()[:16],16)
    observed_scale=prior['noise_scale']
    fresh=np.random.default_rng(seed).normal(size=gps.size)*observed_scale
    previous=np.random.default_rng(int(key[:16],16)).normal(size=gps.size)*observed_scale
    cov=checks.receiver_covariance(times,gps)
    metric=local.physical_metric(gps).reshape(-1,1)
    result={}
    for model in checks.MATCHED_MODELS:
        base,x=checks.build_problem(values,times,gps,cov,
            dict(model=model,offset_dph=3.,case='profiled_removal'),**kernels)
        if model==size.MODEL:
            x[:-1]=point[:-3]
            raw=np.column_stack([standard[:,:-3],-standard[:,-1]/4])
        else:
            _,raw,_=base.prediction_tangent(x,model)
        w=base.whiten_columns(raw)
        for mode,profile in checks.CASES.items():
            part=slice(None) if profile else slice(None,-1)
            j=w[:,part]
            physical=raw[:,part]*metric
            _,pinv=local.inverse(j)
            error=local.rms(physical@(pinv@previous))
            expected=prior['modes'][mode]['controls'][model]['all']['draws']['full']['error_m']
            if not np.allclose(error,expected,atol=1e-7,rtol=1e-5):
                raise ValueError('original projection differs')
            result[model+'-'+mode]=dict(model=model,mode=mode,names=list(base.bounds.active[part]),
                point=x[part].tolist(),seed=seed,**reduce_design(j,physical,fresh))
    return result


def diagnose(problem,case,endpoints,prior):
    point=problem.point(case['saved']['normalized_parameters'],measured.STANDARD)
    names=list(problem.bounds.active)
    if names!=case['saved']['active_parameters']+list(size.NAMES):
        raise ValueError('changed anchor parameters')
    points={'standard':point}
    for task in size.tasks(dict(cases=[case])):
        record=endpoints[task['identity']]
        if record['active_parameters']!=names:
            raise ValueError('changed endpoint columns')
        points[task['start']]=np.array(record['normalized_parameters'])
    vertical={}
    starts={}
    for label,x in points.items():
        if not np.isfinite(x).all() or max(abs(x))>1:
            raise ValueError('endpoint outside bounds')
        path,raw,_=problem.prediction_tangent(x,size.MODEL)
        residual=problem.whiten(path-problem.gps)
        anchor=prior['endpoints'][label]
        if (not np.isclose(residual@residual,anchor['cost'],atol=0,rtol=1e-6) or
                not np.allclose(local.reduction(residual),anchor['energy'],atol=1e-9,rtol=1e-6)):
            raise ValueError('replayed bands differ')
        vertical[label]=residual[2::3].tolist()
        low=slow(residual[2::3])
        if label=='standard':
            base=low
            standard=raw
            jac=problem.whiten_columns(raw)
            cost=float(residual@residual)
            continue
        components=traces(names,jac,x-point)
        starts[label]=dict(slow_height=float((base@base-low@low)/cost),
            comparisons={k:match(base,low,v) for k,v in components.items()},
            components={k:v.tolist() for k,v in components.items()})
    return dict(weighted_height=vertical,starts=starts),standard,point


def _evaluate(task,context):
    recoverable.project_root(context.root)
    key=task['identity']
    case,=[c for c in json.loads(context.input_path('cases').read_bytes())['cases'] if c['segment_id']==key]
    prior=json.loads(context.input_path('prior').read_bytes())['results'][key]['data']
    values,times,gps,source=size.known.load_stretch(task,context)
    if source!=prior['provenance'] or len(times)!=prior['epochs'] or not np.allclose(np.diff(times),1,atol=1e-8,rtol=0):
        raise ValueError('changed flight evidence')
    kernels=replay.phases.kernels(context)
    scratch=context.root/'shards'/f'{context.shard:03d}'/'kernels'
    fn,setter,build=measured.load_measured(scratch)
    if build['source_sha256']!=prior['measured']['source_sha256']:
        raise ValueError('changed multiplier source')
    problem,_=measured.build_measured(values,times,gps,3.,measured.STANDARD,kernel=kernels['kernel'],
                                     function=fn,setter=setter,reserve=context.charge)
    context.charge(bound_calls=1,bound_steps=1)
    height,standard,point=diagnose(problem,case,json.loads(context.input_path('endpoints').read_bytes()),prior)
    designs=controls(key,prior,values,times,gps,kernels,standard,point) if task['control'] else {}
    context.save('diagnosis.json',dict(date=case['date'],height=height,first_epoch=float(times[0]),designs=designs))
    return dict(passed=True,scientific_decision='abstain',observed_fit_starts=0,date=case['date'])


evaluate=recoverable.guarded(_evaluate)


def tasks():
    cases=json.loads(Path(size.CASES).read_bytes())['cases']
    prior=json.loads(Path(INPUTS['prior']).read_bytes())['results']
    controls_set={key for key,r in prior.items() if r['data']['distortions']}
    rows=replay.tasks(cases,controls_set)
    for row in rows:
        n=6 if row['control'] else 3
        row['limits'].update(native_calls=n,packet_visits=n*row['native_packets'])
    # Distribute approximately equal packet work among the two shards.
    rows.sort(key=lambda t:-t['limits']['packet_visits'])
    balanced=[]
    for i in range(0,len(rows),2):
        pair=rows[i:i+2]
        balanced.extend(pair[::-1] if i%4 else pair)
    return balanced


if __name__=='__main__':
    if sys.argv[1] not in ('request','prepare','report'):
        raise SystemExit('Run the frozen native stage through lll.studies as a user service.')
    print(stage(sys.argv[1],'height','analysis/lll/flight_height.py',TESTS,
          'Vertical and slow cross decomposition at sealed settings with generated control designs',
          INPUTS,tasks(),workers=2,wall=1200,seeds=('analysis/lll/ilvis0_tangent.cpp',
          'analysis/lll/ilvis0_native.c','analysis/tests/test_task_resume.py',
          'analysis/tests/test_ilvis0_measured_globe.py')))
