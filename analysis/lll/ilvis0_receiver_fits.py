# SPDX-License-Identifier: AGPL-3.0-or-later
"""Replay known trajectories, then fit the eleven independently selected GPS intervals."""
import argparse
import json
from pathlib import Path

import numpy as np

from . import ilvis0_fit_phases as phases
from . import ilvis0_known_answer_finish as finish
from . import ilvis0_receiver_information as audit
from . import ilvis0_recovered_fits as fits
from . import ilvis0_review_study as review
from . import ilvis0_stretch_checks as checks
from .ilvis0_matched_observed_inputs import _write_equal
from .ilvis0_solver_position import physical_metric
from .studies import recoverable
from .studies.artifacts import encoded
from .studies.closed import ClosedStudy


ID = 'ilvis0-receiver-fits-v1'
FOLDER = 'docs/ilvis0-receiver-fits/'
PLAN = FOLDER+'PLAN.md'
ADAPTER = 'analysis/lll/ilvis0_receiver_fits.py'
TEST = 'analysis/tests/test_ilvis0_receiver_fits.py'
POINTS = FOLDER+'control-endpoints.json'
AUDIT = audit.FOLDER+'result.json'
SCOPE = {'control': 'replay the generating and saved endpoint tracks of fifteen one-degree controls',
         'primary': 'primary fits of the eleven audited GPS-selected intervals',
         'repeat': 'perturbed repeat fits of the eleven audited GPS-selected intervals'}
TESTS = ('test_all_eleven_get_eight_primary_tasks','test_track_check_detects_equal_cost_wrong_track',
         'test_all_fifteen_control_replays_are_bounded','test_recovery_path_loads_audited_interval',
         'test_known_trajectory_primary_and_repeat','test_repeat_rejects_bad_cost_epoch_track_or_convergence',
         'test_incomplete_comparison_withholds_rotation','test_replay_reproduces_published_costs',
         'test_every_native_sweep_is_reserved_before_it_runs','test_reboot_resume_skips_sealed_and_preserves_charges')


def load(path):
    return json.loads(path.read_bytes())


def control_inventory(root):
    """Bind the individually verified first and last round to the original task and noise draw."""
    parent = ClosedStudy(root, 'data/'+finish.ID)
    try:
        controls = []
        for key, task in sorted(parent.tasks.items()):
            if task['fit']['offset_dph'] != 1:
                continue
            if task['group'] != finish.NEW or task['origin_dph'] != 1:
                raise ValueError('unexpected one-degree control')
            search = parent.artifact(key, 'search.json')
            rounds = sorted({1,len(search['rounds'])})
            endpoints = []
            for number in rounds:
                saved = parent.artifact(key, f'round-{number:02d}.json')
                endpoints.append(dict(round=number, **{k:saved[k] for k in
                    ('active_parameters','normalized_parameters','residual_sum_squares','converged')}))
            controls.append(dict(identity=key, segment_id=task['segment_id'], origin=task['origin'],
                fit=task['fit'], source_task=task['source_task'], source_path=task['source_path'],
                source_sha256=task['source_sha256'], compressed_bytes=task['compressed_bytes'],
                native_packets=task['native_packets'], endpoints=endpoints,
                known_cost=search['known_settings_cost'], track_sha256=search['made_track_sha256'],
                parent_receipt=parent.rows[key]['artifact_sha256']))
        if len(controls)!=15 or len({r['segment_id'] for r in controls})!=5:
            raise ValueError('all fifteen known-answer controls required')
        _write_equal(root/POINTS,encoded(dict(parent=parent.completion,controls=controls)))
    finally:
        parent.close()


def control_tasks(root):
    return [dict(row,input_key='points',limits=phases.limits(1+len(row['endpoints']),row['native_packets']))
            for row in load(root/POINTS)['controls']]


def track_rms(one, two, receiver):
    one, two, receiver = (np.asarray(x, dtype=float) for x in (one, two, receiver))
    if one.shape != two.shape or one.shape != receiver.shape or not len(one) or one.shape[1:] != (3,):
        raise ValueError('aligned three-coordinate receiver epochs required')
    delta = one-two
    delta[:,1] = (delta[:,1]+np.pi)%(2*np.pi)-np.pi
    rms = np.sqrt(np.mean((delta*physical_metric(receiver))**2,axis=0))
    if not np.isfinite(rms).all():
        raise ValueError('nonfinite track distance')
    return rms.tolist()


def replay(task, context):
    values,times,gps,_ = finish.known.load_stretch(task,context)
    cases = load(context.input_path('cases'))[finish.NEW]['cases']
    case, = [c for c in cases if c['segment_id']==task['segment_id']]
    kernels = phases.kernels(context)
    model = task['origin']
    track,truth,made = finish.made_track(values,times,gps,case,model,1.,**kernels)
    if made['made_track_sha256']!=task['track_sha256']:
        raise ValueError('known noisy track hash differs')
    problem,_ = checks.build_problem(values,times,track,checks.receiver_covariance(times,track),
                                     task['fit'],**kernels)
    clean_residual = problem.whiten(truth-track)
    if not np.isclose(clean_residual@clean_residual,task['known_cost'],rtol=1e-6,atol=0):
        raise ValueError('generating cost differs')
    outputs, metrics = [], []
    for p in task['endpoints']:
        if p['active_parameters']!=list(problem.bounds.active):
            raise ValueError('known endpoint parameter order differs')
        trajectory,_,_ = problem.prediction_tangent(np.asarray(p['normalized_parameters']),model)
        residual = problem.whiten(trajectory-track)
        if not np.isclose(residual@residual,p['residual_sum_squares'],rtol=1e-6,atol=0):
            raise ValueError('saved endpoint cost differs')
        outputs.append(trajectory)
        metrics.append(dict(round=p['round'],cost_ratio=p['residual_sum_squares']/task['known_cost'],
                            truth_rms_m=track_rms(trajectory,truth,track)))
    a,b = (task['endpoints'][j]['residual_sum_squares'] for j in (0,-1))
    outcome = dict(segment_id=task['segment_id'],model=model,rounds=metrics,
                   distinct_rounds=len(outputs)==2,relative_cost_difference=abs(a-b)/max(1.,a,b),
                   endpoint_rms_m=track_rms(outputs[0],outputs[-1],track))
    context.save('replay.json',outcome)
    return dict(passed=True,observed_fit_starts=0)


def fit_tasks(root, primary=None):
    records = load(root/AUDIT)['records']
    intervals = audit.tasks(root)
    profiles = {r['segment_id']:r for r in records}
    if len(records)!=11 or set(profiles)!={i['identity'] for i in intervals}:
        raise ValueError('incomplete audit inventory')
    tasks = []
    for interval in intervals:
        key = interval['identity']
        record = profiles[key]
        if not record['outcome']['passed'] or len(record['profiles'])!=8 or not record['audit']:
            raise ValueError('incomplete interval audit')
        for fit in fits.info.GRID:
            label = checks.label(fit)
            columns = record['profiles'][label]['columns']
            if len(columns)!=(27 if fit['case']=='profiled_removal' else 26):
                raise ValueError('incomplete parameter grid')
            tasks.append(dict(identity=key+'-'+label,input_key='information',interval=interval,fit=fit,
                              primary=None,limits=phases.limits(201,interval['maximum_packets'])))
    if primary is None:
        return tasks
    if set(primary)!={t['identity'] for t in tasks}:
        raise ValueError('incomplete primary inventory')
    repeats = []
    for task in tasks:
        row = primary[task['identity']]
        if row['result']['passed']:
            fit = phases.artifact(root,row,'fit.json')
            task['primary'] = dict(endpoint=fit['normalized_parameters'],active=fit['active_parameters'],
                                   receipt=row['envelope_sha256'])
            repeats.append(task)
    return repeats


def _evaluate(task,context):
    scope = context.manifest['scope']
    if scope==SCOPE['control']:
        return replay(task,context)
    role = 'primary' if task['primary'] is None else 'repeat'
    interval,fit = task['interval'],task['fit']
    key = interval['identity']
    if scope!=SCOPE[role] or fit not in fits.info.GRID or task['identity']!=key+'-'+checks.label(fit):
        raise ValueError('undeclared observed task')
    values,times,gps,details = audit.audit(interval,context)
    record, = [r for r in load(context.input_path('information'))['records'] if r['segment_id']==key]
    if details!=record['audit']:
        raise ValueError('interval audit changed')
    problem,start = checks.build_problem(values,times,gps,checks.receiver_covariance(times,gps),
                                         fit,**phases.kernels(context))
    names = list(problem.bounds.active)
    if set(names)!=set(record['profiles'][checks.label(fit)]['columns']):
        raise ValueError('parameter columns changed')
    if role=='repeat':
        if names!=task['primary']['active']:
            raise ValueError('repeat parameter order changed')
        start = fits.repeat_start(task['primary']['endpoint'])
    result,track = fits.fit_track(problem,start,fit['model'])
    context.save('fit.json',dict(result,start=start.tolist(),provenance=details['provenance']))
    context.save('track.json',track)
    return dict(passed=True,observed_fit_starts=1,converged=result['converged'],scientific_decision='abstain')


evaluate = recoverable.guarded(_evaluate)


def report_fits(root, primary, repeat):
    records = []
    fields = ('model','residual_sum_squares','converged','evaluations','message',
              'exact_projected_gradient_relative','endpoint_replay_agrees')
    for interval in audit.tasks(root):
        key = interval['identity']
        rows = []
        for fit in fits.info.GRID:
            identity = key+'-'+checks.label(fit)
            row = dict(case=fit['case'],model=fit['model'])
            tracks = []
            for role,phase in (('primary',primary),('repeat',repeat)):
                envelope = phase.get(identity)
                if envelope is None:
                    row[role+'_unavailable'] = True
                    continue
                row[role+'_receipt'] = envelope['envelope_sha256']
                if not envelope['result']['passed']:
                    row[role+'_failure'] = envelope['result']
                    continue
                outcome = phases.artifact(root,envelope,'fit.json')
                row[role] = {k:outcome[k] for k in fields}
                tracks.append(phases.artifact(root,envelope,'track.json'))
            if len(tracks)==2:
                row['agreement'] = fits.compare(row['primary'],row['repeat'],*tracks)
            rows.append(row)
        records.append(dict(segment_id=key,date=interval['chosen']['date'],fits=rows,
                            comparison=fits.interpretation(rows)))
    result = dict(intervals=records,primary_tasks=len(primary),repeat_tasks=len(repeat),
                  scientific_decision='abstain')
    _write_equal(root/(FOLDER+'result.json'),encoded(result))
    lines = ['# Fits of the 11 GPS-selected NASA stretches','',
        f'{len(primary)} primary tasks and {len(repeat)} repeat tasks closed. Every stretch needed all eight model and processing pairs to pass.','',
        '| Flight date | Stretch | Passing pairs | Shape comparison |','| --- | --- | ---: | --- |']
    for row in sorted(records,key=lambda r:(r['date'],r['segment_id'])):
        count = sum(f.get('agreement',{}).get('qualified',False) for f in row['fits'])
        lines.append(f"| {row['date']} | {row['segment_id'][:8]} | {count} / 8 | {row['comparison']['conditional_shape_preference']} |")
    lines.extend(['','Each comparison uses the assumed clock, gyro bounds and GPS error model. Agreement between two searches measures repeatability. The earlier GPS selection and these fits provide development evidence.',
                  '','[Fixed plan](PLAN.md) · [Costs, failures and receipts](result.json)'])
    _write_equal(root/(FOLDER+'RESULT.md'),('\n'.join(lines)+'\n').encode())
    return dict(primary=len(primary),repeat=len(repeat),intervals=len(records))


def campaign(root,action,reserved=0):
    if action=='inventory':
        control_inventory(root)
        return dict(controls=len(control_tasks(root)))
    sources = review.code_sources(root,ADAPTER,TEST,fits.TEST,checks.TEST,'analysis/tests/test_ilvis0_shape.py',
        'analysis/tests/test_task_resume.py','analysis/lll/ilvis0_native.c','analysis/lll/ilvis0_tangent.cpp',
        PLAN,POINTS,AUDIT,audit.TABLE,audit.scan.REFERENCE,audit.scan.RETENTION,audit.scan.inventory.INVENTORY,
        finish.CASES)
    request = FOLDER+'qualification.json'
    if action=='request':
        return review.request(root,sources=sources,output=request,report=FOLDER+'tests.xml')
    phases_done = {}
    for role in ('control','primary','repeat'):
        if role=='control':
            tasks = control_tasks(root)
            inputs = dict(points=POINTS,cases=finish.CASES,selection=checks.SELECTION,contexts=checks.CONTEXTS)
        else:
            tasks = fit_tasks(root,phases_done.get('primary'))
            inputs = dict(information=AUDIT,reference=audit.scan.REFERENCE,contexts=checks.CONTEXTS,
                          candidates=audit.TABLE,control_result=FOLDER+'control-result.json')
        identity = ID+'-'+role
        if tasks and not (root/'data'/identity).exists() and action!='report':
            review.prepare(root,identity=identity,scope=SCOPE[role],adapter=ADAPTER,plan=PLAN,sources=sources,
                qualification=request,tests=TESTS,inputs=inputs,tasks=tasks,workers=1 if role=='control' else min(2,len(tasks)),
                wall_s=3600 if role=='control' else 7*86400)
        if action=='prepare':
            return dict(study=identity,tasks=len(tasks))
        rows = phases.finish_phase(root,identity,tasks=tasks,reserved=reserved,execute=action=='run') if tasks else {}
        phases_done[role] = rows
        if role=='control':
            control = [dict(identity=k,receipt=v['envelope_sha256'],outcome=v['result'],
                            replay=phases.artifact(root,v,'replay.json') if v['result']['passed'] else None)
                       for k,v in sorted(rows.items())]
            _write_equal(root/(FOLDER+'control-result.json'),encoded(dict(controls=control,observed_fit_starts=0)))
            if len(control)!=15 or any(r['replay'] is None for r in control):
                raise ValueError('failed trajectory replay; observed phases blocked')
        print(json.dumps(dict(phase=role,completed=len(rows))),flush=True)
    return report_fits(root,phases_done['primary'],phases_done['repeat'])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('inventory','request','prepare','run','report'))
    parser.add_argument('--reserved-threads',type=int,default=0)
    args = parser.parse_args()
    print(json.dumps(campaign(Path.cwd(),args.action,args.reserved_threads)))
