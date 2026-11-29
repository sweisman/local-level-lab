# SPDX-License-Identifier: AGPL-3.0-or-later
"""Whole-interval fits of the two steady intervals found below 700 km/h.

One task is one fit. Each fit reuses the problem, start, solver and limits of
the wider-gyro-offset check on the published stretches. Only the recording
interval differs. A stop with no numerical outcome stays recoverable.
"""
import argparse
from contextlib import closing
import json
from pathlib import Path

from . import ilvis0_slower_legs as slower
from . import ilvis0_stretch_checks as checks
from .studies import recoverable

ID = 'ilvis0-slower-leg-fits-v1'
FOLDER = slower.FOLDER
ADAPTER = 'analysis/lll/ilvis0_slower_leg_fits.py'
TEST = 'analysis/tests/test_ilvis0_slower_leg_fits.py'
PLAN = FOLDER+'FIT_PLAN.md'
SELECTION = FOLDER+'fit-selection.json'
REQUEST = FOLDER+'fit-qualification.json'
TEST_REPORT = FOLDER+'fit-tests.xml'
RECOVERY = checks.RECOVERY
CONTEXTS = checks.CONTEXTS
SCOPE = 'wider gyro-offset allowances on the two steady intervals below 700 km/h; development only'
WORKERS = 2
WALL_S = 24*3600
TESTS = ('test_each_task_is_one_fit_of_the_wider_offset_grid',
         'test_a_rescanned_interval_must_equal_the_sealed_one',
         'test_a_fit_error_is_kept_and_a_stop_is_passed_on',
         'test_the_interval_is_loaded_from_a_recovery_stage_folder',
         'test_wider_allowances_change_only_the_gyro_offset',
         'test_every_native_sweep_is_reserved_before_it_runs',
         'test_disc_with_field_uses_the_disc_metric_and_field_kernel',
         'test_replay_reproduces_published_costs',
         'test_a_frozen_worker_in_a_recovery_stage_folder_seals_recoverable_stops')


def sealed_form(segment):
    """An interval in the form the selection scan sealed it: fix count and end fixes, not every fix."""
    from .studies.artifacts import encoded

    fixes = segment['receiver_fixes']
    row = dict(segment, receiver_fixes_count=len(fixes), first_receiver_fix=fixes[0],
               last_receiver_fix=fixes[-1])
    del row['receiver_fixes']
    return json.loads(encoded(row))


def matched(sealed, fresh):
    """Rescanned intervals of one file, required to equal the sealed ones exactly."""
    if [sealed_form(segment) for segment in fresh] != sealed:
        raise ValueError('rescanned interval differs from the sealed scan')
    return fresh


def select(root):
    """Rebuild the sealed intervals with their GPS fixes and count their IMU packets.

    The closed selection scan sealed each interval without its list of GPS
    fixes. Each file with an interval is scanned again under the frozen rule
    and must reproduce the sealed interval exactly. No model is evaluated.
    """
    from . import ilvis0_segments as segments
    from .studies.artifacts import atomic, encoded, safe_path
    from .studies.closed import ClosedStudy

    root = Path(root).resolve()
    chosen = []
    with closing(ClosedStudy(root, 'data/'+slower.ID)) as study:
        if study.manifest['scope'] != slower.SCOPE or study.completion['state'] != 'complete':
            raise ValueError('the complete slower-flight selection scan is required')
        policy = study.input('policy')
        contexts = {row['task_id']: row for row in study.input('contexts')['results']}
        for identity, task in sorted(study.tasks.items()):
            saved = study.artifact(identity, 'inventory.json')
            if not saved['segments']:
                continue
            source = safe_path(root, task['source_path'])
            report = segments.scan(source, contexts[identity], policy=policy)
            for segment in matched(saved['segments'], report['segments']):
                values, _, _, _ = segments.extract_segment(source, contexts[identity], segment)
                chosen.append(dict(task=identity, filename=task['filename'], source_path=task['source_path'],
                    source_sha256=task['source_sha256'], compressed_bytes=task['compressed_bytes'],
                    native_packets=len(values), segment=segment))
        value = dict(scan=slower.ID, manifest_sha256=study.completion['manifest_sha256'],
                     summary_sha256=study.completion['summary_sha256'], selected=chosen)
    raw = encoded(value)
    target = root/SELECTION
    if target.is_file():
        if target.read_bytes() != raw:
            raise ValueError('saved fit selection changed')
    else:
        atomic(target, raw)
    return dict(intervals=len(chosen), packets=sum(row['native_packets'] for row in chosen))


def tasks(selection):
    """One task for each interval and each fit of the wider-offset grid."""
    calls = checks.EVALUATIONS+1
    out = []
    for fit in checks.allowance_fits():
        for chosen in selection['selected']:
            identity = chosen['segment']['segment_id']
            out.append(dict(identity=identity+'-'+checks.label(fit), input_key='selection',
                native_kind='tangent', segment_id=identity, source_task=chosen['task'],
                filename=chosen['filename'], source_path=chosen['source_path'],
                source_sha256=chosen['source_sha256'], compressed_bytes=chosen['compressed_bytes'],
                native_packets=chosen['native_packets'], fit=fit,
                limits=dict(native_calls=calls, packet_visits=calls*chosen['native_packets'],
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
    recovery, recovery_tests = checked(root, RECOVERY, sources=qualification_sources(root),
        environment=environment, required_tests=RECOVERY_TESTS, minimum_tests=len(RECOVERY_TESTS))
    selection = json.loads((root/SELECTION).read_bytes())
    rows = tasks(selection)
    policy = dict(checks.RECOVERY_POLICY, maximum_wall_s=WALL_S)
    staged = dict(recipe=encoded(dict(id=ID, fits=checks.allowance_fits(), evaluations=checks.EVALUATIONS,
                                      weighting=checks.WEIGHTING, independent_neu_m=[.3, .3, .7],
                                      clock='nominal_200Hz', gravity_mps2=9.81, disc_radius_m=6371000.,
                                      intervals=[row['segment']['segment_id'] for row in selection['selected']])),
                  qualification=qualification, qualification_tests=tests, recovery=recovery,
                  recovery_tests=recovery_tests, recovery_policy=encoded(policy))
    inputs = dict(plan=PLAN, selection=SELECTION, contexts=CONTEXTS)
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
    return dict(study=ID, intervals=len(selection['selected']), fits=len(rows),
                limits=manifest['limits'], allocation=manifest['allocation'])


def load_interval(task, context):
    """The selected interval's IMU records and GPS fixes, found from any study or stage folder."""
    from . import ilvis0_segments as segments
    from .studies.artifacts import safe_path

    root = recoverable.project_root(context.root)
    selection = json.loads(context.input_path('selection').read_bytes())
    chosen = [row for row in selection['selected'] if row['segment']['segment_id'] == task['segment_id']]
    contexts = json.loads(context.input_path('contexts').read_bytes())
    prior = [row for row in contexts['results'] if row['task_id'] == task['source_task']]
    if (len(chosen) != 1 or len(prior) != 1 or chosen[0]['task'] != task['source_task']
            or chosen[0]['source_sha256'] != task['source_sha256']
            or prior[0]['inspection']['source_sha256'] != task['source_sha256']):
        raise ValueError('sealed interval and source bindings required')
    source = safe_path(root, task['source_path'])
    if source.stat().st_size != task['compressed_bytes']:
        raise ValueError('original source byte count changed')
    values, times, gps, provenance = segments.extract_segment(source, prior[0], chosen[0]['segment'])
    if provenance['source_sha256'] != task['source_sha256'] or len(values) != task['native_packets']:
        raise ValueError('extracted interval differs from the selected one')
    return values, times, gps, provenance


def _evaluate(task, context):
    from . import ilvis0_exploratory as exploratory, ilvis0_shape as shape

    calls = checks.EVALUATIONS+1
    fit = task['fit']
    if (context.manifest['scope'] != SCOPE or fit not in checks.allowance_fits()
            or task['identity'] != task['segment_id']+'-'+checks.label(fit)
            or task['limits'] != dict(native_calls=calls, packet_visits=calls*task['native_packets'],
                                      bound_calls=0, bound_steps=0)):
        raise ValueError('unchanged declared study, fit and allowance required')
    values, times, gps, provenance = load_interval(task, context)
    directory = context.root/'shards'/f'{context.shard:03d}'/'kernels'
    kernel, value_build = exploratory.load_kernel(directory)
    tangent, tangent_build = shape.load_tangent(directory)
    frozen = context.manifest['sources']
    if (value_build['source_sha256'] != frozen['analysis/lll/ilvis0_native.c']
            or tangent_build['source_sha256'] != frozen['analysis/lll/ilvis0_tangent.cpp']):
        raise ValueError('compiled native source differs from freeze')
    context.save('provenance.json', dict(provenance, value_kernel=value_build, tangent_kernel=tangent_build))
    covariance = checks.receiver_covariance(times, gps)
    problem, point = checks.build_problem(values, times, gps, covariance, fit, kernel=kernel,
                                          tangent=tangent, reserve=context.charge)
    # A fit that ran and failed is a result and is kept. A time-limit or stop
    # request is not caught here, so the wrapper below seals it as interrupted.
    try:
        result = checks.run_fit(problem, point, fit['model'])
    except (ValueError, FloatingPointError) as error:
        result = dict(model=fit['model'], error=str(error), scientific_decision='abstain')
    result.update(case=fit['case'], offset_dph=fit['offset_dph'], label=checks.label(fit))
    context.save('fit.json', result)
    row = {key: result.get(key) for key in ('label', 'model', 'case', 'offset_dph',
                                            'residual_sum_squares', 'converged', 'evaluations', 'error')}
    return dict(row, passed=row['error'] is None, segment_id=task['segment_id'], observed_fit_starts=1,
                confidence_calibrated=False, scientific_decision='abstain')


evaluate = recoverable.guarded(_evaluate)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('select', 'request', 'prepare'))
    action = parser.parse_args().action
    print(json.dumps({'select': select, 'request': request, 'prepare': prepare}[action](Path.cwd()),
                     sort_keys=True))


if __name__ == '__main__':
    main()
