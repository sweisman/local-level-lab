# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check the immutable targets and recount the two decisions without fitting a path."""
from collections import Counter
import json
from pathlib import Path

import numpy as np

from . import flight_errors as study
from .flight_review import DOC, keep
from .studies.artifacts import digest, encoded


def check_probe(probe):
    policy = study.stop.POLICY
    def stable(row):
        expected = (row['cost']-probe['cost'])/max(1., row['cost'], probe['cost'])
        if expected != row['signed_change'] or row['residual_step'] < 0:
            raise ValueError('bad correction record')
        return (abs(expected) <= policy['relative_cost_tolerance']
                and row['residual_step'] <= policy['relative_residual_step_tolerance'])
    if 'actual' not in probe:
        reason = 'local_linear_solve_unfinished'
    else:
        predicted, actual = stable(probe['linear']), stable(probe['actual'])
        if probe['stationarity'] > policy['stationarity_tolerance']:
            reason = 'not_stationary'
        elif not predicted:
            reason = 'linear_correction_not_stable'
        elif not actual or probe['fresh_stationarity'] > policy['stationarity_tolerance']:
            reason = 'fresh_probe_not_stable'
        else:
            reason = 'fresh_stability_verified'
    if probe['reason'] != reason or probe['passed'] != (reason == 'fresh_stability_verified'):
        raise ValueError('changed stability decision')


def rms(x):
    return float(np.sqrt(np.mean(np.square(x))))


def height(series):
    return dict(mean_m=float(series.mean()), rms_m=rms(series), centered_m=rms(series-series.mean()))


def interaction(series):
    """Residual from adding changes relative to clean, in metres at each epoch."""
    baseline = series['clean']
    summed = baseline+sum(series[key]-baseline for key in study.COMPONENTS)
    return height(series['all']-summed)


def summarize(report, parent, control):
    tasks = study.tasks()
    rows = report['results']
    if (digest(parent) != report['inputs']['parent'] or digest(control) != report['inputs']['ambiguity']
            or set(rows) != {t['identity'] for t in tasks}):
        raise ValueError('changed study inventory')
    old = json.loads(parent)['results']
    ambiguity = study.spatial.ambiguity(json.loads(control)['results'])
    fixed, pairs, truths, targets, fits, injections = {}, {}, {}, {}, {}, {}
    draws = {flight:study.draws(study.recording(flight, study.spatial.SECONDS)[1], flight)
             for flight in study.FLIGHTS}
    native = 0
    for task in tasks:
        key = task['identity']
        data, receipt = rows[key]['data'], rows[key]['result']
        prior = 'source' in task
        probe = data['probe']
        check_probe(probe)
        native += data['calls']
        if (data['identity'] != key or receipt['evaluations'] != data['calls']
                or receipt['observed_fit_starts'] != 0 or receipt['generated_fit_starts'] != int(not prior)
                or data['calls'] != data.get('solver_calls', 0)+3+int('actual' in probe)
                or data['calls'] > task['limits']['native_calls']
                or data['passed'] != receipt['passed'] or data['cost'] != probe['cost']
                or len(data['names']) != 26+int(study.spatial.checks.CASES[task['case']])
                or len(data['point']) != len(data['names']) or max(map(abs, data['point'])) > 1.
                or not set(probe['blocked']) <= set(data['names'])):
            raise ValueError('different task or charges')
        if prior:
            previous = old[task['source']]['data']
            if (any(data[k] != previous[k] for k in ['names', 'truth', 'target', 'point'])
                    or data['original_pass'] != previous['passed'] or data['original_stopped'] != previous['stopped']
                    or not np.isclose(previous['cost'], data['cost'], rtol=1e-6, atol=0)
                    or not np.allclose(previous['error_m'], data['error_m'], rtol=0, atol=1e-5)
                    or data['passed'] != (previous['stopped'] == probe['passed'])):
                raise ValueError('changed original evidence')
            fixed[key] = dict(reproduced=data['passed'], original_pass=previous['passed'], probe=probe)
            continue
        flight, kind, case, index = [task[k] for k in ('flight', 'component', 'case', 'start_index')]
        error = np.asarray(data['injected_m'])
        expected = draws[flight][kind]
        if (truths.setdefault(flight, data['truth']) != data['truth']
                or targets.setdefault((flight, kind), data['target']) != data['target']
                or error.shape != expected.shape
                or not np.array_equal(error, injections.setdefault((flight, kind), error))
                or not np.allclose(error, expected, atol=1e-12, rtol=1e-13)
                or (kind == 'clean') != (data['truth'] == data['target'])):
            raise ValueError('unmatched targets')
        agrees = data['solver_probe']['reason'] == probe['reason']
        if data['passed'] != (study.spatial.qualified(data) and probe['passed'] and agrees):
            raise ValueError('changed acceptance decision')
        fits[flight, kind, case, index] = data
    if len(set(truths.values())) != len(study.FLIGHTS) or len(set(targets.values())) != len(targets):
        raise ValueError('non-distinct paths or injections')
    for flight in study.FLIGHTS:
        if not np.array_equal(sum(injections[flight,k] for k in study.COMPONENTS), injections[flight,'all']):
            raise ValueError('combined target uses a different draw')
    by_kind = {}
    for kind in study.TARGETS:
        group = []
        for flight in study.FLIGHTS:
            for case in study.CASES:
                a, b = [fits[flight, kind, case, i] for i in (0, 1)]
                stats = study.spatial.judge(a, b)
                stats.update(injected=height(np.array(a['injected_m'])[:, 2]),
                             height_m=max(t[2] for t in stats['rms_m']),
                             centered_height_m=max(t[2] for t in stats['centered_rms_m']),
                             stop_reasons=[t['probe']['reason'] for t in (a,b)])
                pairs[f'{flight}-{kind}-{case}'] = stats
                group.append(stats)
        by_kind[kind] = dict(passed=sum(p['passed'] for p in group),
            repeated=sum(p['repeated'] for p in group), accurate=sum(p['accurate'] for p in group),
            always_over_cm=all(x[2] > .01 for p in group for x in p['rms_m']),
            range_m=[min(p['height_m'] for p in group), max(p['height_m'] for p in group)],
            centered_range_m=[min(p['centered_height_m'] for p in group), max(p['centered_height_m'] for p in group)])
    interactions = {}
    for flight in study.FLIGHTS:
        for case in study.CASES:
            for i in (0, 1):
                series = {k:np.array(fits[flight,k,case,i]['error_m'])[:,2] for k in study.TARGETS}
                interactions[f'{flight}-{case}-{i}'] = interaction(series)
    reasons = Counter(d['probe']['reason'] for d in fits.values())
    blocked = Counter(k for d in fits.values() for k in d['probe']['blocked'])
    verified = (all(t['reproduced'] for t in fixed.values()) and
                all(d['solver_probe']['reason'] == d['probe']['reason'] for d in fits.values()))
    return dict(native_calls=native, fixed=fixed, ambiguity=ambiguity, pairs=pairs, components=by_kind,
                searches=len(fits), passes=sum(d['passed'] for d in fits.values()),
                stop_reasons=dict(reasons), blocked=dict(blocked), interaction=interactions,
                verified=verified, qualified=verified and all(p['passed'] for p in pairs.values()))


def readback(folder):
    raw = (folder/'errors-results.json').read_bytes()
    results = summarize(json.loads(raw), (folder/'spatial-results.json').read_bytes(),
                        (folder/'solver-results.json').read_bytes())
    return dict(parent=digest(raw), results=results)


if __name__ == '__main__':
    result = readback(Path(DOC))
    keep(Path(DOC)/'errors-summary.json', encoded(result))
    print(json.dumps({k:v for k, v in result['results'].items() if k not in ('pairs', 'fixed')}, indent=2))
