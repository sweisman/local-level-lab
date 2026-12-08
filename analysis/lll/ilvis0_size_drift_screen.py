# SPDX-License-Identifier: AGPL-3.0-or-later
"""Finite local sensitivity screen for a paired, generated-track pitch-drift pilot."""
import argparse
from contextlib import closing
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import lsq_linear

from . import ilvis0_known_answer as known
from . import ilvis0_measured_globe as globe
from . import ilvis0_stretch_checks as checks
from .ilvis0_exploratory import load_kernel
from .studies import recoverable
from .studies.artifacts import encoded
from .studies.closed import ClosedStudy
from .studies.dependencies import source_closure
from .studies.runtime import Definition
from .ilvis0_matched_observed_inputs import _write_equal

ID = 'ilvis0-size-drift-screen-v1'
FOLDER = 'docs/ilvis0-size-drift-screen/'
ADAPTER = 'analysis/lll/ilvis0_size_drift_screen.py'
TEST = 'analysis/tests/test_ilvis0_size_drift_screen.py'
SCOPE = 'generated-track pitch-drift sensitivity at the three previously simulated standard globes'
END_DPH = .1
SIZE_FLOOR = .008
COST_FLOOR = .046


def pitch_ramp(count, period, endpoint_dph):
    """Signed radians added per raw gyro interval, using its midpoint on the nominal clock."""
    fraction = (np.arange(count)+.5)/count
    return (2*fraction-1)*math.radians(endpoint_dph)/3600*period


def inventory(root):
    with closing(ClosedStudy(root, 'data/'+globe.ID)) as source:
        rows = []
        for case in source.input('cases')['cases']:
            chosen = [s for s in case['sets'] if s['chosen']==globe.STANDARD]
            if not chosen:
                continue
            if len(chosen)!=1:
                raise ValueError('expected one standard globe per selected stretch')
            controls = {}
            for start in globe.STARTS:
                identity = f"{case['segment_id']}-{chosen[0]['name']}-3to3dph-{start}"
                control = source.artifact(identity, 'search.json')
                if control['error'] or control['chosen'] != globe.STANDARD:
                    raise ValueError('incomplete or mismatched saved control')
                controls[start] = {key:control[key] for key in
                                   ('fitted','residual_sum_squares','made_track_sha256','known_settings_cost')}
            if any(controls['low'][key] != controls['high'][key]
                   for key in ('made_track_sha256','known_settings_cost')):
                raise ValueError('the two starts used different control tracks')
            rows.append(dict(case, chosen=chosen[0], controls=controls))
        if len(rows)!=3 or len({row['date'] for row in rows})!=3:
            raise ValueError('exactly three historical standard-globe controls required')
        return dict(source_manifest=source.completion['manifest_sha256'],
                    source_summary=source.completion['summary_sha256'], cases=rows)


def bounded_projection(columns, change, point):
    """Retain every column and the remaining box around the generating settings."""
    solved = lsq_linear(columns, -change, bounds=(-1-point,1-point), method='bvls',
                        tol=1e-12, max_iter=400)
    if not solved.success:
        raise ValueError('bounded sensitivity calculation did not finish')
    residual = change+columns@solved.x
    return solved.x, float(residual@residual)


def _evaluate(task, context):
    if context.manifest['scope']!=SCOPE or task['limits']['native_calls']!=3:
        raise ValueError('three charged predictions per stretch required')
    case = next(c for c in json.loads(context.input_path('cases').read_bytes())['cases']
                if c['segment_id']==task['identity'])
    values,times,gps,provenance = known.load_stretch(task,context)
    directory = context.root/'shards'/f'{context.shard:03d}'/'kernels'
    kernel, value_build = load_kernel(directory)
    function,setter,build = globe.load_measured(directory)
    sources = context.manifest['sources']
    if (value_build['source_sha256']!=sources['analysis/lll/ilvis0_native.c']
            or build['fitting_kernel_sha256']!=sources['analysis/lll/ilvis0_tangent.cpp']):
        raise ValueError('frozen kernels required')
    problem,_ = globe.build_measured(values,times,gps,3.,globe.STANDARD,kernel=kernel,
                                     function=function,setter=setter,reserve=context.charge)
    saved = case['settings']['3']
    if list(problem.base.bounds.active)!=saved['active_parameters']:
        raise ValueError('generator parameter order changed')
    point = problem.point(saved['normalized_parameters'],globe.STANDARD)
    clean,jac,_ = problem.prediction_tangent(point,globe.MODEL)
    residual = problem.whiten(clean-gps)
    if not math.isclose(float(residual@residual),saved['residual_sum_squares'],rel_tol=known.REPRODUCED):
        raise ValueError('saved generator cost changed')
    noise = globe.noise(problem,case['segment_id'],3.,case['chosen']['name'],saved['residual_sum_squares'])
    track = clean+noise
    track[:,1]=(track[:,1]+math.pi)%(2*math.pi)-math.pi
    from .studies.artifacts import digest
    if digest(np.ascontiguousarray(track).tobytes())!=case['controls']['low']['made_track_sha256']:
        raise ValueError('regenerated GPS track differs from both saved controls')
    columns = problem.whiten_columns(jac)
    n = len(saved['active_parameters'])
    reference = case['controls']['low']['known_settings_cost']
    clean_pitch = problem.base.theta[:,1].copy()
    ramp = pitch_ramp(len(clean_pitch),.005,END_DPH)
    results = []
    for sign in (-1,1):
        problem.base.theta[:,1] = clean_pitch+sign*ramp
        altered,_,_ = problem.prediction_tangent(point,globe.MODEL)
        change = problem.whiten(altered-clean)
        _,fixed = bounded_projection(columns[:,:n],change,point[:n])
        step,free = bounded_projection(columns,change,point)
        size_range = globe.RANGES['globe_size']
        size_shift = step[n]*(size_range[1]-size_range[0])/2
        gain = (fixed-free)/(reference+fixed)
        results.append(dict(sign=sign, fixed_excess_cost=fixed, free_excess_cost=free,
                            projected_size_shift=size_shift, projected_gain=gain,
                            clears_both=abs(size_shift)>=SIZE_FLOOR and gain>=COST_FLOOR))
    context.save('screen.json',dict(date=case['date'],known_noise_cost=reference,signs=results,
                                    provenance=provenance))
    return dict(passed=True, date=case['date'], informative=any(r['clears_both'] for r in results),
                observed_fit_starts=0, scientific_decision='abstain')


evaluate = recoverable.guarded(_evaluate)


def prepare(root):
    if (root/'data'/ID).exists():
        raise ValueError('screen already prepared')
    cases = inventory(root)
    _write_equal(root/(FOLDER+'cases.json'),encoded(cases))
    tasks = [dict(identity=c['segment_id'],segment_id=c['segment_id'],input_key='cases',
                  **{k:c[k] for k in globe.TASK_KEYS},
                  limits=dict(native_calls=3,packet_visits=3*c['native_packets'],bound_calls=0,bound_steps=0))
             for c in cases['cases']]
    sources = source_closure(root,[ADAPTER,TEST,'analysis/lll/ilvis0_native.c','analysis/lll/ilvis0_tangent.cpp'])
    config = dict(id=ID,scope=SCOPE,sources=sources,adapter=ADAPTER,workers=1,threads=1,maximum_wall_s=600,
                  inputs=dict(cases=FOLDER+'cases.json',plan=FOLDER+'PLAN.md',selection=checks.SELECTION,
                              contexts=checks.CONTEXTS),tasks=tasks)
    return Definition.from_dict(config,root).prepare(root)['limits']


def report(root):
    with closing(ClosedStudy(root,'data/'+ID)) as study:
        if set(study.rows)!=set(study.tasks) or not all(r['passed'] for r in study.rows.values()):
            raise ValueError('complete technical screen required')
        rows=[study.artifact(t,'screen.json') for t in study.tasks]
        informative=sum(any(s['clears_both'] for s in row['signs']) for row in rows)
        result=dict(manifest=study.completion['manifest_sha256'],summary=study.completion['summary_sha256'],
                    calls=study.summary['charged']['native_calls'], rows=rows,informative=informative,
                    qualifies=len(rows)==3 and informative>=2, refits=0)
        _write_equal(root/(FOLDER+'result.json'),encoded(result))
        return dict(calls=result['calls'],informative=informative,qualifies=result['qualifies'],
                    signs=[(row['date'],row['signs']) for row in rows])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','report'))
    action=parser.parse_args().action
    print(json.dumps(dict(prepare=prepare,report=report)[action](Path.cwd()),indent=1))
