# SPDX-License-Identifier: AGPL-3.0-or-later
"""Sensitivity of signed aircraft pitch comparisons on separate control flights."""
import argparse
import csv
import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from . import ilvis0_fit_phases as phases
from . import ilvis0_known_answer as known
from . import ilvis0_ncar_motion_lag as lag
from . import ilvis0_review_study as review
from .ilvis0_matched_observed_inputs import _write_equal
from .ilvis0_rf04_motion_match import prefix_rotations
from .studies import recoverable
from .studies.artifacts import digest, encoded


ID = 'ilvis0-aircraft-pitch-sensitivity-v1'
SCOPE = 'Independent injection readings on six NASA control dates outside the five proposed recorder comparisons'
FOLDER = 'docs/ilvis0-aircraft-pitch/'
ADAPTER = 'analysis/lll/ilvis0_aircraft_pitch.py'
TEST = 'analysis/tests/test_ilvis0_aircraft_pitch.py'
TESTS = ('test_three_independent_injection_arms_and_constant_rate',
         'test_nearest_boundaries_and_average_over_fifty_phases',
         'test_controls_are_disjoint_and_have_ten_supported_windows',
         'test_all_arms_and_settings_required', 'test_window_worker_recovers_all_labels_with_fixed_charges')
PAIRS = 'docs/ilvis0-current-findings-20261015/shared-leg-pairs.csv'
SIZES = 'docs/ilvis0-measured-size/stretches.csv'
TARGET_DATES = ('2015-09-26','2015-09-29','2015-10-03','2015-10-10','2015-10-17')
ARMS = {'unchanged': 0, 'rising': 1, 'falling': -1}
DURATIONS = (400, 500)
END_DPH = .1
MODES = {'center': np.array([0.]), 'averaged': (np.arange(50)-24.5)/50}


def inventory(root):
    with (root/SIZES).open() as stream:
        reported = {r['segment_id'] for r in csv.DictReader(stream) if r['reported'] == 'True'}
    matched = {r['identity']: r for r in lag.tasks(root) if r['date'].startswith('2015-')}
    targets = []
    with (root/PAIRS).open() as stream:
        for pair in csv.DictReader(stream):
            ids = [pair[k+'_segment_id'] for k in ('left','right')]
            if not reported.intersection(ids) or not all(i in matched for i in ids):
                continue
            dates = {matched[i]['date'] for i in ids}
            if len(dates) != 1 or pair['same_track_candidate'] != 'True':
                raise ValueError('preselected same-flight pair required')
            targets.append(dict(date=dates.pop(), segments=ids, shared_leg=pair['shared_leg_id'],
                                start_s=float(pair['overlap_start_utc_week_s']),
                                end_s=float(pair['overlap_end_utc_week_s'])))
    if sorted(t['date'] for t in targets) != list(TARGET_DATES):
        raise ValueError('five original covered dates required')
    controls = {}
    for row in sorted(matched.values(), key=lambda r: (-r['seconds'], r['identity'])):
        if row['date'] not in TARGET_DATES:
            controls.setdefault(row['date'], row)
    tasks = []
    for date, row in sorted(controls.items()):
        lengths = [n for n in DURATIONS if row['seconds'] >= n+5]
        packets = row['native_packets']
        steps = packets+3*sum(packets+4*51*(n+1) for n in lengths)
        tasks.append(dict(row, lengths=lengths, limits=dict(native_calls=0, packet_visits=0,
                          bound_calls=1+27*len(lengths), bound_steps=steps)))
    if len(tasks) != 6 or sum(len(r['lengths']) for r in tasks) != 10:
        raise ValueError('six disjoint dates and ten control windows required')
    return targets, tasks


def inject(angles, ends, dt, start, length, sign):
    mid = ends-dt/2
    rate = sign*END_DPH*np.clip(2*(mid-start)/length-1, -1., 1.)
    result = angles.copy()
    result[:, 1] += np.deg2rad(rate)*dt/3600
    return result


def nearest_edges(edges, times):
    if np.any(times < edges[0]) or np.any(times > edges[-1]):
        raise ValueError('sample window outside contiguous packet coverage')
    hi = np.clip(np.searchsorted(edges, times), 1, len(edges)-1)
    selected = np.where(times-edges[hi-1] <= edges[hi]-times, hi-1, hi)
    if np.max(np.abs(edges[selected]-times)) > .00376:
        raise ValueError('missing packet edge near the reference time')
    return selected


def pitch_curve(prefix, edges, reference, starts, shift, offsets):
    times = starts[None, :] + shift + offsets[:, None]
    indices = nearest_edges(edges, times)
    rotations = prefix[indices[:, :-1].ravel()].inv()*prefix[indices[:, 1:].ravel()]
    # Repeat the recorded one-second reference for each sampling phase.
    ref = Rotation.from_quat(np.tile(reference.as_quat(), (len(offsets), 1)))
    delta = (ref.inv()*rotations).as_rotvec(degrees=True)[:, 1]
    return np.r_[0., np.cumsum(delta.reshape(len(offsets), -1).mean(axis=0))]


def classify(curve):
    if curve.ndim != 1 or len(curve) < 4 or not np.isfinite(curve).all():
        raise ValueError('complete accumulated pitch curve required')
    n = len(curve)-1
    t = np.arange(n+1, dtype=float)
    template = END_DPH/3600*(t*t/n-t)
    centered = t-t.mean()

    def detrend(v):
        return v-v.mean()-centered*(centered@v/(centered@centered))

    y, shape = detrend(curve), detrend(template)
    errors = {arm:float(np.sqrt(np.mean((y-sign*shape)**2))) for arm,sign in ARMS.items()}
    best, second, _ = sorted(errors, key=errors.get)
    return dict(choice=best if errors[second]-errors[best] > 1e-12 else 'unjudged',
                amplitude=float(shape@y/(shape@shape)), rms_deg=errors)


def window_rows(values, attitudes, origin, task, seconds, reserve):
    n = task['native_packets']
    start = (len(attitudes)-1-seconds)//2
    starts = start+np.arange(seconds+1)
    ref = attitudes[starts[:-1]].inv()*attitudes[starts[1:]]
    ends, dt = values[:, 1]-origin, values[:, 2]
    header = np.r_[ends[0]-dt[0], ends]
    clocks = dict(header_elapsed=header, nominal_200Hz=header[0]+.005*np.arange(n+1))
    shifts = dict(gps_lag=task['gps_lag_s'], midpoint=lag.AVERAGE_S)
    rows = []
    for arm, sign in ARMS.items():
        reserve(bound_calls=1, bound_steps=n)
        prefix = prefix_rotations(inject(values[:, 9:12], ends, dt, start, seconds, sign))
        for clock, edges in clocks.items():
            for convention, shift in shifts.items():
                for mode, offsets in MODES.items():
                    reserve(bound_calls=1, bound_steps=len(offsets)*(seconds+1))
                    curve = pitch_curve(prefix, edges, ref, starts, shift, offsets)
                    rows.append(dict(seconds=seconds, arm=arm, clock=clock, shift=convention,
                                     sampling=mode, **classify(curve)))
    return rows


def qualifies(rows, lengths):
    expected = {(n,a,c,s,m) for n in lengths for a in ARMS for c in lag.CLOCKS
                for s in ('gps_lag','midpoint') for m in MODES}
    keys = {(r['seconds'],r['arm'],r['clock'],r['shift'],r['sampling']) for r in rows}
    if keys != expected or len(rows) != len(expected):
        raise ValueError('incomplete or duplicate sensitivity grid')
    return all(r['choice'] == r['arm'] for r in rows)


def _evaluate(task, context):
    if context.manifest['scope'] != SCOPE or task['date'] in TARGET_DATES:
        raise ValueError('control-flight task required')
    raw = context.input_path().read_bytes()
    extract = json.loads(raw)
    rows = extract['rows']
    if (digest(raw) != task['extract_sha256'] or extract['segment_id'] != task['identity']
            or len(rows) != task['seconds']):
        raise ValueError('aircraft extract identity differs')
    first = datetime.fromisoformat(rows[0]['utc'])
    if any(datetime.fromisoformat(row['utc']) != first+timedelta(seconds=i) for i,row in enumerate(rows)):
        raise ValueError('continuous UTC reference seconds required')
    euler = np.asarray([[r[k] for k in ('THDG','PITCH','ROLL')] for r in rows], float)
    if not np.isfinite(euler).all():
        raise ValueError('complete aircraft attitudes required')
    attitudes = Rotation.from_euler('ZYX', euler, degrees=True)
    context.charge(bound_calls=1, bound_steps=task['native_packets'])
    values, _, _, provenance = known.load_stretch(task, context)
    if provenance['group1_observations_used']:
        raise ValueError('recorded increments required')
    comparisons = []
    for seconds in task['lengths']:
        comparisons.extend(window_rows(values, attitudes, lag.match.week_second(rows[0]['utc']),
                                       task, seconds, context.charge))
    passed = qualifies(comparisons, task['lengths'])
    context.save('injections.json', dict(date=task['date'], flight=task['aircraft_file'], source=provenance,
        aircraft_sha256=task['extract_sha256'], first_utc=rows[0]['utc'], reference_reports=len(rows),
        gps_lag_s=task['gps_lag_s'], rows=comparisons))
    return dict(passed=True, all_labels_recovered=passed, comparisons=len(comparisons),
                earth_model_fits=0, target_comparisons=0, reserved_reads=0, scientific_decision='abstain')


evaluate = recoverable.guarded(_evaluate)


def campaign(root, action):
    targets, tasks = inventory(root)
    plan = FOLDER+'PLAN.md'
    if action in ('request','prepare'):
        sources = review.code_sources(root, ADAPTER, TEST, plan)
        request = FOLDER+'qualification.json'
        if action == 'request':
            return review.request(root,sources=sources,output=request,report=FOLDER+'tests.xml')
        inputs = dict(selection=lag.checks.SELECTION, contexts=lag.checks.CONTEXTS, pairs=PAIRS, sizes=SIZES,
                      match=lag.PARENT, intake=lag.match.INTAKE, packets=lag.checks.PACKETS,
                      analytics=lag.checks.ANALYTICS)
        for task in tasks:
            path = lag.match.EXTRACTS+task['identity']+'.json'
            if digest((root/path).read_bytes()) != task['extract_sha256']:
                raise ValueError('changed NCAR extract')
            inputs[task['input_key']] = path
        return review.prepare(root,identity=ID,scope=SCOPE,adapter=ADAPTER,plan=plan,sources=sources,
             qualification=request,tests=TESTS,inputs=inputs,tasks=tasks,wall_s=900)
    closed = phases.finish_phase(root,ID,tasks=tasks,reserved=0,execute=action=='run')
    dates = []
    for task in tasks:
        row = closed[task['identity']]
        evidence = dict(identity=task['identity'],date=task['date'],receipt=row['envelope_sha256'],
                        charged=row['charged'],outcome=row['result'])
        if row['result']['passed']:
            data = phases.artifact(root,row,'injections.json')
            if (row['charged'] != task['limits'] or
                    qualifies(data['rows'],task['lengths']) != row['result']['all_labels_recovered']):
                raise ValueError('comparison or charge readback differs')
            evidence['data'] = data
        dates.append(evidence)
    decision = dict(qualified=all(d['outcome'].get('all_labels_recovered',False) for d in dates),
                    technical_errors=sum(not d['outcome']['passed'] for d in dates),
                    comparisons=sum(d['outcome'].get('comparisons',0) for d in dates))
    _write_equal(root/(FOLDER+'result.json'),encoded(dict(decision=decision,dates=dates,targets=targets)))
    return decision


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('request','prepare','run','report'))
    print(json.dumps(campaign(Path.cwd(),parser.parse_args().action)))
