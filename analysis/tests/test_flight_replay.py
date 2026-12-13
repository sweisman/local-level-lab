# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np
from lll import flight_local as local, ilvis0_shape as shape, ilvis0_stretch_checks as checks
from lll.ilvis0_exploratory import load_kernel
from test_ilvis0_measured_globe import _level_flight


def test_projection():
    a=np.array([[1.,1.],[0.,0.],[0.,0.]])
    q,p=local.inverse(a)
    assert q.shape==(3,1) and np.allclose(a@p@a,a)
    assert np.allclose(local.information(a,a,np.ones(3))['matrix'],0)
    assert np.allclose(local.information(a,np.eye(3),np.ones(3))['matrix'],np.diag([0,1,1]))


def test_frequency():
    e=local.reduction(np.arange(75.))
    assert np.allclose([sum(e[:4]),sum(e[4:7]),sum(e[7:])],np.arange(75.)@np.arange(75.))


def test_zero_field(tmp_path):
    v,t,g=_level_flight()
    model='sphere_still'
    kernel,_=load_kernel(tmp_path)
    original,_=shape.load_tangent(tmp_path)
    calls=[]
    problem,x=checks.build_problem(v,t,g,checks.receiver_covariance(t,g),
        dict(model=model,case='profiled_removal',offset_dph=3.),kernel=kernel,tangent=original,
        reserve=lambda **work:calls.append(work))
    expected,j,_=problem.prediction_tangent(x,model)
    probe=local.field_probe(tmp_path,original)
    problem.tangent_kernel=probe
    actual,deriv,_=problem.prediction_tangent(x,model)
    assert np.array_equal(expected,actual) and np.array_equal(j,deriv)
    direction=np.array([.7,-.2,.9])
    problem.tangent_kernel=local.field_probe(tmp_path,original,direction)
    positive=problem.prediction_tangent(x,model)[0]
    problem.tangent_kernel=local.field_probe(tmp_path,original,-direction)
    change=(positive-problem.prediction_tangent(x,model)[0])/2
    metric=local.physical_metric(g)
    assert np.allclose(change*metric,(probe.columns@direction).reshape(-1,3)*metric,rtol=.002,atol=2e-7)
    assert len(calls)==4


def test_readonly_control(tmp_path,monkeypatch):
    import json
    from types import SimpleNamespace
    from lll import flight_replay as app
    v,t,g=_level_flight()
    kernel,_=load_kernel(tmp_path)
    tangent,_=shape.load_tangent(tmp_path)
    fn,setter,_=local.measured.load_measured(tmp_path)
    charges=[]
    reserve=lambda **c:charges.append(c)
    problem,x=local.measured.build_measured(v,t,g,3.,local.measured.STANDARD,kernel=kernel,
                        function=fn,setter=setter,reserve=reserve)
    path,raw,_=problem.prediction_tangent(x,app.size.MODEL)
    base,z=checks.build_problem(v,t,g,checks.receiver_covariance(t,g),
        dict(model=app.size.MODEL,case='profiled_removal',offset_dph=3.),kernel=kernel,tangent=tangent,reserve=reserve)
    reference,j,_=base.prediction_tangent(z,app.size.MODEL)
    assert np.array_equal(path,reference) and np.allclose(-raw[:,-1]/4,j[:,-1])
    residual=problem.whiten(path-g)
    key='a'*24
    saved=dict(residual_sum_squares=float(residual@residual),normalized_parameters=x[:-3].tolist(),
               active_parameters=list(base.bounds.active[:-1]))
    case=dict(date='test',saved=saved,segment_id=key,**{k:1 for k in app.size.TASK_KEYS})
    fit=dict(saved,active_parameters=list(problem.bounds.active),normalized_parameters=x.tolist())
    (tmp_path/'cases').write_text(json.dumps(dict(cases=[case])))
    (tmp_path/'endpoints').write_text(json.dumps({t['identity']:fit for t in app.size.tasks(dict(cases=[case]))}))
    monkeypatch.setattr(app.recoverable,'project_root',lambda d:tmp_path)
    monkeypatch.setattr(app.size.known,'load_stretch',lambda *args:(v,t,g,{}))
    monkeypatch.setattr(app.phases,'kernels',lambda c:dict(kernel=kernel,tangent=tangent,reserve=reserve))
    ctx=SimpleNamespace(input_path=lambda k:tmp_path/k,root=tmp_path,shard=0,charge=reserve,
                         save=lambda name,obj:json.dumps(obj,allow_nan=False))
    for full,n in [(True,7),(False,4)]:
        charges.clear()
        assert app._evaluate(dict(identity=key,control=full),ctx)['passed']
        assert sum(c.get('native_calls',0) for c in charges)==n
