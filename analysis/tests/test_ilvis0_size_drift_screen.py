# SPDX-License-Identifier: AGPL-3.0-or-later
import math
import numpy as np
import pytest
from lll import ilvis0_size_drift_screen as screen


def test_pitch_ramp_uses_interval_midpoints_and_preserves_integrated_angle():
    sample=screen.pitch_ramp(4,.005,.1)
    assert sample/(math.radians(.1)/3600*.005) == pytest.approx([-.75,-.25,.25,.75])
    assert np.array_equal(-sample,screen.pitch_ramp(4,.005,-.1))
    assert sum(sample)==pytest.approx(0,abs=1e-22)


def test_bounded_projection_keeps_all_columns_and_enforces_remaining_allowance():
    columns=np.array([[1.,0.],[0.,1.],[0.,0.]])
    step,cost=screen.bounded_projection(columns,np.array([-2.,-.2,3.]),np.array([.9,0.]))
    assert step==pytest.approx([.1,.2])
    assert cost==pytest.approx(1.9**2+3**2)
