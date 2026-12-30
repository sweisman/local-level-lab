# SPDX-License-Identifier: AGPL-3.0-or-later
"""C09. Recover a free velocity response from inertial positions alone."""
import sys

import numpy as np
from scipy.spatial.transform import Rotation

from .flight_review import DOC, stage
from .ilvis0_forward import log, skew
from .studies import recoverable

UNIT = np.pi/648000
AXES = ((0.,0.,0.), (9.,-3.,-11.), (-9.,3.,11.), (-6.,4.,8.), (0.,0.,12.))
TESTS = ['test_translation', 'test_all_entries_free', 'test_rate_sign', 'test_convergence',
         'test_zero_denominator', 'test_sensor_error']
SPEED = 120.
PROBES = np.array([[78.,115.,1.],[-64.,93.,-2.],[14.,-197.,.5],[-90.,-44.,0.]])


def motion(axis, dt, velocity):
    """Observer and crossing paths in nonrotating Cartesian coordinates."""
    t = np.array([-dt,0.,dt])
    frames = Rotation.from_rotvec(t[:,None]*np.array(axis)*UNIT).as_matrix()
    origin = np.array([4.,1.,3.])+t[:,None]*[.5,3.,0.]+.5*t[:,None]**2*[.03,-.02,.01]
    # Both paths pass the same point at t=0, with identical relative acceleration.
    common = [2.,3.,-1.]+.5*t[:,None]**2*[.4,.1,-.2]
    fixed = origin+np.einsum('nij,nj->ni',frames,common)
    moving = origin+np.einsum('nij,nj->ni',frames,common+t[:,None]*velocity)
    return frames, fixed, moving


def read_gyro(frames, dt):
    return log(frames[0].T@frames[2])/(2*dt)


def read_force(paths, dt):
    fixed, moving = paths
    def acceleration(r):
        return (r[0]-2*r[1]+r[2])/dt**2
    return acceleration(moving)-acceleration(fixed)


def response(positive, negative, speed):
    """Unconstrained 3-by-3 slopes. No angular vector, cross product or symmetry assumed."""
    if speed<=0 or not np.isfinite(speed) or positive.shape!=(3,3) or negative.shape!=(3,3):
        raise ValueError('three matched axis pairs required')
    return (positive-negative).T/(2*speed)


def experiment(axis, dt, contaminated):
    def measure(v):
        _, fixed, moving = motion(axis,dt,v)
        observed = read_force((fixed,moving),dt)
        if contaminated:
            observed[0] += 1e-5*v[0]
        return observed
    frames, _, _ = motion(axis,dt,np.zeros(3))
    angular = read_gyro(frames,dt)
    plus, minus = [np.array([measure(v) for v in sign*SPEED*np.eye(3)]) for sign in (1,-1)]
    matrix = response(plus,minus,SPEED)
    # Only now compare the angular measurement with all nine observed coefficients.
    unit = skew(angular)
    target = 2*unit
    denom = float(np.sum(unit**2))
    factor = None if denom==0 else float(np.sum(matrix*unit)/denom)
    observed = np.array([measure(v) for v in PROBES])
    predicted = PROBES@target.T
    gap = float(np.max(abs(target-matrix)))
    held = float(np.max(abs(predicted-observed)))
    matches = gap<1e-12 and held<2e-10 and (factor is None or abs(factor-2)<1e-8)
    return dict(axis_dph=axis, dt=dt, contaminated=contaminated, gyro_dph=(angular/UNIT).tolist(),
                matrix_per_s=matrix.tolist(), predicted_per_s=target.tolist(), multiplier=factor,
                max_gap_per_s=gap, max_held_mps2=held, consistent=matches,
                passed=bool(matches != contaminated))


def tasks():
    return [dict(identity=f'axis-{i}-step-{j}-error-{int(error)}',input_key='plan',
                 axis=list(axis),dt=dt,contaminated=error,
                 limits=dict(native_calls=0,packet_visits=0,bound_calls=1,bound_steps=11))
            for i,axis in enumerate(AXES) for j,dt in enumerate((.5,.25)) for error in (False,True)]


def _evaluate(task,context):
    recoverable.project_root(context.root)
    context.charge(bound_calls=1,bound_steps=11)
    out = experiment(task['axis'],task['dt'],task['contaminated'])
    context.save('diagnosis.json',out)
    return dict(passed=out['passed'], scientific_decision='abstain',observed_fit_starts=0)


evaluate = recoverable.guarded(_evaluate)


if __name__ == '__main__':
    print(stage(sys.argv[1], 'rotation-frame', 'analysis/lll/flight_rotation_frame.py', TESTS,
        'C09 generated inertial-coordinate controls only. No observed fits.', {}, tasks(),
        workers=1,wall=90,recovery_request=DOC+'rotation-recovery-request.json'))
