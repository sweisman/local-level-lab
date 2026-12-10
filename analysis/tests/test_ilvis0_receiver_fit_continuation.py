# SPDX-License-Identifier: AGPL-3.0-or-later
from copy import deepcopy
import json
from types import SimpleNamespace

import numpy as np
import pytest

from lll import ilvis0_receiver_fit_continuation as follow
from lll import ilvis0_control_shards as runner
from test_ilvis0_shape import problem as generated_problem


def sample():
    task = dict(identity='control', segment_id='seg', origin='model', known_cost=10.,
                endpoints=[dict(round=1,residual_sum_squares=10.),dict(round=3,residual_sum_squares=9.)],
                native_packets=7,limits=dict(native_calls=3,packet_visits=21,bound_calls=0,bound_steps=0))
    replay = dict(segment_id='seg',model='model',distinct_rounds=True,relative_cost_difference=.1,
                  endpoint_rms_m=[.01,.02,.03],rounds=[
                      dict(round=1,cost_ratio=1.,truth_rms_m=[.1,.2,.3]),
                      dict(round=3,cost_ratio=.9,truth_rms_m=[.2,.1,.3])])
    row = dict(result=dict(passed=False,scientific_decision='abstain',error_type='ValueError',
                           reason=follow.RECORD_ERROR),charged=task['limits'].copy(),
               artifacts={'artifacts/control/replay.json':'a'*64},envelope_sha256='b'*64)
    return task,row,replay


def test_only_the_exact_post_save_failure_is_accepted():
    task,row,replay = sample()
    assert follow.verify_replay(task,row,replay)['original_outcome']==row['result']
    for field,value in [('reason','saved endpoint cost differs'),('passed',True),('error_type','OSError')]:
        bad = deepcopy(row)
        bad['result'][field] = value
        with pytest.raises(ValueError):
            follow.verify_replay(task,bad,replay)
    for field,value in [('charged',dict(task['limits'],native_calls=2)),('artifacts',{})]:
        with pytest.raises(ValueError):
            follow.verify_replay(task,dict(row,**{field:value}),replay)


def test_replay_checks_costs_identities_and_all_three_axes():
    task,row,replay = sample()
    for changes in (dict(rounds=[]),dict(model='wrong'),dict(relative_cost_difference=.09),
                    dict(endpoint_rms_m=[.1,.1,float('nan')]),dict(distinct_rounds=False)):
        with pytest.raises(ValueError):
            follow.verify_replay(task,row,dict(replay,**changes))
    for k,v in [('round',4),('cost_ratio',1.2),('truth_rms_m',[.1,.1])]:
        bad=deepcopy(replay)
        bad['rounds'][1][k]=v
        with pytest.raises(ValueError):
            follow.verify_replay(task,row,bad)


def test_observed_results_meet_runner_contract(tmp_path,monkeypatch):
    study=follow.study
    from lll.ilvis0_exploratory import load_kernel
    kernels=load_kernel(tmp_path)[0],study.fits.shape.load_tangent(tmp_path)[0]
    problem=generated_problem(kernels,profile=False,all_parameters=False)
    fit=next(f for f in study.fits.info.GRID if f['model']=='flat_still' and f['case']=='unsubtracted')
    problem.gps=problem.predict(np.array([.15,-.2]),fit['model'])
    label=study.checks.label(fit)
    details={'provenance':{'segment_id':'sample'}}
    doc=tmp_path/'information.json'
    doc.write_text(json.dumps(dict(records=[dict(segment_id='sample',audit=details,
        profiles={label:dict(columns=dict.fromkeys(problem.bounds.active))})])))
    monkeypatch.setattr(study.audit,'audit',lambda *args:([],problem.gps_times,problem.gps,details))
    monkeypatch.setattr(study.phases,'kernels',lambda ctx:{})
    monkeypatch.setattr(study.checks,'build_problem',lambda *args,**kw:(problem,np.zeros(2)))
    monkeypatch.setattr(study.checks,'receiver_covariance',lambda *args:None)
    monkeypatch.setattr(runner,'_seal',lambda *args:args[4])
    primary=None
    for role in ('primary','repeat'):
        artifacts={}
        task=dict(identity='sample-'+label,interval={'identity':'sample'},fit=fit,primary=primary)
        ctx=SimpleNamespace(manifest={'scope':study.SCOPE[role]},root=tmp_path,shard=0,task=task,
                            _writable=lambda:None,artifacts=artifacts,finished=False,
                            input_path=lambda key:doc,save=artifacts.__setitem__)
        outcome=follow.evaluate(task,ctx)
        assert runner.TaskContext.finish(ctx,outcome)==outcome
        assert outcome['converged'] and outcome['observed_fit_starts']==1 and ctx.finished
        point=artifacts['fit.json']
        primary=dict(endpoint=point['normalized_parameters'],active=point['active_parameters'])
        assert set(artifacts)=={'fit.json','track.json'}
