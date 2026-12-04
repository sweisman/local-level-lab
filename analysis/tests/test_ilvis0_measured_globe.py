# SPDX-License-Identifier: AGPL-3.0-or-later
import itertools
import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from lll import ilvis0_control_shards as runner, ilvis0_known_answer as known
from lll import ilvis0_measured_globe as measured, ilvis0_shape as shape
from lll import ilvis0_stretch_checks as checks
from lll.ilvis0_exploratory import load_kernel

ROOT = Path(__file__).resolve().parents[2]
KERNEL = ROOT/'analysis/lll/ilvis0_tangent.cpp'
SIZE, TURNING, ROTATION = measured.NAMES


def test_the_kernel_copy_differs_only_by_the_listed_substitutions():
    original = KERNEL.read_text()
    copy = measured.measured_source(original)
    restored = copy
    for old, new, count in measured.SUBSTITUTIONS:
        assert copy.count(new) == count
        restored = restored.replace(new, old)
    assert restored == original and copy != original
    before, after = original.splitlines(), copy.splitlines()
    assert len(after) == len(before)+4
    assert sum(line not in before for line in after) == 9+1+1+4+2+2+1+1
    with pytest.raises(ValueError, match='declared number of times'):
        measured.measured_source(original.replace('transport[2]=disc?', 'transport[2]=flat?'))
    with pytest.raises(ValueError, match='declared number of times'):
        measured.measured_source(copy)


def _level_flight():
    """Twenty seconds of straight level flight: constant specific force, no rotation, one fix a second."""
    packets = 4100
    values = np.zeros((packets, 15))
    values[:, 14] = -9.81*.005
    times = np.arange(.25, 20.5, 1.)
    gps = np.column_stack((math.radians(-60.)+230.*times/6371000., np.full_like(times, math.radians(20.)),
                           np.full_like(times, 10000.)))
    return values, times, gps


def _columns_match_differences(problem, centre, columns, tolerance=2e-5):
    """Each new derivative column against central differences of runs, both in units of the GPS error.

    Differences at two step sizes are combined, so that the curvature of a setting cancels.
    """
    scaled = problem.whiten_columns(columns)
    assert scaled.shape == columns.shape and np.array_equal(
        scaled[:, :-3], problem.base.whiten_columns(np.ascontiguousarray(columns[:, :-3])))
    worst = []
    for index in range(-3, 0):
        estimates = []
        for size in (2e-2, 1e-2):
            step = np.zeros(len(centre))
            step[index] = size
            sides = [problem.prediction_tangent(centre+sign*step, measured.MODEL)[0] for sign in (1., -1.)]
            estimates.append(problem.whiten(sides[0]-sides[1])/(2*size))
        difference = (4*estimates[1]-estimates[0])/3
        assert np.linalg.norm(difference) > .5
        worst.append(float(np.linalg.norm(scaled[:, index]-difference)/np.linalg.norm(difference)))
    assert max(worst) <= tolerance, worst
    return worst


def test_the_kernel_copy_at_one_matches_the_fitting_kernel_and_its_new_derivatives_match_differences(tmp_path):
    values, times, gps = _level_flight()
    kernel, _ = load_kernel(tmp_path)
    fitting, _ = shape.load_tangent(tmp_path)
    copy, setter, build = measured.load_measured(tmp_path)
    assert build['fitting_kernel_sha256'] != build['source_sha256'] and build['lanes'] == 30
    charged = []
    published, start = checks.build_problem(values, times, gps, checks.receiver_covariance(times, gps),
        dict(model=measured.MODEL, case='unsubtracted', offset_dph=3.), kernel=kernel, tangent=fitting,
        reserve=lambda **work: None)
    problem, point = measured.build_measured(values, times, gps, 3., measured.STANDARD, kernel=kernel,
        function=copy, setter=setter, reserve=lambda **work: charged.append(work))
    assert problem.bounds.active == tuple(published.bounds.active)+measured.NAMES
    assert np.array_equal(point[:-3], start) and len(point) == len(start)+3
    track, jacobian, _ = published.prediction_tangent(start, measured.MODEL)
    same, wider, _ = problem.prediction_tangent(point, measured.MODEL)
    assert np.array_equal(same, track) and np.array_equal(wider[:, :-3], jacobian)
    assert charged == [dict(native_calls=1, packet_visits=len(values))]
    # Away from the standard globe each new derivative column must match a difference of two runs.
    chosen = {SIZE: .85, TURNING: 1.3, ROTATION: .7}
    centre = problem.point(start, chosen)
    moved, columns, _ = problem.prediction_tangent(centre, measured.MODEL)
    assert not np.allclose(moved, track, rtol=0, atol=1e-12)
    _columns_match_differences(problem, centre, columns)
    # A larger globe at the same angular speed covers the same degrees, and each multiplier acts alone.
    for name in measured.NAMES:
        one = problem.prediction_tangent(problem.point(start, dict(measured.STANDARD, **{name: 1.1})),
                                         measured.MODEL)[0]
        assert not np.allclose(one, track, rtol=0, atol=1e-13)
    assert np.array_equal(problem.prediction_tangent(point, measured.MODEL)[0], track)


def _base(removal=False):
    bounds = SimpleNamespace(active=('attitude_x', 'time_offset'), limits=dict(attitude_x=.1, time_offset=.15),
                             fit_earth_removal=removal,
                             decode=lambda point: dict(attitude_x=.1*point[0], time_offset=.15*point[1]))
    return SimpleNamespace(bounds=bounds, gps=np.zeros((2, 3)))


def test_the_three_multipliers_are_further_settings_of_the_published_problem():
    problem = measured.MeasuredProblem(_base(), None, None)
    assert problem.bounds.active == ('attitude_x', 'time_offset')+measured.NAMES
    point = problem.point([.5, -1.], {SIZE: 2., TURNING: -1., ROTATION: 1.})
    assert point.tolist() == [.5, -1., 1., -1., 0.]
    assert problem.bounds.decode(point) == {'attitude_x': .05, 'time_offset': -.15, SIZE: 2., TURNING: -1.,
                                            ROTATION: 1.}
    assert problem.bounds.decode(problem.point([0., 0.], measured.STANDARD))[SIZE] == pytest.approx(1.)
    for wrong in ([0., 0., 0., 0.], [0., 0., 0., 0., 1.01], [0., 0., 0., 0., float('nan')]):
        with pytest.raises(ValueError, match='invalid bound'):
            problem.bounds.decode(wrong)
    with pytest.raises(ValueError, match='without a separate rotation removal'):
        measured.MeasuredProblem(_base(removal=True), None, None)
    # Every chosen level and both starts lie inside the limits, and no start equals a chosen level.
    for name in measured.NAMES:
        low, high = measured.RANGES[name]
        values = list(measured.LEVELS[name])+[start[name] for start in measured.STARTS.values()]
        assert all(low < value < high for value in values) and len(set(values)) == 5
        assert measured.LEVELS[name][1] == 1. and abs(measured.scaled(name, low)) == 1.


def test_the_design_gives_every_stretch_every_level_once():
    used = []
    for place in range(9):
        sets = measured.design(place)
        assert len(sets) == 3
        for name in measured.NAMES:
            assert sorted(chosen['chosen'][name] for chosen in sets) == sorted(measured.LEVELS[name])
        used += [chosen['name'] for chosen in sets]
    assert sorted(set(used)) == [f'r{row}t{column}' for row in range(3) for column in range(3)]
    assert all(used.count(name) == 3 for name in set(used))
    every = {chosen['name']: chosen['chosen'] for place in range(3) for chosen in measured.design(place)}
    assert len(every) == 9 and every['r1t1'] == measured.STANDARD
    # A Latin square: every pair of levels of two multipliers occurs once.
    for first, second in itertools.combinations(measured.NAMES, 2):
        assert len({(chosen[first], chosen[second]) for chosen in every.values()}) == 9


def _stretch(name, place, packets):
    saved = dict(active_parameters=['attitude_x', 'time_offset'], normalized_parameters=[.25, -.5],
                 residual_sum_squares=12.)
    return dict(segment_id=name, date='2010-04-14', place=place, sets=measured.design(place),
                settings={'1': dict(saved), '3': dict(saved, residual_sum_squares=3.)}, source_task='task-'+name,
                filename=name+'.013', source_path=f'data/ilvis0-ready/task-{name}/decoded/{name}.013.gz',
                source_sha256='s'*64, compressed_bytes=5, native_packets=packets)


def _cases():
    return dict(cases=[_stretch('a', 0, 10), _stretch('b', 1, 7)])


def test_each_task_is_one_search_from_one_start():
    rows = measured.tasks(_cases())
    assert len(rows) == 2*3*3*2 and len({row['identity'] for row in rows}) == len(rows)
    assert all(runner.IDENTITY.fullmatch(row['identity']) for row in rows)
    first, second = rows[:2]
    assert first['identity'] == 'a-r0t0-1to1dph-low' and second['identity'] == 'a-r0t0-1to1dph-high'
    assert {(row['origin_dph'], row['offset_dph']) for row in rows} == {(1., 1.), (3., 3.), (3., 10.)}
    # Workers take tasks in turn, so the two starts of a case never share a worker.
    assert all(low['start'] == 'low' and high['start'] == 'high' and low['identity'][:-3] == high['identity'][:-4]
               for low, high in zip(rows[::2], rows[1::2]))
    assert first['limits'] == dict(native_calls=2+15*201, packet_visits=(2+15*201)*10, bound_calls=0,
                                   bound_steps=0)
    assert rows[-1]['limits']['packet_visits'] == 3017*7
    assert runner.IDENTITY.fullmatch('0'*24+'-r2t2-3to10dph-high')


class _Made:
    """A stand-in whose error law is the identity and whose run returns the sum of its coordinates everywhere."""

    def __init__(self, gps, seen):
        self.gps, self.seen = gps, seen
        self.base = SimpleNamespace(bounds=SimpleNamespace(active=('attitude_x', 'time_offset')))

    def point(self, settings, multipliers):
        return np.concatenate([settings, [multipliers[name] for name in measured.NAMES]])

    def prediction_tangent(self, point, model):
        self.seen.append(np.array(point))
        return np.full(self.gps.shape, float(np.sum(point))), None, None

    def whiten(self, difference):
        return np.asarray(difference).ravel()

    def unwhiten_stacked(self, vector):
        return np.asarray(vector)


def test_a_track_is_the_saved_run_at_chosen_multipliers_plus_noise(monkeypatch):
    gps, seen, built = np.zeros((4, 3)), [], []

    def build(values, times, track, allowance, start, **extra):
        built.append((allowance, start, extra))
        return _Made(track, seen), None
    monkeypatch.setattr(measured, 'build_measured', build)
    case = _stretch('a', 0, 10)
    # The saved run at the standard globe returns 0.25-0.5+3 everywhere, so its cost on a zero track is 12*2.75**2.
    for saved in case['settings'].values():
        saved['residual_sum_squares'] = 12*2.75**2

    def make(made=1., chosen=0):
        return measured.made_track('values', 'times', gps, case, made, case['sets'][chosen], kernel='k',
                                   function='f', setter='s', reserve='r')
    track, clean, made = make()
    assert built[0] == (1., measured.STANDARD, dict(kernel='k', function='f', setter='s', reserve='r'))
    assert seen[0].tolist() == [.25, -.5, 1., 1., 1.] and seen[1].tolist() == [.25, -.5, 1.15, .7, .7]
    assert np.allclose(clean, .25-.5+1.15+.7+.7) and made['set'] == 'r0t0' and made['origin_dph'] == 1.
    assert made['chosen'] == {SIZE: 1.15, TURNING: .7, ROTATION: .7}
    assert made['reproduced_saved_cost'] == pytest.approx(12*2.75**2) and len(made['made_track_sha256']) == 64
    assert not np.allclose(track, clean) and np.array_equal(track, make()[0])
    # Each set and each origin allowance has its own draw.
    assert not np.allclose(make(chosen=1)[0]-make(chosen=1)[1], track-clean)
    assert not np.allclose(make(made=3.)[0], track)
    case['settings']['1']['residual_sum_squares'] *= 1.001
    with pytest.raises(ValueError, match='do not reproduce'):
        make()
    case['settings']['1']['active_parameters'] = ['time_offset']
    with pytest.raises(ValueError, match='do not match'):
        make()


class _Problem:
    """A stand-in whose error law is the identity."""

    def __init__(self, gps):
        self.gps = gps
        self.bounds = SimpleNamespace(active=('attitude_x', 'time_offset')+measured.NAMES)

    def whiten(self, difference):
        return np.asarray(difference).ravel()


def _context(tmp_path, saved):
    manifest = dict(scope=measured.SCOPE, sources={'analysis/lll/ilvis0_native.c': 'v',
                                                   'analysis/lll/ilvis0_tangent.cpp': 't'})
    path = tmp_path/'cases.json'
    path.write_text(json.dumps(_cases()))
    return SimpleNamespace(root=tmp_path, shard=0, manifest=manifest, finished=False, charge=None,
                           input_path=lambda key: path, save=lambda name, value: saved.update({name: value}))


def _patched(monkeypatch, track, clean, seen):
    from lll import ilvis0_exploratory as exploratory

    monkeypatch.setattr(known, 'load_stretch', lambda task, context: ('values', 'times', 'real', dict(note='p')))
    monkeypatch.setattr(exploratory, 'load_kernel', lambda directory: ('kernel', dict(source_sha256='v')))
    monkeypatch.setattr(measured, 'load_measured',
                        lambda directory: ('function', 'setter', dict(fitting_kernel_sha256='t')))

    def make(values, times, gps, case, made_at, chosen, **extra):
        seen.update(made=(gps, case['segment_id'], made_at, chosen['name']))
        return track, clean, dict(set=chosen['name'], chosen=chosen['chosen'], origin_dph=made_at)
    monkeypatch.setattr(measured, 'made_track', make)

    def build(values, times, gps, allowance, start, **extra):
        seen.update(gps=gps, allowance=allowance, start=start, extra=extra)
        return _Problem(gps), np.array([0., 0., .1, .2, .3])
    monkeypatch.setattr(measured, 'build_measured', build)


def _fits(monkeypatch, seen, outcomes):
    """Each round moves every setting by 0.01 unless the outcome says otherwise."""
    seen['starts'] = []

    def run(problem, point, model):
        cost, converged, moved = outcomes[len(seen['starts'])]
        seen['starts'].append(np.array(point))
        reached = np.array(point)+(.01 if moved else 0.)
        return dict(model=model, residual_sum_squares=cost, converged=converged, evaluations=199,
                    normalized_parameters=reached.tolist(),
                    parameters=dict(zip(('attitude_x', 'time_offset')+measured.NAMES, reached.tolist())))
    monkeypatch.setattr(checks, 'run_fit', run)


def _task(start='low', made=3., allowance=10.):
    return next(row for row in measured.tasks(_cases()) if row['segment_id'] == 'b' and row['set'] == 'r1t2'
                and (row['origin_dph'], row['offset_dph'], row['start']) == (made, allowance, start))


def test_a_search_repeats_the_fit_from_its_start_and_keeps_the_fitted_multipliers(tmp_path, monkeypatch):
    clean = np.zeros((5, 3))
    track, seen, saved = clean+.5, {}, {}
    _patched(monkeypatch, track, clean, seen)
    _fits(monkeypatch, seen, [(9., False, True)]*20)
    task = _task()
    done = measured._evaluate(task, _context(tmp_path, saved))
    assert seen['made'] == ('real', 'b', 3., 'r1t2') and seen['gps'] is track and seen['allowance'] == 10.
    assert seen['start'] == measured.STARTS['low'] and set(seen['extra']) == {'kernel', 'function', 'setter',
                                                                              'reserve'}
    assert len(seen['starts']) == 15 and done['rounds_run'] == 15 and done['stopped'] == 'round limit'
    assert seen['starts'][0].tolist() == [0., 0., .1, .2, .3]
    assert all(np.allclose(later, earlier+.01) for earlier, later in zip(seen['starts'], seen['starts'][1:]))
    assert done['passed'] is True and done['evaluations'] == 15*199 and done['observed_fit_starts'] == 0
    assert done['known_settings_cost'] == pytest.approx(15*.25) and done['start'] == 'low'
    assert done['chosen'] == {SIZE: 1.15, TURNING: 1.3, ROTATION: 1.}
    assert done['fitted'] == pytest.approx({SIZE: .25, TURNING: .35, ROTATION: .45})
    summary = saved['search.json']
    assert summary['rounds'][0][SIZE] == pytest.approx(.11) and summary['rounds_allowed'] == 15
    assert summary['start_values'] == measured.STARTS['low'] and summary['set'] == 'r1t2'
    assert {f'round-{index:02d}.json' for index in range(1, 16)} <= set(saved)
    _fits(monkeypatch, seen, [(9., False, True)]*20)
    assert measured._evaluate(_task('high'), _context(tmp_path, saved))['start'] == 'high'
    assert seen['start'] == measured.STARTS['high']

    saved.clear()
    _fits(monkeypatch, seen, [(9., False, True)]*6+[(4., True, True), (1., True, True)])
    done = measured._evaluate(task, _context(tmp_path, saved))
    assert done['rounds_run'] == 7 and done['stopped'] == 'stopping check met' and done['converged'] is True
    assert done['residual_sum_squares'] == 4. and 'round-08.json' not in saved

    saved.clear()
    _fits(monkeypatch, seen, [(9., False, True), (9., False, False), (1., True, True)])
    done = measured._evaluate(task, _context(tmp_path, saved))
    assert done['rounds_run'] == 2 and done['stopped'] == 'no progress' and done['converged'] is False


def test_a_fit_error_is_kept_and_a_stop_is_passed_on(tmp_path, monkeypatch):
    clean = np.zeros((5, 3))
    seen, saved = {}, {}
    _patched(monkeypatch, clean+.5, clean, seen)
    task, count = _task(), []

    def second_round_fails(problem, point, model):
        count.append(1)
        if len(count) == 2:
            raise FloatingPointError('fit diverged')
        return dict(model=model, residual_sum_squares=7., converged=False, evaluations=199,
                    normalized_parameters=(np.array(point)+.01).tolist(),
                    parameters=dict.fromkeys(measured.NAMES, 1.))
    monkeypatch.setattr(checks, 'run_fit', second_round_fails)
    failed = measured._evaluate(task, _context(tmp_path, saved))
    assert failed['passed'] is False and failed['error'] == 'fit diverged' and failed['stopped'] == 'fit error'
    assert failed['rounds_run'] == 1 and failed['residual_sum_squares'] == 7. and 'round-01.json' in saved

    def first_round_fails(problem, point, model):
        raise ValueError('tangent prediction outside supported native domain')
    monkeypatch.setattr(checks, 'run_fit', first_round_fails)
    failed = measured._evaluate(task, _context(tmp_path, saved))
    assert failed['passed'] is False and failed['rounds_run'] == 0 and failed['fitted'] is None

    def stop(problem, point, model):
        raise runner.BudgetStopped('original cooperative deadline exhausted')
    monkeypatch.setattr(checks, 'run_fit', stop)
    saved.clear()
    with pytest.raises(runner.BudgetStopped):
        measured._evaluate(task, _context(tmp_path, saved))
    assert 'search.json' not in saved

    for changed in (dict(task, limits=dict(task['limits'], native_calls=3016)), dict(task, start='middle'),
                    dict(task, offset_dph=1.), dict(task, origin_dph=1.), dict(task, set='r0t0')):
        with pytest.raises(ValueError, match='unchanged declared study'):
            measured._evaluate(changed, _context(tmp_path, saved))
    assert measured.evaluate is not measured._evaluate


def test_the_saved_cases_follow_the_plan():
    cases = json.loads((ROOT/measured.CASES).read_bytes())
    rows = cases['cases']
    assert [row['date'] for row in rows] == ['2009-10-20', '2009-10-29', '2010-03-22', '2010-03-29', '2010-04-09',
                                             '2010-04-14', '2011-10-08', '2015-09-24', '2015-09-29']
    assert sum(row['mean_latitude_deg'] > 0 for row in rows) == 4
    assert cases['ranges'] == {name: list(limits) for name, limits in measured.RANGES.items()}
    for place, row in enumerate(rows):
        assert row['place'] == place and row['sets'] == measured.design(place)
        assert set(row['settings']) == {'1', '3'}
        for saved in row['settings'].values():
            assert len(saved['active_parameters']) == len(saved['normalized_parameters']) == 26
            assert all(abs(value) <= 1. for value in saved['normalized_parameters'])
            assert saved['residual_sum_squares'] > 0
        assert row['settings']['1']['active_parameters'] == row['settings']['3']['active_parameters']
    tasks = measured.tasks(cases)
    assert len(tasks) == 162 and sum(task['limits']['native_calls'] for task in tasks) == 162*3017 == 488754
    assert sum(task['set'] == 'r1t1' for task in tasks) == 3*3*2


def _needed(problem, original, settings, chosen):
    """What the search must add to its own start to reach the known answer: speed in m/s and tilt in degrees."""
    truth = original.base.bounds.decode(settings)
    size = chosen['chosen'][measured.NAMES[0]]
    known_speed = size*original.base.initial['velocity_ned_mps'][:2]+[truth['velocity_x'], truth['velocity_y']]
    speed = known_speed-size*problem.base.initial['velocity_ned_mps'][:2]
    vector = np.array([truth[f'attitude_{axis}'] for axis in 'xyz'])
    angle = np.linalg.norm(vector)
    k = np.array([[0, -vector[2], vector[1]], [vector[2], 0, -vector[0]], [-vector[1], vector[0], 0]])
    turned = np.eye(3)+(math.sin(angle)/angle*k+(1-math.cos(angle))/angle**2*k@k if angle else 0.)
    between = problem.base.initial['attitude_body_to_ned'].T@original.base.initial['attitude_body_to_ned']@turned
    # The third column of a rotation gives its tilt away from the vertical axis.
    return speed, math.degrees(math.acos(min(1., between[2, 2])))


def test_saved_settings_reproduce_and_every_known_answer_is_inside_the_search_limits(tmp_path):
    """Every saved setting must return its saved cost, and every made track must start the search within reach."""
    cases = json.loads((ROOT/measured.CASES).read_bytes())['cases']
    if not all((ROOT/case['source_path']).is_file() for case in cases):
        pytest.skip('the original recordings are required')
    kernel, _ = load_kernel(tmp_path)
    function, setter, _ = measured.load_measured(tmp_path)
    tools = dict(kernel=kernel, function=function, setter=setter)

    class Context:
        root = ROOT/'data'/'replay'

        def input_path(self, key):
            return ROOT/dict(selection=checks.SELECTION, contexts=checks.CONTEXTS)[key]

    for case in cases:
        task = measured.tasks(dict(cases=[case]))[0]
        values, times, gps, _ = known.load_stretch(task, Context())
        for made_at, fitted in measured.TRACKS.items():
            settings = np.array(case['settings'][f'{made_at:g}']['normalized_parameters'])
            original, _ = measured.build_measured(values, times, gps, made_at, measured.STANDARD,
                                                  reserve=lambda **work: None, **tools)
            if case is cases[0]:
                # On a whole real stretch, at its saved settings and one chosen set away from the standard globe.
                centre = original.point(settings, case['sets'][0]['chosen'])
                _columns_match_differences(original, centre,
                                           original.prediction_tangent(centre, measured.MODEL)[1])
            for chosen in case['sets']:
                charged = []
                track, clean, record = measured.made_track(values, times, gps, case, made_at, chosen,
                                                           reserve=lambda **work: charged.append(work), **tools)
                assert record['reproduced_saved_cost'] == pytest.approx(record['saved_cost'], rel=1e-6)
                assert charged == [dict(native_calls=1, packet_visits=case['native_packets'])]*2
                assert track.shape == gps.shape and np.all(np.isfinite(track))
                problem, start = measured.build_measured(values, times, track, max(fitted),
                    measured.STARTS['low'], reserve=lambda **work: None, **tools)
                speed, tilt = _needed(problem, original, settings, chosen)
                # The fit may move the starting speed by 20 m/s and tilt the start by 10 degrees.
                assert np.all(abs(speed) < 10.) and tilt < 5., (case['date'], made_at, chosen['name'], speed, tilt)
                assert np.all(abs(start) <= 1.)
