# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np
import pytest

from lll import flight_rotation_frame as f


def test_translation():
    _,x,y=f.motion([6,7,1],.3,np.array([11,18,3]))
    extra=np.arange(9).reshape(3,3)**2
    np.testing.assert_allclose(f.read_force((x+extra,y+extra),.3),f.read_force((x,y),.3),atol=1e-12)


def test_all_entries_free():
    m=np.array([[5,7,0],[1,3,-2],[-1,0,2.]])
    np.testing.assert_allclose(f.response(3*m.T+1,-3*m.T+1,3.),m)
    with pytest.raises(ValueError):
        f.response(m,m,0)


def test_rate_sign():
    def value(sign):
        return np.array(f.experiment([0,0,sign*7],.4,False)['matrix_per_s'])
    a=value(1)
    assert a[1,0]>0 and a[0,1]<0
    np.testing.assert_allclose(a,-value(-1),atol=1e-13)


def test_convergence():
    a,b=[f.experiment([100,20,-80],dt,False)['max_gap_per_s'] for dt in (4.,2.)]
    assert 3.99 < a/b < 4.01


def test_zero_denominator():
    a=f.experiment([0.,0.,0.],.4,False)
    assert a['multiplier'] is None and a['consistent']


def test_sensor_error():
    a=f.experiment([8.,-4.,0.],.3,True)
    assert a['multiplier']==pytest.approx(2.) and not a['consistent']
