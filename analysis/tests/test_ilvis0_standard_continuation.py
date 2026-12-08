# SPDX-License-Identifier: AGPL-3.0-or-later
from pathlib import Path

import pytest

from lll import ilvis0_standard_continuation as study


def test_exact_three_controls_and_both_comparators():
    cases = study.selected(Path(__file__).resolve().parents[2])
    assert tuple(c['date'] for c in cases) == study.DATES
    assert [c['saved']['converged'] for c in cases] == [False, True, False]
    assert all(set(c['free'])=={'low','high'} and len(c['saved']['active_parameters'])==26 for c in cases)
    assert [c['free']['low']/c['saved']['residual_sum_squares'] for c in cases] == pytest.approx(
        [.8692514,.9699565,.97999358],abs=1e-6)


def test_stopping_and_zero_gap():
    moving = dict(converged=False,normalized_parameters=[.2])
    assert study.stop_reason(2,True,[.1],moving)=='repeat of already stopped reference'
    assert study.stop_reason(2,False,[.2],moving)=='no progress'
    assert study.stop_reason(15,False,[.1],moving)=='round limit'
    assert study.stop_reason(2,False,[.1],dict(moving,converged=True))=='stopping check met'
    assert study.stop_reason(2,False,[.1],moving) is None
    assert study.gap(7,6,5)['fraction_closed']==.5
    assert study.gap(7,8,5)['fraction_closed']==-.5
    assert study.gap(7,6,7)['fraction_closed'] is None
