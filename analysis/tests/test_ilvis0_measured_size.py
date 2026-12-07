# SPDX-License-Identifier: AGPL-3.0-or-later
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from lll import ilvis0_control_shards as runner, ilvis0_known_answer as known
from lll import ilvis0_measured_globe as measured, ilvis0_measured_size as size
from lll import ilvis0_stretch_checks as checks
from lll.ilvis0_exploratory import load_kernel

ROOT = Path(__file__).resolve().parents[2]
SIZE, TURNING, ROTATION = measured.NAMES
ACTIVE = ('attitude_x', 'time_offset')


def test_the_search_is_the_checked_one_at_the_one_allowance_that_qualified():
    assert size.MODEL == measured.MODEL == 'sphere_rotating' and size.NAMES is measured.NAMES
    assert size.STARTS is measured.STARTS and size.CAP == measured.CAP == 15
    assert size.ALLOWANCE == 3. and size.ALLOWANCE in measured.TRACKS[3.]
    assert size.calls() == 1+15*201 and size.ROUND_KEYS is measured.ROUND_KEYS
    assert size.ID != measured.ID and size.SCOPE != measured.SCOPE and size.evaluate is not size._evaluate


def _stretch(name, packets, date='2010-04-14'):
    saved = dict(active_parameters=list(ACTIVE), normalized_parameters=[.25, -.5], residual_sum_squares=3.,
                 converged=True)
    return dict(segment_id=name, date=date, mean_latitude_deg=72.5, saved=saved, source_task='task-'+name,
                filename=name+'.013', source_path=f'data/ilvis0-ready/task-{name}/decoded/{name}.013.gz',
                source_sha256='s'*64, compressed_bytes=5, native_packets=packets)


def _cases():
    return dict(cases=[_stretch('a', 10), _stretch('b', 7, '2011-10-08')])


def test_each_task_is_one_search_of_one_real_stretch_from_one_start():
    rows = size.tasks(_cases())
    assert [row['identity'] for row in rows] == ['a-3dph-low', 'a-3dph-high', 'b-3dph-low', 'b-3dph-high']
    assert all(runner.IDENTITY.fullmatch(row['identity']) for row in rows)
    assert runner.IDENTITY.fullmatch('0'*24+'-3dph-high')
    # Workers take tasks in turn, so the two starts of a stretch never share a worker.
    assert [row['start'] for row in rows] == ['low', 'high']*2 and {row['offset_dph'] for row in rows} == {3.}
    assert rows[0]['limits'] == dict(native_calls=3016, packet_visits=3016*10, bound_calls=0, bound_steps=0)
    assert rows[-1]['limits']['packet_visits'] == 3016*7 and rows[-1]['source_task'] == 'task-b'
    assert all('set' not in row and 'origin_dph' not in row for row in rows)


class _Real:
    """A stand-in whose error law is the identity and whose run returns the sum of its coordinates everywhere."""

    def __init__(self, gps, seen):
        self.gps, self.seen = gps, seen
        self.base = SimpleNamespace(bounds=SimpleNamespace(active=ACTIVE))
        self.bounds = SimpleNamespace(active=ACTIVE+measured.NAMES)

    def point(self, settings, multipliers):
        return np.concatenate([settings, [multipliers[name] for name in measured.NAMES]])

    def prediction_tangent(self, point, model):
        self.seen.append((np.array(point), model))
        return np.full(self.gps.shape, float(np.sum(point))), None, None

    def whiten(self, difference):
        return np.asarray(difference).ravel()


def test_the_standard_globe_must_return_its_saved_cost_on_the_real_track():
    seen, case = [], _stretch('a', 10)
    problem = _Real(np.zeros((4, 3)), seen)
    # The saved run at the standard globe returns 0.25-0.5+3 everywhere, so its cost on a zero track is 12*2.75**2.
    case['saved']['residual_sum_squares'] = 12*2.75**2
    assert size.standard_cost(problem, case) == pytest.approx(12*2.75**2)
    assert len(seen) == 1 and seen[0][0].tolist() == [.25, -.5, 1., 1., 1.] and seen[0][1] == size.MODEL
    case['saved']['residual_sum_squares'] *= 1.001
    with pytest.raises(ValueError, match='do not reproduce'):
        size.standard_cost(problem, case)
    case['saved']['active_parameters'] = ['time_offset']
    with pytest.raises(ValueError, match='do not match'):
        size.standard_cost(problem, case)


def _context(tmp_path, saved):
    manifest = dict(scope=size.SCOPE, sources={'analysis/lll/ilvis0_native.c': 'v',
                                               'analysis/lll/ilvis0_tangent.cpp': 't'})
    path = tmp_path/'cases.json'
    path.write_text(json.dumps(_cases()))
    return SimpleNamespace(root=tmp_path, shard=0, manifest=manifest, finished=False, charge='charge',
                           input_path=lambda key: path, save=lambda name, value: saved.update({name: value}))


def _patched(monkeypatch, seen, standard=6.):
    from lll import ilvis0_exploratory as exploratory

    monkeypatch.setattr(known, 'load_stretch', lambda task, context: ('values', 'times', 'real', dict(note='p')))
    monkeypatch.setattr(exploratory, 'load_kernel', lambda directory: ('kernel', dict(source_sha256='v')))
    monkeypatch.setattr(measured, 'load_measured',
                        lambda directory: ('function', 'setter', dict(fitting_kernel_sha256='t')))

    def build(values, times, gps, allowance, start, **extra):
        seen.update(gps=gps, allowance=allowance, start=start, extra=extra)
        return SimpleNamespace(bounds=SimpleNamespace(active=ACTIVE+measured.NAMES)), np.array([0., 0., .1, .2, .3])
    monkeypatch.setattr(measured, 'build_measured', build)

    def confirm(problem, case):
        seen.update(confirmed=case['segment_id'], order=list(seen.get('starts', [])))
        return standard
    monkeypatch.setattr(size, 'standard_cost', confirm)


def _fits(monkeypatch, seen, outcomes):
    """Each round moves every setting by 0.01 unless the outcome says otherwise."""
    seen['starts'] = []

    def run(problem, point, model):
        cost, converged, moved = outcomes[len(seen['starts'])]
        seen['starts'].append(np.array(point))
        reached = np.array(point)+(.01 if moved else 0.)
        return dict(model=model, residual_sum_squares=cost, converged=converged, evaluations=199,
                    normalized_parameters=reached.tolist(),
                    parameters=dict(zip(ACTIVE+measured.NAMES, reached.tolist())))
    monkeypatch.setattr(checks, 'run_fit', run)


def _task(start='low'):
    return next(row for row in size.tasks(_cases()) if row['segment_id'] == 'b' and row['start'] == start)


def test_a_search_repeats_the_fit_of_the_real_track_and_keeps_the_fitted_multipliers(tmp_path, monkeypatch):
    seen, saved = {}, {}
    _patched(monkeypatch, seen)
    _fits(monkeypatch, seen, [(9., False, True)]*20)
    task = _task()
    done = size._evaluate(task, _context(tmp_path, saved))
    # The search is given the recorded track, at the one allowance, and the saved cost is confirmed before any fit.
    assert seen['gps'] == 'real' and seen['allowance'] == 3. and seen['start'] == measured.STARTS['low']
    assert seen['extra'] == dict(kernel='kernel', function='function', setter='setter', reserve='charge')
    assert seen['confirmed'] == 'b' and seen['order'] == []
    assert len(seen['starts']) == 15 and done['rounds_run'] == 15 and done['stopped'] == 'round limit'
    assert seen['starts'][0].tolist() == [0., 0., .1, .2, .3]
    assert all(np.allclose(later, earlier+.01) for earlier, later in zip(seen['starts'], seen['starts'][1:]))
    assert done['passed'] is True and done['evaluations'] == 15*199 and done['observed_fit_starts'] == 15
    assert done['standard_globe_cost'] == 6. and done['start'] == 'low' and done['segment_id'] == 'b'
    assert done['fitted'] == pytest.approx({SIZE: .25, TURNING: .35, ROTATION: .45})
    assert done['scientific_decision'] == 'abstain' and done['confidence_calibrated'] is False
    summary = saved['search.json']
    assert summary['rounds'][0][SIZE] == pytest.approx(.11) and summary['rounds_allowed'] == 15
    assert summary['start_values'] == measured.STARTS['low'] and summary['saved_standard_globe_cost'] == 3.
    assert summary['active_parameters'] == list(ACTIVE+measured.NAMES) and saved['provenance.json']['note'] == 'p'
    assert {f'round-{index:02d}.json' for index in range(1, 16)} <= set(saved)
    _fits(monkeypatch, seen, [(9., False, True)]*20)
    assert size._evaluate(_task('high'), _context(tmp_path, saved))['start'] == 'high'
    assert seen['start'] == measured.STARTS['high']

    saved.clear()
    _fits(monkeypatch, seen, [(9., False, True)]*6+[(4., True, True), (1., True, True)])
    done = size._evaluate(task, _context(tmp_path, saved))
    assert done['rounds_run'] == 7 and done['stopped'] == 'stopping check met' and done['converged'] is True
    assert done['residual_sum_squares'] == 4. and 'round-08.json' not in saved

    saved.clear()
    _fits(monkeypatch, seen, [(9., False, True), (9., False, False), (1., True, True)])
    done = size._evaluate(task, _context(tmp_path, saved))
    assert done['rounds_run'] == 2 and done['stopped'] == 'no progress' and done['converged'] is False


def test_a_failed_round_is_kept_and_a_stop_request_is_passed_on(tmp_path, monkeypatch):
    seen, saved = {}, {}
    _patched(monkeypatch, seen)
    task, count = _task(), []

    def second_round_fails(problem, point, model):
        count.append(1)
        if len(count) == 2:
            raise FloatingPointError('fit diverged')
        return dict(model=model, residual_sum_squares=7., converged=False, evaluations=199,
                    normalized_parameters=(np.array(point)+.01).tolist(),
                    parameters=dict.fromkeys(measured.NAMES, 1.))
    monkeypatch.setattr(checks, 'run_fit', second_round_fails)
    failed = size._evaluate(task, _context(tmp_path, saved))
    assert failed['passed'] is False and failed['error'] == 'fit diverged' and failed['stopped'] == 'fit error'
    assert failed['rounds_run'] == 1 and failed['residual_sum_squares'] == 7. and 'round-01.json' in saved

    def first_round_fails(problem, point, model):
        raise ValueError('tangent prediction outside supported native domain')
    monkeypatch.setattr(checks, 'run_fit', first_round_fails)
    failed = size._evaluate(task, _context(tmp_path, saved))
    assert failed['passed'] is False and failed['rounds_run'] == 0 and failed['fitted'] is None
    assert failed['observed_fit_starts'] == 0

    def stop(problem, point, model):
        raise runner.BudgetStopped('original cooperative deadline exhausted')
    monkeypatch.setattr(checks, 'run_fit', stop)
    saved.clear()
    with pytest.raises(runner.BudgetStopped):
        size._evaluate(task, _context(tmp_path, saved))
    assert 'search.json' not in saved

    for changed in (dict(task, limits=dict(task['limits'], native_calls=3017)), dict(task, start='middle'),
                    dict(task, offset_dph=1.), dict(task, identity='b-10dph-low'), dict(task, segment_id='a')):
        with pytest.raises(ValueError, match='unchanged declared study'):
            size._evaluate(changed, _context(tmp_path, saved))
    context = _context(tmp_path, saved)
    context.manifest['scope'] = measured.SCOPE
    with pytest.raises(ValueError, match='unchanged declared study'):
        size._evaluate(task, context)


def test_the_saved_cases_are_one_stretch_per_flight_date_with_the_standard_globes_saved_fit():
    cases = json.loads((ROOT/size.CASES).read_bytes())
    rows = cases['cases']
    assert len(rows) == 27 and len({row['date'] for row in rows}) == 27
    assert [row['date'] for row in rows] == sorted(row['date'] for row in rows)
    assert sum(row['mean_latitude_deg'] > 0 for row in rows) == 4
    assert cases['allowance_dph'] == 3. and cases['starts'] == measured.STARTS
    assert cases['ranges'] == {name: list(limits) for name, limits in measured.RANGES.items()}
    assert cases['saved_fit'] == dict(model=size.MODEL, case='unsubtracted', offset_dph=3.)
    for row in rows:
        saved = row['saved']
        assert len(saved['active_parameters']) == len(saved['normalized_parameters']) == 26
        assert all(abs(value) <= 1. for value in saved['normalized_parameters'])
        assert saved['residual_sum_squares'] > 0 and not set(measured.NAMES) & set(saved['active_parameters'])
    # The nine stretches of the known-answer check are among them.
    checked = {row['segment_id'] for row in json.loads((ROOT/measured.CASES).read_bytes())['cases']}
    assert len(checked) == 9 and checked <= {row['segment_id'] for row in rows}
    tasks = size.tasks(cases)
    assert len(tasks) == 54 and sum(task['limits']['native_calls'] for task in tasks) == 54*3016 == 162864


def test_every_saved_fit_returns_its_saved_cost_and_both_starts_run_on_every_recording(tmp_path):
    """Before any fit: the saved settings return the saved cost, and the software runs at each start."""
    cases = json.loads((ROOT/size.CASES).read_bytes())['cases']
    if not all((ROOT/case['source_path']).is_file() for case in cases):
        pytest.skip('the original recordings are required')
    kernel, _ = load_kernel(tmp_path)
    function, setter, _ = measured.load_measured(tmp_path)

    class Context:
        root = ROOT/'data'/'replay'

        def input_path(self, key):
            return ROOT/dict(selection=checks.SELECTION, contexts=checks.CONTEXTS)[key]

    for case in cases:
        task = size.tasks(dict(cases=[case]))[0]
        values, times, gps, _ = known.load_stretch(task, Context())
        charged = []
        for name, start in measured.STARTS.items():
            problem, point = measured.build_measured(values, times, gps, size.ALLOWANCE, start, kernel=kernel,
                function=function, setter=setter, reserve=lambda **work: charged.append(work))
            assert np.all(abs(point) <= 1.) and len(point) == 29
            if name == 'low':
                cost = size.standard_cost(problem, case)
                assert cost == pytest.approx(case['saved']['residual_sum_squares'], rel=1e-6), case['date']
            # One run at the start shows the software runs there. Its cost is not read, and nothing is fitted.
            track, columns, _ = problem.prediction_tangent(point, size.MODEL)
            assert track.shape == gps.shape and columns.shape == (gps.size, 29)
        assert charged == [dict(native_calls=1, packet_visits=case['native_packets'])]*3
