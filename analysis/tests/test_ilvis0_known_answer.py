# SPDX-License-Identifier: AGPL-3.0-or-later
import csv
import gzip
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from lll import ilvis0_control_shards as runner, ilvis0_known_answer as known
from lll import ilvis0_segments as segments, ilvis0_stretch_checks as checks

ROOT = Path(__file__).resolve().parents[2]
GLOBE, DISC, DISC_FIELD = known.ORIGINS


def _case(name='a', packets=10):
    origins = {model: dict(active_parameters=['p', 'q'], normalized_parameters=[.1, -.2],
                           residual_sum_squares=2.+index, converged=True)
               for index, model in enumerate(known.ORIGINS)}
    return dict(segment_id=name, date='2010-04-14', source_task='task-'+name, filename=name+'.013',
                source_path=f'data/ilvis0-ready/task-{name}/decoded/{name}.013.gz', source_sha256='s'*64,
                compressed_bytes=5, native_packets=packets, noise_cost=2., origins=origins)


def _task(origin=DISC, fit=None):
    fit = fit or known.fit_grid()[0]
    return next(row for row in known.tasks(dict(cases=[_case()]))
                if row['origin'] == origin and row['fit'] == fit)


def test_the_four_stretches_follow_the_stated_rule():
    def row(name, latitude, ratio, allowance=10., fitted='True'):
        return dict(segment_id=name, date='d-'+name, mean_latitude_deg=str(latitude),
                    allowance_dph=str(allowance), ratio_to_globe=str(ratio), fitted=fitted)
    table = [row('n1', 72, 1.2), row('n2', 73, 1.1), row('n3', 75, 1.3), row('n0', 80, 1.0, fitted='False'),
             row('n2', 73, 900., allowance=3.), row('s1', -60, 50.), row('s2', -61, 9.), row('s3', -62, 400.),
             row('s4', -63, 30.), row('s5', -64, 2000.)]
    picks = known.choose(table)
    assert [pick['segment_id'] for pick in picks] == ['n2', 'n1', 's2', 's1']
    assert picks[3]['role'] == 'southern stretch with the median ratio'
    with pytest.raises(ValueError):
        known.choose([row('n1', 72, 1.2), row('s1', -60, 50.)])
    with (ROOT/known.TABLE).open(newline='') as stream:
        published = known.choose(list(csv.DictReader(stream)))
    assert [pick['date'] for pick in published] == ['2010-04-14', '2010-04-09', '2015-09-29', '2009-10-29']


def test_each_task_is_one_fit_of_one_made_track():
    rows = known.tasks(dict(cases=[_case('a', 10), _case('b', 7)]))
    assert len(rows) == 2*3*6 and len({row['identity'] for row in rows}) == len(rows)
    assert all(runner.IDENTITY.fullmatch(row['identity']) for row in rows)
    assert {(row['origin'], row['fit']['model'], row['fit']['offset_dph']) for row in rows} == {
        (origin, model, offset) for origin in known.ORIGINS for model in known.ORIGINS for offset in (3., 10.)}
    assert {row['fit']['case'] for row in rows} == {'unsubtracted'}
    first = rows[0]
    assert first['identity'] == 'a-from-sphere_rotating-sphere_rotating-unsubtracted-3dph'
    assert first['limits'] == dict(native_calls=202, packet_visits=2020, bound_calls=0, bound_steps=0)
    longest = '0'*24+'-from-'+DISC_FIELD+'-'+checks.label(dict(model=DISC_FIELD, case='unsubtracted', offset_dph=10.))
    assert runner.IDENTITY.fullmatch(longest)


def test_noise_is_fixed_by_the_stretch_and_costs_what_was_asked():
    problem = SimpleNamespace(gps=np.zeros((600, 3)), unwhiten_stacked=lambda values: 2.*values)
    first = known.noise(problem, 'a', 10.)
    assert first.shape == (600, 3) and np.array_equal(first, known.noise(problem, 'a', 10.))
    assert not np.array_equal(first, known.noise(problem, 'b', 10.))
    whitened = first.ravel()/2.
    assert float(whitened@whitened) == pytest.approx(10., rel=.15)
    assert np.allclose(known.noise(problem, 'a', 40.), 2.*first)


class _Problem:
    """A stand-in whose error law is the identity and whose run returns fixed positions."""

    def __init__(self, gps, clean):
        self.gps, self.clean = gps, clean
        self.bounds = SimpleNamespace(active=['p', 'q'])
        self.asked = []

    def prediction_tangent(self, point, model):
        self.asked.append((point.tolist(), model))
        return self.clean.copy(), None, 0

    def whiten(self, difference):
        return np.asarray(difference).ravel()

    def unwhiten_stacked(self, values):
        return values


def test_a_made_track_is_the_saved_run_plus_noise_and_must_reproduce_the_saved_cost(monkeypatch):
    gps = np.zeros((40, 3))
    clean = np.full((40, 3), .01)
    problem = _Problem(gps, clean)
    built = []
    monkeypatch.setattr(checks, 'receiver_covariance', lambda times, track: 'covariance')
    monkeypatch.setattr(checks, 'build_problem',
                        lambda values, times, track, covariance, fit, **kwargs: built.append(fit) or (problem, None))
    case = _case()
    case['origins'][DISC]['residual_sum_squares'] = float((clean**2).sum())
    track, returned, made = known.made_track('values', 'times', gps, case, DISC, kernel=1, tangent=2, reserve=3)
    assert built == [dict(model=DISC, case='unsubtracted', offset_dph=3.)]
    assert problem.asked == [([.1, -.2], DISC)]
    assert np.array_equal(returned, clean)
    assert np.allclose(track-clean, known.noise(problem, 'a', 2.))
    assert made['origin'] == DISC and made['reproduced_saved_cost'] == pytest.approx(.012)
    assert len(made['made_track_sha256']) == 64
    again, _, repeat = known.made_track('values', 'times', gps, case, DISC, kernel=1, tangent=2, reserve=3)
    assert np.array_equal(again, track) and repeat['made_track_sha256'] == made['made_track_sha256']

    case['origins'][DISC]['residual_sum_squares'] *= 1.001
    with pytest.raises(ValueError, match='reproduce the saved cost'):
        known.made_track('values', 'times', gps, case, DISC, kernel=1, tangent=2, reserve=3)
    case['origins'][DISC]['active_parameters'] = ['p']
    with pytest.raises(ValueError, match='do not match'):
        known.made_track('values', 'times', gps, case, DISC, kernel=1, tangent=2, reserve=3)


def _context(tmp_path, saved, case):
    manifest = dict(scope=known.SCOPE, sources={'analysis/lll/ilvis0_native.c': 'v',
                                                'analysis/lll/ilvis0_tangent.cpp': 't'})
    cases = tmp_path/'cases.json'
    cases.write_text(json.dumps(dict(cases=[case])))
    return SimpleNamespace(root=tmp_path, shard=0, manifest=manifest, finished=False, charge=None,
                           input_path=lambda key: cases, save=lambda name, value: saved.update({name: value}))


def _patched(monkeypatch, track, clean):
    from lll import ilvis0_exploratory as exploratory, ilvis0_shape as shape

    monkeypatch.setattr(known, 'load_stretch', lambda task, context: ('values', 'times', 'real', dict(note='p')))
    monkeypatch.setattr(exploratory, 'load_kernel', lambda directory: ('kernel', dict(source_sha256='v')))
    monkeypatch.setattr(shape, 'load_tangent', lambda directory: ('tangent', dict(source_sha256='t')))
    monkeypatch.setattr(checks, 'receiver_covariance', lambda times, gps: ('covariance', id(gps)))
    monkeypatch.setattr(known, 'made_track', lambda values, times, gps, case, origin, **kwargs: (
        track, clean, dict(origin=origin, made_track_sha256='h')))


def test_a_fit_sees_the_made_track_and_not_the_known_settings(tmp_path, monkeypatch):
    clean = np.zeros((5, 3))
    track = clean+.5
    _patched(monkeypatch, track, clean)
    seen = {}

    def build(values, times, gps, covariance, fit, **kwargs):
        seen.update(values=values, gps=gps, covariance=covariance, fit=fit, extra=kwargs)
        return _Problem(gps, clean), 'start'

    def run(problem, point, model):
        seen.update(point=point)
        return dict(model=model, residual_sum_squares=3., converged=True, evaluations=40)

    monkeypatch.setattr(checks, 'build_problem', build)
    monkeypatch.setattr(checks, 'run_fit', run)
    task, saved = _task(), {}
    done = known._evaluate(task, _context(tmp_path, saved, _case()))
    assert seen['gps'] is track and seen['covariance'] == ('covariance', id(track))
    assert seen['values'] == 'values' and seen['point'] == 'start' and seen['fit'] == task['fit']
    assert set(seen['extra']) == {'kernel', 'tangent', 'reserve'}
    assert done['passed'] is True and done['origin'] == DISC and done['observed_fit_starts'] == 0
    assert done['known_settings_cost'] == pytest.approx(15*.25)
    assert saved['fit.json']['origin'] == DISC and saved['fit.json']['made_track_sha256'] == 'h'
    assert saved['fit.json']['known_settings_cost'] == done['known_settings_cost']


def test_a_fit_error_is_kept_and_a_stop_is_passed_on(tmp_path, monkeypatch):
    clean = np.zeros((5, 3))
    _patched(monkeypatch, clean+.5, clean)
    monkeypatch.setattr(checks, 'build_problem', lambda *args, **kwargs: (_Problem(args[2], clean), 'start'))
    task, saved = _task(), {}

    def diverge(problem, point, model):
        raise FloatingPointError('fit diverged')
    monkeypatch.setattr(checks, 'run_fit', diverge)
    failed = known._evaluate(task, _context(tmp_path, saved, _case()))
    assert failed['passed'] is False and failed['error'] == 'fit diverged'
    assert saved['fit.json']['error'] == 'fit diverged' and saved['fit.json']['origin'] == DISC

    def stop(problem, point, model):
        raise runner.BudgetStopped('original cooperative deadline exhausted')
    monkeypatch.setattr(checks, 'run_fit', stop)
    saved.clear()
    with pytest.raises(runner.BudgetStopped):
        known._evaluate(task, _context(tmp_path, saved, _case()))
    assert 'fit.json' not in saved

    with pytest.raises(ValueError, match='unchanged declared study'):
        known._evaluate(dict(task, limits=dict(task['limits'], native_calls=201)),
                        _context(tmp_path, saved, _case()))
    with pytest.raises(ValueError, match='unchanged declared study'):
        known._evaluate(dict(task, origin='sphere_still'), _context(tmp_path, saved, _case()))
    assert known.evaluate is not known._evaluate


def test_the_stretch_is_loaded_from_a_recovery_stage_folder(tmp_path, monkeypatch):
    (tmp_path/'analysis/lll').mkdir(parents=True)
    (tmp_path/'analysis/lll/__init__.py').touch()
    (tmp_path/'AGENTS.md').touch()
    task = _task()
    source = tmp_path/task['source_path']
    source.parent.mkdir(parents=True)
    source.write_bytes(b'12345')
    stage = tmp_path/'data'/(known.ID+'-recovery')/'stage-000'
    stage.mkdir(parents=True)
    inputs = dict(selection=stage/'selection.json.gz', contexts=stage/'contexts.json')
    segment = dict(segment_id=task['segment_id'])
    with gzip.open(inputs['selection'], 'wt') as stream:
        json.dump(dict(selected=[dict(task=task['source_task'], segment=segment)]), stream)
    inputs['contexts'].write_text(json.dumps(dict(results=[
        dict(task_id=task['source_task'], inspection=dict(source_sha256=task['source_sha256']))])))
    seen = {}

    def extract(path, context, chosen):
        seen.update(path=path, segment=chosen)
        return list(range(10)), 'times', 'gps', dict(source_sha256=task['source_sha256'])

    monkeypatch.setattr(segments, 'extract_segment', extract)
    context = SimpleNamespace(root=stage, input_path=lambda key: inputs[key])
    values, times, gps, provenance = known.load_stretch(task, context)
    assert seen == dict(path=source, segment=segment) and len(values) == 10 and gps == 'gps'
    source.write_bytes(b'123456')
    with pytest.raises(ValueError, match='byte count'):
        known.load_stretch(task, context)
