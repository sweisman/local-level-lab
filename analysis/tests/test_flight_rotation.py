# SPDX-License-Identifier: AGPL-3.0-or-later
import math
import numpy as np
import pytest

from lll import flight_rotation as study
from lll import coriolis_guidance as guide, coriolis_force as force, models


def test_open_arc():
    f = 2*models.OMEGA_E*math.sin(math.radians(38))
    case = (38, 190, 20, 1, False, 'open')
    row, = guide.simulate([case])
    assert row['final_m'] == pytest.approx(190*(1-math.cos(300*f))/f, abs=1e-5)
    assert row['peak_bank_deg'] == 0


def test_feedback_inputs():
    assert guide.feedback_bank(0., 0.) == 0.
    assert guide.feedback_bank(0., 1.) < 0.
    assert guide.feedback_bank(-1., 0.) > 0.
    a, b, c = guide.simulate([(40, 180, 10, s, False, 'feedback') for s in (-1, 0, 1)])
    assert a['final_m'] == pytest.approx(-c['final_m'])
    assert b['peak_m'] == 0
    assert 0 < c['final_m'] < 10
    assert c['history'][0][2] == 0


def test_gust_reversal():
    rows = guide.simulate([(0, 150, h, 1, True, mode) for h in (0, 180) for mode in guide.MODES])
    assert rows[0]['final_m'] == pytest.approx(720)
    assert rows[4]['final_m'] == pytest.approx(-720)
    assert rows[0]['history'] == rows[2]['history']
    assert abs(rows[1]['final_m']) < 1
    fine, = guide.simulate([(0, 150, 0, 1, True, 'feedback')], dt=.05)
    assert abs(rows[1]['peak_m']-fine['peak_m']) < 1


def test_axis_signs():
    for lat in (0., .5, -.5):
        for v in ([200, 0, 0], [0, -200, 0]):
            g, a = force.terms(lat, v, gyro_rate=.3, acceleration_rate=.4)
            np.testing.assert_allclose(a, [.8*math.sin(lat)*v[1], -.8*math.sin(lat)*v[0],
                                           .8*math.cos(lat)*v[1]])
            assert np.dot(v, a) == 0
            assert np.linalg.norm(g) == pytest.approx(.3)


def test_gyro_independence():
    calls = [force.terms(.9, [10, 210, 1], gyro_rate=x, acceleration_rate=y)
             for x, y in [(0, 1), (1, 1), (1, -1)]]
    np.testing.assert_array_equal(calls[0][1], calls[1][1])
    np.testing.assert_array_equal(calls[1][1], -calls[2][1])
    np.testing.assert_array_equal(calls[1][0], calls[2][0])


def test_analytic_east():
    radius = models.WGS84_A
    rate = 190/radius
    q = [[0, dt*rate, 0] for dt in (-30, 0, 30)]
    p = force.predict(q)
    assert p['right_mps2'] == pytest.approx(0)
    assert p['up_mps2'] == pytest.approx(-2*models.OMEGA_E*190)
    assert p['candidates']['together'][2] == pytest.approx(
        force.gravity(0, 0)-190**2/radius-2*models.OMEGA_E*190, abs=1e-8)
    assert force.predict(q[::-1])['up_mps2'] == -p['up_mps2']


def test_tie():
    control = force.generated(32, 0, 1, False)
    scores = force.score(control)
    assert scores['vertical']['passed'] and scores['vertical']['winner'] is None
    assert scores['lateral']['winner'] is None and not scores['lateral']['passed']
    assert not scores['together']['passed']
    assert force.score(force.generated(32, 90, -1, False))['vertical']['passed']


def test_clock_support():
    t = np.arange(61.)
    xyz = t[:, None]*np.array([1e-5, 0, 0])
    dv = np.tile([0, 0, -9.8], (60, 1))
    assert force.windows(t, xyz, t[1:]-.5, dv, np.ones(60))[0]['measured_mps2'] == pytest.approx(9.8)
    for bad in [t[1:]+.5, t[1:]-.51, np.zeros(60)]:
        with pytest.raises(ValueError):
            force.windows(t, xyz, bad, dv, np.ones(60))
    t[20] = t[21]
    with pytest.raises(ValueError):
        force.windows(t, xyz, np.arange(60)+.5, dv, np.ones(60))


def test_offset_and_rotation():
    values = np.zeros((12000, 15))
    values[:, 2] = .005
    values[:, 12:15] = np.array([3., 0., -4.])*.005
    t = np.arange(61.)
    xyz = t[:, None]*np.array([1e-5, 0, 0])
    a = force.archive(values, t, xyz)
    values[:, 12:15] = values[:, [14, 13, 12]]
    values[:, 9:12] = 1000
    assert a == force.archive(values, t, xyz)
    assert a['header'][0]['measured_mps2'] == pytest.approx(5.)


def test_tasks():
    tasks = study.controls()
    assert len(set(t['identity'] for t in tasks)) == len(tasks) == 50
    assert len(guide.grid()) == 1440
    assert all(t['limits']['bound_calls'] == 1 for t in tasks)
    assert sum(t['limits']['native_calls'] for t in tasks) == 0


def test_group_partition():
    with pytest.raises(ValueError, match='all published'):
        force.inventory([], [], {})


def test_gate():
    results = {'inventory':dict(data=dict(reciprocal_pairs=[]))}
    for t in study.controls()[2:]:
        lat, course, sign, noisy = t['case']
        results[t['identity']] = dict(data=dict(latitude=lat, course=course, sign=sign, noisy=noisy,
            scores={k:dict(passed=True) for k in force.CHANNELS}))
    assert not study.gates(results)['vertical']
    results['inventory']['data']['reciprocal_pairs'] = [['a', 'b']]
    results['truth-02']['data']['scores']['lateral']['passed'] = False
    r = study.gates(results)
    assert not r['lateral'] and r['vertical'] and not r['free_rate_eligible']
