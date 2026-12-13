# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np
import pytest
from lll.flight_solver import solve,LocalControl
from lll.flight_followup import endpoints,height_summary,solver_summary


def test_partition():
    start=dict(slow_height=.4,comparisons=dict(total=dict(qualifies=True,mismatch=.01,gain_error=.01)))
    rows={i:dict(date=i,height=dict(starts=dict(low=start,high=start))) for i in range(27)}
    old={i:[.25]*4+[.2,.3,.5,.7,.3] for i in rows}
    out=height_summary(rows,old)
    assert np.allclose(out['mean'],[1,.4,.1,.3,.2])
    assert np.allclose(out['omit_one'],[.4,.4])
    old[1][0]=.125
    with pytest.raises(ValueError):
        height_summary(rows,old)


def test_endpoints():
    row=solve(LocalControl(None),'bounded',0)
    endpoints([row],LocalControl(None))
    with pytest.raises(ValueError):
        endpoints([dict(row,rms=[0,0,0])],LocalControl(None))


def test_inventory():
    with pytest.raises(ValueError):
        solver_summary({},{})

    # Every generated case must retain one projection and four distinct searches.
    design=dict(names=['a','b'],point=[.4,0.],objective=[[1.,0.,1.],[0.,1.,.3],[0.,0.,1.]],
                axes=np.stack([np.eye(2)]*3))
    height={str(i):dict(designs={str(j):design for j in range(8)}) for i in range(9)}
    results={}
    for case in [f'{i}-{j}' for i in range(9) for j in range(8)]+['ambiguity']:
        for method in ['free','bounded','trust']:
            if method=='free' and case=='ambiguity':
                continue
            for start in range(1 if method=='free' else 2):
                control=LocalControl(None if case=='ambiguity' else design)
                results[len(results)]=dict(solve(control,method,start),case_id=case,method=method,start_index=start)
    output=solver_summary(height,results)
    assert output['comparable_agree']==72
    assert output['free']['feasible']==0
    assert output['methods']['bounded']['stopped']==144
    assert output['ambiguity']['trust']['rejected_as_required']
