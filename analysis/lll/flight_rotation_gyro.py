# SPDX-License-Identifier: AGPL-3.0-or-later
"""C06. Construct alternative body orientations from the same gyro packets."""
import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation

from . import ilvis0_known_answer as known, ilvis0_stretch_checks as checks
from .coriolis_force import terms
from .flight_review import DOC, stage
from .studies import recoverable
from .studies.artifacts import digest

INPUTS = dict(selection=checks.SELECTION, packets=checks.PACKETS, contexts=checks.CONTEXTS,
              analytics=checks.ANALYTICS, inventory=DOC+'rotation-results.json',
              readout=DOC+'rotation-force-results.json')
TESTS = ['test_noncommuting', 'test_alternative_axes', 'test_reject_clock', 'test_zero_gyro',
         'test_prediction_sign', 'test_provenance']
RATES = (-12., 0., 12.)
DPS = math.pi/648000  # radians per second for one degree per hour


def alternatives(angles, periods, initial):
    """Body-to-Earth orientations are unconstrained except for a common initial rotation."""
    n = len(angles)
    if (not n or angles.shape != (n, 3) or periods.shape != (n,)
            or not np.isfinite(angles).all() or not np.isfinite(periods).all()
            or np.any(periods <= 0) or np.max(np.linalg.norm(angles, axis=1)) >= math.pi
            or not np.allclose(initial.T@initial, np.eye(3), rtol=0, atol=1e-10)
            or np.linalg.det(initial) < 0):
        raise ValueError('finite unambiguous increments and proper orientation required')
    moves = Rotation.from_rotvec(angles).as_matrix()
    inertial = np.empty((n+1,3,3))
    inertial[0] = initial
    for i, move in enumerate(moves):
        inertial[i+1] = inertial[i]@move
    epochs = np.r_[0., np.cumsum(periods)]
    answers = []
    for rate in RATES:
        omega = rate*DPS
        # Each row is a rotation about one axis, so SciPy expects shape (N, 1).
        orientations = Rotation.from_euler('z', -omega*epochs[:, None]).as_matrix()@inertial
        # Replay using separate per-packet durations and the forward equation.
        replay = (orientations[:-1].transpose(0,2,1)@
                  Rotation.from_euler('z', omega*periods[:, None]).as_matrix()@orientations[1:])
        error = np.max(abs(replay-moves))
        end = orientations[-1]
        delta = Rotation.from_matrix(end@inertial[-1].T).as_rotvec()
        answers.append(dict(rate_dph=rate, max_matrix_error=float(error), end=end.tolist(),
            separation_deg=float(np.degrees(np.linalg.norm(delta))),
            expected_deg=abs(rate)*float(periods.sum())/3600))
    return answers


def predict(windows, rate):
    """Extra support in fixed local coordinates under one possible angular rate."""
    values = []
    for w in windows:
        v = np.array(w['velocity_ned'])
        _, a = terms(math.radians(w['latitude_deg']), v, gyro_rate=0., acceleration_rate=rate*DPS)
        across = np.array([-v[1],v[0],0.])/math.hypot(*v[:2])
        values.append([float(a@across), float(-a[2])])
    return values


def sources(inventory, readout, stretches):
    if readout['inputs']['controls'] != digest(inventory):
        raise ValueError('control and force reports differ')
    indexed = {s['segment_id']:s for s in stretches}
    selected = json.loads(inventory)['results']['inventory']['data']['rows']
    reps = [r for r in selected if r['representative']]
    if (len(reps) != 27 or len({r['group'] for r in reps}) != 27
            or len({r['segment'] for r in reps}) != 27 or len(indexed) != 53
            or set(indexed) != set(readout['results'])):
        raise ValueError('representative coverage changed')
    result = []
    for r in reps:
        s = indexed[r['segment']]
        previous = readout['results'][r['segment']]['data']['provenance']
        if (s['source_sha256'] != r['source'] or previous['source_sha256'] != r['source']
                or previous['native_packets'] != s['native_packets']):
            raise ValueError('source differs')
        result.append(dict(s, identity=r['segment'], group=r['group'], input_key='selection',
            limits=dict(native_calls=0, packet_visits=0, bound_calls=1, bound_steps=6*s['native_packets'])))
    return result


def _evaluate(task, context):
    recoverable.project_root(context.root)
    prior = json.loads(context.input_path('readout').read_bytes())['results'][task['identity']]['data']
    context.charge(bound_calls=1, bound_steps=6*task['native_packets'])
    data, _, _, provenance = known.load_stretch(task, context)
    if provenance != prior['provenance']:
        raise ValueError('source provenance differs')
    # No use of angle-independent motion estimates in building the orientations.
    out = dict(group=task['group'], provenance=provenance, clocks={})
    passed = True
    for name, dt in [('nominal',np.full(len(data),.005)), ('header',data[:,2])]:
        rows = alternatives(data[:,9:12], dt, np.eye(3))
        for r in rows:
            r['right_up_mps2'] = predict(prior['clocks'][name], r['rate_dph'])
            passed &= (r['max_matrix_error'] < 1e-9
                       and abs(r['separation_deg']-r['expected_deg']) < 1e-8)
        out['clocks'][name] = rows
    context.save('diagnosis.json', out)
    return dict(passed=passed, scientific_decision='abstain', observed_fit_starts=0)


evaluate = recoverable.guarded(_evaluate)


if __name__ == '__main__':
    root = Path.cwd()
    tasks = sources((root/INPUTS['inventory']).read_bytes(), json.loads((root/INPUTS['readout']).read_bytes()),
                    checks.stretches(root))
    print(stage(sys.argv[1], 'rotation-gyro', 'analysis/lll/flight_rotation_gyro.py', TESTS,
        'C06, gyro-only attitude ambiguity on the 27 published representatives. No observed fits.',
        INPUTS, tasks, workers=4, wall=300, recovery_request=DOC+'rotation-recovery-request.json'))
