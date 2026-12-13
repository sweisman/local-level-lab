# SPDX-License-Identifier: AGPL-3.0-or-later
import pytest
from lll.flight_selection import classify, predict, transfer


def test_disagreement():
    fit=dict(residual_sum_squares=2,converged=True,endpoint_replay_agrees=True,exact_projected_gradient_relative=0)
    agreement=dict(qualified=False,relative_cost_difference=0,track_rms_neu_m=[0,.011,0])
    row=dict(primary=fit,repeat=fit,agreement=agreement)
    assert classify(row)=='track'
    agreement['qualified']=True
    with pytest.raises(ValueError):
        classify(row)


def test_holdout():
    rows=[dict(date=k,passes=p,x=1) for k,p in [('a',8),('a',8),('b',0)]]
    assert predict(rows,['x'])['fraction_mae']==1


def test_transfer_grid():
    rows=[dict(segment_id=str(i),date=str(i),imu_type=6,allowance_dph=a,
          **{m+'_'+k:v for m in ('globe','disc','disc_field') for k,v in
             [('offset_right_dph',i),('predicted_right_dph',i),('met_stopping_check','True')]})
          for a in [10,30] for i in range(29)]
    result=transfer(dict(fast=rows,slow=[],original=rows,legs=[]))
    assert len(result)==6 and result[-1]['mae']['geometry']==0
    assert result[0]['rows'][0]['common']==14.5
