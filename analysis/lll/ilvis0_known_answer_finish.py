# SPDX-License-Identifier: AGPL-3.0-or-later
"""Does repeating the published fit until its stopping check is met finish it?

Each task is one search of one made GPS track by the candidate that made it:
the published 200-evaluation fit from the published start, repeated from where
it stopped until a round meets the stopping check, for at most 15 rounds.

The earlier cases are the made tracks of the closed known-answer check, remade
exactly and checked against their sealed hashes. The new cases are tracks on
five stretches not used before, made from each candidate's saved fit at 1 and
at 3 degrees/hour with new noise draws. The recorded IMU data never change,
and a search is never given the known settings.
"""
import argparse
from contextlib import closing
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from . import ilvis0_known_answer as known
from . import ilvis0_known_answer_search as search
from . import ilvis0_stretch_checks as checks
from .studies import recoverable

ID = 'ilvis0-known-answer-finish-v1'
FOLDER = 'docs/ilvis0-known-answer-finish/'
ADAPTER = 'analysis/lll/ilvis0_known_answer_finish.py'
TEST = 'analysis/tests/test_ilvis0_known_answer_finish.py'
PLAN = FOLDER+'PLAN.md'
CASES = FOLDER+'cases.json'
REQUEST = FOLDER+'qualification.json'
TEST_REPORT = FOLDER+'tests.xml'
FIT_ANALYTICS = 'docs/ilvis0-current-findings-20261015/fit-analytics.csv'
SCOPE = ('published fit repeated until its stopping check is met, on known-answer GPS tracks of nine selected '
         'NASA stretches; fitting-procedure check; development only')
CAP = 15
EARLIER, NEW = 'earlier', 'new'
PUBLISHED_DPH = 1.
# The allowance of the saved fit that makes a track, and the allowances that track is fitted at.
TRACKS = {EARLIER: {known.ORIGIN_DPH: known.ALLOWANCES_DPH}, NEW: {PUBLISHED_DPH: (PUBLISHED_DPH,), 3.: (3., 10.)}}
WIDE, FIELD = checks.STUDIES['gyro-allowance'], checks.STUDIES['disc-field']
WORKERS = 2
WALL_S = 14*24*3600
TASK_KEYS = ('source_task', 'filename', 'source_path', 'source_sha256', 'compressed_bytes', 'native_packets')
TESTS = ('test_each_task_is_one_search_of_one_made_track',
         'test_the_new_stretches_are_chosen_by_date_and_hemisphere_alone',
         'test_published_settings_are_scaled_to_the_published_allowance',
         'test_a_new_track_is_the_saved_run_plus_a_new_noise_draw',
         'test_a_search_repeats_the_published_fit_until_its_stopping_check_is_met',
         'test_an_earlier_track_must_match_the_sealed_one',
         'test_a_fit_error_is_kept_and_a_stop_is_passed_on',
         'test_the_saved_cases_follow_the_plan',
         'test_saved_settings_of_the_new_tracks_reproduce_their_saved_costs',
         'test_a_made_track_is_the_saved_run_plus_noise_and_must_reproduce_the_saved_cost',
         'test_the_stretch_is_loaded_from_a_recovery_stage_folder',
         'test_wider_allowances_change_only_the_gyro_offset',
         'test_every_native_sweep_is_reserved_before_it_runs',
         'test_disc_with_field_uses_the_disc_metric_and_field_kernel',
         'test_replay_reproduces_published_costs',
         'test_a_frozen_worker_in_a_recovery_stage_folder_seals_recoverable_stops')


def calls():
    """One run to remake the track, then the published allowance for every round."""
    return 1+CAP*(checks.EVALUATIONS+1)


def choose(table, used):
    """Five stretches not used before, by flight date and hemisphere alone. No fit result is read."""
    rows = {row['segment_id']: row for row in table if row['segment_id'] not in used}
    ordered = sorted(rows.values(), key=lambda row: (row['date'], row['segment_id']))
    north = [row for row in ordered if float(row['mean_latitude_deg']) > 0]
    south = {}
    for row in ordered:
        if float(row['mean_latitude_deg']) < 0:
            south.setdefault(row['date'][:4], row)
    if len(north) != 2 or len(south) != 3:
        raise ValueError('two unused northern stretches and three southern campaigns are required')
    picks = [(row, 'northern stretch not used before') for row in north]
    picks += [(south[year], f'first unused flight date of the {year} southern campaign') for year in sorted(south)]
    return [dict(segment_id=row['segment_id'], date=row['date'], role=role,
                 mean_latitude_deg=float(row['mean_latitude_deg'])) for row, role in picks]


def published_settings(records, table, segment_id, model, active):
    """The published 1 degree/hour fit of one stretch, in the fit's own scaled settings.

    The first saved record with the published cost is used, as in the replay test.
    """
    cost = table[segment_id][f'bias1_unsubtracted__{model}__cost']
    found = [row for row in records if row['segment_id'] == segment_id and row['case_id'] == 'bias1_unsubtracted'
             and row['model'] == model and row['cost'] == cost and row['parameters']]
    if not found:
        raise ValueError('a published fit with saved settings is required')
    parameters, bounds = json.loads(found[0]['parameters']), checks.limits(PUBLISHED_DPH)
    return dict(active_parameters=list(active), residual_sum_squares=float(cost), source='published fit',
                normalized_parameters=[float(np.clip(parameters[name]/bounds[name], -1., 1.)) for name in active])


def _saved_fit(fits, fit, source):
    saved = fits[checks.label(fit)]
    if saved.get('error') is not None:
        raise ValueError('a saved fit of every origin is required')
    return dict(active_parameters=saved['active_parameters'], normalized_parameters=saved['normalized_parameters'],
                residual_sum_squares=saved['residual_sum_squares'], source=source)


def select(root):
    """Fix the earlier cases, the five new stretches and every known setting. No model is evaluated."""
    from .ilvis0_stretch_checks_report import sealed
    from .studies.artifacts import atomic, encoded
    from .studies.closed import ClosedStudy

    root = Path(root).resolve()
    source = json.loads((root/search.CASES).read_bytes())
    earlier = []
    with closing(ClosedStudy(root, 'data/'+search.ID)) as study:
        if study.manifest['scope'] != search.SCOPE or study.completion['state'] != 'complete':
            raise ValueError('the closed repeated-search study is required')
        for case in source['cases']:
            rounds = {}
            for origin in known.ORIGINS:
                rounds[origin] = {}
                for allowance in known.ALLOWANCES_DPH:
                    label = checks.label(search.own_fit(origin, allowance))
                    found = study.artifact(f"{case['segment_id']}-{label}-published", 'search.json')
                    rounds[origin][f'{allowance:g}'] = dict(
                        costs=[entry['residual_sum_squares'] for entry in found['rounds']],
                        stopped=found['stopped'], known_settings_cost=found['known_settings_cost'])
            earlier.append(dict(case, saved_rounds=rounds))
        first = dict(source=search.ID, manifest_sha256=study.completion['manifest_sha256'],
                     summary_sha256=study.completion['summary_sha256'], cases=earlier)
    with (root/known.TABLE).open(newline='') as stream:
        chosen = choose(list(csv.DictReader(stream)), {case['segment_id'] for case in earlier})
    wanted = {pick['segment_id'] for pick in chosen}
    csv.field_size_limit(10**9)
    with (root/FIT_ANALYTICS).open(newline='') as stream:
        records = [row for row in csv.DictReader(stream) if row['segment_id'] in wanted]
    with (root/checks.ANALYTICS).open(newline='') as stream:
        table = {row['segment_id']: row for row in csv.DictReader(stream)}
    # Sealed fits of the two earlier checks, from their original runs and recovery stages.
    wide_tasks, _, wide, _, wide_runs, _ = sealed(root, WIDE['id'])
    _, _, field, _, field_runs, _ = sealed(root, FIELD['id'])
    stretch = {task['segment_id']: task for task in wide_tasks}
    new = []
    for pick in chosen:
        identity = pick['segment_id']
        three = {model: _saved_fit(wide[identity], search.own_fit(model, 3.), WIDE['id']) for model in known.ORIGINS}
        one = {model: (_saved_fit(field[identity], search.own_fit(model, PUBLISHED_DPH), FIELD['id'])
                       if model == checks.DISC_WITH_FIELD else
                       published_settings(records, table, identity, model, three[model]['active_parameters']))
               for model in known.ORIGINS}
        settings = {f'{made:g}': dict(noise_cost=min(row['residual_sum_squares'] for row in origins.values()),
                                      origins=origins) for made, origins in ((PUBLISHED_DPH, one), (3., three))}
        new.append(dict(pick, **{key: stretch[identity][key] for key in TASK_KEYS}, settings=settings))
    second = dict(sources=dict(wider_gyro_offsets=wide_runs, disc_with_field=field_runs),
                  published_fits=FIT_ANALYTICS, cases=new)
    raw = encoded({EARLIER: first, NEW: second})
    target = root/CASES
    if target.is_file():
        if target.read_bytes() != raw:
            raise ValueError('saved cases changed')
    else:
        atomic(target, raw)
    return dict(earlier_stretches=len(earlier), new_stretches=[(case['date'], case['native_packets']) for case in new],
                searches=len(tasks(json.loads(raw))))


def tasks(cases):
    """One task for each made track and each allowance it is fitted at.

    Workers take tasks in turn, so the three candidates of one allowance are kept
    together. That divides the slow disc searches between the workers.
    """
    out = []
    for group in (EARLIER, NEW):
        for case in cases[group]['cases']:
            for made, fitted in TRACKS[group].items():
                for allowance in fitted:
                    for origin in known.ORIGINS:
                        fit = search.own_fit(origin, allowance)
                        out.append(dict(identity=f"{case['segment_id']}-{checks.label(fit)}", input_key='cases',
                            native_kind='tangent', segment_id=case['segment_id'], origin=origin, group=group,
                            origin_dph=made, fit=fit, **{key: case[key] for key in TASK_KEYS},
                            limits=dict(native_calls=calls(), packet_visits=calls()*case['native_packets'],
                                        bound_calls=0, bound_steps=0)))
    return out


def noise(problem, segment_id, origin_dph, cost):
    """A new seeded draw for each stretch and origin allowance, shared by the three candidates."""
    seed = int(hashlib.sha256(f'{ID}:{segment_id}:{origin_dph:g}'.encode()).hexdigest()[:16], 16)
    unit = np.random.default_rng(seed).standard_normal(problem.gps.size)
    return problem.unwhiten_stacked(unit*math.sqrt(cost/problem.gps.size)).reshape(problem.gps.shape)


def made_track(values, times, gps, case, origin, origin_dph, *, kernel, tangent, reserve):
    """Positions one candidate computes at its saved settings on a new stretch, plus noise. One charged run."""
    chosen = case['settings'][f'{origin_dph:g}']
    saved = chosen['origins'][origin]
    problem, _ = checks.build_problem(values, times, gps, checks.receiver_covariance(times, gps),
        search.own_fit(origin, origin_dph), kernel=kernel, tangent=tangent, reserve=reserve)
    if list(problem.bounds.active) != saved['active_parameters']:
        raise ValueError('saved settings do not match the origin candidate')
    clean, _, _ = problem.prediction_tangent(np.array(saved['normalized_parameters'], float), origin)
    residual = problem.whiten(clean-gps)
    cost = float(residual@residual)
    if not math.isclose(cost, saved['residual_sum_squares'], rel_tol=known.REPRODUCED):
        raise ValueError('saved settings do not reproduce the saved cost on the real track')
    track = clean+noise(problem, case['segment_id'], origin_dph, chosen['noise_cost'])
    track[:, 1] = (track[:, 1]+math.pi) % (2*math.pi)-math.pi
    return track, clean, dict(origin=origin, origin_dph=origin_dph, reproduced_saved_cost=cost,
        saved_cost=saved['residual_sum_squares'], noise_cost_requested=chosen['noise_cost'],
        made_track_sha256=hashlib.sha256(np.ascontiguousarray(track).tobytes()).hexdigest())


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
    staged = dict(recipe=encoded(dict(id=ID, origins=list(known.ORIGINS), round_limit=CAP,
                                      tracks={group: {f'{made:g}': list(fitted) for made, fitted in grid.items()}
                                              for group, grid in TRACKS.items()},
                                      start='published', evaluations_per_round=checks.EVALUATIONS,
                                      weighting=checks.WEIGHTING, independent_neu_m=[.3, .3, .7],
                                      clock='nominal_200Hz', gravity_mps2=9.81, disc_radius_m=6371000.,
                                      noise='fit error law scaled to the saved best cost',
                                      stretches={group: [case['segment_id'] for case in cases[group]['cases']]
                                                 for group in (EARLIER, NEW)})),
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


ROUND_KEYS = search.ROUND_KEYS


def _evaluate(task, context):
    from . import ilvis0_exploratory as exploratory, ilvis0_shape as shape

    fit, origin, group, made_at = task['fit'], task['origin'], task.get('group'), task.get('origin_dph')
    if (context.manifest['scope'] != SCOPE or origin not in known.ORIGINS or group not in TRACKS
            or fit not in [search.own_fit(origin, allowance) for allowance in TRACKS[group].get(made_at, ())]
            or task['identity'] != f"{task['segment_id']}-{checks.label(fit)}"
            or task['limits'] != dict(native_calls=calls(), packet_visits=calls()*task['native_packets'],
                                      bound_calls=0, bound_steps=0)):
        raise ValueError('unchanged declared study, track and allowance required')
    cases = json.loads(context.input_path('cases').read_bytes())
    case = next(row for row in cases[group]['cases'] if row['segment_id'] == task['segment_id'])
    values, times, gps, provenance = known.load_stretch(task, context)
    directory = context.root/'shards'/f'{context.shard:03d}'/'kernels'
    kernel, value_build = exploratory.load_kernel(directory)
    tangent, tangent_build = shape.load_tangent(directory)
    frozen = context.manifest['sources']
    if (value_build['source_sha256'] != frozen['analysis/lll/ilvis0_native.c']
            or tangent_build['source_sha256'] != frozen['analysis/lll/ilvis0_tangent.cpp']):
        raise ValueError('compiled native source differs from freeze')
    context.save('provenance.json', dict(provenance, value_kernel=value_build, tangent_kernel=tangent_build))
    if group == EARLIER:
        track, clean, made = known.made_track(values, times, gps, case, origin, kernel=kernel, tangent=tangent,
                                              reserve=context.charge)
        if made['made_track_sha256'] != case['made_track_sha256'][origin]:
            raise ValueError('the remade track differs from the one sealed by the known-answer check')
    else:
        track, clean, made = made_track(values, times, gps, case, origin, made_at, kernel=kernel, tangent=tangent,
                                        reserve=context.charge)
    # The search has the made track and the recorded IMU data only, and starts as the published fit does.
    problem, point = checks.build_problem(values, times, track, checks.receiver_covariance(times, track),
                                          fit, kernel=kernel, tangent=tangent, reserve=context.charge)
    left = problem.whiten(clean-track)
    made['known_settings_cost'] = float(left@left)
    history, error, stopped, result = [], None, 'round limit', None
    for index in range(CAP):
        # A fit that ran and failed is a result and is kept. A time-limit or stop
        # request is not caught here, so the wrapper below seals it as interrupted.
        try:
            result = checks.run_fit(problem, point, fit['model'])
        except (ValueError, FloatingPointError) as failure:
            error, stopped = str(failure), 'fit error'
            break
        context.save(f'round-{index+1:02d}.json', result)
        history.append({key: result.get(key) for key in ROUND_KEYS})
        reached = np.array(result['normalized_parameters'], float)
        if result['converged']:
            stopped = 'stopping check met'
            break
        if np.array_equal(reached, point):
            stopped = 'no progress'
            break
        point = reached
    summary = dict(made, model=fit['model'], case=fit['case'], offset_dph=fit['offset_dph'], group=group,
                   label=checks.label(fit), rounds=history, rounds_allowed=CAP, stopped=stopped, error=error,
                   scientific_decision='abstain',
                   residual_sum_squares=history[-1]['residual_sum_squares'] if history else None,
                   converged=bool(history and history[-1]['converged']),
                   evaluations=sum(row['evaluations'] for row in history),
                   parameters=result['parameters'] if history else None,
                   normalized_parameters=result['normalized_parameters'] if history else None,
                   active_parameters=list(problem.bounds.active))
    context.save('search.json', summary)
    row = {key: summary[key] for key in ('label', 'model', 'origin', 'group', 'origin_dph', 'offset_dph',
                                         'residual_sum_squares', 'known_settings_cost', 'converged', 'evaluations',
                                         'stopped', 'error')}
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
