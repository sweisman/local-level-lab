# SPDX-License-Identifier: AGPL-3.0-or-later
"""Verify the sealed control trajectories before launching the unchanged observed fits."""
import argparse
import json
import math
from pathlib import Path

from . import ilvis0_receiver_fits as study
from . import ilvis0_review_study as review
from . import ilvis0_fit_phases as phases
from .ilvis0_matched_observed_inputs import _write_equal
from .studies import recoverable
from .studies.artifacts import encoded


ID = 'ilvis0-receiver-fits-v2'
ADAPTER = 'analysis/lll/ilvis0_receiver_fit_continuation.py'
TEST = 'analysis/tests/test_ilvis0_receiver_fit_continuation.py'
PLAN = study.FOLDER+'CORRECTION.md'
VERIFIED = study.FOLDER+'verified-replays.json'
REQUEST = study.FOLDER+'continuation-qualification.json'
REPORT = study.FOLDER+'continuation-tests.xml'
RECORD_ERROR = 'one explicit software result and continued scientific abstention required'
TESTS = study.TESTS+('test_only_the_exact_post_save_failure_is_accepted',
                     'test_replay_checks_costs_identities_and_all_three_axes',
                     'test_observed_results_meet_runner_contract')


def distances(values):
    return len(values)==3 and all(math.isfinite(v) and v>=0 for v in values)


def verify_replay(task,row,replay):
    expected_error = dict(passed=False,scientific_decision='abstain',error_type='ValueError',reason=RECORD_ERROR)
    key = 'artifacts/'+task['identity']+'/replay.json'
    if row['result']!=expected_error or row['charged']!=task['limits'] or set(row['artifacts'])!={key}:
        raise ValueError('sealed artifact, charges or original failure differs')
    endpoints = task['endpoints']
    a,b = (endpoints[i]['residual_sum_squares'] for i in (0,-1))
    if (replay['segment_id']!=task['segment_id'] or replay['model']!=task['origin'] or
            replay['distinct_rounds'] is not (len(endpoints)==2) or
            len(replay['rounds'])!=len(endpoints) or not distances(replay['endpoint_rms_m']) or
            replay['relative_cost_difference']!=abs(a-b)/max(1.,a,b)):
        raise ValueError('saved trajectory identity, round or comparison differs')
    for saved,expected in zip(replay['rounds'],endpoints,strict=True):
        if (saved['round']!=expected['round'] or not distances(saved['truth_rms_m']) or
                saved['cost_ratio']!=expected['residual_sum_squares']/task['known_cost']):
            raise ValueError('saved endpoint evidence differs from frozen control')
    if len(endpoints)==1 and any(replay['endpoint_rms_m']):
        raise ValueError('single-round track differs from itself')
    return dict(identity=task['identity'],envelope_sha256=row['envelope_sha256'],artifact_sha256=row['artifacts'][key],
                original_outcome=row['result'],charged=row['charged'],replay=replay)


def readback(root):
    for role in ('primary','repeat'):
        if (root/'data'/(study.ID+'-'+role)).exists():
            raise ValueError('an original observed phase already exists')
    tasks = study.control_tasks(root)
    rows = phases.finish_phase(root,study.ID+'-control',tasks=tasks,reserved=0,execute=False)
    checks = []
    for task in tasks:
        row = rows[task['identity']]
        artifact = phases.artifact(root,row,'replay.json')
        checks.append(verify_replay(task,row,artifact))
    if len(checks)!=15 or sum(r['charged']['native_calls'] for r in checks)!=42:
        raise ValueError('all fifteen replays and all 42 prior charges required')
    result = dict(verified=checks,original_nonpassing=len(checks),new_predictions=0,observed_fits=0)
    _write_equal(root/VERIFIED,encoded(result))
    return checks


def _evaluate(task,context):
    if context.manifest['scope'] not in (study.SCOPE['primary'],study.SCOPE['repeat']):
        raise ValueError('only the two original observed fitting phases are permitted')
    return study._evaluate(task,context)


evaluate = recoverable.guarded(_evaluate)


def campaign(root,action,reserved=0):
    controls = readback(root)
    if action=='verify':
        return dict(verified=len(controls),original_nonpassing=15,new_predictions=0)
    historical = study.load(root/(study.FOLDER+'qualification.json'))['sources']
    sources = review.code_sources(root,*historical,ADAPTER,TEST,PLAN,VERIFIED)
    if action=='request':
        return review.request(root,sources=sources,output=REQUEST,report=REPORT)
    phases_done = {}
    for role in ('primary','repeat'):
        tasks = study.fit_tasks(root,phases_done.get('primary'))
        identity = ID+'-'+role
        if tasks and not (root/'data'/identity).exists() and action!='report':
            review.prepare(root,identity=identity,scope=study.SCOPE[role],adapter=ADAPTER,plan=PLAN,
                sources=sources,qualification=REQUEST,tests=TESTS,workers=min(2,len(tasks)),wall_s=7*86400,
                inputs=dict(information=study.AUDIT,reference=study.audit.scan.REFERENCE,contexts=study.checks.CONTEXTS,
                            candidates=study.audit.TABLE,verified_replays=VERIFIED,original_plan=study.PLAN),
                tasks=tasks)
        if action=='prepare':
            return dict(study=identity,tasks=len(tasks))
        phases_done[role] = phases.finish_phase(root,identity,tasks=tasks,reserved=reserved,execute=action=='run') if tasks else {}
        print(json.dumps(dict(phase=role,completed=len(phases_done[role]))),flush=True)
    return study.report_fits(root,phases_done['primary'],phases_done['repeat'])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('verify','request','prepare','run','report'))
    parser.add_argument('--reserved-threads',type=int,default=0)
    args = parser.parse_args()
    print(json.dumps(campaign(Path.cwd(),args.action,args.reserved_threads)))
