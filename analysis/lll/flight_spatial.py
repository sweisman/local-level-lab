# SPDX-License-Identifier: AGPL-3.0-or-later
"""Full native three-dimensional generated control with fresh receiver initialization."""
import json
import sys

import numpy as np
from scipy.spatial.transform import Rotation

from . import flight_solver as solver, ilvis0_fit_phases as phases, ilvis0_stretch_checks as checks
from .flight_review import DOC, stage
from .studies import recoverable
from .studies.artifacts import digest

SECONDS = 240
PACKETS = SECONDS*200
MODEL = 'sphere_rotating'
TESTS = ['test_recording', 'test_seed_change', 'test_spatial_pair', 'test_spatial_tasks',
         'test_ambiguity_receipt', 'test_reboot_resume_skips_sealed_and_preserves_charges']


def recording(seconds):
    """Independent, deterministic sensor input and a straight nominal track for the generator."""
    t = (np.arange(seconds*200)+.5)*.005
    values = np.zeros((len(t), 15))
    values[:, 9:12] = .005*np.column_stack((.003*np.cos(.21*t), .002*np.sin(.18*t),
                                            .004*np.sin(.088*t)+.001*np.cos(.37*t)))
    values[:, 12:15] = .005*np.column_stack((.14*np.sin(.24*t), .18*np.cos(.13*t),
                                            -9.81+.08*np.sin(.28*t)))
    times = np.arange(seconds)+.252
    reference = np.column_stack((np.radians(-60.)+times*175/6371000.,
                                 np.full(seconds, np.radians(20.)), np.full(seconds, 9000.)))
    return values, times, reference


def calibration():
    return np.array([0.]*9 + [.12, -.15, .08, .012, -.02, .016, -.12, .15, .05,
                              .015, -.013, .002, .12, -.09, .15, .03, .17])


def rebase(original, fitted, truth):
    """Express the same physical initial state in the solver's new GPS-derived frame."""
    if np.any(truth[:9]) or truth.shape != (26,):
        raise ValueError('expected the generator origin')
    names = fitted.bounds.active
    x = np.zeros(len(names))
    x[:26] = truth
    if fitted.bounds.fit_earth_removal:
        x[-1] = -1.
    a, b = original.initial, fitted.initial
    coordinates = ['latitude_rad', 'longitude_rad', 'height_m']
    diff = np.array([a[k]-b[k] for k in coordinates])
    metric = solver.flight_local.physical_metric([[b[k] for k in coordinates]])[0]
    position = diff*metric*np.array([1., 1., -1.])
    angle = Rotation.from_matrix(b['attitude_body_to_ned'].T@a['attitude_body_to_ned']).as_rotvec()
    speed = a['velocity_ned_mps']-b['velocity_ned_mps']
    x[:9] = np.r_[angle, speed, position]/np.array([fitted.bounds.limits[k] for k in names[:9]])
    fitted.bounds.decode(x)
    return x


def generate(case, noisy, kernels, seconds=SECONDS):
    values, times, nominal = recording(seconds)
    def build(gps, mode):
        return checks.build_problem(values, times, gps, checks.receiver_covariance(times, gps),
                                    dict(model=MODEL, case=mode, offset_dph=3.), **kernels)
    origin, _ = build(nominal, 'unsubtracted')
    truth = calibration()
    clean = origin.prediction_tangent(truth, MODEL)[0]
    z = np.random.default_rng(914078).normal(size=clean.size)
    target = clean+int(noisy)*origin.unwhiten_stacked(z).reshape(clean.shape)
    base, start = build(target, case)
    answer = rebase(origin, base, truth)
    known = base.prediction_tangent(answer, MODEL)[0]
    metric = solver.flight_local.physical_metric(clean)
    if np.max(np.abs((known-clean)*metric)) > 1e-5:
        raise ValueError('starting frame changed generating path')
    return base, start, answer, clean, known, metric


def judge(a, b):
    if a['target'] != b['target'] or a['truth'] != b['truth']:
        raise ValueError('different paths')
    err = np.asarray([r['error_m'] for r in (a, b)])
    if err.shape != (2, SECONDS, 3) or not np.isfinite(err).all():
        raise ValueError('incomplete path')
    gap = np.sqrt(np.mean((err[0]-err[1])**2, axis=0))
    rms = np.sqrt(np.mean(err**2, axis=1))
    relative = abs(a['cost']-b['cost'])/max(1., a['cost'], b['cost'])
    accurate = bool(np.max(rms) <= .01)
    repeat = bool(a['passed'] and b['passed'] and relative <= 1e-6 and max(gap) <= .01)
    centered = err-err.mean(axis=1, keepdims=True)
    return dict(passed=repeat and accurate, repeated=repeat, accurate=accurate, rms_m=rms.tolist(),
                gap_m=gap.tolist(), relative_cost=relative, mean_m=err.mean(axis=1).tolist(),
                centered_rms_m=np.sqrt(np.mean(centered**2, axis=1)).tolist())


def ambiguity(rows):
    pair = [rows[f'case000-bounded-{i}']['data'] for i in (0, 1)]
    if any(d['case_id'] != 'ambiguity' or d['method'] != 'bounded' or d['start_index'] != i
           or not d['converged'] for i, d in enumerate(pair)):
        raise ValueError('wrong control')
    result = solver.pair(solver.LocalControl(None), *pair)
    if result['qualified'] or result['cost_difference'] > 1e-6 or max(result['axis_rms']) <= .01:
        raise ValueError('ambiguity control failed')
    return result


def qualified(row):
    return bool(row['stopped'] and row['relative_gradient'] <= 1e-4 and row['replayed']
                and row['cost'] <= row['reference']+max(1e-7, row['reference']*1e-6))


def _evaluate(task, context):
    recoverable.project_root(context.root)
    if not json.loads(context.input_path('parent').read_bytes())['results']['advantage_in_control']:
        raise ValueError('height gate failed')
    ambiguity(json.loads(context.input_path('ambiguity').read_bytes())['results'])
    context.charge(bound_calls=1, bound_steps=203)
    base, x, answer, clean, known, metric = generate(task['case'], task['noisy'], phases.kernels(context))
    if task['start_index']:
        x = np.clip(x+.01*(-1.)**np.arange(len(x)), -1., 1.)
    fit = solver.METHODS['bounded'](base, MODEL, start=x, maximum_evaluations=200)
    point = np.array(fit['normalized_parameters'])
    path = base.prediction_tangent(point, MODEL)[0]
    residual = base.whiten(path-base.gps)
    reference = base.whiten(known-base.gps)
    cost = float(residual@residual)
    row = dict(target=digest(base.gps.tobytes()), truth=digest(clean.tobytes()), case=task['case'],
               noisy=task['noisy'], start_index=task['start_index'], start=x.tolist(),
               names=list(base.bounds.active), answer=answer.tolist(), point=point.tolist(),
               cost=cost, reference=float(reference@reference), error_m=((path-clean)*metric).tolist(),
               stopped=fit['converged'], relative_gradient=fit['exact_projected_gradient_relative'],
               evaluations=fit['evaluations']+3, reason=fit['message'], history=fit['evaluation_trace'],
               contacts=fit['active_bounds'], replayed=abs(cost-fit['residual_sum_squares'])<=1e-6*max(1.,cost))
    row['passed'] = qualified(row)
    context.save('diagnosis.json', row)
    return dict(passed=row['passed'], scientific_decision='abstain', observed_fit_starts=0,
                evaluations=row['evaluations'])


evaluate = recoverable.guarded(_evaluate)


def tasks():
    return [dict(identity=f'{case}-{noise}-{i}', input_key='parent', case=case, noisy=noise,
                 start_index=i, native_packets=PACKETS, native_kind='tangent',
                 limits=dict(phases.limits(203, PACKETS), bound_calls=1, bound_steps=203))
            for noise in (0, 1) for case in checks.CASES for i in (0, 1)]


if __name__ == '__main__':
    if sys.argv[1] not in ('request', 'prepare', 'report'):
        raise SystemExit('Use lll.studies for the frozen native stage.')
    print(stage(sys.argv[1], 'spatial', 'analysis/lll/flight_spatial.py', TESTS,
          'Generated full native spatial path recovery under two processing assumptions',
          dict(parent=DOC+'nonlinear-pairs.json', ambiguity=DOC+'solver-results.json'),
          tasks(), workers=4, wall=14400, seeds=('analysis/lll/ilvis0_tangent.cpp',
          'analysis/lll/ilvis0_native.c', 'analysis/tests/test_task_resume.py')))
