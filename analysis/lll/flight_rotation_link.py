# SPDX-License-Identifier: AGPL-3.0-or-later
"""C07 and C08. Separate tasks for each training fit, then sealed predictions."""
import json
from pathlib import Path
import sys

from . import rotation_pair as pair
from .flight_review import DOC, stage
from .studies import recoverable

TESTS = ['test_null', 'test_unrelated_vectors', 'test_independent_inversions',
         'test_mismatch', 'test_unidentifiable', 'test_no_leak', 'test_shared_error',
         'test_incomplete', 'test_held_order', 'test_inventory']
PARENT = DOC+'rotation-link-results.json'


def task(key, steps, **kw):
    return dict(identity=key, input_key='plan', **kw,
                limits=dict(native_calls=0, packet_visits=0, bound_calls=1, bound_steps=steps))


def cases():
    for field in pair.FIELDS:
        for error in pair.ERRORS:
            for seed in range(3 if error in ('small','stress') else 1):
                yield f'{field}-{error}-{seed}', dict(field=field, error=error, seed=seed)


def tasks(scoring):
    if scoring:
        return [task(key,pair.TEST,channel='score',**c) for key,c in cases()]
    return [task(f'{key}-{channel}',pair.TRAIN,channel=channel,**c)
            for key,c in [*cases(),('degenerate',dict(field='equal',error='exact',seed=0))]
            for channel in ('gyro','force')]


def fit(channel, field, error, seed, degenerate):
    gyro, force = pair.FIELDS[field]
    if channel == 'gyro':
        data = pair.gyro_records(gyro,error,seed,fixed=degenerate)
        result = pair.solve(pair.gyro_system(*data))
        truth = gyro
    elif channel == 'force':
        data = pair.flight_records(force,error,seed,fixed_speed=degenerate)
        result = pair.solve(pair.force_system(*data))
        truth = force
    else:
        raise ValueError('unknown channel')
    # Reveal control truth only to score the finished inversion.
    beta = result['coefficients']
    deviation = None if beta is None else max(abs(b-a) for a,b in zip(truth,beta[:3],strict=True))
    passed = beta is None if degenerate else (beta is not None and deviation < (1e-7 if error=='exact' else 1.))
    return dict(result,channel=channel,field=field,error=error,seed=seed,
                max_error_dph=deviation,degenerate=degenerate,passed=passed)


def score(saved, key, field, error, seed):
    rows = []
    for channel in ('gyro','force'):
        entry = saved[key+'-'+channel]
        r = entry['data']
        if (r['field'],r['error'],r['seed'],r['channel'],r['degenerate']) != (field,error,seed,channel,False):
            raise ValueError('training case differs')
        rows.append(r)
    gyro, force = pair.FIELDS[field]
    later = pair.flight_records(force,error,seed,held=True)
    values = pair.forecast(*rows,later)
    expected = gyro == force
    recovered = all(r['passed'] for r in rows)
    correct = expected == values['consistent']
    return dict(values,field=field,error=error,seed=seed,expected=expected,
                recovered=recovered,correct=correct,passed=correct and recovered)


def _evaluate(task, context):
    recoverable.project_root(context.root)
    key = task['identity']
    args = [task[k] for k in ('field','error','seed')]
    if task['channel'] == 'score':
        saved = json.loads(context.input_path('training').read_bytes())['results']
        context.charge(bound_calls=1,bound_steps=pair.TEST)
        output = score(saved,key,*args)
    else:
        context.charge(bound_calls=1,bound_steps=pair.TRAIN)
        output = fit(task['channel'],*args,key.startswith('degenerate-'))
    context.save('diagnosis.json',output)
    return dict(passed=output['passed'],scientific_decision='abstain',observed_fit_starts=0)


evaluate = recoverable.guarded(_evaluate)


def main(name, action):
    if name not in ('link','check'):
        raise ValueError('unknown phase')
    scoring = name=='check'
    if scoring and action == 'prepare':
        main('link','report')
        rows = json.loads(Path(PARENT).read_bytes())['results']
        for k,r in rows.items():
            if (r['data']['coefficients'] is None) != k.startswith('degenerate-'):
                raise ValueError('unexpected rank failure or ambiguity accepted')
    return stage(action,'rotation-'+name,'analysis/lll/flight_rotation_link.py',TESTS,
        'Generated independent rate controls only. No aircraft fit or consumer inference.',
        dict(training=PARENT) if scoring else {}, tasks(scoring),
        seeds=(DOC+'rotation-check-plan.md',) if not scoring else (),
        workers=1,wall=120,recovery_request=DOC+'rotation-recovery-request.json')


if __name__ == '__main__':
    print(main(*sys.argv[1:]))
