# SPDX-License-Identifier: AGPL-3.0-or-later
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from lll import ilvis0_receiver_fits as study


ROOT = Path(__file__).resolve().parents[2]


def test_all_eleven_get_eight_primary_tasks():
    tasks = study.fit_tasks(ROOT)
    assert len(tasks) == len({t['identity'] for t in tasks}) == 88
    assert len({t['interval']['identity'] for t in tasks}) == 11
    assert all(t['limits']['native_calls'] == 201 and t['primary'] is None for t in tasks)
    prior = {t['identity']: {'result': {'passed': False}} for t in tasks}
    assert study.fit_tasks(ROOT, prior) == []
    del prior[tasks[0]['identity']]
    with pytest.raises(ValueError, match='primary inventory'):
        study.fit_tasks(ROOT, prior)


def test_track_check_detects_equal_cost_wrong_track():
    gps = np.array([[.8, .2, 100.], [.8, .2, 100.]])
    first, second = gps.copy(), gps.copy()
    first[:, 2] += .008
    second[:, 2] -= .008
    metric = study.track_rms(first, second, gps)
    assert metric[2] == pytest.approx(.016)
    assert study.track_rms(first, gps, gps)[2] == pytest.approx(.008)
    assert study.track_rms(first, first, gps) == [0., 0., 0.]
    with pytest.raises(ValueError):
        study.track_rms(first[:1], second, gps)


def test_all_fifteen_control_replays_are_bounded():
    tasks = study.control_tasks(ROOT)
    assert len(tasks) == len({t['identity'] for t in tasks}) == 15
    assert sum(t['limits']['native_calls'] for t in tasks) == 42
    assert len({t['segment_id'] for t in tasks}) == 5
    assert all(t['fit']['offset_dph'] == 1 and t['endpoints'][0]['round'] == 1 for t in tasks)


def test_recovery_path_loads_audited_interval():
    interval = study.audit.tasks(ROOT)[0]
    inputs = dict(contexts=ROOT/study.checks.CONTEXTS,reference=ROOT/study.audit.scan.REFERENCE)
    if not (ROOT/interval['source_path']).is_file() or not inputs['contexts'].is_file():
        pytest.skip('the original NASA recording and its inspection are required')
    context = SimpleNamespace(root=ROOT/'data'/(study.ID+'-primary-recovery')/'stage-000',
                              input_path=inputs.__getitem__)
    _,_,_,details = study.audit.audit(interval,context)
    records = study.load(ROOT/study.AUDIT)['records']
    saved, = [r for r in records if r['segment_id'] == interval['identity']]
    assert details == saved['audit']
