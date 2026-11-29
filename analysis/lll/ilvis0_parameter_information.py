# SPDX-License-Identifier: AGPL-3.0-or-later
"""What one steady stretch can measure: sensitivities at the globe's saved fit. No fits are run.

One task is one stretch. Five model runs give the sensitivity of the computed
GPS track to every adjustable setting and to three physical multipliers:
the background rotation, the globe's turning and the globe's size. The last
two are not settings of the fitting software, so the runs use a copy of its
kernel made by fixed text substitutions.
"""
import argparse
import ctypes
import hashlib
import json
import math
from pathlib import Path
import subprocess

import numpy as np

from . import ilvis0_known_answer as known
from . import ilvis0_stretch_checks as checks
from .studies import recoverable

ID = 'ilvis0-parameter-information-v1'
FOLDER = 'docs/ilvis0-parameter-information/'
ADAPTER = 'analysis/lll/ilvis0_parameter_information.py'
TEST = 'analysis/tests/test_ilvis0_parameter_information.py'
PLAN = FOLDER+'PLAN.md'
CASES = FOLDER+'cases.json'
REQUEST = FOLDER+'qualification.json'
TEST_REPORT = FOLDER+'tests.xml'
SOURCE = checks.STUDIES['gyro-allowance']
SCOPE = 'sensitivities at the saved globe fit of 27 selected NASA stretches; no fits; development only'
MODEL = 'sphere_rotating'
SAVED_FIT = dict(model=MODEL, case='unsubtracted', offset_dph=3.)
PROBED_FIT = dict(model=MODEL, case='profiled_removal', offset_dph=3.)
STEPS = dict(turning=1e-3, size=1e-4)
RUNS = 5
REPRODUCED = 1e-6
WALL_S = 4*3600
# Each pair is (text in the fitting kernel, replacement). Every text must occur exactly once.
SUBSTITUTIONS = (
    ('static void metric(int model,',
     'static double TURNING=1.,SIZE=1.;\n'
     'extern "C" void ilvis0_set_scales(double turning,double size) {TURNING=turning; SIZE=size;}\n'
     'static void metric(int model,'),
    ('*mn=6378137.*(1-6.69437999014e-3)/pow(d,1.5)+h;',
     '*mn=SIZE*(6378137.*(1-6.69437999014e-3)/pow(d,1.5)+h);'),
    ('*me=(6378137./sqrt(d)+h)*cos(phi);}', '*me=SIZE*(6378137./sqrt(d)+h)*cos(phi);}'),
    ('transport[0]=disc?0:cos(phi)*rate[1]; transport[1]=disc?0:-rate[0];',
     'transport[0]=disc?0:TURNING*cos(phi)*rate[1]; transport[1]=disc?0:-TURNING*rate[0];'),
    ('transport[2]=disc?-rate[1]:-sin(phi)*rate[1];', 'transport[2]=disc?-rate[1]:-TURNING*sin(phi)*rate[1];'))
TESTS = ('test_the_kernel_copy_differs_only_by_the_listed_substitutions',
         'test_the_kernel_copy_at_one_matches_the_fitting_kernel_and_responds_to_each_multiplier',
         'test_each_task_is_five_runs_at_one_saved_fit',
         'test_sensitivities_are_central_differences_and_the_saved_cost_must_be_reproduced',
         'test_a_stop_is_passed_on_and_changed_limits_are_refused',
         'test_wider_allowances_change_only_the_gyro_offset',
         'test_every_native_sweep_is_reserved_before_it_runs',
         'test_replay_reproduces_published_costs',
         'test_the_stretch_is_loaded_from_a_recovery_stage_folder',
         'test_a_frozen_worker_in_a_recovery_stage_folder_seals_recoverable_stops')


def scaled_source(text):
    """The fitting kernel with multipliers on the globe's turning and metres per degree."""
    for old, new in SUBSTITUTIONS:
        if text.count(old) != 1:
            raise ValueError('kernel text for a declared substitution must occur exactly once')
        text = text.replace(old, new)
    return text


def load_scaled(directory):
    """Compile the kernel copy. Returns the tangent function, the multiplier setter and build facts."""
    frozen = Path(__file__).with_name('ilvis0_tangent.cpp')
    text = scaled_source(frozen.read_text())
    digest = hashlib.sha256(text.encode()).hexdigest()
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    source, binary = directory/f'tangent-scaled-{digest}.cpp', directory/f'tangent-scaled-{digest}.so'
    flags = ['-O2', '-std=c++17', '-fPIC', '-shared']
    if not binary.exists():
        source.write_text(text)
        temporary = binary.with_suffix('.partial.so')
        subprocess.run(['c++', *flags, str(source), '-o', str(temporary)], check=True, capture_output=True)
        temporary.replace(binary)
    library = ctypes.CDLL(str(binary))
    function = library.ilvis0_tangent
    array = np.ctypeslib.ndpointer(dtype=np.float64, flags='C_CONTIGUOUS')
    function.argtypes = [ctypes.c_size_t, array, array, array, ctypes.c_size_t,
        array, array, array, array, array, array, ctypes.c_int, ctypes.c_int,
        ctypes.c_double, ctypes.c_double, array, array, ctypes.POINTER(ctypes.c_int)]
    function.restype = ctypes.c_int
    setter = library.ilvis0_set_scales
    setter.argtypes, setter.restype = [ctypes.c_double, ctypes.c_double], None
    return function, setter, dict(source_sha256=digest,
        fitting_kernel_sha256=hashlib.sha256(frozen.read_bytes()).hexdigest(),
        binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(), flags=flags,
        compiler=subprocess.check_output(['c++', '--version'], text=True).splitlines()[0])


def select(root):
    """Fix the 27 stretches and the globe's saved settings at each. No model is evaluated."""
    from .ilvis0_stretch_checks_report import sealed
    from .studies.artifacts import atomic, encoded

    root = Path(root).resolve()
    tasks, _, fits, _, runs, _ = sealed(root, SOURCE['id'])
    cases = []
    for task in sorted(tasks, key=lambda row: row['segment_id']):
        saved = fits.get(task['segment_id'], {}).get(checks.label(SAVED_FIT))
        if saved is None or saved.get('error') is not None:
            raise ValueError('the globe\'s saved fit of every stretch is required')
        cases.append(dict({key: task[key] for key in (
            'segment_id', 'date', 'source_task', 'filename', 'source_path', 'source_sha256', 'compressed_bytes',
            'native_packets')}, saved={key: saved[key] for key in (
                'normalized_parameters', 'active_parameters', 'residual_sum_squares', 'converged')}))
    value = dict(source=SOURCE['id'], runs=[{key: run[key] for key in (
        'study', 'manifest_sha256', 'summary_sha256')} for run in runs], saved_fit=SAVED_FIT, cases=cases)
    raw = encoded(value)
    target = root/CASES
    if target.is_file():
        if target.read_bytes() != raw:
            raise ValueError('saved cases changed')
    else:
        atomic(target, raw)
    return dict(stretches=len(cases), packets=sum(case['native_packets'] for case in cases))


def tasks(cases):
    return [dict(identity=case['segment_id'], input_key='cases', native_kind='tangent',
                 segment_id=case['segment_id'], source_task=case['source_task'], filename=case['filename'],
                 source_path=case['source_path'], source_sha256=case['source_sha256'],
                 compressed_bytes=case['compressed_bytes'], native_packets=case['native_packets'],
                 limits=dict(native_calls=RUNS, packet_visits=RUNS*case['native_packets'],
                             bound_calls=0, bound_steps=0)) for case in cases['cases']]


def code_sources(root):
    from .studies.dependencies import source_closure

    return source_closure(root, (ADAPTER, TEST, checks.TEST, known.TEST,
                                 'analysis/tests/test_recoverable_stops.py',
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
        raise ValueError('the existing allowance must be retained')
    environment = runtime_environment()
    code = code_sources(root)
    qualification, tests = checked(root, REQUEST, sources=code, environment=environment,
                                   required_tests=TESTS, minimum_tests=len(TESTS))
    recovery, recovery_tests = checked(root, checks.RECOVERY, sources=qualification_sources(root),
        environment=environment, required_tests=RECOVERY_TESTS, minimum_tests=len(RECOVERY_TESTS))
    cases = json.loads((root/CASES).read_bytes())
    rows = tasks(cases)
    policy = dict(checks.RECOVERY_POLICY, maximum_wall_s=WALL_S)
    staged = dict(recipe=encoded(dict(id=ID, saved_fit=SAVED_FIT, probed_fit=PROBED_FIT, steps=STEPS,
                                      runs_per_stretch=RUNS, weighting=checks.WEIGHTING,
                                      substitutions=[list(pair) for pair in SUBSTITUTIONS],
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
        inputs=inputs, tasks=rows, workers=1, threads=1, maximum_wall_s=WALL_S)
    manifest = Definition.from_dict(definition, root).prepare(root)
    return dict(study=ID, stretches=len(rows), limits=manifest['limits'], allocation=manifest['allocation'])


def sensitivities(problem, setter, saved):
    """Whitened sensitivity columns at the saved settings: every active setting, then turning and size."""
    names = list(problem.bounds.active)
    known_point = dict(zip(saved['active_parameters'], saved['normalized_parameters']))
    if set(names) != set(known_point) | {'earth_removal'}:
        raise ValueError('saved settings do not match the probed candidate')
    # Rotation removal of zero leaves the saved prediction unchanged and adds its sensitivity column.
    point = np.array([-1. if name == 'earth_removal' else known_point[name] for name in names])
    setter(1., 1.)
    try:
        residual, jacobian, _ = problem.residual_tangent(point, MODEL)
        cost = float(residual@residual)
        if not math.isclose(cost, saved['residual_sum_squares'], rel_tol=REPRODUCED):
            raise ValueError('saved settings do not reproduce the saved cost')
        columns, curvature = [], {}
        for name, step in STEPS.items():
            sides = []
            for sign in (1., -1.):
                setter(*(1.+sign*step if name == key else 1. for key in STEPS))
                sides.append(problem.prediction_tangent(point, MODEL)[0])
            column = problem.whiten(sides[0]-sides[1])/(2*step)
            # A second difference much smaller than the first shows the step is in the linear range.
            bend = problem.whiten(sides[0]-problem.gps)+problem.whiten(sides[1]-problem.gps)-2*residual
            curvature[name] = float(np.linalg.norm(bend)/max(np.linalg.norm(column)*step, 1e-300))
            columns.append(column)
    finally:
        setter(1., 1.)
    matrix = np.column_stack([jacobian, *columns])
    norms = np.linalg.norm(matrix, axis=0)
    if not np.all(norms > 0):
        raise ValueError('a setting has no effect on the track')
    triangle = np.linalg.qr(matrix/norms, mode='r')
    return dict(columns=names+list(STEPS), column_norms=norms.tolist(), triangle=triangle.tolist(),
                reproduced_saved_cost=cost, residuals=int(residual.size), second_difference_share=curvature,
                parameter_limits={name: float(problem.bounds.limits[name]) for name in names
                                  if name in problem.bounds.limits})


def _evaluate(task, context):
    from . import ilvis0_exploratory as exploratory

    if (context.manifest['scope'] != SCOPE or task['identity'] != task['segment_id']
            or task['limits'] != dict(native_calls=RUNS, packet_visits=RUNS*task['native_packets'],
                                      bound_calls=0, bound_steps=0)):
        raise ValueError('unchanged declared study and limits required')
    cases = json.loads(context.input_path('cases').read_bytes())
    case = next(row for row in cases['cases'] if row['segment_id'] == task['segment_id'])
    values, times, gps, provenance = known.load_stretch(task, context)
    directory = context.root/'shards'/f'{context.shard:03d}'/'kernels'
    kernel, value_build = exploratory.load_kernel(directory)
    function, setter, build = load_scaled(directory)
    frozen = context.manifest['sources']
    if (value_build['source_sha256'] != frozen['analysis/lll/ilvis0_native.c']
            or build['fitting_kernel_sha256'] != frozen['analysis/lll/ilvis0_tangent.cpp']):
        raise ValueError('compiled native source differs from freeze')
    context.save('provenance.json', dict(provenance, value_kernel=value_build, scaled_tangent_kernel=build))
    problem, _ = checks.build_problem(values, times, gps, checks.receiver_covariance(times, gps), PROBED_FIT,
                                      kernel=kernel, tangent=function, reserve=context.charge)
    result = sensitivities(problem, setter, case['saved'])
    result.update(segment_id=task['segment_id'], saved_fit=SAVED_FIT, steps=STEPS,
                  saved_cost=case['saved']['residual_sum_squares'], saved_converged=case['saved']['converged'])
    context.save('sensitivities.json', result)
    return dict(passed=True, segment_id=task['segment_id'], residuals=result['residuals'],
                reproduced_saved_cost=result['reproduced_saved_cost'], observed_fit_starts=0,
                confidence_calibrated=False, scientific_decision='abstain')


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
