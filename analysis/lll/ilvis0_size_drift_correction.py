# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reproduce the registered drift screen with a private gyro array for each sign."""
import argparse
from contextlib import closing
from copy import copy
import json
import math
from pathlib import Path

import numpy as np

from . import ilvis0_size_drift_screen as first
from . import ilvis0_measured_globe as globe
from . import ilvis0_review_study as review
from .studies import recoverable
from .studies.artifacts import digest, encoded
from .studies.closed import ClosedStudy
from .studies.qualification import checked
from .studies.runtime import Definition
from .ilvis0_control_shards import runtime_environment

ID = 'ilvis0-size-drift-screen-v2'
FOLDER = first.FOLDER
ADAPTER = 'analysis/lll/ilvis0_size_drift_correction.py'
TEST = 'analysis/tests/test_ilvis0_size_drift_correction.py'
TESTS = ('test_both_signs_reach_the_native_predictor_and_preserve_the_input',)


def changed_prediction(problem, point, ramp):
    local = copy(problem)
    local.base = copy(problem.base)
    theta = problem.base.theta.copy()
    theta[:, 1] += ramp
    theta.setflags(write=False)
    local.base.theta = theta
    return local.prediction_tangent(point, globe.MODEL)[0]


def _evaluate(task, context):
    if context.manifest['scope'] != first.SCOPE or task['limits']['native_calls'] != 3:
        raise ValueError('three predictions under the original scope required')
    case, = [r for r in json.loads(context.input_path('cases').read_bytes())['cases']
             if r['segment_id'] == task['identity']]
    values, times, gps, provenance = first.known.load_stretch(task, context)
    directory = context.root/'shards'/f'{context.shard:03d}'/'kernels'
    kernel, build = first.load_kernel(directory)
    function, setter, measured = globe.load_measured(directory)
    sources = context.manifest['sources']
    if (build['source_sha256'] != sources['analysis/lll/ilvis0_native.c'] or
            measured['fitting_kernel_sha256'] != sources['analysis/lll/ilvis0_tangent.cpp']):
        raise ValueError('frozen native code required')
    problem, _ = globe.build_measured(values, times, gps, 3., globe.STANDARD, kernel=kernel,
                                      function=function, setter=setter, reserve=context.charge)
    saved = case['settings']['3']
    if list(problem.base.bounds.active) != saved['active_parameters']:
        raise ValueError('the generating settings changed order')
    point = problem.point(saved['normalized_parameters'], globe.STANDARD)
    clean, jac, _ = problem.prediction_tangent(point, globe.MODEL)
    residual = problem.whiten(clean-gps)
    cost = saved['residual_sum_squares']
    if not math.isclose(residual@residual, cost, rel_tol=first.known.REPRODUCED):
        raise ValueError('generating cost differs')
    track = clean + globe.noise(problem, case['segment_id'], 3., case['chosen']['name'], cost)
    track[:, 1] = (track[:, 1]+math.pi)%(2*math.pi)-math.pi
    track_hash = digest(np.ascontiguousarray(track).tobytes())
    if any(c['made_track_sha256'] != track_hash for c in case['controls'].values()):
        raise ValueError('track differs from its two controls')
    reference = case['controls']['low']['known_settings_cost']
    columns = problem.whiten_columns(jac)
    n = len(problem.base.bounds.active)
    ramp = first.pitch_ramp(len(problem.base.theta), .005, first.END_DPH)
    rows = []
    for sign in (-1, 1):
        change = problem.whiten(changed_prediction(problem, point, sign*ramp)-clean)
        _, fixed = first.bounded_projection(columns[:, :n], change, point[:n])
        step, free = first.bounded_projection(columns, change, point)
        low, high = globe.RANGES['globe_size']
        shift = float(step[n]*(high-low)/2)
        gain = (fixed-free)/(reference+fixed)
        rows.append(dict(sign=sign, projected_gain=gain, projected_size_shift=shift,
                         free_excess_cost=free, fixed_excess_cost=fixed,
                         clears_both=abs(shift)>=first.SIZE_FLOOR and gain>=first.COST_FLOOR))
    context.save('screen.json', dict(date=case['date'], known_noise_cost=reference, signs=rows,
                                     provenance=provenance))
    return dict(passed=True, informative=any(r['clears_both'] for r in rows), observed_fit_starts=0,
                scientific_decision='abstain')


evaluate = recoverable.guarded(_evaluate)


def receipts(root, study_id):
    with closing(ClosedStudy(root, 'data/'+study_id)) as study:
        if len(study.rows) != 3 or set(study.rows) != set(study.tasks):
            raise ValueError('all three terminal outcomes required')
        cases = {c['segment_id']: c for c in study.input('cases')['cases']}
        rows = []
        for identity in study.tasks:
            outcome = study.envelope(identity)['result']
            record = study.artifact(identity, 'screen.json') if outcome['passed'] else outcome
            rows.append(dict(record, date=cases[identity]['date'], identity=identity,
                             receipt=study.rows[identity]['artifact_sha256']))
        informative = sum(any(s['clears_both'] for s in r.get('signs', [])) for r in rows)
        passed = sum('signs' in r for r in rows)
        return dict(manifest=study.completion['manifest_sha256'], summary=study.completion['summary_sha256'],
                    calls=study.summary['charged']['native_calls'], passed=passed, informative=informative,
                    qualifies=informative>=2 if passed==3 else None, rows=rows, refits=0)


def main(root, action):
    if action in ('report', 'prior'):
        corrected = action == 'report'
        record = receipts(root, ID if corrected else first.ID)
        first._write_equal(root/(FOLDER+('result.json' if corrected else 'technical-result.json')), encoded(record))
        return {k:v for k,v in record.items() if k != 'rows'}
    sources = review.code_sources(root, ADAPTER, TEST, 'analysis/lll/ilvis0_native.c', 'analysis/lll/ilvis0_tangent.cpp')
    qualification = FOLDER+'correction-qualification.json'
    report = FOLDER+'correction-tests.xml'
    if action == 'request':
        return review.request(root, sources=sources, output=qualification, report=report)
    checked(root, qualification, sources=sources, environment=runtime_environment(),
            required_tests=TESTS, minimum_tests=len(TESTS))
    with closing(ClosedStudy(root, 'data/'+first.ID)) as previous:
        if any(r['passed'] for r in previous.rows.values()) or len(previous.rows) != 3:
            raise ValueError('three sealed failures required')
        tasks = list(previous.tasks.values())
        inputs = dict(cases=FOLDER+'cases.json', selection=first.checks.SELECTION, contexts=first.checks.CONTEXTS,
                      original_plan=FOLDER+'PLAN.md', plan=FOLDER+'CORRECTION_PLAN.md', failures=FOLDER+'technical-result.json',
                      qualification=qualification, tests=report)
        for key in ('cases','selection','contexts'):
            if digest((root/inputs[key]).read_bytes()) != previous.manifest['inputs'][key]['sha256']:
                raise ValueError('frozen inputs differ')
    definition = dict(id=ID, scope=first.SCOPE, adapter=ADAPTER, sources=sources, inputs=inputs, tasks=tasks,
                      workers=1, threads=1, maximum_wall_s=600)
    return Definition.from_dict(definition, root).prepare(root)['limits']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prior','request','prepare','report'))
    print(json.dumps(main(Path.cwd(), parser.parse_args().action)))
