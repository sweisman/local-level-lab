# SPDX-License-Identifier: AGPL-3.0-or-later
"""One bounded replay and synthetic local design per original representative."""
from contextlib import closing
from copy import copy
import json
import math
from pathlib import Path
import sys
import numpy as np
from . import flight_local as local, ilvis0_measured_size as size, ilvis0_fit_phases as phases
from .flight_review import stage, keep, DOC
from .ilvis0_size_drift_screen import pitch_ramp
from .studies import recoverable
from .studies.artifacts import encoded
from .studies.closed import ClosedStudy

checks=size.checks
measured=size.measured
ENDPOINTS=DOC+'size-endpoints.json'
TESTS=['test_readonly_control','test_projection','test_zero_field','test_frequency','test_reboot_resume_skips_sealed_and_preserves_charges']


def bind(root):
    with closing(ClosedStudy(root,'data/'+size.ID)) as study:
        baseline=json.loads((root/size.FOLDER/'result.json').read_bytes())['run']
        if (study.completion['manifest_sha256']!=baseline['manifest_sha256'] or
                study.completion['summary_sha256']!=baseline['summary_sha256'] or
                study.input('cases',raw=True)!=(root/size.CASES).read_bytes() or len(study.rows)!=54):
            raise ValueError('unverified parent')
        out={}
        for task in size.tasks(study.input('cases')):
            key=task['identity']
            record=study.artifact(key,'search.json')
            out[key]=dict(receipt=study.rows[key]['artifact_sha256'],
                          **{k:record[k] for k in ('active_parameters','normalized_parameters','residual_sum_squares')})
    keep(root/ENDPOINTS,encoded(out))


def tasks(cases,controls):
    if len(controls)!=9 or not controls<={c['segment_id'] for c in cases} or len(cases)!=27 or len({c['date'] for c in cases})!=27:
        raise ValueError('all 27 dates required')
    return [dict(identity=c['segment_id'],control=c['segment_id'] in controls,input_key='cases',segment_id=c['segment_id'],
                 **{k:c[k] for k in size.TASK_KEYS},native_kind='tangent',
                 limits=dict(phases.limits(7 if c['segment_id'] in controls else 4,c['native_packets']),bound_calls=1,bound_steps=1)) for c in cases]


def replay(problem,case,endpoints,control):
    saved=case['saved']
    point=problem.point(saved['normalized_parameters'],measured.STANDARD)
    records={'standard':dict(saved,normalized_parameters=point,active_parameters=saved['active_parameters']+list(size.NAMES))}
    for t in size.tasks(dict(cases=[case])):
        records[t['start']]=endpoints[t['identity']]
    summary={}
    for name,row in records.items():
        if row['active_parameters']!=list(problem.bounds.active):
            raise ValueError('parameter order')
        path,raw,_=problem.prediction_tangent(np.array(row['normalized_parameters']),size.MODEL)
        residual=problem.whiten(path-problem.gps)
        cost=float(residual@residual)
        if not math.isclose(cost,row['residual_sum_squares'],rel_tol=1e-6):
            raise ValueError('cost mismatch')
        if name=='standard':
            baseline=path
            standard_raw=raw
            jac=problem.whiten_columns(raw)
            time_axis=problem.base.bounds.active.index('time_offset')
            clock=raw[:,time_axis].reshape(-1,3)*np.linspace(-.005,.005,len(path))[:,None]/problem.base.bounds.limits['time_offset']
            timing=problem.base.whiten_stacked(clock.ravel())
        summary[name]=dict(energy=local.reduction(residual).tolist(),cost=cost,
                           rms_m=local.rms((path-problem.gps)*local.physical_metric(problem.gps)))
    ramp=None
    if control:
        changed=copy(problem)
        changed.base=copy(problem.base)
        changed.base.theta=problem.base.theta.copy()
        changed.base.theta[:,1]+=pitch_ramp(len(changed.base.theta),.005,.1)
        changed.base.theta.setflags(write=False)
        altered=changed.prediction_tangent(point,size.MODEL)[0]
        ramp=problem.whiten(altered-baseline)
    return summary,baseline,jac,point,ramp,timing,standard_raw


def _evaluate(task,context):
    recoverable.project_root(context.root)
    case,=[r for r in json.loads(context.input_path('cases').read_bytes())['cases'] if r['segment_id']==task['identity']]
    values,times,gps,provenance=size.known.load_stretch(task,context)
    if not np.allclose(np.diff(times),1,atol=1e-8,rtol=0):
        raise ValueError('uneven GPS times')
    scratch=context.root/'shards'/f'{context.shard:03d}'/'kernels'
    kernels=phases.kernels(context)
    function,setter,build=measured.load_measured(scratch)
    probe=local.field_probe(scratch,kernels['tangent'])
    problem,_=measured.build_measured(values,times,gps,3.,measured.STANDARD,kernel=kernels['kernel'],
                                       function=function,setter=setter,reserve=context.charge)
    context.charge(bound_calls=1,bound_steps=1)
    summary,clean,jac,point,ramp,clock,original=replay(problem,case,json.loads(context.input_path('endpoints').read_bytes()),task['control'])
    scale=math.sqrt(summary['standard']['cost']/gps.size)
    unit=np.random.default_rng(int(task['identity'][:16],16)).normal(size=gps.size)
    noise=scale*unit
    covariance=checks.receiver_covariance(times,gps)
    draws=dict(clean=np.zeros_like(unit),half=noise/2,full=noise,
               independent=problem.base.whiten_stacked(noise*np.sqrt(np.diag(covariance))))
    modes={name:dict(controls={}) for name in checks.CASES}
    designs={name:{} for name in modes}
    for model in (checks.MATCHED_MODELS if task['control'] else (size.MODEL,'sphere_still')):
        field=model=='sphere_still'
        config=dict(model=model,case='profiled_removal',offset_dph=3.)
        base,x=checks.build_problem(values,times,gps,covariance,config,
                                    **(dict(kernels,tangent=probe) if field else kernels))
        if list(base.bounds.active)!=case['saved']['active_parameters']+['earth_removal']:
            raise ValueError('incomplete nuisance model')
        if model==size.MODEL:
            x[:-1]=point[:-3]
            # At zero removal its derivative is -1/4 of the normalized rotation lane.
            path=clean
            raw=np.column_stack([original[:,:-3],-original[:,-1]/4])
        else:
            path,raw,_=base.prediction_tangent(x,model)
        columns=base.whiten_columns(raw)
        for name,profile in checks.CASES.items():
            active=slice(None) if profile else slice(None,-1)
            nuisance=columns[:,active]
            control={}
            for label,indices in [('all',list(range(nuisance.shape[1]))),
                                  ('fixed_gyros',[i for i in range(nuisance.shape[1]) if i not in (9,10,11)])]:
                control[label]=local.recovery(base,nuisance[:,indices],x[indices],raw[:,indices],draws,scale)
            modes[name]['controls'][model]=control
            designs[name][model]=(base.whiten(path-gps),local.inverse(nuisance)[0])
            if model==size.MODEL:
                modes[name]['size']=local.information(nuisance,jac[:,-3:]/np.array([.75,2.,2.]),unit)
            if field:
                signal=np.column_stack([base.whiten_stacked(c.copy()) for c in probe.columns.T])
                modes[name]['field']=local.information(nuisance,signal,unit)
    for name,group in modes.items():
        group['costs']=local.compare(designs[name],noise) if task['control'] else None
    data=dict(date=case['date'],provenance=provenance,measured=build,field_probe=probe.hashes,
              noise_scale=scale,epochs=len(times),endpoints=summary,modes=modes,
              distortions=local.distortions(jac,point,noise,ramp,clock) if task['control'] else None)
    context.save('diagnosis.json',data)
    return dict(passed=True,scientific_decision='abstain',observed_fit_starts=0,date=case['date'])


evaluate=recoverable.guarded(_evaluate)


if __name__=='__main__':
    action=sys.argv[1]
    if action=='bind':
        bind(Path.cwd())
    else:
        controls='docs/ilvis0-measured-size-diagnosis/result.json'
        chosen={r['segment_id'] for r in json.loads(Path(controls).read_bytes())['rows'] if r['used_to_make_tracks']}
        print(stage(action,'path-controls','analysis/lll/flight_replay.py',TESTS,
              'Closed endpoint replays and generated local controls, no observed searches',
              dict(cases=size.CASES,selection=checks.SELECTION,contexts=checks.CONTEXTS,endpoints=ENDPOINTS,controls=controls,original_plan=DOC+"replay-plan.md",technical=DOC+"replay-terminal.json"),
              tasks(json.loads(Path(size.CASES).read_bytes())['cases'],chosen),workers=2,wall=760,
              seeds=('analysis/lll/ilvis0_tangent.cpp','analysis/lll/ilvis0_native.c',
                     'analysis/tests/test_task_resume.py','analysis/tests/test_ilvis0_measured_globe.py')))
