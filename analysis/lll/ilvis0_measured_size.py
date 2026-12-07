# SPDX-License-Identifier: AGPL-3.0-or-later
"""Measure the globe's size on real stretches, with its turning and rotation free in the fit.

Each task is one search of the real GPS track of one stretch. The search is
the one the known-answer check tested, unchanged: the published fit at the
3 degrees per hour allowance with the globe's size, turning and rotation as
further settings, repeated from where it stopped for at most 15 rounds.
Every stretch is searched from a low and a high start of the three
multipliers.

Before a search starts, one run confirms that the standard globe's saved
settings return their saved cost on the stretch.
"""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from . import ilvis0_known_answer as known
from . import ilvis0_measured_globe as measured
from . import ilvis0_parameter_information as information
from . import ilvis0_stretch_checks as checks
from .studies import recoverable

ID = 'ilvis0-measured-size-v1'
FOLDER = 'docs/ilvis0-measured-size/'
ADAPTER = 'analysis/lll/ilvis0_measured_size.py'
TEST = 'analysis/tests/test_ilvis0_measured_size.py'
PLAN = FOLDER+'PLAN.md'
CASES = FOLDER+'cases.json'
REQUEST = FOLDER+'qualification.json'
TEST_REPORT = FOLDER+'tests.xml'
SCOPE = ('published fit with the globe\'s size, turning and rotation free, on the real GPS track of one selected '
         'NASA stretch per flight date at 3 degrees per hour; development only')
MODEL = measured.MODEL
NAMES = measured.NAMES
STARTS = measured.STARTS
# The one allowance at which the known-answer check found the size followed.
ALLOWANCE = 3.
CAP = measured.CAP
RUNS_TO_CONFIRM = 1
STRETCHES = 27
WORKERS = 2
WALL_S = 21*24*3600
TASK_KEYS = measured.TASK_KEYS
ROUND_KEYS = measured.ROUND_KEYS
TESTS = ('test_the_search_is_the_checked_one_at_the_one_allowance_that_qualified',
         'test_each_task_is_one_search_of_one_real_stretch_from_one_start',
         'test_the_standard_globe_must_return_its_saved_cost_on_the_real_track',
         'test_a_search_repeats_the_fit_of_the_real_track_and_keeps_the_fitted_multipliers',
         'test_a_failed_round_is_kept_and_a_stop_request_is_passed_on',
         'test_the_saved_cases_are_one_stretch_per_flight_date_with_the_standard_globes_saved_fit',
         'test_every_saved_fit_returns_its_saved_cost_and_both_starts_run_on_every_recording',
         'test_the_kernel_copy_differs_only_by_the_listed_substitutions',
         'test_the_kernel_copy_at_one_matches_the_fitting_kernel_and_its_new_derivatives_match_differences',
         'test_the_three_multipliers_are_further_settings_of_the_published_problem',
         'test_the_stretch_is_loaded_from_a_recovery_stage_folder',
         'test_wider_allowances_change_only_the_gyro_offset',
         'test_every_native_sweep_is_reserved_before_it_runs',
         'test_replay_reproduces_published_costs',
         'test_a_frozen_worker_in_a_recovery_stage_folder_seals_recoverable_stops')


def select(root):
    """Fix the 27 stretches and the standard globe's saved fit of each. No model is evaluated."""
    from .studies.artifacts import atomic, encoded

    root = Path(root).resolve()
    source = json.loads((root/information.CASES).read_bytes())
    if source['saved_fit'] != dict(model=MODEL, case='unsubtracted', offset_dph=ALLOWANCE):
        raise ValueError('the standard globe\'s saved fits at the allowance are required')
    with (root/known.TABLE).open(newline='') as stream:
        latitude = {row['segment_id']: float(row['mean_latitude_deg']) for row in csv.DictReader(stream)}
    cases = [dict(segment_id=case['segment_id'], date=case['date'], mean_latitude_deg=latitude[case['segment_id']],
                  saved=case['saved'], **{key: case[key] for key in TASK_KEYS})
             for case in sorted(source['cases'], key=lambda row: (row['date'], row['segment_id']))]
    if len(cases) != STRETCHES or len({case['date'] for case in cases}) != STRETCHES:
        raise ValueError('one stretch on each of the 27 flight dates is required')
    raw = encoded(dict(saved_fits_from=source['source'], runs=source['runs'], taken_from=information.CASES,
                       saved_fit=source['saved_fit'], model=MODEL, names=list(NAMES), ranges=measured.RANGES,
                       starts=STARTS, allowance_dph=ALLOWANCE, cases=cases))
    target = root/CASES
    if target.is_file():
        if target.read_bytes() != raw:
            raise ValueError('saved cases changed')
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        atomic(target, raw)
    return dict(stretches=len(cases), northern=sum(case['mean_latitude_deg'] > 0 for case in cases),
                searches=len(tasks(json.loads(raw))), packets=sum(case['native_packets'] for case in cases))


def calls():
    """One run to confirm the saved cost, then the published allowance for every round."""
    return RUNS_TO_CONFIRM+CAP*(checks.EVALUATIONS+1)


def tasks(cases):
    """One task for each stretch and each start.

    Workers take tasks in turn, so the two starts of a stretch run on different workers.
    """
    out = []
    for case in cases['cases']:
        for start in STARTS:
            out.append(dict(identity=f"{case['segment_id']}-{ALLOWANCE:g}dph-{start}", input_key='cases',
                            native_kind='tangent', segment_id=case['segment_id'], offset_dph=ALLOWANCE,
                            start=start, **{key: case[key] for key in TASK_KEYS},
                            limits=dict(native_calls=calls(), packet_visits=calls()*case['native_packets'],
                                        bound_calls=0, bound_steps=0)))
    return out


def standard_cost(problem, case):
    """The standard globe's cost at its saved settings on the real track. One charged run."""
    saved = case['saved']
    if list(problem.base.bounds.active) != saved['active_parameters']:
        raise ValueError('saved settings do not match the globe')
    settings = np.array(saved['normalized_parameters'], float)
    track, _, _ = problem.prediction_tangent(problem.point(settings, measured.STANDARD), MODEL)
    residual = problem.whiten(track-problem.gps)
    cost = float(residual@residual)
    if not math.isclose(cost, saved['residual_sum_squares'], rel_tol=known.REPRODUCED):
        raise ValueError('saved settings do not reproduce the saved cost on the real track')
    return cost


def code_sources(root):
    from .studies.dependencies import source_closure

    return source_closure(root, (ADAPTER, TEST, measured.TEST, known.TEST, checks.TEST,
                                 'analysis/tests/test_recoverable_stops.py', 'analysis/lll/ilvis0_native.c',
                                 'analysis/lll/ilvis0_tangent.cpp'))


def request(root):
    from .ilvis0_control_shards import runtime_environment
    from .studies.qualification import request as qualify

    return qualify(root, sources=code_sources(root), environment=runtime_environment(),
                   output=REQUEST, report=TEST_REPORT)


def prepare(root):
    from .ilvis0_control_shards import runtime_environment
    from .studies.artifacts import atomic, encoded
    from .studies.qualification import checked
    from .studies.runtime import Definition
    from .studies.task_resume import REQUIRED_TESTS as RECOVERY_TESTS, qualification_sources

    root = Path(root).resolve()
    if (root/'data'/ID).exists():
        raise ValueError('the existing fit allowance must be retained')
    environment = runtime_environment()
    code = code_sources(root)
    qualification, tests = checked(root, REQUEST, sources=code, environment=environment,
                                   required_tests=TESTS, minimum_tests=len(TESTS))
    recovery, recovery_tests = checked(root, checks.RECOVERY, sources=qualification_sources(root),
        environment=environment, required_tests=RECOVERY_TESTS, minimum_tests=len(RECOVERY_TESTS))
    cases = json.loads((root/CASES).read_bytes())
    rows = tasks(cases)
    policy = dict(checks.RECOVERY_POLICY, maximum_wall_s=WALL_S)
    staged = dict(recipe=encoded(dict(id=ID, model=MODEL, names=list(NAMES), ranges=measured.RANGES, starts=STARTS,
                                      allowance_dph=ALLOWANCE, round_limit=CAP, lanes=measured.LANES,
                                      substitutions=[list(entry) for entry in measured.SUBSTITUTIONS],
                                      evaluations_per_round=checks.EVALUATIONS, weighting=checks.WEIGHTING,
                                      independent_neu_m=[.3, .3, .7], clock='nominal_200Hz', gravity_mps2=9.81,
                                      track='the recorded GPS positions of each stretch',
                                      stretches=[case['segment_id'] for case in cases['cases']])),
                  qualification=qualification, qualification_tests=tests, recovery=recovery,
                  recovery_tests=recovery_tests, recovery_policy=encoded(policy))
    inputs = dict(plan=PLAN, cases=CASES, selection=checks.SELECTION, contexts=checks.CONTEXTS)
    folder = root/'data'/(ID+'-inputs')
    folder.mkdir(parents=True, exist_ok=True)
    for key, raw in staged.items():
        path = folder/key
        if path.is_file() and path.read_bytes() != raw:
            raise ValueError('prepared study materials changed')
        if not path.is_file():
            atomic(path, raw)
        inputs[key] = path.relative_to(root).as_posix()
    definition = dict(id=ID, scope=SCOPE, adapter=ADAPTER, sources=sorted(set(code+[PLAN])),
        inputs=inputs, tasks=rows, workers=WORKERS, threads=1, maximum_wall_s=WALL_S)
    manifest = Definition.from_dict(definition, root).prepare(root)
    return dict(study=ID, searches=len(rows), limits=manifest['limits'], allocation=manifest['allocation'])


def _evaluate(task, context):
    from . import ilvis0_exploratory as exploratory

    start = task.get('start')
    if (context.manifest['scope'] != SCOPE or task.get('offset_dph') != ALLOWANCE or start not in STARTS
            or task['identity'] != f"{task['segment_id']}-{ALLOWANCE:g}dph-{start}"
            or task['limits'] != dict(native_calls=calls(), packet_visits=calls()*task['native_packets'],
                                      bound_calls=0, bound_steps=0)):
        raise ValueError('unchanged declared study, stretch, allowance and start required')
    cases = json.loads(context.input_path('cases').read_bytes())
    case = next(row for row in cases['cases'] if row['segment_id'] == task['segment_id'])
    values, times, gps, provenance = known.load_stretch(task, context)
    directory = context.root/'shards'/f'{context.shard:03d}'/'kernels'
    kernel, value_build = exploratory.load_kernel(directory)
    function, setter, build = measured.load_measured(directory)
    frozen = context.manifest['sources']
    if (value_build['source_sha256'] != frozen['analysis/lll/ilvis0_native.c']
            or build['fitting_kernel_sha256'] != frozen['analysis/lll/ilvis0_tangent.cpp']):
        raise ValueError('compiled native source differs from freeze')
    context.save('provenance.json', dict(provenance, value_kernel=value_build, measured_tangent_kernel=build))
    # The search is given the recorded GPS track and IMU data, and starts from the published starting values.
    problem, point = measured.build_measured(values, times, gps, ALLOWANCE, STARTS[start], kernel=kernel,
                                             function=function, setter=setter, reserve=context.charge)
    reference = standard_cost(problem, case)
    history, error, stopped, result = [], None, 'round limit', None
    for index in range(CAP):
        # A fit that ran and failed is a result and is kept. A time-limit or stop
        # request is not caught here, so the wrapper below seals it as interrupted.
        try:
            result = checks.run_fit(problem, point, MODEL)
        except (ValueError, FloatingPointError) as failure:
            error, stopped = str(failure), 'fit error'
            break
        context.save(f'round-{index+1:02d}.json', result)
        history.append(dict({key: result.get(key) for key in ROUND_KEYS},
                            **{name: result['parameters'][name] for name in NAMES}))
        reached = np.array(result['normalized_parameters'], float)
        if result['converged']:
            stopped = 'stopping check met'
            break
        if np.array_equal(reached, point):
            stopped = 'no progress'
            break
        point = reached
    fitted = {name: result['parameters'][name] for name in NAMES} if history else None
    summary = dict(model=MODEL, offset_dph=ALLOWANCE, start=start, start_values=STARTS[start],
                   standard_globe_cost=reference, saved_standard_globe_cost=case['saved']['residual_sum_squares'],
                   rounds=history, rounds_allowed=CAP, stopped=stopped, error=error, fitted=fitted,
                   scientific_decision='abstain',
                   residual_sum_squares=history[-1]['residual_sum_squares'] if history else None,
                   converged=bool(history and history[-1]['converged']),
                   evaluations=sum(row['evaluations'] for row in history),
                   parameters=result['parameters'] if history else None,
                   normalized_parameters=result['normalized_parameters'] if history else None,
                   active_parameters=list(problem.bounds.active))
    context.save('search.json', summary)
    row = {key: summary[key] for key in ('offset_dph', 'start', 'residual_sum_squares', 'standard_globe_cost',
                                         'converged', 'evaluations', 'stopped', 'error')}
    return dict(row, rounds_run=len(history), passed=error is None, segment_id=task['segment_id'], fitted=fitted,
                observed_fit_starts=len(history), confidence_calibrated=False, scientific_decision='abstain')


evaluate = recoverable.guarded(_evaluate)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('select', 'request', 'prepare'))
    parser.add_argument('--root', default=Path(__file__).resolve().parents[2])
    arguments = parser.parse_args()
    print(json.dumps(dict(select=select, request=request, prepare=prepare)[arguments.action](arguments.root),
                     indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
