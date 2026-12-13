# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np
import pytest
from lll.flight_joint import solve,best,inventory


def test_identifiable():
    h=np.diag([4.,9.,16.])
    r=solve(h,np.array([0.,9.,0.]))
    assert np.allclose(r['se'],[.5,1/3,.25])
    assert np.allclose(r['noiseless'],np.eye(3))
    assert np.allclose(r['noisy_zero'],[0,1,0])


def test_confounded():
    h=np.eye(3)
    result=solve(np.block([[h,-h],[-h,h]]),np.zeros(6))
    assert result['rank']==3 and result['se']==[None]*6
    with pytest.raises(ValueError):
        solve(-h,np.zeros(3))


def test_cost_tie():
    assert best({'a':.1,'b':.10000001})=='tie'
    assert best({'a':.1,'b':.2})=='a'


def test_invalid_inventory():
    with pytest.raises(ValueError):
        inventory(dict(paths={'results':{}},inventory={'results':{'selection':{'data':{'originals':[]}}}},
                       real={'rows':[]}),[])
