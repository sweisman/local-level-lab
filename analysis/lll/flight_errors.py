# SPDX-License-Identifier: AGPL-3.0-or-later
"""Paired receiver-error controls and a non-optimizing audit of the final correction."""
import json
import sys

import numpy as np
from scipy.optimize import lsq_linear

from . import flight_spatial as spatial
from . import ilvis0_solver_refinement as stop
from .flight_review import DOC, stage
from .studies import recoverable
from .studies.artifacts import digest

MODEL = spatial.MODEL
CASES = tuple(spatial.checks.CASES)
COMPONENTS = ('independent', 'offset', 'drift', 'correlated')
TARGETS = ('clean', *COMPONENTS, 'all')
FLIGHTS = ('gentle', 'turns')
SEED = 248119
TESTS = ['test_law', 'test_components', 'test_probe', 'test_clipped', 'test_cases',
         'test_inventory', 'test_reboot_resume_skips_sealed_and_preserves_charges']


def draws(times, flight):
    """Independent components in metres. Reuse the exact arrays for the combined draw."""
    rng = np.random.default_rng(np.random.SeedSequence([SEED, FLIGHTS.index(flight)]))
    scales = np.array([1., 1., 3.])
    t = np.asarray(times)-times[0]
    if len(t) < 2 or not np.all(np.diff(t) > 0):
        raise ValueError('increasing epochs required')
    shape = (len(t), 3)
    z = rng.normal(size=shape)
    for i, a in enumerate(np.exp(-np.diff(t)/60), 1):
        z[i] = a*z[i-1]+np.sqrt(1-a*a)*z[i]
    result = dict(independent=rng.normal(size=shape)*[.3, .3, .7],
                  offset=np.broadcast_to(scales*rng.normal(size=3), shape).copy(),
                  drift=(t/t[-1])[:, None]*scales*rng.normal(size=3),
                  correlated=z*scales)
    result['all'] = sum(result.values())
    result['clean'] = np.zeros(shape)
    return result


def recording(flight, seconds):
    values, times, nominal = spatial.recording(seconds)
    if flight == 'gentle':
        values[:, 9:12] *= [.6, .7, .6]
        values[:, 12:14] *= .65
        nominal[:, 0] = np.radians(-55.)+times*165/6371000.
    elif flight == 'turns':
        t = (np.arange(len(values))+.5)*.005
        values[:, 9:12] *= [1.3, 1.5, 1.8]
        values[:, 10] += .005*.001*np.sin(.32*t)
        values[:, 13] += .005*.12*np.sin(.19*t)
        nominal[:, 0] = np.radians(53.)+times*190/6371000.
    else:
        raise ValueError('unknown motion')
    return values, times, nominal


def generate(flight, target, case, kernels, seconds=spatial.SECONDS):
    values, times, nominal = recording(flight, seconds)
    checks = spatial.checks
    def build(gps, mode):
        return checks.build_problem(values, times, gps, checks.receiver_covariance(times, gps),
            dict(model=MODEL, case=mode, offset_dph=3.), **kernels)
    origin, _ = build(nominal, 'unsubtracted')
    truth = spatial.calibration()
    clean = origin.prediction_tangent(truth, MODEL)[0]
    metric = spatial.solver.flight_local.physical_metric(clean)
    error = draws(times, flight)[target]
    base, x = build(clean+error/metric, case)
    answer = spatial.rebase(origin, base, truth)
    known = base.prediction_tangent(answer, MODEL)[0]
    if np.max(np.abs((known-clean)*metric)) > 1e-5:
        raise ValueError('generating settings differ after initialization')
    return base, x, answer, clean, known, metric, error


def change(residual, other):
    old, new = float(residual@residual), float(other@other)
    return dict(cost=new, signed_change=(new-old)/max(new, old, 1.),
                residual_step=float(np.linalg.norm(other-residual)/max(np.linalg.norm(residual), 1.)))


def correction(x, r, j, names, evaluate):
    """Probe once even when the original stop check would reject the linear change."""
    policy = stop.POLICY
    stationarity, gradient, projected, _ = stop.projected_stationarity(x, r, j)
    blocked = {name:float(g) for name, g, p in zip(names, gradient, projected) if g != p}
    result = lsq_linear(j, -r, bounds=(-1-x, 1-x), method='bvls',
                        tol=policy['stability_probe_linear_tolerance'],
                        max_iter=policy['stability_probe_linear_maximum_iterations'])
    row = dict(stationarity=stationarity, blocked=blocked, cost=float(r@r))
    if not result.success or not np.all(np.isfinite(result.x)):
        return dict(row, reason='local_linear_solve_unfinished', passed=False)
    delta = result.x
    point = np.clip(x+delta, -1., 1.)
    linear = change(r, r+j@delta)
    actual_r, actual_j = evaluate(point)
    actual = change(r, actual_r)
    fresh = stop.projected_stationarity(point, actual_r, actual_j)[0]
    def stable(test):
        return (abs(test['signed_change']) <= policy['relative_cost_tolerance'] and
                test['residual_step'] <= policy['relative_residual_step_tolerance'])
    if stationarity > policy['stationarity_tolerance']:
        reason = 'not_stationary'
    elif not stable(linear):
        reason = 'linear_correction_not_stable'
    elif not stable(actual) or fresh > policy['stationarity_tolerance']:
        reason = 'fresh_probe_not_stable'
    else:
        reason = 'fresh_stability_verified'
    return dict(row, reason=reason, passed=reason == 'fresh_stability_verified', linear=linear,
                actual=actual, fresh_stationarity=fresh, delta=delta.tolist(),
                displacement_error=float(np.linalg.norm(actual_r-r-j@delta)/max(np.linalg.norm(r),1.)))


def audit(base, point, clean, metric):
    path, raw, _ = base.prediction_tangent(point, MODEL)
    residual = base.whiten(path-base.gps)
    probe = correction(point, residual, base.whiten_columns(raw), base.bounds.active,
                       lambda p: base.residual_tangent(p, MODEL)[:2])
    return dict(probe=probe, cost=probe['cost'], point=point.tolist(), names=list(base.bounds.active),
                truth=digest(clean.tobytes()), target=digest(base.gps.tobytes()),
                error_m=((path-clean)*metric).tolist())


def fixed(task, context, kernels):
    old = json.loads(context.input_path('parent').read_bytes())['results'][task['source']]['data']
    base, _, _, clean, _, metric = spatial.generate(task['case'], 1, kernels)
    row = audit(base, np.array(old['point']), clean, metric)
    if (row['truth'] != old['truth'] or row['target'] != old['target'] or row['names'] != old['names']
            or not np.isclose(row['cost'], old['cost'], rtol=1e-6, atol=0)
            or not np.allclose(row['error_m'], old['error_m'], rtol=0, atol=1e-5)
            or old['start_index'] != task['start_index'] or old['case'] != task['case']):
        raise ValueError('different sealed endpoint')
    return dict(row, original_pass=old['passed'], original_stopped=old['stopped'],
                passed=old['stopped'] == row['probe']['passed'])


def search(task, kernels):
    base, x, answer, clean, known, metric, error = generate(
        task['flight'], task['component'], task['case'], kernels)
    if task['start_index']:
        x = np.clip(x+.01*(-1.)**np.arange(len(x)), -1., 1.)
    fit = spatial.solver.METHODS['bounded'](base, MODEL, start=x, maximum_evaluations=200)
    row = audit(base, np.array(fit['normalized_parameters']), clean, metric)
    ref = base.whiten(known-base.gps)
    row.update(answer=answer.tolist(), start=x.tolist(), reference=float(ref@ref),
               injected_m=error.tolist(), solver_calls=fit['evaluations'], contacts=fit['active_bounds'],
               solver_probe=fit['stability_probe'], reason=fit['message'], history=fit['step_history'],
               relative_gradient=fit['exact_projected_gradient_relative'], stopped=fit['converged'],
               replayed=abs(row['cost']-fit['residual_sum_squares']) <= 1e-6*max(1.,row['cost']))
    row['passed'] = bool(spatial.qualified(row) and row['probe']['passed']
                         and row['solver_probe']['reason'] == row['probe']['reason'])
    return row


def _evaluate(task, context):
    recoverable.project_root(context.root)
    context.charge(bound_calls=1, bound_steps=task['limits']['bound_steps'])
    spatial.ambiguity(json.loads(context.input_path('ambiguity').read_bytes())['results'])
    kernels = spatial.phases.kernels(context)
    count = 0
    def reserve(**work):
        nonlocal count
        context.charge(**work)
        count += work['native_calls']
    kernels['reserve'] = reserve
    prior = 'source' in task
    row = fixed(task, context, kernels) if prior else search(task, kernels)
    if count != row.get('solver_calls', 0)+3+int('actual' in row['probe']):
        raise ValueError('native charge mismatch')
    context.save('diagnosis.json', dict(row, calls=count, identity=task['identity']))
    return dict(passed=row['passed'], scientific_decision='abstain', observed_fit_starts=0,
                generated_fit_starts=int(not prior), evaluations=count)


evaluate = recoverable.guarded(_evaluate)


def tasks():
    def task(identity, case, i, calls, **extra):
        return dict(identity=identity, case=case, start_index=i, input_key='parent',
                    native_packets=spatial.PACKETS, native_kind='tangent', **extra,
                    limits=dict(spatial.phases.limits(calls, spatial.PACKETS), bound_calls=1, bound_steps=calls))
    rows = [task(f'prior-{case}-{i}', case, i, 4, source=f'{case}-1-{i}')
            for case in CASES for i in (0, 1)]
    for j, component in enumerate(TARGETS):
        for k, flight in enumerate(FLIGHTS):
            cases = CASES[::-1] if (j+k)%2 else CASES
            rows.extend(task(f'{flight}-{component}-{case}-{i}', case, i, 204,
                             component=component, flight=flight) for case in cases for i in (0, 1))
    return rows


if __name__ == '__main__':
    if sys.argv[1] not in ('request', 'prepare', 'report', 'run'):
        raise SystemExit('Use the study service for execution.')
    print(stage(sys.argv[1], 'errors', 'analysis/lll/flight_errors.py', TESTS,
                'Generated GPS error components and last-step stability including four fixed N11 endpoints',
                dict(parent=DOC+'spatial-results.json', ambiguity=DOC+'solver-results.json'),
                tasks(), workers=4, wall=43200, seeds=('analysis/lll/ilvis0_tangent.cpp',
                'analysis/lll/ilvis0_native.c', 'analysis/tests/test_task_resume.py')))
