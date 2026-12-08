# SPDX-License-Identifier: AGPL-3.0-or-later
"""Fit and independently repeat the fixed eight cases on the 16 recovered intervals."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from . import ilvis0_fit_phases as phases
from . import ilvis0_receiver_information as audit
from . import ilvis0_recovered_information as info
from . import ilvis0_review_study as review
from . import ilvis0_shape as shape
from . import ilvis0_standard_continuation as standard
from . import ilvis0_stretch_checks as checks
from .ilvis0_matched_observed_inputs import _write_equal
from .ilvis0_solver_position import physical_metric
from .studies import recoverable
from .studies.artifacts import encoded

ID = 'ilvis0-recovered-fits-v1'
FOLDER = 'docs/ilvis0-recovered-fits/'
ADAPTER = 'analysis/lll/ilvis0_recovered_fits.py'
TEST = 'analysis/tests/test_ilvis0_recovered_fits.py'
SCOPE = 'primary and perturbed repeat of the eight fixed model cases on each recovered interval'
CASES = info.FOLDER+'cases.json'
INFORMATION = info.FOLDER+'result.json'
MOTION = info.ablation.FOLDER+'receiver-motion.csv'
ADDED_DATES = ('2011-10-17','2015-10-12')
TESTS = ('test_exact_grid_and_repeat_start', 'test_known_trajectory_primary_and_repeat',
         'test_repeat_rejects_bad_cost_epoch_track_or_convergence',
         'test_incomplete_comparison_withholds_rotation', 'test_replay_reproduces_published_costs',
         'test_every_native_sweep_is_reserved_before_it_runs',
         'test_reboot_resume_skips_sealed_and_preserves_charges')


def repeat_start(point):
    point = np.asarray(point,float)
    if not np.isfinite(point).all() or np.any(np.abs(point)>1):
        raise ValueError('invalid primary endpoint')
    return np.clip(point+np.where(point>=0,-.01,.01),-1,1)


def fit_track(problem,point,model):
    fit = shape.fit_shape_candidate(problem,model,start=point,maximum_evaluations=checks.EVALUATIONS)
    predicted,_,boundaries = problem.prediction_tangent(np.array(fit['normalized_parameters']),model)
    residual = problem.whiten(predicted-problem.gps)
    replay = float(residual@residual)
    if not np.isfinite(predicted).all() or not np.isfinite(replay):
        raise ValueError('nonfinite endpoint prediction')
    fit.update(evaluations=fit['evaluations']+1,endpoint_replay_cost=replay,
               endpoint_replay_agrees=bool(np.isclose(replay,fit['residual_sum_squares'],rtol=1e-6,atol=0)),
               endpoint_packet_boundaries=boundaries)
    track = dict(times_s=problem.gps_times.tolist(),predicted=predicted.tolist(),
                 gps=problem.gps.tolist())
    return fit,track


def compare(primary,repeat,one,two):
    if one['times_s']!=two['times_s'] or one['gps']!=two['gps']:
        raise ValueError('different receiver epochs or coordinates')
    gps = np.asarray(one['gps'])
    delta = np.array(one['predicted'])-np.array(two['predicted'])
    if delta.shape!=gps.shape or len(gps)!=len(one['times_s']) or not np.isfinite(delta).all():
        raise ValueError('different or invalid predicted track')
    delta[:,1] = (delta[:,1]+np.pi)%(2*np.pi)-np.pi
    rms = np.sqrt(np.mean((delta*physical_metric(gps))**2,axis=0))
    a,b = (fit['residual_sum_squares'] for fit in (primary,repeat))
    relative = abs(a-b)/max(1.,a,b)
    stopped = all(fit['converged'] and fit['exact_projected_gradient_relative']<=1e-4
                  and fit['endpoint_replay_agrees'] for fit in (primary,repeat))
    return dict(qualified=bool(stopped and relative<=1e-6 and np.all(rms<=.01)),
                both_stopped_and_replayed=bool(stopped),relative_cost_difference=relative,
                track_rms_neu_m=rms.tolist())


def inventory(root):
    selected = json.loads((root/CASES).read_bytes())['cases']
    receipt = json.loads((root/INFORMATION).read_bytes())
    labels = {checks.label(f):27 if f['case']=='profiled_removal' else 26 for f in info.GRID}
    if (len(selected)!=16 or receipt['passed']!=16 or
            set(receipt['records'])!={c['segment']['segment_id'] for c in selected}):
        raise ValueError('complete information inventory required')
    for c in selected:
        profiles = receipt['records'][c['segment']['segment_id']]['profiles']
        if (profiles.keys()!=labels.keys() or any(len(p['columns'])!=labels[k] or p['count']!=labels[k]
                                                 for k,p in profiles.items())):
            raise ValueError('incomplete parameter information')
    return selected


def fit_tasks(root,completed=None):
    tasks = []
    for case in inventory(root):
        key = case['segment']['segment_id']
        for fit in info.GRID:
            identity = key+'-'+checks.label(fit)
            primary = None
            if completed is not None:
                row = completed[identity]
                if not row['result']['passed']:
                    continue
                previous = phases.artifact(root,row,'fit.json')
                primary = dict(endpoint=previous['normalized_parameters'],active=previous['active_parameters'],
                               receipt=row['envelope_sha256'])
            tasks.append(dict(identity=identity,input_key='cases',segment_id=key,fit=fit,primary=primary,
                              limits=phases.limits(201,case['maximum_packets'])))
    return tasks


def _evaluate(task,context):
    fit = task['fit']
    key = task['segment_id']
    if context.manifest['scope']!=SCOPE or fit not in info.GRID or task['identity']!=key+'-'+checks.label(fit):
        raise ValueError('fixed 16-interval model grid required')
    case, = [c for c in json.loads(context.input_path('cases').read_bytes())['cases'] if c['segment']['segment_id']==key]
    values,times,gps,provenance = info.extract(case,context)
    old = json.loads(context.input_path('information').read_bytes())['records'][key]
    if provenance!=old['provenance'] or len(values)>case['maximum_packets']:
        raise ValueError('extraction differs from the information check')
    problem,start = checks.build_problem(values,times,gps,checks.receiver_covariance(times,gps),
                                         fit,**phases.kernels(context))
    names = list(problem.bounds.active)
    if set(names)!=set(old['profiles'][checks.label(fit)]['columns']):
        raise ValueError('parameter columns differ from the information check')
    if task['primary'] is not None:
        if names!=task['primary']['active']:
            raise ValueError('changed repeat parameter order')
        start = repeat_start(task['primary']['endpoint'])
    result,track = fit_track(problem,start,fit['model'])
    context.save('fit.json',dict(result,start=start.tolist(),bounds=problem.bounds.limits,provenance=provenance))
    context.save('track.json',track)
    return dict(passed=True,observed_fit_starts=1,converged=result['converged'],scientific_decision='abstain')


evaluate = recoverable.guarded(_evaluate)


def interpretation(rows):
    if len(rows)!=8 or any(not row.get('agreement',{}).get('qualified') for row in rows):
        return dict(conditional_shape_preference='unresolved',rotation_diagnostics=None,
                    scientific_decision='abstain')
    cases = []
    for case in checks.CASES:
        fits = [r['primary'] for r in rows if r['case']==case and r['model']!='flat_geographic_field']
        cases.append(dict(case_id=case,fits=fits))
    return shape.hierarchical_profile(cases)


def package(root,primary,repeat):
    with (root/MOTION).open() as stream:
        motion = {r['identity']:r for r in csv.DictReader(stream) if r['kind']=='recovered'}
    records = []
    for case in inventory(root):
        key = case['segment']['segment_id']
        fits = []
        for fit in info.GRID:
            identity = key+'-'+checks.label(fit)
            row = dict(model=fit['model'],case=fit['case'])
            fits.append(row)
            for role,sealed in (('primary',primary),('repeat',repeat)):
                if identity not in sealed:
                    row[role+'_unavailable'] = True
                    continue
                source = sealed[identity]
                row[role+'_receipt'] = source['envelope_sha256']
                if not source['result']['passed']:
                    row[role+'_failure'] = source['result']
                    continue
                outcome = phases.artifact(root,source,'fit.json')
                row[role] = {k:outcome[k] for k in ('model','residual_sum_squares','converged','evaluations',
                    'exact_projected_gradient_relative','endpoint_replay_agrees','active_bounds','message')}
            if 'primary' in row and 'repeat' in row:
                row['agreement'] = compare(row['primary'],row['repeat'],phases.artifact(root,primary[identity],'track.json'),
                                           phases.artifact(root,repeat[identity],'track.json'))
        records.append(dict(segment_id=key,date=case['date'],additional_leg=case['date'] in ADDED_DATES,
            motion_exception=motion[case['source_task']]['inside_published_range']=='False',
            fits=fits,comparison=interpretation(fits)))
    result = dict(primary_tasks=len(primary),repeat_tasks=len(repeat),intervals=records,scientific_decision='abstain')
    _write_equal(root/(FOLDER+'result.json'),encoded(result))
    return dict(primary_tasks=len(primary),repeat_tasks=len(repeat),intervals=len(records))


def campaign(root,action,reserved=0):
    sources = review.code_sources(root,ADAPTER,TEST,checks.TEST,'analysis/tests/test_ilvis0_shape.py',
        'analysis/tests/test_task_resume.py',
        'analysis/lll/ilvis0_native.c','analysis/lll/ilvis0_tangent.cpp',FOLDER+'PLAN.md',CASES,INFORMATION,MOTION)
    request = FOLDER+'qualification.json'
    if action=='request':
        return review.request(root,sources=sources,output=request,report=FOLDER+'tests.xml')
    fixed = standard.campaign(root,'report')
    new = audit.campaign(root,'report')
    if fixed['complete_dates']!=3 or new['intervals']!=11 or new['profiles']!=8*new['audits_passed']:
        raise ValueError('preceding comparisons or audited information checks are incomplete')
    prior = {}
    for role in ('primary','repeat'):
        identity = ID+'-'+role
        tasks = fit_tasks(root,prior.get('primary'))
        if not tasks:
            prior[role] = {}
            continue
        if not (root/'data'/identity).exists() and action!='report':
            review.prepare(root,identity=identity,scope=SCOPE,adapter=ADAPTER,plan=FOLDER+'PLAN.md',sources=sources,
                qualification=request,tests=TESTS,inputs=dict(cases=CASES,information=INFORMATION,
                contexts=checks.CONTEXTS,earlier_comparison=standard.FOLDER+'result.json',
                receiver_audit=audit.FOLDER+'result.json'),tasks=tasks,workers=min(2,len(tasks)),wall_s=7*86400)
        prior[role] = phases.finish_phase(root,identity,tasks=tasks,reserved=reserved,execute=action=='run')
    return package(root,prior['primary'],prior['repeat'])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('request','run','report'))
    parser.add_argument('--reserved-threads',type=int,default=0)
    args = parser.parse_args()
    print(json.dumps(campaign(Path.cwd(),args.action,args.reserved_threads)))
