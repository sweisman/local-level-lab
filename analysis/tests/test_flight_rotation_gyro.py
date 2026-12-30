# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np
import pytest

from lll import flight_rotation_gyro as gyro
from lll.ilvis0_forward import exp


def test_noncommuting():
    increments = np.array([[.1,.2,-.02],[-.4,.3,.12]])
    values = gyro.alternatives(increments, np.array([1.,.5]),np.eye(3))
    np.testing.assert_allclose(values[1]['end'],exp(increments[0])@exp(increments[1]),atol=1e-14)
    assert max(x['max_matrix_error'] for x in values) < 1e-13


def test_alternative_axes():
    start = exp(np.array([.1,.2,.3]))
    a, b, c = gyro.alternatives(np.eye(3),np.array([1.,3.,4.]),start)
    rot = exp(np.array([0.,0.,12*gyro.DPS*8]))
    np.testing.assert_allclose(rot@c['end'],b['end'],atol=1e-13)
    np.testing.assert_allclose(rot@b['end'],a['end'],atol=1e-13)


def test_reject_clock():
    with pytest.raises(ValueError):
        gyro.alternatives(np.eye(3),np.zeros(3),np.eye(3))
    with pytest.raises(ValueError):
        gyro.alternatives(np.eye(3),np.ones(3),-np.eye(3))


def test_zero_gyro():
    for row in gyro.alternatives(np.zeros((4,3)),np.full(4,900.),np.eye(3)):
        assert row['separation_deg'] == pytest.approx(abs(row['rate_dph']))


def test_prediction_sign():
    east = dict(latitude_deg=45,velocity_ned=[0.,200.,0.])
    r, = gyro.predict([east], 7)
    assert r[0] == pytest.approx(r[1]) and r[0] < 0
    np.testing.assert_allclose(gyro.predict([east],-7),[-np.array(r)])


def test_provenance():
    with pytest.raises(ValueError,match='reports differ'):
        gyro.sources(b'{}',dict(inputs={'controls':'x'}),[])
