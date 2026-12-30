# SPDX-License-Identifier: AGPL-3.0-or-later
"""Pre-fit, gyro-independent diagnostics of the size of specific force."""
from itertools import combinations, product
import math

import numpy as np

from . import gnss_position, models
from .ilvis0_receiver_force import evaluate_batch as exact_force

HALF = 30
SIGNS = (-1, 0, 1)
CHANNELS = ('lateral', 'vertical', 'together')


def gravity(latitude, height):
    """Assumed normal gravity and first-order free-air gradient, m/s²."""
    s = np.sin(latitude)**2
    return 9.7803253359*(1+.00193185265241*s)/np.sqrt(1-models.WGS84_E2*s)-3.086e-6*height


def terms(latitude, velocity, *, gyro_rate, acceleration_rate):
    """Return independent gyro and translation terms in north, east, down."""
    unit = np.array([math.cos(latitude), 0., -math.sin(latitude)])
    return gyro_rate*unit, 2*acceleration_rate*np.cross(unit, velocity)


def predict(fixes):
    """One equally spaced triplet, in geodetic radians and metres. Geometry held fixed."""
    p, q, r = map(lambda x: gnss_position.ecef(*x), fixes)
    lat, lon, height = fixes[1]
    ned = gnss_position.local_rotation(lat, lon)
    ned[2] *= -1
    v = ned@(r-p)/(2*HALF)
    # Earth-fixed Cartesian second differences already include path curvature.
    base = ned@(p-2*q+r)/HALF**2 - [0, 0, gravity(lat, height)]
    _, delta = terms(lat, v, gyro_rate=0., acceleration_rate=models.OMEGA_E)
    horizontal = delta.copy()
    horizontal[2] = 0.
    vertical = delta-horizontal
    speed = math.hypot(*v[:2])
    if speed <= 0:
        raise ValueError('nonzero horizontal velocity required')
    right = np.array([-v[1], v[0], 0.])/speed
    # For each component, hold the other conventional. Change both in the third control.
    candidates = {}
    for channel, term, fixed in zip(CHANNELS, (horizontal, vertical, delta),
                                     (vertical, horizontal, np.zeros(3)), strict=True):
        candidates[channel] = [float(np.linalg.norm(base+fixed+k*term)) for k in SIGNS]
    tilt = math.degrees(math.atan2(np.linalg.norm(np.cross(base, base+horizontal)),
                                  base@(base+horizontal)))
    return dict(candidates=candidates, latitude_deg=math.degrees(lat), velocity_ned=v.tolist(),
                right_mps2=float(right@delta), up_mps2=float(-delta[2]),
                base_ned=base.tolist(), direction_change_deg=tilt)


def windows(times, gps, packet_mid, dv, period):
    """Compare the triangular mean packet norm with the norm of the required mean vector."""
    if (len(times) < 2*HALF+1 or gps.shape != (len(times), 3)
            or dv.shape != (len(packet_mid), 3) or period.shape != packet_mid.shape
            or not all(np.isfinite(a).all() for a in (times, gps, packet_mid, dv, period))
            or not np.allclose(np.diff(times), 1., rtol=0, atol=1e-8)
            or np.any(period <= 0)
            or not np.allclose(np.diff(packet_mid), (period[1:]+period[:-1])/2, rtol=0, atol=1e-8)
            or packet_mid[0]-period[0]/2 > times[0]+1e-8
            or packet_mid[-1]+period[-1]/2 < times[-1]-1e-8):
        raise ValueError('continuous one-second fixes and full packet support required')
    magnitude = np.linalg.norm(dv, axis=1)
    output = []
    for i in range(HALF, len(times)-HALF, 2*HALF):
        a, b = np.searchsorted(packet_mid, [times[i]-HALF, times[i]+HALF])
        weight = 1-abs(packet_mid[a:b]-times[i])/HALF
        measured = float((weight@magnitude[a:b])/(weight@period[a:b]))
        output.append(dict(predict(gps[[i-HALF, i, i+HALF]]),
                           center_s=float(times[i]-times[0]), measured_mps2=measured))
    return output


def archive(values, times, gps):
    """Preserve both clocks. No fused attitude, gyro or fit is needed for a norm."""
    result = {}
    for name, period in [('nominal', np.full(len(values), .005)), ('header', values[:, 2])]:
        mid = np.cumsum(period)-period/2
        result[name] = windows(times, gps, mid, values[:, 12:15], period)
    return result


def inventory(stretches, groups, selected):
    """Use only receiver fixes, declared groups, and frozen identities."""
    by_id = {r['segment_id']: r for r in stretches}
    members = [key for g in groups for key in g['members'].split(';')]
    if (len(groups) != 27 or len({g['group_id'] for g in groups}) != 27
            or len(stretches) != 53 or len(set(members)) != 53 or len(members) != 53
            or set(members) != set(by_id) or set(by_id) != set(selected)):
        raise ValueError('all published stretches and recording groups required')
    rows = []
    for group in groups:
        keys = group['members'].split(';')
        if group['representative'] not in keys:
            raise ValueError('representative missing')
        for key in keys:
            fixes = selected[key]['receiver_fixes']
            xyz = np.array([[p['latitude_rad'], p['longitude_rad'], p['height_m']] for p in fixes])
            lat, lon, h = np.mean(xyz, axis=0)
            # Direction along the endpoint chord in the mid-track local frame.
            delta = gnss_position.ecef(*xyz[-1])-gnss_position.ecef(*xyz[0])
            n, e, _ = gnss_position.local_rotation(lat, lon)@delta/(fixes[-1]['time_s']-fixes[0]['time_s'])
            speed = math.hypot(n, e)
            direction = (('E' if e > 0 else 'W') if abs(e) >= .8*speed else
                         ('N' if n > 0 else 'S') if abs(e) <= .2*speed else 'oblique')
            rows.append(dict(segment=key, group=group['group_id'], date=by_id[key]['date'],
                             representative=group['representative'] == key, direction=direction,
                             speed=speed, east=float(e), height=float(h), latitude=math.degrees(lat),
                             course=math.degrees(math.atan2(e, n)) % 360,
                             start=fixes[0]['time_s'], end=fixes[-1]['time_s'],
                             imu=selected[key]['imu_type'], source=by_id[key]['source_sha256'],
                             midpoint=gnss_position.ecef(lat, lon, h).tolist()))
    possible, matched = [], []
    for x, y in combinations(rows, 2):
        if {x['direction'], y['direction']} != {'E', 'W'}:
            continue
        if (abs((x['course']-y['course']) % 360-180) <= 15
                and abs(x['speed']-y['speed']) <= 10 and abs(x['height']-y['height']) <= 150
                and math.dist(x['midpoint'], y['midpoint']) <= 100000):
            pair = [x['segment'], y['segment']]
            possible.append(pair)
            if (x['source'] == y['source'] and x['imu'] == y['imu']
                    and max(x['start'], y['start']) >= min(x['end'], y['end'])
                    and selected[x['segment']]['signature'] == selected[y['segment']]['signature']):
                matched.append(pair)
    return dict(rows=rows, geographic_pairs=possible, reciprocal_pairs=matched)


def generated_cases():
    return list(product((-60, 45), (0, 90, 180, 270), SIGNS, (False, True)))


def generated(latitude, course, sign, noisy):
    """Independent local-frame truth and a Cartesian three-fix reconstruction."""
    from .flight_errors import draws
    t = np.arange(241, dtype=float)
    lat, h = math.radians(latitude), 8500.
    rm, rn = models.radii(lat)
    rate = np.array([220*math.cos(math.radians(course))/(rm+h),
                     220*math.sin(math.radians(course))/((rn+h)*math.cos(lat)), 0.])
    origin = np.array([lat, .3, h])-120*rate
    gps = origin+t[:, None]*rate
    mid = (np.arange(48000)+.5)*.005
    xyz = origin+mid[:, None]*rate
    force = exact_force(xyz, np.broadcast_to(rate, xyz.shape), np.zeros_like(xyz),
                        model='sphere_rotating', background_rate_rads=sign*models.OMEGA_E,
                        gravity_mps2=gravity(xyz[:, 0], h), disc_radius_m=6371000.)['specific_force_ned_mps2']
    # Rotate into a moving sensor frame before applying axis errors.
    yaw = math.radians(course)+.05*np.sin(mid/20)
    n, e = force[:, :2].T.copy()
    force[:, 0] = n*np.cos(yaw)+e*np.sin(yaw)
    force[:, 1] = -n*np.sin(yaw)+e*np.cos(yaw)
    if noisy:
        # Independent of the sign. Same persistent position-error law as N12.
        noise = draws(t, 'gentle' if latitude < 0 else 'turns')['all']
        gps += noise/[(rm+h), (rn+h)*math.cos(lat), 1.]
        rng = np.random.default_rng(303400+course+latitude)
        force *= [1.0003, .9997, 1.0005]
        force += ([.001, -.002, .003]+(mid[:, None]/240-.5)*[.001, 0., .002]
                  +rng.normal(0., .002, force.shape))
    values = windows(t, gps, mid, force*.005, np.full(len(mid), .005))
    return dict(latitude=latitude, course=course, sign=sign, noisy=noisy, windows=values)


def score(control):
    """Compare fixed predictions only on generated examples, retaining all ties."""
    expected = control['sign']
    out = {}
    for name in CHANNELS:
        # To test one direction, hold the other at its generating value.
        errors = []
        for w in control['windows']:
            base = np.array(w['base_ned'])
            _, effect = terms(math.radians(w['latitude_deg']), w['velocity_ned'],
                              gyro_rate=0., acceleration_rate=models.OMEGA_E)
            varied = effect.copy()
            if name == 'lateral':
                varied[2] = 0
            if name == 'vertical':
                varied[:2] = 0
            errors.append([np.linalg.norm(base+expected*(effect-varied)+s*varied)-w['measured_mps2']
                           for s in SIGNS])
        rms = np.sqrt(np.mean(np.square(errors), axis=0))
        best = np.argsort(rms)
        winner = None if rms[best[1]]-rms[best[0]] <= 1e-6 else SIGNS[best[0]]
        # North/south has no vertical signal. Require a tie instead of a false detection.
        target = None if name == 'vertical' and control['course'] % 180 == 0 else expected
        out[name] = dict(rms=rms.tolist(), winner=winner, target=target, passed=winner == target)
    return out
