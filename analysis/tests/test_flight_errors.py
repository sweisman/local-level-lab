# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np
import pytest
from lll import flight_errors as errors, ilvis0_exploratory, ilvis0_shape
from lll.ilvis0_solver_verified_stop import verify_stability


def test_law():
    t = np.arange(7.)+.252
    gps = errors.recording('gentle', len(t))[2]
    metric = errors.spatial.solver.flight_local.physical_metric(gps).ravel()
    cov = errors.spatial.checks.receiver_covariance(t, gps)
    ar = np.exp(-abs(t[:, None]-t[None, :])/60)
    u = (t-t[0])/(t[-1]-t[0])
    expected = (np.kron(np.eye(len(t)), np.diag([.09, .09, .49]))+
                np.kron(ar+1+np.outer(u,u), np.diag([1., 1., 9.])))
    np.testing.assert_allclose(cov*np.outer(metric,metric), expected, rtol=1e-12)


def test_components():
    t = np.arange(240.)
    a = errors.draws(t, 'gentle')
    b = errors.draws(t, 'turns')
    np.testing.assert_array_equal(sum(a[k] for k in errors.COMPONENTS), a['all'])
    assert np.count_nonzero(a['clean']) == 0
    assert np.all(a['offset'] == a['offset'][0])
    np.testing.assert_allclose(a['drift'], (t/239)[:, None]*a['drift'][-1])
    assert all(not np.array_equal(a[k], b[k]) for k in errors.COMPONENTS)
    np.testing.assert_array_equal(a['all'], errors.draws(t, 'gentle')['all'])
    with pytest.raises(ValueError):
        errors.draws(t[::-1], 'gentle')


def test_probe():
    x = np.array([0.])
    j = np.array([[1.], [0.]])
    for offset in [0., 1e-7, 1e-5, .01]:
        r = np.array([offset, 1.])
        evaluate = lambda p: (r+j@p, j)
        result = errors.correction(x, r, j, ['a'], evaluate)
        reference = verify_stability(x, r, j, lambda p, fresh: (*evaluate(p), 0))
        assert result['reason'] == reference['reason'] and result['passed'] == reference['passed']
        assert result['linear'] == result['actual']
    r = np.array([1e-7, 1.])
    result = errors.correction(x, r, j, ['a'], lambda p: (r+3., j))
    assert not result['passed'] and result['reason'] == 'fresh_probe_not_stable'
    assert result['actual']['signed_change'] > 0 > result['linear']['signed_change']


def test_clipped():
    x = np.array([1., -1., 0.])
    r = np.array([-1., 2., 0.])
    j = np.eye(3)
    check = errors.correction(x, r, j, ['a','b','c'], lambda p: (p-x+r, j))
    assert check['passed'] and check['blocked'] == {'a':-1., 'b':2.}
    assert check['delta'] == [0., 0., 0.]


def test_cases(tmp_path):
    charges = []
    kernels = dict(kernel=ilvis0_exploratory.load_kernel(tmp_path)[0],
                   tangent=ilvis0_shape.load_tangent(tmp_path)[0],
                   reserve=lambda **w: charges.append(w))
    for flight in errors.FLIGHTS:
        previous = None
        for case in errors.CASES:
            base, _, answer, clean, _, metric, error = errors.generate(flight, 'all', case, kernels, 18)
            np.testing.assert_allclose((base.gps-clean)*metric, error, atol=1e-8)
            assert np.max(abs(answer)) <= 1
            if previous is not None:
                np.testing.assert_array_equal(previous, base.gps)
            previous = base.gps
    assert charges == [dict(native_calls=1,packet_visits=3600)]*8


def test_inventory():
    rows = errors.tasks()
    assert len({t['identity'] for t in rows}) == 52
    assert len({t['source'] for t in rows if 'source' in t}) == 4
    assert sum(r['limits']['native_calls'] for r in rows) == 9808
    for k in range(4):
        assert sum(t['case'] == 'profiled_removal' for t in rows[4+k::4]) == 6
    assert all(r['limits']['packet_visits'] == r['limits']['native_calls']*48000 for r in rows)
