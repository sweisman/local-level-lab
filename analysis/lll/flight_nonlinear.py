# SPDX-License-Identifier: AGPL-3.0-or-later
"""Independent one-dimensional calibration, orientation and antenna trajectory control."""
import json
from pathlib import Path
import sys

import numpy as np
from .flight_review import stage,DOC
from .flight_solver import METHODS
from .studies import recoverable

PARENT=DOC+'followup-results.json'
FACTORS=np.array([100,20,.05,.25,.15,np.pi/18,np.pi/216000,10.])
TRUTHS={'interior':[.02,-.01,.04,.01,-.015,.015,-.1,.15],
        'edge':[-.02,.01,-.95,-.10,.09,-.03,.94,-.96]}


def integrate(a):
    return np.cumsum(np.cumsum(a,axis=0)-.5*a,axis=0)


class Vertical:
    active=('position_z','velocity_z','gravity_delta','accel_bias_z','accel_gain_z',
            'attitude_y','gyro_bias_y','lever_x')

    def __init__(self,motion,calibration,noisy):
        self.bounds=self
        self.calls=0
        self.t=np.arange(1.,401.)
        mid=self.t-.5
        alpha={'light':.004,'strong':.05}[motion]
        self.pitch=lambda t:alpha*(np.sin(.113*t)+.35*np.cos(.071*t))
        self.truth=np.array(TRUTHS[calibration])
        _,_,g,b,k,tilt,drift,_=self.truth*FACTORS
        force=9.81+g+.06*np.cos(.088*mid)+.022*np.sin(.201*mid)
        self.sensor=b+(1+k)*force/np.cos(self.pitch(mid)+tilt+mid*drift)
        self.clean=self.predict(self.truth)[0]
        self.target=self.clean+noisy*.03*np.random.default_rng(81375).normal(size=len(mid))

    def decode(self,x):
        if x.shape!=(8,) or not np.isfinite(x).all() or max(abs(x))>1:
            raise ValueError('invalid normalized settings')
        return dict(zip(self.active,(x*FACTORS).tolist()))

    def predict(self,x):
        z,v,g,b,k,tilt,drift,lever=x*FACTORS
        t=self.t
        mid=t-.5
        angle=self.pitch(mid)+tilt+mid*drift
        final=self.pitch(t)+tilt+t*drift
        rate=(self.sensor-b)/(1+k)
        accel=rate*np.cos(angle)-9.81-g
        path=z+t*v+integrate(accel)+lever*np.sin(final)
        ones=np.ones(len(t))
        changes=np.column_stack([-ones,-np.cos(angle)/(1+k),-rate*np.cos(angle)/(1+k),
                                 -rate*np.sin(angle),-rate*np.sin(angle)*mid])
        j=integrate(changes)
        j[:,3]+=lever*np.cos(final)
        j[:,4]+=lever*t*np.cos(final)
        return path,np.column_stack([ones,t,j,np.sin(final)])*FACTORS

    def residual_tangent(self,x,model):
        if self.calls>=200:
            raise ValueError('maximum evaluations exceeded')
        self.calls+=1
        path,j=self.predict(x)
        return (path-self.target)/.03,j/.03,0


def search(problem,method,start):
    x=start*.01*(-1.)**np.arange(8)
    fit=METHODS[method](problem,'height',start=x,maximum_evaluations=200)
    path=problem.predict(np.array(fit['normalized_parameters']))[0]
    cost=float(np.sum(((path-problem.target)/.03)**2))
    reference=float(np.sum(((problem.clean-problem.target)/.03)**2))
    replay=abs(cost-fit['residual_sum_squares'])<=1e-6*max(1.,cost)
    passed=bool(fit['converged'] and fit['exact_projected_gradient_relative']<=1e-4 and replay
                and cost<=reference+max(1e-7,reference*1e-6))
    return dict(passed=passed,cost=cost,reference=reference,replayed=bool(replay),
                stopped=fit['converged'],evaluations=problem.calls+1,reason=fit['message'],
                path=path.tolist(),height_rms=float(np.sqrt(np.mean((path-problem.clean)**2))),
                relative_gradient=fit['exact_projected_gradient_relative'],point=fit['normalized_parameters'])


def judge(a,b):
    gap=float(np.sqrt(np.mean((np.array(a['path'])-b['path'])**2)))
    agree=abs(a['cost']-b['cost'])<=1e-6*max(1.,a['cost'],b['cost'])
    accurate=max(a['height_rms'],b['height_rms'])<=.01
    return dict(passed=bool(a['passed'] and b['passed'] and agree and gap<=.01 and accurate),
                cost_agrees=agree,path_gap_m=gap,accurate=accurate)


def _evaluate(task,context):
    recoverable.project_root(context.root)
    parent=json.loads(context.input_path('parent').read_bytes())
    if not parent['results']['solver']['data']['eligible_for_nonlinear_software_controls']:
        raise ValueError('linear control gate failed')
    context.charge(bound_calls=1,bound_steps=201)
    problem=Vertical(task['motion'],task['calibration'],task['noisy'])
    result=search(problem,task['method'],task['start_index'])
    context.save('diagnosis.json',result)
    return dict(passed=result['passed'],scientific_decision='abstain',observed_fit_starts=0,
                evaluations=result['evaluations'])


evaluate=recoverable.guarded(_evaluate)


def tasks():
    return [dict(identity=f'{motion}-{calibration}-{noise}-{method}-{start}',input_key='parent',
                 motion=motion,calibration=calibration,noisy=noise,method=method,start_index=start,
                 limits=dict(native_calls=0,packet_visits=0,bound_calls=1,bound_steps=201))
            for motion in ['light','strong'] for calibration in TRUTHS for noise in [0,1]
            for method in METHODS for start in [0,1]]


if __name__=='__main__':
    print(stage(sys.argv[1],'nonlinear','analysis/lll/flight_nonlinear.py',
        ['test_derivative','test_integral','test_pair','test_inventory'],
        'Generated nonlinear vertical software controls, no observed trials',dict(parent=PARENT),tasks()))
