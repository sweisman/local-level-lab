# SPDX-License-Identifier: AGPL-3.0-or-later
from pathlib import Path

import numpy as np
import pytest

from lll import ilvis0_recovered_fits as study
from lll.ilvis0_exploratory import load_kernel
from test_ilvis0_shape import problem as generated_problem


def test_exact_grid_and_repeat_start():
    tasks = study.fit_tasks(Path(__file__).resolve().parents[2])
    assert len(tasks)==len({r['identity'] for r in tasks})==128
    assert len({r['segment_id'] for r in tasks})==16
    assert all(r['primary'] is None and r['limits']['native_calls']==201 for r in tasks)
    np.testing.assert_array_equal(study.repeat_start([-1,0,1]),[-.99,-.01,.99])
    with pytest.raises(ValueError):
        study.repeat_start([float('nan')])


def test_known_trajectory_primary_and_repeat(tmp_path):
    kernels = load_kernel(tmp_path)[0],study.shape.load_tangent(tmp_path)[0]
    problem = generated_problem(kernels,profile=False,all_parameters=False)
    truth = np.array([.15,-.2])
    model = 'flat_still'
    problem.gps = problem.predict(truth,model)
    first,one = study.fit_track(problem,np.zeros(2),model)
    second,two = study.fit_track(problem,study.repeat_start(first['normalized_parameters']),model)
    assert study.compare(first,second,one,two)['qualified']
    for fit in (first,second):
        np.testing.assert_allclose(fit['normalized_parameters'],truth,atol=2e-5)
        assert fit['evaluations']<=201 and fit['endpoint_replay_agrees']


def test_repeat_rejects_bad_cost_epoch_track_or_convergence():
    track = dict(times_s=[1.],gps=[[0.,0.,0.]],predicted=[[0.,0.,0.]])
    fit = dict(residual_sum_squares=1.,converged=True,exact_projected_gradient_relative=0.,
               endpoint_replay_agrees=True)
    for change in (dict(converged=False),dict(residual_sum_squares=1.001),
                   dict(exact_projected_gradient_relative=.00011),dict(endpoint_replay_agrees=False)):
        assert not study.compare(fit,dict(fit,**change),track,track)['qualified']
    assert not study.compare(fit,fit,track,dict(track,predicted=[[0.,0.,.01001]]))['qualified']
    assert study.compare(fit,fit,track,dict(track,predicted=[[0.,2*np.pi,.01]]))['qualified']
    with pytest.raises(ValueError,match='receiver epochs'):
        study.compare(fit,fit,track,dict(track,times_s=[2.]))


def test_incomplete_comparison_withholds_rotation():
    rows = [dict(case=f['case'],model=f['model'],agreement=dict(qualified=True),
            primary=dict(model=f['model'],converged=True,exact_projected_gradient_relative=0.,
                         residual_sum_squares=3. if f['model']=='flat_still' else 1.)) for f in study.info.GRID]
    assert study.interpretation(rows)['conditional_shape_preference']=='globe'
    rows[-1]['agreement']['qualified'] = False
    assert study.interpretation(rows)['rotation_diagnostics'] is None
