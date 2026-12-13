# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np
import pytest
from lll import flight_height as h
from lll.ilvis0_exploratory import load_kernel
from lll.ilvis0_shape import load_tangent
from test_ilvis0_measured_globe import _level_flight


def test_bands():
    t=np.arange(240)
    low=1+np.cos(t*np.pi/30)
    high=np.sin(t*np.pi/10)
    assert np.allclose(h.slow(low+high),low)
    assert h.match(low,low/2,-low/2)['qualifies']
    assert not h.match(low,low/2,low/2)['qualifies']


def test_families():
    j=np.arange(720.).reshape(360,2)
    result=h.traces(['position_z','lever_y'],j,[.1,-.1])
    assert np.allclose(result['total'],-.1)
    assert np.allclose(result['position_z']+result['lever'],result['total'])
    with pytest.raises(ValueError):
        h.traces(['invalid'],j[:,:1],[0.])


def test_reduction():
    rng=np.random.default_rng(17)
    j=rng.normal(size=(90,8))
    physical=rng.normal(size=(90,8))
    y=rng.normal(size=90)
    x=rng.normal(size=8)
    compressed=h.reduce_design(j,physical,y)
    assert np.isclose(np.linalg.norm(j@x-y),np.linalg.norm(compressed['objective']@np.r_[x,-1]))
    assert np.allclose(h.local.rms(physical@x),[np.linalg.norm(a@x) for a in compressed['axes']])


def test_height_control(tmp_path):
    v,t,g=_level_flight()
    kernel,_=load_kernel(tmp_path)
    tangent,_=load_tangent(tmp_path)
    fn,setter,_=h.measured.load_measured(tmp_path)
    charges=[]
    kernels=dict(kernel=kernel,tangent=tangent,reserve=lambda **c:charges.append(c))
    problem,x=h.measured.build_measured(v,t,g,3.,h.measured.STANDARD,kernel=kernel,
                                  function=fn,setter=setter,reserve=kernels['reserve'])
    key='b'*24
    anchor=dict(active_parameters=list(problem.base.bounds.active),normalized_parameters=x[:-3].tolist())
    case=dict(segment_id=key,saved=anchor,**{k:1 for k in h.size.TASK_KEYS})
    prior=dict(endpoints={},modes={name:dict(controls={}) for name in h.checks.CASES},noise_scale=.03)
    endpoints={}
    for label,point in [('standard',x),('low',x.copy()),('high',x.copy())]:
        if label!='standard':
            point[8]=-.01 if label=='low' else .01
            endpoints[f'{key}-3dph-{label}']=dict(active_parameters=list(problem.bounds.active),normalized_parameters=point)
        residual=problem.whiten(problem.prediction_tangent(point,h.size.MODEL)[0]-g)
        prior['endpoints'][label]=dict(cost=residual@residual,energy=h.local.reduction(residual))
    old=np.random.default_rng(int(key[:16],16)).normal(size=g.size)*.03
    for model in h.checks.MATCHED_MODELS:
        b,p=h.checks.build_problem(v,t,g,h.checks.receiver_covariance(t,g),
            dict(model=model,offset_dph=3.,case='profiled_removal'),**kernels)
        raw=b.prediction_tangent(p,model)[1]
        for mode,profile in h.checks.CASES.items():
            last=None if profile else -1
            step=h.local.inverse(b.whiten_columns(raw)[:,:last])[1]@old
            rms=h.local.rms((raw[:,:last]@step).reshape(-1,3)*h.local.physical_metric(g))
            prior['modes'][mode]['controls'][model]=dict(all=dict(draws=dict(full=dict(error_m=rms))))
    charges.clear()
    height,standard,point=h.diagnose(problem,case,endpoints,prior)
    assert len(height['starts'])==2
    assert len(h.controls(key,prior,v,t,g,kernels,standard,point))==8
    assert len(charges)==6
