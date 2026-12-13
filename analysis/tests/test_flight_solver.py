# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np
import pytest
from lll.flight_solver import LocalControl,solve,pair,METHODS


def example():
    return LocalControl(dict(names=['a','b'],point=[.4,0.],objective=[[1.,0.,1.],[0.,1.,.3],[0.,0.,1.]],
                             axes=np.stack([np.eye(2)]*3)))


def test_free():
    free=solve(example(),'free',0)
    assert not free['feasible'] and free['calls']==1
    for method in METHODS:
        a,b=[solve(example(),method,i) for i in range(2)]
        assert np.isclose(a['cost'],1.16)
        assert pair(example(),a,b)['qualified']
        assert a['contacts']==['a']
        assert max(a['rms'])<max(free['rms'])


@pytest.mark.parametrize('method',list(METHODS))
def test_ambiguous(method):
    a,b=[solve(LocalControl(None),method,i) for i in range(2)]
    check=pair(LocalControl(None),a,b)
    assert a['converged'] and b['converged'] and check['cost_difference']<=1e-6
    assert not check['qualified'] and np.isclose(max(check['axis_rms']),.1)


def test_path_gate():
    a=solve(example(),'bounded',0)
    assert not pair(example(),a,dict(a,converged=False))['qualified']
    assert not pair(example(),a,dict(a,cost=a['cost']+.01))['qualified']
    assert not pair(example(),a,dict(a,point=[.9,.3]))['qualified']


def test_precharge(tmp_path,monkeypatch):
    from types import SimpleNamespace
    from lll import flight_solver as solver
    design=tmp_path/'design'
    design.write_text('null')
    events=[]
    monkeypatch.setattr(solver.recoverable,'project_root',lambda d:d)
    def stop(**work):
        events.append(work)
        raise RuntimeError('no allowance')
    ctx=SimpleNamespace(root=tmp_path,input_path=lambda key:design,charge=stop)
    monkeypatch.setattr(solver,'solve',lambda *args:pytest.fail('started before charging'))
    with pytest.raises(RuntimeError,match='no allowance'):
        solver._evaluate(dict(method='bounded',input_key='a',start_index=0),ctx)
    assert events==[dict(bound_calls=1,bound_steps=201)]
