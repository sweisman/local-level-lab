# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np
from lll.flight_nonlinear import Vertical,integrate,judge,tasks


def test_derivative():
    problem=Vertical('strong','edge',1)
    point=np.linspace(-.4,.5,8)
    jac=problem.predict(point)[1]
    for i in range(8):
        h=np.zeros(8,dtype=complex)
        h[i]=1e-25j
        assert np.allclose(problem.predict(point+h)[0].imag/1e-25,jac[:,i],rtol=1e-10,atol=1e-9)


def test_integral():
    t=np.arange(1,17)
    assert np.array_equal(integrate(np.full(16,2.)),t*t)
    x=np.arange(16)/8.
    assert np.allclose(integrate(x),[sum((i-j-.5)*x[j] for j in range(i)) for i in t])


def test_pair():
    one=dict(cost=2.,path=[0.,0.],height_rms=.001,passed=True)
    assert judge(one,one)['passed']
    for change in [dict(cost=2.01),dict(path=[.02,.02]),dict(height_rms=.02),dict(passed=False)]:
        assert not judge(one,dict(one,**change))['passed']


def test_inventory():
    rows=tasks()
    assert len(rows)==len({r['identity'] for r in rows})==32
    assert sum(t['limits']['bound_steps'] for t in rows)==32*201
