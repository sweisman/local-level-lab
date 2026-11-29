# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from lll import ilvis0_control_shards as runner, ilvis0_known_answer as known
from lll import ilvis0_parameter_information as information, ilvis0_shape as shape
from lll import ilvis0_stretch_checks as checks
from lll.ilvis0_exploratory import load_kernel

ROOT = Path(__file__).resolve().parents[2]
KERNEL = ROOT/'analysis/lll/ilvis0_tangent.cpp'


def test_the_kernel_copy_differs_only_by_the_listed_substitutions():
    original = KERNEL.read_text()
    copy = information.scaled_source(original)
    restored = copy
    for old, new in information.SUBSTITUTIONS:
        assert copy.count(new) == 1
        restored = restored.replace(new, old)
    assert restored == original and copy != original
    before, after = original.splitlines(), copy.splitlines()
    assert len(after) == len(before)+2
    assert sum(line not in before for line in after) == 6
    with pytest.raises(ValueError, match='exactly once'):
        information.scaled_source(original.replace('transport[2]=disc?', 'transport[2]=flat?'))
    with pytest.raises(ValueError, match='exactly once'):
        information.scaled_source(copy)


def _level_flight():
    """Twenty seconds of straight level flight: constant specific force, no rotation, one fix a second."""
    packets = 4100
    values = np.zeros((packets, 15))
    values[:, 14] = -9.81*.005
    times = np.arange(.25, 20.5, 1.)
    gps = np.column_stack((math.radians(-60.)+230.*times/6371000., np.full_like(times, math.radians(20.)),
                           np.full_like(times, 10000.)))
    return values, times, gps


def test_the_kernel_copy_at_one_matches_the_fitting_kernel_and_responds_to_each_multiplier(tmp_path):
    values, times, gps = _level_flight()
    kernel, _ = load_kernel(tmp_path)
    fitting, _ = shape.load_tangent(tmp_path)
    copy, setter, build = information.load_scaled(tmp_path)
    assert build['fitting_kernel_sha256'] != build['source_sha256']
    covariance = checks.receiver_covariance(times, gps)

    def run(tangent, turning=1., size=1.):
        problem, point = checks.build_problem(values, times, gps, covariance, information.PROBED_FIT,
                                              kernel=kernel, tangent=tangent, reserve=lambda **work: None)
        setter(turning, size)
        try:
            return problem.prediction_tangent(point, information.MODEL)
        finally:
            setter(1., 1.)

    track, jacobian, _ = run(fitting)
    same, same_jacobian, _ = run(copy)
    assert np.array_equal(same, track) and np.array_equal(same_jacobian, jacobian)
    turned, _, _ = run(copy, turning=1.01)
    sized, _, _ = run(copy, size=1.01)
    assert not np.allclose(turned, track, rtol=0, atol=1e-12)
    # A larger globe at the same speed in metres covers fewer degrees.
    assert abs(sized[-1, 0]-gps[0, 0]) < abs(track[-1, 0]-gps[0, 0])
    assert np.array_equal(run(copy)[0], track)


def _cases():
    case = dict(segment_id='a', date='2010-04-14', source_task='task-a', filename='a.013',
                source_path='data/ilvis0-ready/task-a/decoded/a.013.gz', source_sha256='s'*64,
                compressed_bytes=5, native_packets=10,
                saved=dict(active_parameters=['p', 'q'], normalized_parameters=[.25, -.5],
                           residual_sum_squares=1., converged=True))
    return dict(cases=[case, dict(case, segment_id='b', native_packets=7)])


def test_each_task_is_five_runs_at_one_saved_fit():
    rows = information.tasks(_cases())
    assert [row['identity'] for row in rows] == ['a', 'b']
    assert all(runner.IDENTITY.fullmatch(row['identity']) for row in rows)
    assert rows[0]['limits'] == dict(native_calls=5, packet_visits=50, bound_calls=0, bound_steps=0)
    assert rows[1]['limits']['packet_visits'] == 35
    assert information.SAVED_FIT['case'] == 'unsubtracted' and information.PROBED_FIT['case'] == 'profiled_removal'


class _Linear:
    """A stand-in whose track is linear in the settings and in both multipliers."""

    def __init__(self, scales, bend=0.):
        rng = np.random.default_rng(7)
        self.gps = np.zeros((8, 3))
        self.design = rng.standard_normal((24, 3))
        self.effect = dict(turning=rng.standard_normal(24), size=rng.standard_normal(24))
        self.offset = rng.standard_normal(24)*.1
        self.bounds = SimpleNamespace(active=['q', 'earth_removal', 'p'], limits=dict(p=2., q=3.))
        self.scales, self.bend, self.runs = scales, bend, 0

    def prediction_tangent(self, point, model):
        self.runs += 1
        turning, size = self.scales
        track = (self.offset+self.design@point+self.effect['turning']*(turning-1)
                 +self.effect['size']*(size-1)+self.bend*self.effect['turning']*(turning-1)**2)
        return track.reshape(8, 3), self.design, 0

    def whiten(self, difference):
        return np.asarray(difference).ravel()

    def residual_tangent(self, point, model):
        track, jacobian, boundaries = self.prediction_tangent(point, model)
        return self.whiten(track-self.gps), jacobian, boundaries


def test_sensitivities_are_central_differences_and_the_saved_cost_must_be_reproduced():
    scales = [1., 1.]
    problem = _Linear(scales)

    def setter(turning, size):
        scales[:] = [turning, size]

    point = np.array([-.5, -1., .25])
    residual = problem.offset+problem.design@point
    saved = dict(active_parameters=['p', 'q'], normalized_parameters=[.25, -.5],
                 residual_sum_squares=float(residual@residual))
    value = information.sensitivities(problem, setter, saved)
    assert problem.runs == information.RUNS and scales == [1., 1.]
    assert value['columns'] == ['q', 'earth_removal', 'p', 'turning', 'size'] and value['residuals'] == 24
    assert value['parameter_limits'] == dict(q=3., p=2.)
    matrix = np.column_stack([problem.design, problem.effect['turning'], problem.effect['size']])
    norms = np.array(value['column_norms'])
    assert norms == pytest.approx(np.linalg.norm(matrix, axis=0), rel=1e-6)
    triangle = np.array(value['triangle'])
    assert triangle.T@triangle == pytest.approx((matrix/norms).T@(matrix/norms), abs=1e-6)
    assert max(value['second_difference_share'].values()) < 1e-6

    bent = _Linear(scales, bend=1e5)
    assert information.sensitivities(bent, setter, saved)['second_difference_share']['turning'] > .1
    with pytest.raises(ValueError, match='reproduce the saved cost'):
        information.sensitivities(problem, setter, dict(saved, residual_sum_squares=saved['residual_sum_squares']*1.01))
    assert scales == [1., 1.]
    with pytest.raises(ValueError, match='do not match'):
        information.sensitivities(problem, setter, dict(saved, active_parameters=['p', 'r']))


def test_a_stop_is_passed_on_and_changed_limits_are_refused(tmp_path, monkeypatch):
    from lll import ilvis0_exploratory as exploratory

    cases = tmp_path/'cases.json'
    cases.write_text(json.dumps(_cases()))
    saved = {}
    manifest = dict(scope=information.SCOPE, sources={'analysis/lll/ilvis0_native.c': 'v',
                                                      'analysis/lll/ilvis0_tangent.cpp': 't'})
    context = SimpleNamespace(root=tmp_path, shard=0, manifest=manifest, finished=False, charge=None,
                              input_path=lambda key: cases, save=lambda name, value: saved.update({name: value}))
    monkeypatch.setattr(known, 'load_stretch', lambda task, context: ('values', 'times', 'gps', dict(note='p')))
    monkeypatch.setattr(exploratory, 'load_kernel', lambda directory: ('kernel', dict(source_sha256='v')))
    monkeypatch.setattr(information, 'load_scaled', lambda directory: (
        'function', 'setter', dict(fitting_kernel_sha256='t', source_sha256='c')))
    monkeypatch.setattr(checks, 'receiver_covariance', lambda times, gps: 'covariance')
    built = []
    monkeypatch.setattr(checks, 'build_problem', lambda *args, **kwargs: built.append((args[4], kwargs)) or ('problem', 0))
    monkeypatch.setattr(information, 'sensitivities', lambda problem, setter, case: dict(
        residuals=24, reproduced_saved_cost=1., columns=['p']))
    task = information.tasks(_cases())[0]
    done = information._evaluate(task, context)
    assert done['passed'] is True and done['observed_fit_starts'] == 0 and done['residuals'] == 24
    assert built[0][0] == information.PROBED_FIT and built[0][1]['tangent'] == 'function'
    assert saved['sensitivities.json']['saved_cost'] == 1. and 'provenance.json' in saved

    def stop(problem, setter, case):
        raise runner.BudgetStopped('original cooperative deadline exhausted')
    monkeypatch.setattr(information, 'sensitivities', stop)
    saved.clear()
    with pytest.raises(runner.BudgetStopped):
        information._evaluate(task, context)
    assert 'sensitivities.json' not in saved
    with pytest.raises(ValueError, match='unchanged declared study'):
        information._evaluate(dict(task, limits=dict(task['limits'], native_calls=6)), context)
    monkeypatch.setattr(information, 'load_scaled', lambda directory: (
        'function', 'setter', dict(fitting_kernel_sha256='other', source_sha256='c')))
    with pytest.raises(ValueError, match='differs from freeze'):
        information._evaluate(task, context)
    assert information.evaluate is not information._evaluate
