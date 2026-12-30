# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np
import pytest

from lll import flight_rotation_link as study
from lll import rotation_pair as p


def solved(g,f):
    return (p.solve(p.gyro_system(*p.gyro_records(g,'exact',7))),
            p.solve(p.force_system(*p.flight_records(f,'exact',7))))


def test_null():
    a,b = solved(p.ZERO,p.ZERO)
    assert (a['rank'],b['rank']) == (9,12)
    np.testing.assert_allclose([a['coefficients'][:3],b['coefficients'][:3]],0,atol=1e-8)


def test_unrelated_vectors():
    g,f = [-4.,1.8,2.5],[0.,-7.9,-.23]
    a,b = solved(g,f)
    np.testing.assert_allclose(a['coefficients'][:3],g,atol=1e-9)
    np.testing.assert_allclose(b['coefficients'][:3],f,atol=1e-9)


def test_independent_inversions():
    a,b = solved(p.ZERO,p.VECTOR)
    c,d = solved(p.VECTOR,p.VECTOR)
    e,f = solved(p.VECTOR,p.ZERO)
    assert b == d and c == e and a!=c and b!=f


def test_mismatch():
    g,f = (1.,2.,3.),(1.,2.,-3.)
    later = p.flight_records(f,'exact',15,held=True)
    result = p.forecast(*solved(g,f),later)
    assert not result['consistent'] and result['rms']['force']['vector'] < 1e-12
    assert result['rms']['gyro']['vector'] > .005
    assert p.forecast(*solved(f,f),later)['consistent']


def test_unidentifiable():
    a = study.fit('gyro','equal','exact',3,True)
    b = study.fit('force','equal','exact',3,True)
    for x in (a,b):
        assert x['passed'] and x['rank'] < x['columns'] and x['coefficients'] is None
    with pytest.raises(ValueError):
        p.forecast(a,b,None)


def test_no_leak():
    a,b = solved(p.VECTOR,p.ZERO)
    before = list(b['coefficients'])
    test = list(p.flight_records(p.ZERO,'exact',0,held=True))
    first = p.forecast(a,b,test)
    test[-1][:,2] += .08
    second = p.forecast(a,b,test)
    assert b['coefficients'] == before and first['predicted_ned'] == second['predicted_ned']
    assert first['rms']['force']['vector'] < second['rms']['force']['vector']


def test_shared_error():
    rows = {f'example-{k}':{'data':study.fit(k,'null','shared',7,False)} for k in ('gyro','force')}
    y = study.score(rows,'example','null','shared',7)
    assert y['consistent'] and not y['recovered'] and not y['passed']
    np.testing.assert_allclose(y['gyro_dph'],[-3,6,2],atol=1e-9)


def test_incomplete():
    t, body, v, a, y = p.flight_records(p.VECTOR,'exact',7)
    with pytest.raises(ValueError):
        p.force_system(t,body,v[:-1],a,y)
    with pytest.raises(ValueError):
        p.force_system(t,-body,v,a,y)
    with pytest.raises(ValueError):
        p.gyro_system(t[::-1],body,y)


def test_held_order():
    earlier = p.flight_records(p.ZERO,'exact',17)
    later = p.flight_records(p.ZERO,'exact',17,held=True)
    assert earlier[0][-1]<later[0][0]
    assert (abs(later[2][:,:2])>50).all()


def test_inventory():
    a,b = study.tasks(False),study.tasks(True)
    assert len({r['identity'] for r in a}) == len(a) == 146
    assert len({r['identity'] for r in b}) == len(b) == 72
    assert sum(r['limits']['bound_steps'] for r in a) == 146*16
    assert sum(r['limits']['bound_steps'] for r in b) == 72*8
