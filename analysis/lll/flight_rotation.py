# SPDX-License-Identifier: AGPL-3.0-or-later
"""C02–C05. Freeze generated controls and an independent descriptive readout."""
import csv
import gzip
import json
from pathlib import Path
import sys

from . import coriolis_guidance as guidance, coriolis_force as force
from . import ilvis0_stretch_checks as checks, ilvis0_known_answer as known
from . import ilvis0_review_study as review
from .flight_review import DOC, stage
from .studies import recoverable, task_resume

RECOVERY = DOC+'rotation-recovery-request.json'
INPUTS = dict(selection=checks.SELECTION, packets=checks.PACKETS, analytics=checks.ANALYTICS,
              groups='docs/analysis-provenance/nasa-group-evidence-current.csv')
TESTS = ['test_open_arc', 'test_feedback_inputs', 'test_gust_reversal', 'test_axis_signs',
         'test_gyro_independence', 'test_analytic_east', 'test_tie', 'test_clock_support',
         'test_offset_and_rotation', 'test_tasks', 'test_group_partition', 'test_gate']


def task(identity, steps, **fields):
    return dict(identity=identity, input_key='selection', **fields,
                limits=dict(bound_calls=1, bound_steps=steps, native_calls=0, packet_visits=0))


def controls():
    return [task('inventory', 53), task('guidance', len(guidance.grid())*3000),
            *[task(f'truth-{i:02d}', 48000, case=list(case))
              for i, case in enumerate(force.generated_cases())]]


def gates(results):
    """Only a necessary condition. No field fitting or automatic promotion."""
    trials = [results[t['identity']]['data'] for t in controls() if 'case' in t]
    if [tuple(t[k] for k in ('latitude', 'course', 'sign', 'noisy')) for t in trials] != force.generated_cases():
        raise ValueError('unexpected generated controls')
    counts = {c:sum(t['scores'][c]['passed'] for t in trials) for c in force.CHANNELS}
    pairs = results['inventory']['data']['reciprocal_pairs']
    return dict(correct=counts, trials=len(trials), reciprocal_pairs=len(pairs),
                lateral=counts['lateral'] == len(trials),
                vertical=counts['vertical'] == len(trials) and bool(pairs),
                free_rate_eligible=False, observed_fit_starts=0)


def _evaluate(task, context):
    recoverable.project_root(context.root)
    key = task['identity']
    context.charge(bound_calls=1, bound_steps=task['limits']['bound_steps'])
    passed = True
    if key == 'guidance':
        output = guidance.simulate(guidance.grid())
        passed = guidance.check(output)
    elif key == 'inventory':
        with gzip.open(context.input_path('selection')) as stream:
            selected = {x['segment']['segment_id']:x['segment'] for x in json.load(stream)['selected']}
        with context.input_path('groups').open() as stream:
            groups = list(csv.DictReader(stream))
        with context.input_path('analytics').open() as stream:
            rows = [dict(segment_id=r['segment_id'], source_sha256=r['source_sha256'],
                         date=r['start_utc'][:10]) for r in csv.DictReader(stream)]
        output = force.inventory(rows, groups, selected)
    elif 'case' in task:
        output = force.generated(*task['case'])
        output['scores'] = force.score(output)
        passed = all(s['passed'] for s in output['scores'].values())
    else:
        values, times, gps, provenance = known.load_stretch(task, context)
        output = dict(provenance=provenance, clocks=force.archive(values, times, gps))
    context.save('diagnosis.json', output)
    return dict(passed=passed, scientific_decision='abstain', observed_fit_starts=0)


evaluate = recoverable.guarded(_evaluate)


def main(name, action):
    root = Path.cwd()
    if name == 'recovery' and action == 'request':
        return review.request(root, sources=task_resume.qualification_sources(root),
                              output=RECOVERY, report=DOC+'rotation-recovery-tests.xml')
    inputs = dict(INPUTS)
    if name == 'rotation':
        rows = controls()
        scope = 'Trajectory inventory, guidance and known force controls only'
        workers, wall = 1, 90
    elif name == 'rotation-force':
        inputs.update(contexts=checks.CONTEXTS, controls=DOC+'rotation-results.json')
        if action != 'request':
            if action == 'prepare':
                main('rotation', 'report')
            saved = json.loads((root/inputs['controls']).read_bytes())['results']
            gates(saved)
            expected = {r['segment']:r['source'] for r in saved['inventory']['data']['rows']}
            stretches = checks.stretches(root)
            if {r['segment_id']:r['source_sha256'] for r in stretches} != expected:
                raise ValueError('inventory does not match observed sources')
            rows = [task(r['segment_id'], r['native_packets'], **r) for r in stretches]
        else:
            rows = []
        scope = 'Fixed measurement and prediction summaries on every saved stretch. No observed fits'
        workers, wall = 4, 300
    else:
        raise ValueError('unknown study')
    return stage(action, name, 'analysis/lll/flight_rotation.py', TESTS, scope, inputs, rows,
                 workers=workers, wall=wall, recovery_request=RECOVERY)


if __name__ == '__main__':
    print(main(*sys.argv[1:]))
