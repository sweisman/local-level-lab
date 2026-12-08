# SPDX-License-Identifier: AGPL-3.0-or-later
"""Continue only the fixed standard globe on three preselected real recordings."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from . import ilvis0_fit_phases as phases
from . import ilvis0_known_answer as known
from . import ilvis0_measured_size as size
from . import ilvis0_review_study as review
from . import ilvis0_stretch_checks as checks
from .ilvis0_matched_observed_inputs import _write_equal
from .studies import recoverable
from .studies.artifacts import encoded

ID = 'ilvis0-standard-continuation-v1'
FOLDER = 'docs/ilvis0-standard-continuation/'
ADAPTER = 'analysis/lll/ilvis0_standard_continuation.py'
TEST = 'analysis/tests/test_ilvis0_standard_continuation.py'
DATES = ('2009-10-20', '2010-03-29', '2011-10-08')
HISTORICAL = 'docs/ilvis0-size-drift-screen/cases.json'
FREE = size.FOLDER+'searches.csv'
SCOPE = 'additional fixed standard-globe rounds on the three historical standard-globe control dates'
FIT = dict(model='sphere_rotating', case='unsubtracted', offset_dph=3.)
TESTS = ('test_exact_three_controls_and_both_comparators', 'test_stopping_and_zero_gap',
         'test_replay_reproduces_published_costs', 'test_every_native_sweep_is_reserved_before_it_runs',
         'test_the_stretch_is_loaded_from_a_recovery_stage_folder',
         'test_reboot_resume_skips_sealed_and_preserves_charges')


def selected(root):
    historical = json.loads((root/HISTORICAL).read_bytes())['cases']
    dates = {c['segment_id']:c['date'] for c in historical}
    cases = [c for c in json.loads((root/size.CASES).read_bytes())['cases'] if c['segment_id'] in dates]
    if tuple(c['date'] for c in cases) != DATES or any(dates[c['segment_id']]!=c['date'] for c in cases):
        raise ValueError('historical standard-globe subset changed')
    with (root/FREE).open(newline='') as stream:
        free = list(csv.DictReader(stream))
    for case in cases:
        rows = [r for r in free if r['segment_id']==case['segment_id']]
        if (sorted(r['start'] for r in rows)!=['high','low'] or
                any(r['error'] or float(r['saved_standard_globe_cost'])!=case['saved']['residual_sum_squares']
                    for r in rows)):
            raise ValueError('two saved free-globe comparisons required')
        case['free'] = {r['start']:float(r['final_cost']) for r in rows}
    return cases


def sources(root):
    return review.code_sources(root, ADAPTER, TEST, checks.TEST, known.TEST, 'analysis/tests/test_task_resume.py',
                               'analysis/lll/ilvis0_native.c', 'analysis/lll/ilvis0_tangent.cpp',
                               FOLDER+'PLAN.md', size.CASES, HISTORICAL, FREE)


def stop_reason(index, original_stopped, start, fit):
    if index==2 and original_stopped:
        return 'repeat of already stopped reference'
    if fit['converged']:
        return 'stopping check met'
    if np.array_equal(start, fit['normalized_parameters']):
        return 'no progress'
    if index==15:
        return 'round limit'
    return None


def gap(old, new, free):
    difference = old-free
    return dict(original_gap=difference, remaining_gap=new-free,
                fraction_closed=(old-new)/difference if difference else None)


def _evaluate(task, context):
    case = task['case']
    index = task['round']
    saved = case['saved']
    if (context.manifest['scope']!=SCOPE or not 2<=index<=15 or
            task['limits']!=phases.limits(201+int(index==2), case['native_packets'])):
        raise ValueError('fixed scope and exact round allowance required')
    values, times, gps, provenance = known.load_stretch(case, context)
    problem, _ = checks.build_problem(values, times, gps, checks.receiver_covariance(times,gps),
                                      FIT, **phases.kernels(context))
    if list(problem.bounds.active)!=saved['active_parameters']:
        raise ValueError('saved fixed-globe parameter order changed')
    point = np.array(task['start'], float)
    if index==2:
        residual, _, _ = problem.residual_tangent(point,FIT['model'])
        replay = float(residual@residual)
        if not math.isclose(replay,saved['residual_sum_squares'],rel_tol=known.REPRODUCED):
            return dict(passed=False, reason='saved cost failed replay', replay_cost=replay,
                        observed_fit_starts=0, scientific_decision='abstain')
    result = checks.run_fit(problem, point, FIT['model'])
    stopped = stop_reason(index, saved['converged'], point, result)
    context.save('fit.json',dict(result, provenance=provenance, stopped=stopped,
                                 replay_cost=replay if index==2 else None))
    return dict(passed=True, stopped=stopped, observed_fit_starts=1, scientific_decision='abstain')


evaluate = recoverable.guarded(_evaluate)


def campaign(root, action, reserved=0):
    cases = selected(root)
    code = sources(root)
    request = FOLDER+'qualification.json'
    if action=='request':
        return review.request(root,sources=code,output=request,report=FOLDER+'tests.xml')
    pending = {c['segment_id']:(c['saved']['normalized_parameters'],None) for c in cases}
    records = {key:[] for key in pending}
    for index in range(2,16):
        if not pending:
            break
        tasks = [dict(identity=c['segment_id'], input_key='cases', case=c, round=index,
                      start=pending[c['segment_id']][0], predecessor_sha256=pending[c['segment_id']][1],
                      limits=phases.limits(201+int(index==2),c['native_packets']))
                 for c in cases if c['segment_id'] in pending]
        identity = ID+f'-round-{index:02d}'
        if not (root/'data'/identity).exists() and action!='report':
            review.prepare(root,identity=identity,scope=SCOPE,adapter=ADAPTER,plan=FOLDER+'PLAN.md',
                sources=code,qualification=request,tests=TESTS,tasks=tasks,workers=min(2,len(tasks)),
                inputs=dict(cases=size.CASES,selection=checks.SELECTION,contexts=checks.CONTEXTS),wall_s=86400)
        if action=='prepare':
            return dict(first_phase=identity,tasks=len(tasks))
        rows = phases.finish_phase(root,identity,tasks=tasks,reserved=reserved,execute=action=='run')
        pending = {}
        for key, row in rows.items():
            entry = dict(round=index,receipt=row['envelope_sha256'],study=row['path'],charged=row['charged'],
                         passed=row['result']['passed'])
            if entry['passed']:
                fit = phases.artifact(root,row,'fit.json')
                entry.update({k:fit[k] for k in ('stopped','residual_sum_squares','converged','evaluations','replay_cost')})
                if not fit['stopped']:
                    pending[key] = fit['normalized_parameters'],row['envelope_sha256']
            else:
                entry['failure'] = row['result']
            records[key].append(entry)
    findings = []
    for case in cases:
        history = records[case['segment_id']]
        old = case['saved']['residual_sum_squares']
        final = history[-1].get('residual_sum_squares')
        findings.append(dict(date=case['date'],segment_id=case['segment_id'],original=old,
            original_converged=case['saved']['converged'],free=case['free'],rounds=history,
            gaps={s:gap(old,final,v) for s,v in case['free'].items()} if final is not None else None))
    result = dict(cases=findings,complete_dates=sum(r['gaps'] is not None for r in findings),
                  scientific_decision='abstain')
    _write_equal(root/(FOLDER+'result.json'),encoded(result))
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('request','prepare','run','report'))
    parser.add_argument('--reserved-threads',type=int,default=0)
    args = parser.parse_args()
    print(json.dumps(campaign(Path.cwd(),args.action,args.reserved_threads)))
