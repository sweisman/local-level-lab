# SPDX-License-Identifier: AGPL-3.0-or-later
"""Local, constant-latitude heading dynamics. No flight data or fitted gains."""
from itertools import product

import numpy as np

from .models import G0, OMEGA_E

MODES = ('open', 'feedback', 'explicit', 'both')
DURATION = 300
DT = 0.1


def grid():
    return list(product((-70, -45, 0, 45, 70), (100, 175, 250), (0, 90, 180, 270),
                        (1, 0, -1), (False, True), MODES))


def feedback_bank(error, ground_cross_speed):
    """Only cross-track displacement (m) and its rate (m/s) enter this controller."""
    return np.arctan2(-.008*error - .16*ground_cross_speed, G0)


def simulate(cases, dt=DT):
    """Advance all cases together. Positive error, heading deviation and bank are right."""
    lat, speed, course, rotation, wind, mode = zip(*cases, strict=True)
    speed = np.asarray(speed, float)
    course = np.radians(course)
    wind = np.asarray(wind, bool)
    f = 2*OMEGA_E*np.sin(np.radians(lat))*rotation
    use_fb = np.isin(mode, ['feedback', 'both'])
    use_ff = np.isin(mode, ['explicit', 'both'])
    if (not np.isin(mode, MODES).all() or np.any(speed <= 0) or not 0 < dt <= .2
            or abs(round(10/dt)*dt-10) > 1e-10):
        raise ValueError('invalid control, speed or integration step')
    # Ground velocity = air velocity + prescribed wind. Ideal thrust holds airspeed.
    error, heading, bank, peak, effort, max_bank, max_command = np.zeros((7, len(cases)))
    samples = []
    for step in range(round(DURATION/dt)+1):
        t = step*dt
        gust = wind*(np.sin(np.pi*(t-60)/120)**2 if 60 <= t <= 180 else 0.)
        along = gust*(8*np.cos(course)+12*np.sin(course))
        cross = gust*(12*np.cos(course)-8*np.sin(course))
        v_cross = speed*np.sin(heading)+cross
        # Project the horizontal Coriolis acceleration onto air-heading right.
        disturbance = f*(speed+along*np.cos(heading)+cross*np.sin(heading))
        target = use_fb*G0*np.tan(feedback_bank(error, v_cross))-use_ff*disturbance
        command = np.clip(np.arctan2(target, G0), -np.pi/6, np.pi/6)
        peak = np.maximum(peak, abs(error))
        max_bank = np.maximum(max_bank, abs(bank))
        max_command = np.maximum(max_command, abs(command))
        if step % round(10/dt) == 0:
            samples.append(np.stack([error, np.degrees(heading), np.degrees(command),
                                     np.degrees(bank)], axis=1))
        if step == round(DURATION/dt):
            break
        effort += dt*abs(command)
        # First-order bank response, 1 s time constant. Midpoint rule for heading and track.
        mid_bank = command+(bank-command)*np.exp(-dt/2)
        change = dt*(G0*np.tan(mid_bank)+disturbance)/speed
        error += dt*(speed*np.sin(heading+change/2)+cross)
        heading += change
        bank = command+(bank-command)*np.exp(-dt)
    series = np.stack(samples, axis=1)
    if not np.isfinite(series).all():
        raise ValueError('nonfinite simulation')
    return [dict(latitude=a, speed=b, course=c, field=d, gust=e, mode=m,
                 final_m=float(error[i]), peak_m=float(peak[i]),
                 peak_command_deg=float(np.degrees(max_command[i])),
                 peak_bank_deg=float(np.degrees(max_bank[i])),
                 effort_deg_s=float(np.degrees(effort[i])), history=series[i].tolist())
            for i, (a, b, c, d, e, m) in enumerate(cases)]


def check(rows):
    if len(rows) != len(grid()):
        raise ValueError('incomplete simulation')
    for r in rows:
        if r['mode'] == 'open' and not r['gust']:
            f = 2*OMEGA_E*np.sin(np.radians(r['latitude']))*r['field']
            exact = r['speed']*(1-np.cos(f*DURATION))/f if f else 0.
            if abs(r['final_m']-exact) > 1e-5:
                return False
        if r['mode'] in ('feedback', 'both'):
            if abs(r['final_m']) > 10 or r['peak_m'] > (200 if r['gust'] else 10):
                return False
    return True
