# SPDX-License-Identifier: AGPL-3.0-or-later
"""Can a fit return a known size, turning and rotation of the globe?

Each task is one search of one made GPS track. The track is made by the globe
at its saved settings of a real stretch, with chosen multipliers on its size,
its turning and the rotation the gyros are assumed to sense. The search is the
published fit with those three multipliers as further settings, repeated from
where it stopped for at most 15 rounds. Every case is searched from a low and
a high start of the three multipliers.

The multipliers are not settings of the fitting software, so the runs use a
copy of its kernel made by fixed text substitutions, with three more
derivative lanes. No real GPS track is fitted with the multipliers free.
"""
import argparse
import csv
import ctypes
import hashlib
import json
import math
from pathlib import Path
import subprocess

import numpy as np

from . import ilvis0_known_answer as known
from . import ilvis0_known_answer_finish as finish
from . import ilvis0_known_answer_search as search
from . import ilvis0_stretch_checks as checks
from .studies import recoverable

ID = 'ilvis0-measured-globe-known-answer-v1'
FOLDER = 'docs/ilvis0-measured-globe-known-answer/'
ADAPTER = 'analysis/lll/ilvis0_measured_globe.py'
TEST = 'analysis/tests/test_ilvis0_measured_globe.py'
PLAN = FOLDER+'PLAN.md'
CASES = FOLDER+'cases.json'
REQUEST = FOLDER+'qualification.json'
TEST_REPORT = FOLDER+'tests.xml'
SCOPE = ('published fit with the globe\'s size, turning and rotation free, on known-answer GPS tracks of nine '
         'selected NASA stretches; fitting-procedure check; development only')
MODEL = 'sphere_rotating'
NAMES = ('globe_size', 'globe_turning', 'globe_rotation')
# The limits of each multiplier, its three chosen levels and its two starts.
RANGES = dict(globe_size=(.5, 2.), globe_turning=(-1., 3.), globe_rotation=(-1., 3.))
LEVELS = dict(globe_size=(.85, 1., 1.15), globe_turning=(.7, 1., 1.3), globe_rotation=(.7, 1., 1.3))
STARTS = dict(low=dict(globe_size=.8, globe_turning=.5, globe_rotation=.5),
              high=dict(globe_size=1.2, globe_turning=1.5, globe_rotation=1.5))
STANDARD = dict(globe_size=1., globe_turning=1., globe_rotation=1.)
# The allowance of the saved fit that makes a track, and the allowances that track is fitted at.
TRACKS = {1.: (1.,), 3.: (3., 10.)}
CAP = 15
LANES = 30
RUNS_TO_MAKE = 2
WORKERS = 2
WALL_S = 28*24*3600
TASK_KEYS = finish.TASK_KEYS
# Each entry is (text in the fitting kernel, replacement, times the text must occur).
SUBSTITUTIONS = (
    ('std::array<double,27> d;', 'std::array<double,30> d;', 1),
    ('for(int i=0;i<27;i++)r.d[i]', 'for(int i=0;i<30;i++)r.d[i]', 9),
    ('for(int h=0;h<27;h++)jacobian[(3*j+i)*27+h]=value.d[h];',
     'for(int h=0;h<30;h++)jacobian[(3*j+i)*30+h]=value.d[h];', 1),
    ('static void metric(int model,',
     'static Dual SIZE(1.),TURNING(1.),ROTATION(1.);\n'
     'extern "C" void ilvis0_set_measured(const double *value,const double *seed) {\n'
     '    SIZE=Dual(value[0]);SIZE.d[27]=seed[0];TURNING=Dual(value[1]);TURNING.d[28]=seed[1];\n'
     '    ROTATION=Dual(value[2]);ROTATION.d[29]=seed[2];}\n'
     'static void metric(int model,', 1),
    ('*mn=6378137.*(1-6.69437999014e-3)/pow(d,1.5)+h;',
     '*mn=SIZE*(6378137.*(1-6.69437999014e-3)/pow(d,1.5)+h);', 1),
    ('*me=(6378137./sqrt(d)+h)*cos(phi);}', '*me=SIZE*(6378137./sqrt(d)+h)*cos(phi);}', 1),
    ('transport[0]=disc?0:cos(phi)*rate[1]; transport[1]=disc?0:-rate[0];',
     'transport[0]=disc?0:TURNING*cos(phi)*rate[1]; transport[1]=disc?0:-TURNING*rate[0];', 1),
    ('transport[2]=disc?-rate[1]:-sin(phi)*rate[1];', 'transport[2]=disc?-rate[1]:-TURNING*sin(phi)*rate[1];', 1),
    # Only the rotation the gyros are assumed to sense is scaled. Its effect on the motion stays standard.
    ('win[i]=earth[i]+transport[i]-removal*standard;',
     'win[i]=earth[i]+transport[i]-(removal-(ROTATION-1))*standard;', 1),
    # The starting ground speed comes from GPS in degrees per second, so in metres it scales with the size.
    ('v[i]=initial_v[i]+p[3+i];', 'v[i]=(i<2?SIZE:Dual(1.))*initial_v[i]+p[3+i];', 1))
TESTS = ('test_the_kernel_copy_differs_only_by_the_listed_substitutions',
         'test_the_kernel_copy_at_one_matches_the_fitting_kernel_and_its_new_derivatives_match_differences',
         'test_the_three_multipliers_are_further_settings_of_the_published_problem',
         'test_the_design_gives_every_stretch_every_level_once',
         'test_each_task_is_one_search_from_one_start',
         'test_a_track_is_the_saved_run_at_chosen_multipliers_plus_noise',
         'test_a_search_repeats_the_fit_from_its_start_and_keeps_the_fitted_multipliers',
         'test_a_fit_error_is_kept_and_a_stop_is_passed_on',
         'test_the_saved_cases_follow_the_plan',
         'test_saved_settings_reproduce_and_every_known_answer_is_inside_the_search_limits',
         'test_a_made_track_is_the_saved_run_plus_noise_and_must_reproduce_the_saved_cost',
         'test_the_stretch_is_loaded_from_a_recovery_stage_folder',
         'test_wider_allowances_change_only_the_gyro_offset',
         'test_every_native_sweep_is_reserved_before_it_runs',
         'test_replay_reproduces_published_costs',
         'test_a_frozen_worker_in_a_recovery_stage_folder_seals_recoverable_stops')


def measured_source(text):
    """The fitting kernel with three multipliers that carry their own derivative lanes."""
    for old, new, count in SUBSTITUTIONS:
        if text.count(old) != count:
            raise ValueError('kernel text for a declared substitution must occur the declared number of times')
        text = text.replace(old, new)
    return text


def load_measured(directory):
    """Compile the kernel copy. Returns the tangent function, the multiplier setter and build facts."""
    frozen = Path(__file__).with_name('ilvis0_tangent.cpp')
    text = measured_source(frozen.read_text())
    digest = hashlib.sha256(text.encode()).hexdigest()
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    source, binary = directory/f'tangent-measured-{digest}.cpp', directory/f'tangent-measured-{digest}.so'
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
    setter = library.ilvis0_set_measured
    setter.argtypes, setter.restype = [array, array], None
    return function, setter, dict(source_sha256=digest, lanes=LANES,
        fitting_kernel_sha256=hashlib.sha256(frozen.read_bytes()).hexdigest(),
        binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(), flags=flags,
        compiler=subprocess.check_output(['c++', '--version'], text=True).splitlines()[0])


def scaled(name, value):
    """A multiplier as the fit's coordinate between -1 and 1."""
    low, high = RANGES[name]
    return (value-(low+high)/2)/((high-low)/2)


class MeasuredBounds:
    """The published settings and limits, followed by the three multipliers."""

    def __init__(self, base):
        self.base = base
        self.active = tuple(base.active)+NAMES
        self.limits = dict(base.limits)
        self.fit_earth_removal = base.fit_earth_removal

    def decode(self, point):
        point = np.asarray(point, float)
        if point.shape != (len(self.active),) or not np.all(np.isfinite(point)) or np.any(abs(point) > 1):
            raise ValueError('invalid bound coordinates')
        count = len(self.base.active)
        values = self.base.decode(point[:count])
        for name, coordinate in zip(NAMES, point[count:]):
            low, high = RANGES[name]
            values[name] = float((low+high)/2+coordinate*(high-low)/2)
        return values


class MeasuredProblem:
    """The published stretch problem with the three multipliers as further settings."""

    def __init__(self, base, function, setter):
        if base.bounds.fit_earth_removal:
            raise ValueError('the multipliers are fitted without a separate rotation removal')
        self.base, self.function, self.setter = base, function, setter
        self.bounds = MeasuredBounds(base.bounds)
        self.gps = base.gps

    def whiten(self, values):
        return self.base.whiten(values)

    def unwhiten_stacked(self, values):
        return self.base.unwhiten_stacked(values)

    def whiten_columns(self, values):
        """The published error law on the published columns, then on each new column."""
        count = len(self.base.bounds.active)
        new = [self.base.whiten_stacked(np.ascontiguousarray(values[:, index]))
               for index in range(count, values.shape[1])]
        return np.column_stack([self.base.whiten_columns(np.ascontiguousarray(values[:, :count])), *new])

    def point(self, settings, multipliers):
        return np.concatenate([np.asarray(settings, float), [scaled(name, multipliers[name]) for name in NAMES]])

    def prediction_tangent(self, point, model):
        from .ilvis0_shape import PARAMETERS

        point = np.asarray(point, float)
        values = self.bounds.decode(point)
        base = self.base
        names = base.bounds.active
        coordinates = dict(zip(names, point))
        expanded = np.array([coordinates.get(name, 0.) for name in PARAMETERS])
        limits = np.array([base.bounds.limits.get(name, 0.) for name in PARAMETERS])
        start = np.array([base.initial['latitude_rad'], base.initial['longitude_rad'], base.initial['height_m']])
        # Every sweep is reserved before it runs, as in the published problem.
        base.reserve(native_calls=1, packet_visits=len(base.dt))
        self.setter(np.array([values[name] for name in NAMES]),
                    np.array([(RANGES[name][1]-RANGES[name][0])/2 for name in NAMES]))
        out, boundaries = np.empty_like(base.gps), ctypes.c_int()
        jacobian = np.empty((out.size, LANES))
        code = self.function(len(base.dt), np.ascontiguousarray(base.theta), np.ascontiguousarray(base.dv),
            np.ascontiguousarray(base.dt), len(base.gps_times), np.ascontiguousarray(base.gps_times), start,
            np.ascontiguousarray(base.initial['velocity_ned_mps']),
            np.ascontiguousarray(base.initial['attitude_body_to_ned']), limits, expanded,
            base.kernel_model(model), 0, base.gravity, base.radius or 6371000., out, jacobian,
            ctypes.byref(boundaries))
        if code or not np.all(np.isfinite(out)) or not np.all(np.isfinite(jacobian)):
            raise ValueError('tangent prediction outside supported native domain')
        columns = [PARAMETERS.index(name) for name in names]+list(range(LANES-len(NAMES), LANES))
        return out, jacobian[:, columns], boundaries.value

    def residual_tangent(self, point, model):
        out, jacobian, boundaries = self.prediction_tangent(point, model)
        return self.whiten(out-self.gps), self.whiten_columns(jacobian), boundaries


def build_measured(values, times, gps, allowance, start, *, kernel, function, setter, reserve):
    """The published problem and start for the globe at one allowance, with the multipliers at a start."""
    base, point = checks.build_problem(values, times, gps, checks.receiver_covariance(times, gps),
                                       search.own_fit(MODEL, allowance), kernel=kernel, tangent=None,
                                       reserve=reserve)
    problem = MeasuredProblem(base, function, setter)
    return problem, problem.point(point, start)


def design(index):
    """The three sets of chosen values of the stretch at one place in date order.

    The nine sets form a Latin square: each pair of levels of two multipliers
    occurs once, and the middle set is the standard globe. A stretch gets one
    set from each row, so it sees every level of every multiplier once.
    """
    out = []
    for row in range(3):
        column = (index+row) % 3
        level = dict(globe_rotation=row, globe_turning=column, globe_size=(row+column+2) % 3)
        out.append(dict(name=f'r{row}t{column}', levels=level,
                        chosen={name: LEVELS[name][level[name]] for name in NAMES}))
    return out


def select(root):
    """Fix the nine stretches, the globe's saved settings and the chosen values. No model is evaluated."""
    from .studies.artifacts import atomic, encoded

    root = Path(root).resolve()
    source = json.loads((root/finish.CASES).read_bytes())
    csv.field_size_limit(10**9)
    with (root/finish.FIT_ANALYTICS).open(newline='') as stream:
        records = [row for row in csv.DictReader(stream) if row['model'] == MODEL]
    with (root/checks.ANALYTICS).open(newline='') as stream:
        table = {row['segment_id']: row for row in csv.DictReader(stream)}
    found = []
    for case in source[finish.EARLIER]['cases']:
        three = dict(case['origins'][MODEL], source=source[finish.EARLIER]['source'])
        one = finish.published_settings(records, table, case['segment_id'], MODEL, three['active_parameters'])
        found.append((case, one, three))
    for case in source[finish.NEW]['cases']:
        found.append((case, case['settings']['1']['origins'][MODEL], case['settings']['3']['origins'][MODEL]))
    found.sort(key=lambda item: (item[0]['date'], item[0]['segment_id']))
    cases = [dict(segment_id=case['segment_id'], date=case['date'], mean_latitude_deg=case['mean_latitude_deg'],
                  place=index, sets=design(index), settings={'1': one, '3': three},
                  **{key: case[key] for key in TASK_KEYS}) for index, (case, one, three) in enumerate(found)]
    raw = encoded(dict(source=finish.ID, published_fits=finish.FIT_ANALYTICS, model=MODEL, names=list(NAMES),
                       ranges=RANGES, levels=LEVELS, starts=STARTS, cases=cases))
    target = root/CASES
    if target.is_file():
        if target.read_bytes() != raw:
            raise ValueError('saved cases changed')
    else:
        atomic(target, raw)
    return dict(stretches=[(case['date'], [chosen['name'] for chosen in case['sets']]) for case in cases],
                searches=len(tasks(json.loads(raw))))


def calls():
    """Two runs to make the track, then the published allowance for every round."""
    return RUNS_TO_MAKE+CAP*(checks.EVALUATIONS+1)


def tasks(cases):
    """One task for each made track, each allowance it is fitted at and each start.

    Workers take tasks in turn, so the two starts of a case run on different workers.
    """
    out = []
    for case in cases['cases']:
        for chosen in case['sets']:
            for made, fitted in TRACKS.items():
                for allowance in fitted:
                    for start in STARTS:
                        out.append(dict(
                            identity=f"{case['segment_id']}-{chosen['name']}-{made:g}to{allowance:g}dph-{start}",
                            input_key='cases', native_kind='tangent', segment_id=case['segment_id'],
                            set=chosen['name'], origin_dph=made, offset_dph=allowance, start=start,
                            **{key: case[key] for key in TASK_KEYS},
                            limits=dict(native_calls=calls(), packet_visits=calls()*case['native_packets'],
                                        bound_calls=0, bound_steps=0)))
    return out


def noise(problem, segment_id, origin_dph, name, cost):
    """A seeded draw for each stretch, origin allowance and set, shared by the searches of that track."""
    seed = int(hashlib.sha256(f'{ID}:{segment_id}:{origin_dph:g}:{name}'.encode()).hexdigest()[:16], 16)
    unit = np.random.default_rng(seed).standard_normal(problem.gps.size)
    return problem.unwhiten_stacked(unit*math.sqrt(cost/problem.gps.size)).reshape(problem.gps.shape)


def made_track(values, times, gps, case, origin_dph, chosen, *, kernel, function, setter, reserve):
    """Positions the globe computes at its saved settings and chosen multipliers, plus noise. Two charged runs."""
    saved = case['settings'][f'{origin_dph:g}']
    problem, _ = build_measured(values, times, gps, origin_dph, STANDARD, kernel=kernel, function=function,
                                setter=setter, reserve=reserve)
    if list(problem.base.bounds.active) != saved['active_parameters']:
        raise ValueError('saved settings do not match the globe')
    settings = np.array(saved['normalized_parameters'], float)
    standard, _, _ = problem.prediction_tangent(problem.point(settings, STANDARD), MODEL)
    residual = problem.whiten(standard-gps)
    cost = float(residual@residual)
    if not math.isclose(cost, saved['residual_sum_squares'], rel_tol=known.REPRODUCED):
        raise ValueError('saved settings do not reproduce the saved cost on the real track')
    clean, _, _ = problem.prediction_tangent(problem.point(settings, chosen['chosen']), MODEL)
    track = clean+noise(problem, case['segment_id'], origin_dph, chosen['name'], saved['residual_sum_squares'])
    track[:, 1] = (track[:, 1]+math.pi) % (2*math.pi)-math.pi
    return track, clean, dict(set=chosen['name'], chosen=chosen['chosen'], origin_dph=origin_dph,
        reproduced_saved_cost=cost, saved_cost=saved['residual_sum_squares'],
        noise_cost_requested=saved['residual_sum_squares'],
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
    staged = dict(recipe=encoded(dict(id=ID, model=MODEL, names=list(NAMES), ranges=RANGES, levels=LEVELS,
                                      starts=STARTS, round_limit=CAP, lanes=LANES,
                                      tracks={f'{made:g}': list(fitted) for made, fitted in TRACKS.items()},
                                      substitutions=[list(entry) for entry in SUBSTITUTIONS],
                                      evaluations_per_round=checks.EVALUATIONS, weighting=checks.WEIGHTING,
                                      independent_neu_m=[.3, .3, .7], clock='nominal_200Hz', gravity_mps2=9.81,
                                      noise='fit error law scaled to the globe\'s saved cost',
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


ROUND_KEYS = search.ROUND_KEYS


def _evaluate(task, context):
    from . import ilvis0_exploratory as exploratory

    made_at, allowance, start = task.get('origin_dph'), task.get('offset_dph'), task.get('start')
    if (context.manifest['scope'] != SCOPE or allowance not in TRACKS.get(made_at, ()) or start not in STARTS
            or task['identity'] != f"{task['segment_id']}-{task['set']}-{made_at:g}to{allowance:g}dph-{start}"
            or task['limits'] != dict(native_calls=calls(), packet_visits=calls()*task['native_packets'],
                                      bound_calls=0, bound_steps=0)):
        raise ValueError('unchanged declared study, track, allowance and start required')
    cases = json.loads(context.input_path('cases').read_bytes())
    case = next(row for row in cases['cases'] if row['segment_id'] == task['segment_id'])
    chosen = next(row for row in case['sets'] if row['name'] == task['set'])
    values, times, gps, provenance = known.load_stretch(task, context)
    directory = context.root/'shards'/f'{context.shard:03d}'/'kernels'
    kernel, value_build = exploratory.load_kernel(directory)
    function, setter, build = load_measured(directory)
    frozen = context.manifest['sources']
    if (value_build['source_sha256'] != frozen['analysis/lll/ilvis0_native.c']
            or build['fitting_kernel_sha256'] != frozen['analysis/lll/ilvis0_tangent.cpp']):
        raise ValueError('compiled native source differs from freeze')
    context.save('provenance.json', dict(provenance, value_kernel=value_build, measured_tangent_kernel=build))
    track, clean, made = made_track(values, times, gps, case, made_at, chosen, kernel=kernel, function=function,
                                    setter=setter, reserve=context.charge)
    # The search has the made track and the recorded IMU data only. It is never given the chosen values.
    problem, point = build_measured(values, times, track, allowance, STARTS[start], kernel=kernel,
                                    function=function, setter=setter, reserve=context.charge)
    left = problem.whiten(clean-track)
    made['known_settings_cost'] = float(left@left)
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
    summary = dict(made, model=MODEL, offset_dph=allowance, start=start, start_values=STARTS[start],
                   rounds=history, rounds_allowed=CAP, stopped=stopped, error=error, fitted=fitted,
                   scientific_decision='abstain',
                   residual_sum_squares=history[-1]['residual_sum_squares'] if history else None,
                   converged=bool(history and history[-1]['converged']),
                   evaluations=sum(row['evaluations'] for row in history),
                   parameters=result['parameters'] if history else None,
                   normalized_parameters=result['normalized_parameters'] if history else None,
                   active_parameters=list(problem.bounds.active))
    context.save('search.json', summary)
    row = {key: summary[key] for key in ('set', 'origin_dph', 'offset_dph', 'start', 'residual_sum_squares',
                                         'known_settings_cost', 'converged', 'evaluations', 'stopped', 'error')}
    return dict(row, rounds_run=len(history), passed=error is None, segment_id=task['segment_id'],
                chosen=chosen['chosen'], fitted=fitted, observed_fit_starts=0, made_track_fit_starts=len(history),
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
