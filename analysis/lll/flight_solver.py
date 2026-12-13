# SPDX-License-Identifier: AGPL-3.0-or-later
"""One generated local control search per sealed task."""
import json
from pathlib import Path
import sys

import numpy as np

from . import flight_local, ilvis0_shape, ilvis0_solver_boundary
from .flight_review import DOC, keep, stage
from .studies import recoverable
from .studies.artifacts import digest, encoded

METHODS={'trust':ilvis0_shape.fit_shape_candidate,'bounded':ilvis0_solver_boundary.fit_candidate}
TESTS=['test_free','test_ambiguous[trust]','test_ambiguous[bounded]','test_path_gate',
       'test_precharge','test_reboot_resume_skips_sealed_and_preserves_charges']
HEIGHT=DOC+'height-results.json'


class LocalControl:
    """Residual protocol used by both existing search implementations."""
    def __init__(self,design):
        self.bounds=self
        self.calls=0
        self.ambiguous=design is None
        if self.ambiguous:
            self.active=['horizontal','vertical']
            self.truth=np.array([.5,0.])
            self.axes=np.array([[[.1,0]],[[0,0]],[[0,1.]]])
        else:
            self.active=design['names']
            self.truth=np.array(design['point'])
            self.axes=np.array(design['axes'])
            objective=np.array(design['objective'])
            self.matrix=objective[:,:-1]
            self.noise=objective[:,-1]
            if (len(self.active)!=len(self.truth) or len(set(self.active))!=len(self.truth)
                    or self.matrix.shape!=(len(self.truth)+1,len(self.truth))
                    or self.axes.shape!=(3,len(self.truth),len(self.truth))
                    or not np.isfinite(objective).all() or not np.isfinite(self.axes).all()):
                raise ValueError('invalid reduced design')
        self.decode(self.truth)

    def decode(self,x):
        if not np.isfinite(x).all() or np.max(abs(x))>1 or x.shape!=self.truth.shape:
            raise ValueError('infeasible control settings')
        return dict(zip(self.active,x.tolist()))

    def residual_tangent(self,x,model):
        if self.calls>=201:
            raise ValueError('control allowance exhausted')
        self.calls+=1
        if self.ambiguous:
            return np.array([x[0]**2-.25,x[1],1.]),np.array([[2*x[0],0.],[0,1.],[0,0]]),0
        return self.matrix@(x-self.truth)-self.noise,self.matrix,0

    def rms(self,difference):
        return np.linalg.norm(self.axes@difference,axis=1).tolist()


def solve(control,method,start):
    if method=='free':
        _,pinv=flight_local.inverse(control.matrix)
        point=control.truth+pinv@control.noise
        stopped=True
        reason='direct projection'
        gradient=None
    else:
        if control.ambiguous:
            x=np.array([-.8 if start==0 else .8,.2])
        else:
            x=start*.01*(-1.)**np.arange(len(control.truth))
        fit=METHODS[method](control,'generated',start=x,maximum_evaluations=200)
        point=np.array(fit['normalized_parameters'])
        gradient=fit['exact_projected_gradient_relative']
        stopped=fit['converged'] and gradient<=1e-4
        reason=fit['message']
    residual=control.residual_tangent(point,'generated')[0]
    cost=float(residual@residual)
    feasible=bool(np.max(abs(point))<=1)
    replay=method=='free' or bool(np.isclose(cost,fit['residual_sum_squares'],atol=0,rtol=1e-6))
    ok=bool(stopped and replay and (method=='free' or feasible))
    return dict(point=point.tolist(),cost=cost,converged=ok,feasible=feasible,replayed=replay,
                calls=control.calls,reason=reason,gradient=gradient,
                rms=control.rms(point-control.truth),
                contacts=[k for k,x in zip(control.active,point) if abs(x)>=.999])


def pair(control,a,b):
    path=control.rms(np.array(a['point'])-np.array(b['point']))
    cost=abs(a['cost']-b['cost'])/max(1.,a['cost'],b['cost'])
    return dict(cost_difference=cost,axis_rms=path,
                qualified=a['converged'] and b['converged'] and cost<=1e-6 and max(path)<=.01)


def _evaluate(task,context):
    recoverable.project_root(context.root)
    method=task['method']
    design=json.loads(context.input_path(task['input_key']).read_bytes())
    control=LocalControl(design)
    limit=1 if method=='free' else 201
    context.charge(bound_calls=1,bound_steps=limit)
    row=solve(control,method,task['start_index'])
    if row['calls']>limit:
        raise ValueError('evaluation overrun')
    context.save('diagnosis.json',dict(row,method=method,case_id=task['case_id'],start_index=task['start_index']))
    return dict(passed=row['converged'],scientific_decision='abstain',observed_fit_starts=0,
                evaluations=row['calls'])


evaluate=recoverable.guarded(_evaluate)


def inventory(root,prepare=False):
    raw=(root/HEIGHT).read_bytes()
    completed=json.loads(raw)['results']
    if len(completed)!=27 or not all(r['result']['passed'] for r in completed.values()):
        raise ValueError('height evidence incomplete')
    cases={'ambiguity':None}
    for key,row in sorted(completed.items()):
        designs=row['data']['designs']
        if len(designs) not in (0,8):
            raise ValueError('incomplete model coverage')
        for label,design in sorted(designs.items()):
            cases[key+'-'+label]=design
    if len(cases)!=73:
        raise ValueError('72 controls required')
    tasks=[]
    inputs=dict(parent=DOC+'solver-parent.json')
    binding=encoded(dict(path=HEIGHT,sha256=digest(raw)))
    if prepare:
        keep(root/inputs['parent'],binding)
    if (root/inputs['parent']).read_bytes()!=binding:
        raise ValueError('different height receipt')
    for index,(case,design) in enumerate(cases.items()):
        key=f'case{index:03d}'
        name='data/ilvis0-solver-v1-inputs/'+key+'.json'
        if prepare:
            (root/name).parent.mkdir(exist_ok=True)
            keep(root/name,encoded(design))
        if (root/name).read_bytes()!=encoded(design):
            raise ValueError('changed design')
        inputs[key]=name
        for method in (['free'] if design is not None else [])+list(METHODS):
            for start in range(1 if method=='free' else 2):
                tasks.append(dict(identity=f'{key}-{method}-{start}',case_id=case,input_key=key,method=method,
                                  start_index=start,limits=dict(native_calls=0,packet_visits=0,bound_calls=1,
                                                               bound_steps=1 if method=='free' else 201)))
    return inputs,tasks


if __name__=='__main__':
    action=sys.argv[1]
    if action not in ('request','prepare','report'):
        raise SystemExit('Run frozen searches through lll.studies.')
    inputs,tasks=({},[]) if action=='request' else inventory(Path.cwd(),action=='prepare')
    print(stage(action,'solver','analysis/lll/flight_solver.py',TESTS,
          'Generated local box controls and equal-cost ambiguity, no observed fits',
          inputs,tasks,workers=2,wall=240,seeds=('analysis/tests/test_task_resume.py',)))
