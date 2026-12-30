# SPDX-License-Identifier: AGPL-3.0-or-later
"""Independent angular and specific-force inversions for controlled crossings.

Coordinates are north, east, down. Angular vectors are in degrees/hour. An external
survey supplies attitude and trajectory, never inferred from the other channel.
"""
import math

import numpy as np
from scipy.spatial.transform import Rotation

from .ilvis0_forward import skew
from .ilvis0_receiver_force import evaluate_batch
from .models import radii, transport_rate

UNIT = math.pi/648000
ZERO = (0., 0., 0.)
VECTOR = (9., -3., -11.)
FIELDS = {
    'null': (ZERO, ZERO),
    'equal': (VECTOR, VECTOR),
    'equal_other': ((-6., 4., 8.), (-6., 4., 8.)),
    'gyro_only': (VECTOR, ZERO),
    'force_only': (ZERO, VECTOR),
    'reverse': (VECTOR, (-9., 3., 11.)),
    'horizontal_change': (VECTOR, (9., 2., -11.)),
    'vertical_change': (VECTOR, (9., -3., -6.)),
    'half_removed': ((4.5, -1.5, -5.5), VECTOR),
}
ERRORS = ('exact', 'small', 'stress', 'shared')
TRAIN, TEST = 16, 8
LAT = math.radians(40.)
HEIGHT = 1200.


def noise(rng, count):
    """Three-axis smooth correlated variation with unit marginal scale."""
    a = rng.normal(size=(count,3))
    for i in range(1, count):
        a[i] = .8*a[i-1]+.6*a[i]
    return a


def gyro_records(vector, error, seed, *, fixed=False):
    """A different instrument on a precision indexing table, four proper orientations."""
    rng = np.random.default_rng(100+seed)
    settings = np.array([[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]])
    order = [0,1,2,3,3,2,1,0]*2
    if fixed:
        order = [0]*TRAIN
    attitude = np.array([np.diag(settings[i]) for i in order],float)
    t = np.arange(TRAIN)/15
    signal = attitude@np.asarray(vector)
    # Deliberately indistinguishable shared model contamination in the negative control.
    if error == 'shared':
        signal += attitude@np.array([-3., 6., 2.])
    if error in ('small', 'stress'):
        scale = 1 if error == 'small' else 40
        signal += scale*(rng.normal(0, .03, signal.shape)+.04*noise(rng,TRAIN)
                         +signal*[.0002,-.0004,.0001])
    readings = signal+[.8,-1.4,.4]+t[:,None]*[.3,-.1,.2]
    return t, attitude, readings


def crossing_schedule(held, fixed_speed=False):
    if held:
        speeds = [145,225,185,145,225,185,145,225]
        headings = [45,225,135,315,225,45,315,135]
    else:
        headings = [0,180,180,0,90,270,270,90]*2
        speeds = [125]*8+[245]*8
    if fixed_speed:
        speeds = [185]*len(speeds)
    return np.asarray(speeds), np.radians(headings)


def flight_records(vector, error, seed, *, held=False, fixed_speed=False):
    """Independent trajectory/attitude instruments at repeated crossings of one point."""
    rng = np.random.default_rng(300+seed if held else 200+seed)
    speed, course = crossing_schedule(held, fixed_speed)
    count = len(course)
    i = np.arange(count)+(TRAIN if held else 0)
    t = i/15
    v = np.column_stack([speed*np.cos(course), speed*np.sin(course), np.zeros(count)])
    rm, rn = radii(LAT)
    rate = v/np.array([rm+HEIGHT, (rn+HEIGHT)*math.cos(LAT), 1])
    # Independent generator uses coordinate second derivatives. The inversion
    # below instead uses measured local velocity and its time derivative.
    q = np.tile([LAT,.2,HEIGHT], (count,1))
    second = np.column_stack([.06*np.sin(i)/(rm+HEIGHT),
                              .03*np.cos(i)/((rn+HEIGHT)*math.cos(LAT)),
                              .04*np.cos(i*.6)])
    true = evaluate_batch(q,rate,second,model='sphere_still',background_rate_rads=0.,
                          gravity_mps2=np.full(count,9.8),disc_radius_m=6371000.)
    if fixed_speed:
        angles = np.column_stack([course, np.zeros((count,2))])
    else:
        angles = np.column_stack([course+.04*np.sin(i),.045*np.cos(i*.7),.065*np.sin(i*1.1)])
    # External attitude and fixed sensor alignment. Body axes are forward, right, down.
    body = Rotation.from_euler('ZYX',angles).inv().as_matrix()
    field = np.array(vector,float)
    if error == 'shared':
        field += [-3.,6.,2.]
    force = true['specific_force_ned_mps2']+2*np.cross(field*UNIT,v)
    # Unknown constant local reference offset, including a gravity discrepancy.
    observed = np.einsum('nij,nj->ni',body,force+[.0004,-.0007,.003])
    a = true['acceleration_ned_mps2'].copy()
    if error in ('small','stress'):
        scale = 1 if error == 'small' else 40
        observed += scale*(rng.normal(0, .00004, observed.shape)+.00003*noise(rng,count)
                           +observed*[.0001,-.0001,.00005])
        v += scale*rng.normal(0,.015,v.shape)
        a += scale*(.00006*noise(rng,count)+rng.normal(0,.00006,a.shape))
        rotation_error = np.radians(scale*.0005*noise(rng,count))
        body = Rotation.from_rotvec(rotation_error).as_matrix()@body
    observed += [.001,-.002,.004]+t[:,None]*[.0008,-.0007,.0003]
    return t, body, v, a, observed


def _check(t, body, readings):
    n = len(t)
    if (body.shape != (n,3,3) or readings.shape != (n,3) or t.ndim != 1
            or not all(np.isfinite(x).all() for x in (t,body,readings)) or np.any(np.diff(t)<=0)
            or np.max(abs(body@body.transpose(0,2,1)-np.eye(3))) > 1e-10
            or np.any(np.linalg.det(body)<0)):
        raise ValueError('matched finite calibrated observations and proper rotations required')


def sensor_errors(t):
    identity = np.broadcast_to(np.eye(3),(len(t),3,3))
    return np.concatenate([identity, identity*t[:,None,None]],axis=2)


def gyro_system(t, body, readings):
    _check(t,body,readings)
    return np.concatenate([body,sensor_errors(t)],axis=2), readings


def force_system(t, body, velocity, acceleration, readings):
    _check(t,body,readings)
    if (velocity.shape != readings.shape or acceleration.shape != readings.shape or
            not np.isfinite(velocity).all() or not np.isfinite(acceleration).all()):
        raise ValueError('separate velocity and acceleration references required')
    transport = transport_rate(LAT,HEIGHT,velocity[:,0],velocity[:,1])
    zero = acceleration+np.cross(transport,velocity)-[0.,0.,9.8]
    residual = readings-np.einsum('nij,nj->ni',body,zero)
    design = -2*UNIT*body@np.array([skew(v) for v in velocity])
    return np.concatenate([design,sensor_errors(t),body],axis=2), residual


def solve(system):
    """One linear solve, no expected rate, ridge, truncation to preferred axes or starting point."""
    x, y = system
    x, y = x.reshape(-1,x.shape[-1]), y.ravel()
    scale = np.linalg.norm(x,axis=0)
    scaled = x/np.where(scale>0,scale,1)
    u, s, vt = np.linalg.svd(scaled,full_matrices=False)
    rank = int(sum(s > s[0]*1e-10))
    out = dict(rank=rank, columns=x.shape[1], singular=s.tolist(), coefficients=None)
    if rank == x.shape[1]:
        beta = (vt.T@((u.T@y)/s))/scale
        out.update(coefficients=beta.tolist(), rms=float(np.sqrt(np.mean((x@beta-y)**2))))
    return out


def forecast(gyro, force, later):
    """Compare sealed coefficients with later independent data. No readjustment."""
    if gyro['coefficients'] is None or force['coefficients'] is None:
        raise ValueError('unresolved training design')
    x, y = force_system(*later)
    g = np.array(gyro['coefficients'][:3])
    f = np.array(force['coefficients'][:3])
    adjusted = y-x[:,:,3:]@np.array(force['coefficients'][3:])
    # Rotate predictions and target back to local axes before reporting.
    local = later[1].transpose(0,2,1)
    def rotate(values):
        return np.einsum('nij,nj->ni',local,values)
    prediction = rotate(x[:,:,:3]@g)
    target = rotate(adjusted)
    rms = {}
    for label, values in [('gyro',prediction), ('force',rotate(x[:,:,:3]@f)),
                          ('zero',np.zeros_like(prediction)), ('reverse',-prediction)]:
        diff = target-values
        rms[label] = dict(axes=np.sqrt(np.mean(diff**2,axis=0)).tolist(),
                          vector=float(np.sqrt(np.mean(np.sum(diff**2,axis=1)))))
    discrepancy = float(max(abs(g-f)))
    return dict(gyro_dph=g.tolist(),force_dph=f.tolist(),difference_dph=discrepancy,
                predicted_ned=prediction.tolist(),measured_ned=target.tolist(),rms=rms,
                consistent=discrepancy < 1 and rms['gyro']['vector'] < .0015)
