# SPDX-License-Identifier: AGPL-3.0-or-later
"""How much searching does a candidate's own fit need to get back to a track it made?

Each task is one search of one made track from the closed known-answer check:
the published 200-evaluation fit, repeated from where it stopped, for up to five
rounds. Three searches are blind. One uses the published start and two use
starts whose instrument settings are shifted by a seeded draw. A fourth search
is a control that starts with the instrument settings at their known values.
Every track is remade exactly and checked against the hash sealed by the
known-answer check. The recorded IMU data never change.
"""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path

import numpy as np

from . import ilvis0_known_answer as known
from . import ilvis0_stretch_checks as checks
from .studies import recoverable

ID = 'ilvis0-known-answer-search-v1'
FOLDER = 'docs/ilvis0-known-answer-search/'
ADAPTER = 'analysis/lll/ilvis0_known_answer_search.py'
TEST = 'analysis/tests/test_ilvis0_known_answer_search.py'
PLAN = FOLDER+'PLAN.md'
CASES = FOLDER+'cases.json'
REQUEST = FOLDER+'qualification.json'
TEST_REPORT = FOLDER+'tests.xml'
SCOPE = ('repeated-fit search on known-answer GPS tracks of four selected NASA stretches; '
         'fitting-procedure check; development only')
ROUNDS = 5
BLIND = ('published', 'shifted-1', 'shifted-2')
CONTROL = 'known-settings'
SEARCHES = BLIND+(CONTROL,)
SHIFT = .5
STATE = ('attitude_', 'velocity_', 'position_')
FROM_THE_TRACK = STATE+('accel_gain_',)
WORKERS = 2
WALL_S = 7*24*3600
TESTS = ('test_each_task_is_one_search_of_one_made_track',
         'test_shifted_starts_move_only_instrument_settings_and_are_fixed_in_advance',
         'test_the_control_starts_from_the_known_instrument_settings',
         'test_a_search_repeats_the_published_fit_from_where_it_stopped',
         'test_a_blind_search_is_not_given_the_known_settings',
         'test_a_remade_track_must_match_the_sealed_one',
         'test_a_fit_error_is_kept_and_a_stop_is_passed_on',
         'test_the_saved_cases_match_the_published_known_answer_tables',
         'test_a_made_track_is_the_saved_run_plus_noise_and_must_reproduce_the_saved_cost',
         'test_the_stretch_is_loaded_from_a_recovery_stage_folder',
         'test_wider_allowances_change_only_the_gyro_offset',
         'test_every_native_sweep_is_reserved_before_it_runs',
         'test_disc_with_field_uses_the_disc_metric_and_field_kernel',
         'test_replay_reproduces_published_costs',
         'test_a_frozen_worker_in_a_recovery_stage_folder_seals_recoverable_stops')


def own_fit(origin, allowance):
    """The fit of a made track by the candidate that made it."""
    return dict(model=origin, case='unsubtracted', offset_dph=allowance)


def rounds(search):
    return 1 if search == CONTROL else ROUNDS


def calls(search):
    """One run to remake the track, then the published allowance for every round."""
    return 1+rounds(search)*(checks.EVALUATIONS+1)


def select(root):
    """Bind the made tracks and first fits sealed by the known-answer check. No model is evaluated."""
    from .studies.artifacts import atomic, encoded
    from .studies.closed import ClosedStudy

    root = Path(root).resolve()
    raw = (root/known.CASES).read_bytes()
    source = json.loads(raw)
    cases = []
    with closing(ClosedStudy(root, 'data/'+known.ID)) as study:
        if study.manifest['scope'] != known.SCOPE or study.completion['state'] != 'complete':
            raise ValueError('the closed known-answer study is required')
        for case in source['cases']:
            tracks, first = {}, {}
            for origin in known.ORIGINS:
                first[origin] = {}
                for allowance in known.ALLOWANCES_DPH:
                    label = checks.label(own_fit(origin, allowance))
                    fit = study.artifact(f"{case['segment_id']}-from-{origin}-{label}", 'fit.json')
                    if fit.get('error') is not None:
                        raise ValueError('a sealed first fit of every made track is required')
                    if tracks.setdefault(origin, fit['made_track_sha256']) != fit['made_track_sha256']:
                        raise ValueError('sealed fits of one made track name different tracks')
                    first[origin][f'{allowance:g}'] = {key: fit[key] for key in (
                        'residual_sum_squares', 'known_settings_cost', 'converged', 'evaluations')}
            cases.append(dict(case, made_track_sha256=tracks, first_fits=first))
        value = dict(source=known.ID, source_cases_sha256=hashlib.sha256(raw).hexdigest(),
                     manifest_sha256=study.completion['manifest_sha256'],
                     summary_sha256=study.completion['summary_sha256'], cases=cases)
    raw = encoded(value)
    target = root/CASES
    if target.is_file():
        if target.read_bytes() != raw:
            raise ValueError('saved search cases changed')
    else:
        atomic(target, raw)
    return dict(stretches=len(cases), made_tracks=sum(len(case['made_track_sha256']) for case in cases),
                packets=sum(case['native_packets'] for case in cases))


def tasks(cases):
    """One task for each stretch, origin, allowance and search."""
    out = []
    for case in cases['cases']:
        for origin in known.ORIGINS:
            for allowance in known.ALLOWANCES_DPH:
                fit = own_fit(origin, allowance)
                for search in SEARCHES:
                    count = calls(search)
                    out.append(dict(identity=f"{case['segment_id']}-{checks.label(fit)}-{search}",
                        input_key='cases', native_kind='tangent', segment_id=case['segment_id'], origin=origin,
                        search=search, source_task=case['source_task'], filename=case['filename'],
                        source_path=case['source_path'], source_sha256=case['source_sha256'],
                        compressed_bytes=case['compressed_bytes'], native_packets=case['native_packets'], fit=fit,
                        limits=dict(native_calls=count, packet_visits=count*case['native_packets'],
                                    bound_calls=0, bound_steps=0)))
    return out


def shift(segment_id, search, names):
    """A seeded draw for each instrument setting, the same for every candidate and allowance."""
    seed = int(hashlib.sha256(f'{ID}:{segment_id}:{search}'.encode()).hexdigest()[:16], 16)
    ordered = sorted(names)
    return dict(zip(ordered, np.random.default_rng(seed).uniform(-SHIFT, SHIFT, len(ordered)).tolist()))


def start(active, point, search, *, segment_id, saved, allowance):
    """The first point of a search, in the fit's own scaled settings.

    The starting position, speed and orientation always come from the track being
    fitted. A blind search never reads `saved`, the known settings.
    """
    point = np.array(point, float)
    if search == 'published':
        return point
    if search in BLIND:
        free = [name for name in active if not name.startswith(FROM_THE_TRACK) and name != 'earth_removal']
        drawn = shift(segment_id, search, free)
        for index, name in enumerate(active):
            if name in drawn:
                point[index] = drawn[name]
        return point
    if search != CONTROL or list(active) != saved['active_parameters']:
        raise ValueError('declared search and matching known settings required')
    wide, narrow = checks.limits(allowance), checks.limits(known.ORIGIN_DPH)
    for index, (name, value) in enumerate(zip(active, saved['normalized_parameters'])):
        if not name.startswith(STATE):
            point[index] = np.clip(value*narrow[name]/wide[name], -1., 1.)
    return point


def code_sources(root):
    from .studies.dependencies import source_closure

    return source_closure(root, (ADAPTER, TEST, known.TEST, checks.TEST, 'analysis/tests/test_recoverable_stops.py',
                                 'analysis/lll/ilvis0_native.c', 'analysis/lll/ilvis0_tangent.cpp'))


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
    staged = dict(recipe=encoded(dict(id=ID, origins=list(known.ORIGINS), origin_dph=known.ORIGIN_DPH,
                                      allowances_dph=list(known.ALLOWANCES_DPH), searches=list(SEARCHES),
                                      rounds=ROUNDS, control_rounds=rounds(CONTROL), shift_half_range=SHIFT,
                                      evaluations_per_round=checks.EVALUATIONS, weighting=checks.WEIGHTING,
                                      independent_neu_m=[.3, .3, .7], clock='nominal_200Hz', gravity_mps2=9.81,
                                      disc_radius_m=6371000., tracks='remade as in '+known.ID,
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
    return dict(study=ID, stretches=len(cases['cases']), searches=len(rows),
                limits=manifest['limits'], allocation=manifest['allocation'])


ROUND_KEYS = ('residual_sum_squares', 'converged', 'evaluations', 'initialization_evaluations', 'message',
              'exact_projected_gradient_relative', 'solver_reported_success')


def _evaluate(task, context):
    from . import ilvis0_exploratory as exploratory, ilvis0_shape as shape

    fit, origin, search = task['fit'], task['origin'], task.get('search')
    if (context.manifest['scope'] != SCOPE or origin not in known.ORIGINS or search not in SEARCHES
            or fit not in [own_fit(origin, allowance) for allowance in known.ALLOWANCES_DPH]
            or task['identity'] != f"{task['segment_id']}-{checks.label(fit)}-{search}"
            or task['limits'] != dict(native_calls=calls(search), packet_visits=calls(search)*task['native_packets'],
                                      bound_calls=0, bound_steps=0)):
        raise ValueError('unchanged declared study, origin, search and allowance required')
    cases = json.loads(context.input_path('cases').read_bytes())
    case = next(row for row in cases['cases'] if row['segment_id'] == task['segment_id'])
    values, times, gps, provenance = known.load_stretch(task, context)
    directory = context.root/'shards'/f'{context.shard:03d}'/'kernels'
    kernel, value_build = exploratory.load_kernel(directory)
    tangent, tangent_build = shape.load_tangent(directory)
    frozen = context.manifest['sources']
    if (value_build['source_sha256'] != frozen['analysis/lll/ilvis0_native.c']
            or tangent_build['source_sha256'] != frozen['analysis/lll/ilvis0_tangent.cpp']):
        raise ValueError('compiled native source differs from freeze')
    context.save('provenance.json', dict(provenance, value_kernel=value_build, tangent_kernel=tangent_build))
    track, clean, made = known.made_track(values, times, gps, case, origin, kernel=kernel, tangent=tangent,
                                          reserve=context.charge)
    if made['made_track_sha256'] != case['made_track_sha256'][origin]:
        raise ValueError('the remade track differs from the one sealed by the known-answer check')
    problem, point = checks.build_problem(values, times, track, checks.receiver_covariance(times, track),
                                          fit, kernel=kernel, tangent=tangent, reserve=context.charge)
    left = problem.whiten(clean-track)
    made['known_settings_cost'] = float(left@left)
    # A blind search has the made track and the recorded IMU data only.
    point = start(list(problem.bounds.active), point, search, segment_id=task['segment_id'],
                  saved=case['origins'][origin] if search == CONTROL else None, allowance=fit['offset_dph'])
    history, error, stopped, result = [], None, 'round limit', None
    for index in range(rounds(search)):
        # A fit that ran and failed is a result and is kept. A time-limit or stop
        # request is not caught here, so the wrapper below seals it as interrupted.
        try:
            result = checks.run_fit(problem, point, fit['model'])
        except (ValueError, FloatingPointError) as failure:
            error, stopped = str(failure), 'fit error'
            break
        context.save(f'round-{index+1}.json', result)
        history.append({key: result.get(key) for key in ROUND_KEYS})
        reached = np.array(result['normalized_parameters'], float)
        if result['converged']:
            stopped = 'stopping check met'
            break
        if np.array_equal(reached, point):
            stopped = 'no progress'
            break
        point = reached
    summary = dict(made, model=fit['model'], case=fit['case'], offset_dph=fit['offset_dph'],
                   label=checks.label(fit), search=search, rounds=history, rounds_allowed=rounds(search),
                   stopped=stopped, error=error, scientific_decision='abstain',
                   residual_sum_squares=history[-1]['residual_sum_squares'] if history else None,
                   converged=bool(history and history[-1]['converged']),
                   evaluations=sum(row['evaluations'] for row in history),
                   parameters=result['parameters'] if history else None,
                   normalized_parameters=result['normalized_parameters'] if history else None,
                   active_parameters=list(problem.bounds.active))
    context.save('search.json', summary)
    row = {key: summary[key] for key in ('label', 'model', 'origin', 'search', 'offset_dph', 'residual_sum_squares',
                                         'known_settings_cost', 'converged', 'evaluations', 'stopped', 'error')}
    return dict(row, rounds_run=len(history), passed=error is None, segment_id=task['segment_id'],
                observed_fit_starts=0, made_track_fit_starts=len(history), confidence_calibrated=False,
                scientific_decision='abstain')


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
