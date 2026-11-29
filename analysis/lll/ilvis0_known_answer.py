# SPDX-License-Identifier: AGPL-3.0-or-later
"""Known-answer check of the whole-stretch fitting procedure.

A candidate's saved fit of a real stretch supplies known settings. One run of
that candidate at those settings on the recorded IMU data makes a GPS track,
and seeded noise is added. One task then fits one candidate to that made track
with the published procedure. The recorded IMU data never change, and a fit is
never given the known settings.
"""
import argparse
from contextlib import closing
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from . import ilvis0_stretch_checks as checks
from .studies import recoverable

ID = 'ilvis0-known-answer-stretches-v1'
FOLDER = 'docs/ilvis0-known-answer/'
ADAPTER = 'analysis/lll/ilvis0_known_answer.py'
TEST = 'analysis/tests/test_ilvis0_known_answer.py'
PLAN = FOLDER+'PLAN.md'
CASES = FOLDER+'cases.json'
REQUEST = FOLDER+'qualification.json'
TEST_REPORT = FOLDER+'tests.xml'
SOURCE = checks.STUDIES['gyro-allowance']
TABLE = checks.FOLDER+'gyro-allowance.csv'
SCOPE = 'known-answer GPS tracks on four selected NASA stretches; fitting-procedure check; development only'
ORIGINS = ('sphere_rotating', 'flat_still', checks.DISC_WITH_FIELD)
ORIGIN_DPH = 3.
ALLOWANCES_DPH = (3., 10.)
CHOICE_DPH = 10.
REPRODUCED = 1e-6
WORKERS = 2
WALL_S = 48*3600
TESTS = ('test_the_four_stretches_follow_the_stated_rule',
         'test_each_task_is_one_fit_of_one_made_track',
         'test_noise_is_fixed_by_the_stretch_and_costs_what_was_asked',
         'test_a_made_track_is_the_saved_run_plus_noise_and_must_reproduce_the_saved_cost',
         'test_a_fit_sees_the_made_track_and_not_the_known_settings',
         'test_a_fit_error_is_kept_and_a_stop_is_passed_on',
         'test_the_stretch_is_loaded_from_a_recovery_stage_folder',
         'test_wider_allowances_change_only_the_gyro_offset',
         'test_every_native_sweep_is_reserved_before_it_runs',
         'test_disc_with_field_uses_the_disc_metric_and_field_kernel',
         'test_replay_reproduces_published_costs',
         'test_a_frozen_worker_in_a_recovery_stage_folder_seals_recoverable_stops')


def origin_fit(model):
    """The saved fit whose settings become the known answer for one candidate."""
    return dict(model=model, case='unsubtracted', offset_dph=ORIGIN_DPH)


def fit_grid():
    return [dict(model=model, case='unsubtracted', offset_dph=offset)
            for offset in ALLOWANCES_DPH for model in ORIGINS]


def choose(table):
    """Two northern and two southern stretches, ranked by disc cost over globe cost at 10 degrees/hour."""
    rows = [row for row in table if float(row['allowance_dph']) == CHOICE_DPH and row['fitted'] == 'True']

    def ranked(group):
        return sorted(group, key=lambda row: (float(row['ratio_to_globe']), row['segment_id']))

    north = ranked(row for row in rows if float(row['mean_latitude_deg']) > 0)
    south = ranked(row for row in rows if float(row['mean_latitude_deg']) < 0)
    if len(north) < 2 or len(south) < 3:
        raise ValueError('fitted stretches in both hemispheres are required')
    picks = ((north[0], 'northern stretch where the disc came closest'),
             (north[1], 'northern stretch where the disc came second closest'),
             (south[0], 'southern stretch where the disc came closest'),
             (south[len(south)//2], 'southern stretch with the median ratio'))
    return [dict(segment_id=row['segment_id'], date=row['date'], role=role,
                 mean_latitude_deg=float(row['mean_latitude_deg']),
                 disc_over_globe_at_choice=float(row['ratio_to_globe'])) for row, role in picks]


def select(root):
    """Fix the four stretches and the saved settings that become the known answers. No model is evaluated."""
    from .studies.artifacts import atomic, encoded
    from .studies.closed import ClosedStudy

    root = Path(root).resolve()
    with (root/TABLE).open(newline='') as stream:
        chosen = choose(list(csv.DictReader(stream)))
    cases = []
    with closing(ClosedStudy(root, 'data/'+SOURCE['id'])) as study:
        if study.manifest['scope'] != SOURCE['scope']:
            raise ValueError('the sealed wider-gyro-offset study is required')
        for pick in chosen:
            task = study.tasks[pick['segment_id']]
            origins = {}
            for model in ORIGINS:
                saved = study.artifact(pick['segment_id'], 'fit-'+checks.label(origin_fit(model))+'.json')
                if saved.get('error') is not None:
                    raise ValueError('a saved fit of every origin is required')
                origins[model] = {key: saved[key] for key in (
                    'normalized_parameters', 'active_parameters', 'residual_sum_squares', 'converged')}
            cases.append(dict(pick, **{key: task[key] for key in (
                'source_task', 'filename', 'source_path', 'source_sha256', 'compressed_bytes', 'native_packets')},
                noise_cost=min(row['residual_sum_squares'] for row in origins.values()), origins=origins))
        value = dict(source=SOURCE['id'], manifest_sha256=study.completion['manifest_sha256'],
                     summary_sha256=study.completion['summary_sha256'], origin_dph=ORIGIN_DPH, cases=cases)
    raw = encoded(value)
    target = root/CASES
    if target.is_file():
        if target.read_bytes() != raw:
            raise ValueError('saved known-answer cases changed')
    else:
        atomic(target, raw)
    return dict(stretches=[(case['date'], case['native_packets'], round(case['noise_cost'], 4)) for case in cases],
                packets=sum(case['native_packets'] for case in cases))


def tasks(cases):
    """One task for each stretch, origin and fit. One extra run per task makes the track."""
    calls = checks.EVALUATIONS+2
    out = []
    for case in cases['cases']:
        for origin in ORIGINS:
            for fit in fit_grid():
                out.append(dict(identity=f"{case['segment_id']}-from-{origin}-{checks.label(fit)}",
                    input_key='cases', native_kind='tangent', segment_id=case['segment_id'], origin=origin,
                    source_task=case['source_task'], filename=case['filename'], source_path=case['source_path'],
                    source_sha256=case['source_sha256'], compressed_bytes=case['compressed_bytes'],
                    native_packets=case['native_packets'], fit=fit,
                    limits=dict(native_calls=calls, packet_visits=calls*case['native_packets'],
                                bound_calls=0, bound_steps=0)))
    return out


def code_sources(root):
    from .studies.dependencies import source_closure

    return source_closure(root, (ADAPTER, TEST, checks.TEST, 'analysis/tests/test_recoverable_stops.py',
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
    staged = dict(recipe=encoded(dict(id=ID, origins=list(ORIGINS), origin_dph=ORIGIN_DPH, fits=fit_grid(),
                                      evaluations=checks.EVALUATIONS, weighting=checks.WEIGHTING,
                                      independent_neu_m=[.3, .3, .7], clock='nominal_200Hz', gravity_mps2=9.81,
                                      disc_radius_m=6371000., noise='fit error law scaled to the saved best cost',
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
    return dict(study=ID, stretches=len(cases['cases']), fits=len(rows),
                limits=manifest['limits'], allocation=manifest['allocation'])


def load_stretch(task, context):
    """The published stretch's IMU records and GPS fixes, found from any study or stage folder."""
    from . import ilvis0_segments as segments
    from .studies.artifacts import safe_path

    root = recoverable.project_root(context.root)
    with gzip.open(context.input_path('selection'), 'rt') as stream:
        selection = json.load(stream)
    chosen = [row for row in selection['selected'] if row['segment']['segment_id'] == task['segment_id']]
    contexts = json.loads(context.input_path('contexts').read_bytes())
    prior = [row for row in contexts['results'] if row['task_id'] == task['source_task']]
    if (len(chosen) != 1 or len(prior) != 1 or chosen[0]['task'] != task['source_task']
            or prior[0]['inspection']['source_sha256'] != task['source_sha256']):
        raise ValueError('sealed stretch and source bindings required')
    source = safe_path(root, task['source_path'])
    if source.stat().st_size != task['compressed_bytes']:
        raise ValueError('original source byte count changed')
    values, times, gps, provenance = segments.extract_segment(source, prior[0], chosen[0]['segment'])
    if provenance['source_sha256'] != task['source_sha256'] or len(values) != task['native_packets']:
        raise ValueError('extracted stretch differs from the published one')
    return values, times, gps, provenance


def noise(problem, segment_id, cost):
    """Seeded noise in receiver coordinates, drawn from the fit's error law and costing about `cost`."""
    seed = int(hashlib.sha256((ID+':'+segment_id).encode()).hexdigest()[:16], 16)
    unit = np.random.default_rng(seed).standard_normal(problem.gps.size)
    return problem.unwhiten_stacked(unit*math.sqrt(cost/problem.gps.size)).reshape(problem.gps.shape)


def made_track(values, times, gps, case, origin, *, kernel, tangent, reserve):
    """Positions one candidate computes at its saved settings, plus noise. One charged run."""
    saved = case['origins'][origin]
    problem, _ = checks.build_problem(values, times, gps, checks.receiver_covariance(times, gps),
        origin_fit(origin), kernel=kernel, tangent=tangent, reserve=reserve)
    if list(problem.bounds.active) != saved['active_parameters']:
        raise ValueError('saved settings do not match the origin candidate')
    clean, _, _ = problem.prediction_tangent(np.array(saved['normalized_parameters'], float), origin)
    residual = problem.whiten(clean-gps)
    cost = float(residual@residual)
    if not math.isclose(cost, saved['residual_sum_squares'], rel_tol=REPRODUCED):
        raise ValueError('saved settings do not reproduce the saved cost on the real track')
    track = clean+noise(problem, case['segment_id'], case['noise_cost'])
    track[:, 1] = (track[:, 1]+math.pi) % (2*math.pi)-math.pi
    return track, clean, dict(origin=origin, origin_dph=ORIGIN_DPH, reproduced_saved_cost=cost,
        saved_cost=saved['residual_sum_squares'], noise_cost_requested=case['noise_cost'],
        made_track_sha256=hashlib.sha256(np.ascontiguousarray(track).tobytes()).hexdigest())


def _evaluate(task, context):
    from . import ilvis0_exploratory as exploratory, ilvis0_shape as shape

    calls = checks.EVALUATIONS+2
    fit, origin = task['fit'], task['origin']
    if (context.manifest['scope'] != SCOPE or fit not in fit_grid() or origin not in ORIGINS
            or task['identity'] != f"{task['segment_id']}-from-{origin}-{checks.label(fit)}"
            or task['limits'] != dict(native_calls=calls, packet_visits=calls*task['native_packets'],
                                      bound_calls=0, bound_steps=0)):
        raise ValueError('unchanged declared study, origin, fit and allowance required')
    cases = json.loads(context.input_path('cases').read_bytes())
    case = next(row for row in cases['cases'] if row['segment_id'] == task['segment_id'])
    values, times, gps, provenance = load_stretch(task, context)
    directory = context.root/'shards'/f'{context.shard:03d}'/'kernels'
    kernel, value_build = exploratory.load_kernel(directory)
    tangent, tangent_build = shape.load_tangent(directory)
    frozen = context.manifest['sources']
    if (value_build['source_sha256'] != frozen['analysis/lll/ilvis0_native.c']
            or tangent_build['source_sha256'] != frozen['analysis/lll/ilvis0_tangent.cpp']):
        raise ValueError('compiled native source differs from freeze')
    context.save('provenance.json', dict(provenance, value_kernel=value_build, tangent_kernel=tangent_build))
    track, clean, made = made_track(values, times, gps, case, origin, kernel=kernel, tangent=tangent,
                                    reserve=context.charge)
    # From here on the fit has the made track and the recorded IMU data only.
    problem, point = checks.build_problem(values, times, track, checks.receiver_covariance(times, track),
                                          fit, kernel=kernel, tangent=tangent, reserve=context.charge)
    left = problem.whiten(clean-track)
    made['known_settings_cost'] = float(left@left)
    # A fit that ran and failed is a result and is kept. A time-limit or stop
    # request is not caught here, so the wrapper below seals it as interrupted.
    try:
        result = checks.run_fit(problem, point, fit['model'])
    except (ValueError, FloatingPointError) as error:
        result = dict(model=fit['model'], error=str(error), scientific_decision='abstain')
    result.update(made, case=fit['case'], offset_dph=fit['offset_dph'], label=checks.label(fit))
    context.save('fit.json', result)
    row = {key: result.get(key) for key in ('label', 'model', 'origin', 'offset_dph', 'residual_sum_squares',
                                            'known_settings_cost', 'converged', 'evaluations', 'error')}
    return dict(row, passed=row['error'] is None, segment_id=task['segment_id'], observed_fit_starts=0,
                made_track_fit_starts=1, confidence_calibrated=False, scientific_decision='abstain')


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
