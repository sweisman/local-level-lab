# SPDX-License-Identifier: AGPL-3.0-or-later
import json
from pathlib import Path

import numpy as np
import pytest

from lll import flight_spatial as spatial, ilvis0_exploratory, ilvis0_shape


def test_recording():
    values, t, path = spatial.recording(240)
    assert values.shape == (48000, 15) and path.shape == (240, 3)
    assert np.all(np.ptp(values[:, 9:], axis=0) > 0)
    assert np.allclose(np.diff(t), 1) and t[0] > .15 and t[-1] < 240-.15


def test_seed_change(tmp_path):
    charges = []
    kernels = dict(kernel=ilvis0_exploratory.load_kernel(tmp_path)[0],
                   tangent=ilvis0_shape.load_tangent(tmp_path)[0],
                   reserve=lambda **work: charges.append(work))
    for noise in (0, 1):
        earlier = None
        for case in spatial.checks.CASES:
            base, start, truth, clean, known, metric = spatial.generate(case, noise, kernels, 20)
            assert np.max(np.abs((known-clean)*metric)) < 1e-5 and not np.array_equal(start, truth)
            assert len(truth) == 26+int(spatial.checks.CASES[case])
            assert np.all(abs(truth) <= 1)
            assert np.array_equal(clean, base.gps) == (not noise)
            if earlier is not None:
                np.testing.assert_array_equal(earlier, base.gps)
            earlier = base.gps
    assert charges == [dict(native_calls=1, packet_visits=4000)]*8


def test_spatial_pair():
    r = dict(target='a', truth='b', passed=True, cost=1., error_m=np.zeros((240, 3)))
    assert spatial.judge(r, r)['passed']
    wrong = dict(r, error_m=np.full((240, 3), .011))
    out = spatial.judge(wrong, wrong)
    assert not out['passed'] and out['repeated'] and not out['accurate']
    assert not spatial.judge(r, wrong)['repeated']
    assert not spatial.judge(r, dict(r, passed=False))['passed']
    assert not spatial.judge(r, dict(r, cost=1.0001))['passed']
    with pytest.raises(ValueError):
        spatial.judge(r, dict(r, target='other'))


def test_spatial_tasks():
    tasks = spatial.tasks()
    assert len({t['identity'] for t in tasks}) == 8
    assert all(t['limits']['packet_visits'] == 48000*203 for t in tasks)
    assert sum(t['limits']['native_calls'] for t in tasks) == 1624
    row = dict(stopped=True, relative_gradient=1e-5, replayed=True, cost=1e-8, reference=0.)
    assert spatial.qualified(row)
    for change in (dict(stopped=False), dict(relative_gradient=.001), dict(replayed=False), dict(cost=.01)):
        assert not spatial.qualified(dict(row, **change))


def test_ambiguity_receipt():
    file = Path(__file__).resolve().parents[2]/spatial.DOC/'solver-results.json'
    rows = json.loads(file.read_bytes())['results']
    result = spatial.ambiguity(rows)
    assert not result['qualified'] and max(result['axis_rms']) == pytest.approx(.1)
    rows['case000-bounded-1']['data']['point'] = rows['case000-bounded-0']['data']['point']
    with pytest.raises(ValueError):
        spatial.ambiguity(rows)
