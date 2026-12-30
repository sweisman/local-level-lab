# SPDX-License-Identifier: AGPL-3.0-or-later
"""Cross-check saved results only, including the intentionally failed controls."""
import json

import pytest

from lll import rotation_prediction_report as report


def test_evidence_checks():
    phases = report.verified()
    stats, gyro, rows = report.audit(phases)
    assert stats == json.loads((report.ROOT/'rotation-prediction-summary.json').read_bytes())
    assert stats['packets'] == 2684806 and len(gyro) == 54
    assert len({r['segment'] for r in gyro}) == 27
    assert stats['max_error'] < 1e-9
    assert sum(r['gyro_pass'] for r in rows) == 63
    assert sum(r['force_pass'] for r in rows) == 36
    assert [stats['controls'][k]['passed'] for k in ('exact','small','stress','shared')] == [9,27,0,0]
    assert stats['controls']['stress']['false_negative'] == 9
    assert stats['frame']['passed'] == 20
    for r in phases['frame'].values():
        assert r['consistent'] != r['contaminated']
        assert (r['multiplier'] is None) == (r['axis_dph']==[0.,0.,0.])
    for r in phases['link'].values():
        assert r['degenerate'] == (r['rank'] < r['columns'])
    for key, r in phases['check'].items():
        assert r['consistent'] == (r['difference_dph'] < 1 and r['rms']['gyro']['vector'] < .0015)
        assert r['correct'] == (r['consistent'] == r['expected'])
        assert len(r['measured_ned']) == len(r['predicted_ned']) == 8
    phases['check']['null-shared-0']['gyro_dph'][2] += 1
    with pytest.raises(ValueError,match='training and prediction'):
        report.audit(phases)
