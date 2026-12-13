# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np
import pytest
from lll import flight_steps as steps
from lll.ilvis0_exploratory import load_kernel
from test_ilvis0_measured_globe import _level_flight


def test_directional_kernel(tmp_path):
    m = steps.measured
    kernel, _ = load_kernel(tmp_path)
    fn, setter, build = m.load_measured(tmp_path)
    lib, fast = steps.load_directional(tmp_path)
    assert fast['parent'] == build['source_sha256']
    charges = []
    def problem(function, set_values):
        return m.build_measured(*_level_flight(), 3., m.STANDARD, kernel=kernel,
            function=function, setter=set_values, reserve=lambda **kw: charges.append(kw))[0]
    full = problem(fn, setter)
    narrow = problem(lib.ilvis0_tangent, lib.ilvis0_set_measured)
    rng = np.random.default_rng(773)
    for setting in (m.STANDARD, m.STARTS['low'], m.STARTS['high']):
        x = full.point(rng.uniform(-.03, .03, 26), setting)
        d = rng.uniform(-.2, .2, 29)
        r, j, _ = full.residual_tangent(x, m.MODEL)
        residual, rate = steps.sweep(narrow, lib, x, d)
        np.testing.assert_allclose(residual, r, rtol=1e-8, atol=1e-8)
        np.testing.assert_allclose(rate, j@d, rtol=1e-7, atol=1e-8)
        sides = [steps.sweep(narrow, lib, x+s*.001*d, d)[0] for s in (1., -1.)]
        assert np.linalg.norm((sides[0]-sides[1])/.002-rate) < 1e-4*np.linalg.norm(rate)
    assert len(charges) == 12 and all(c['native_calls'] == 1 for c in charges)
    x = full.point(np.zeros(26), m.STANDARD)
    y = full.point(rng.uniform(-.01, .01, 26), m.STARTS['low'])
    report, _ = steps.trace(x, y, lambda a, b: steps.sweep(narrow, lib, a, b))
    assert report['matches']['8']['mismatch'] < .001
    with pytest.raises(ValueError):
        steps.directional_source('')


def test_known_path():
    t = np.arange(120)
    def evaluate(x, d):
        r = np.zeros(360)
        r[2::3] = 2-x[0]**3+np.sin(t*np.pi/2)*x[0]
        dr = np.zeros(360)
        dr[2::3] = (-3*x[0]**2+np.sin(t*np.pi/2))*d[0]
        return r, dr
    row, values = steps.trace(np.zeros(4), np.ones(4), evaluate)
    assert len(values) == 9
    assert not row['matches']['linear']['qualifies']
    for n in ('2', '4', '8'):
        assert row['matches'][n]['mismatch'] < 1e-12 and row['matches'][n]['qualifies']
    with pytest.raises(ValueError):
        steps.integrate(np.ones(8), 8)


def test_order():
    row = steps.order(*(np.array([x]) for x in (2., 1., 4., 3.)), 10.)
    assert row['globe_first'] < 0 < row['globe_last']
    assert row['globe_last']-row['globe_first'] == pytest.approx(row['interaction'])
    for first, last in [('globe', 'other'), ('other', 'globe')]:
        assert row[first+'_first']+row[last+'_last'] == pytest.approx(row['total'])


def test_steps_inventory():
    rows = steps.tasks()
    assert len({r['identity'] for r in rows}) == 27
    assert sum(r['limits']['native_calls'] for r in rows) == 594
    assert all(r['limits']['packet_visits'] == r['native_packets']*22 for r in rows)
