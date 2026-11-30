# SPDX-License-Identifier: AGPL-3.0-or-later
import csv
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from lll import ilvis0_control_shards as runner, ilvis0_known_answer as known
from lll import ilvis0_known_answer_search as search, ilvis0_stretch_checks as checks

ROOT = Path(__file__).resolve().parents[2]
GLOBE, DISC, DISC_FIELD = known.ORIGINS
ACTIVE = ['attitude_x', 'velocity_x', 'position_y', 'accel_gain_x', 'accel_bias_x', 'gyro_bias_y', 'gyro_gain_z',
          'lever_x', 'gravity_delta', 'time_offset']
KNOWN = [.9, -.8, .7, .6, -.5, -1., 1., .25, -.125, .5]


def _case(name='a', packets=10):
    origins = {model: dict(active_parameters=list(ACTIVE), normalized_parameters=list(KNOWN),
                           residual_sum_squares=2.+index, converged=True)
               for index, model in enumerate(known.ORIGINS)}
    return dict(segment_id=name, date='2010-04-14', source_task='task-'+name, filename=name+'.013',
                source_path=f'data/ilvis0-ready/task-{name}/decoded/{name}.013.gz', source_sha256='s'*64,
                compressed_bytes=5, native_packets=packets, noise_cost=2., origins=origins,
                made_track_sha256={model: 'h-'+model for model in known.ORIGINS})


def _task(origin=DISC, allowance=10., kind='published'):
    return next(row for row in search.tasks(dict(cases=[_case()]))
                if row['origin'] == origin and row['fit']['offset_dph'] == allowance and row['search'] == kind)


def test_each_task_is_one_search_of_one_made_track():
    rows = search.tasks(dict(cases=[_case('a', 10), _case('b', 7)]))
    assert len(rows) == 2*3*2*4 and len({row['identity'] for row in rows}) == len(rows)
    assert all(runner.IDENTITY.fullmatch(row['identity']) for row in rows)
    assert all(row['fit'] == dict(model=row['origin'], case='unsubtracted', offset_dph=row['fit']['offset_dph'])
               for row in rows)
    assert {(row['origin'], row['fit']['offset_dph'], row['search']) for row in rows} == {
        (origin, offset, kind) for origin in known.ORIGINS for offset in (3., 10.) for kind in search.SEARCHES}
    first = rows[0]
    assert first['identity'] == 'a-sphere_rotating-unsubtracted-3dph-published'
    assert first['limits'] == dict(native_calls=1+5*201, packet_visits=(1+5*201)*10, bound_calls=0, bound_steps=0)
    control = next(row for row in rows if row['search'] == 'known-settings')
    assert control['limits'] == dict(native_calls=202, packet_visits=2020, bound_calls=0, bound_steps=0)
    longest = '0'*24+'-'+checks.label(dict(model=DISC_FIELD, case='unsubtracted', offset_dph=10.))+'-known-settings'
    assert runner.IDENTITY.fullmatch(longest)


def test_shifted_starts_move_only_instrument_settings_and_are_fixed_in_advance():
    point = np.array([0., 0., 0., .3, 0., 0., 0., 0., 0., 0.])
    same = search.start(ACTIVE, point, 'published', segment_id='a', saved=None, allowance=3.)
    assert np.array_equal(same, point)
    one = search.start(ACTIVE, point, 'shifted-1', segment_id='a', saved=None, allowance=3.)
    assert np.array_equal(one[:4], point[:4]) and np.all(abs(one[4:]) <= .5) and np.all(one[4:] != 0.)
    assert np.array_equal(one, search.start(ACTIVE, point, 'shifted-1', segment_id='a', saved=None, allowance=10.))
    two = search.start(ACTIVE, point, 'shifted-2', segment_id='a', saved=None, allowance=3.)
    other = search.start(ACTIVE, point, 'shifted-1', segment_id='b', saved=None, allowance=3.)
    assert not np.array_equal(one[4:], two[4:]) and not np.array_equal(one[4:], other[4:])
    # The draw belongs to the setting's name, so every candidate gets the same shift.
    reordered = ACTIVE[:4]+ACTIVE[:3:-1]
    again = search.start(reordered, point, 'shifted-1', segment_id='a', saved=None, allowance=3.)
    assert dict(zip(reordered, again)) == dict(zip(ACTIVE, one))
    assert np.array_equal(point, [0., 0., 0., .3, 0., 0., 0., 0., 0., 0.])


def test_the_control_starts_from_the_known_instrument_settings():
    point = np.array([.01, .02, .03, .3, 0., 0., 0., 0., 0., 0.])
    saved = _case()['origins'][DISC]
    same = search.start(ACTIVE, point, 'known-settings', segment_id='a', saved=saved, allowance=3.)
    assert np.allclose(same, [.01, .02, .03]+KNOWN[3:])
    wide = search.start(ACTIVE, point, 'known-settings', segment_id='a', saved=saved, allowance=10.)
    # Only the gyro offset has a wider range at 10 degrees/hour, so only it is rescaled.
    assert np.allclose(wide, [.01, .02, .03, .6, -.5, -.3, 1., .25, -.125, .5])
    with pytest.raises(ValueError, match='matching known settings'):
        search.start(ACTIVE[1:], point[1:], 'known-settings', segment_id='a', saved=saved, allowance=3.)
    with pytest.raises(ValueError, match='declared search'):
        search.start(ACTIVE, point, 'elsewhere', segment_id='a', saved=saved, allowance=3.)


class _Problem:
    """A stand-in whose error law is the identity."""

    def __init__(self, gps):
        self.gps = gps
        self.bounds = SimpleNamespace(active=list(ACTIVE))

    def whiten(self, difference):
        return np.asarray(difference).ravel()


def _context(tmp_path, saved, case):
    manifest = dict(scope=search.SCOPE, sources={'analysis/lll/ilvis0_native.c': 'v',
                                                 'analysis/lll/ilvis0_tangent.cpp': 't'})
    cases = tmp_path/'cases.json'
    cases.write_text(json.dumps(dict(cases=[case])))
    return SimpleNamespace(root=tmp_path, shard=0, manifest=manifest, finished=False, charge=None,
                           input_path=lambda key: cases, save=lambda name, value: saved.update({name: value}))


def _patched(monkeypatch, track, clean, seen, origin=DISC):
    from lll import ilvis0_exploratory as exploratory, ilvis0_shape as shape

    monkeypatch.setattr(known, 'load_stretch', lambda task, context: ('values', 'times', 'real', dict(note='p')))
    monkeypatch.setattr(exploratory, 'load_kernel', lambda directory: ('kernel', dict(source_sha256='v')))
    monkeypatch.setattr(shape, 'load_tangent', lambda directory: ('tangent', dict(source_sha256='t')))
    monkeypatch.setattr(checks, 'receiver_covariance', lambda times, gps: ('covariance', id(gps)))
    monkeypatch.setattr(known, 'made_track', lambda values, times, gps, case, made_by, **kwargs: (
        track, clean, dict(origin=made_by, made_track_sha256='h-'+made_by)))

    def build(values, times, gps, covariance, fit, **kwargs):
        seen.update(gps=gps, covariance=covariance, fit=fit, extra=kwargs)
        return _Problem(gps), np.array([0., 0., 0., .3, 0., 0., 0., 0., 0., 0.])
    monkeypatch.setattr(checks, 'build_problem', build)


def _fits(monkeypatch, seen, outcomes):
    """Each round moves every setting by 0.01 unless the outcome says otherwise."""
    seen['starts'] = []

    def run(problem, point, model):
        cost, converged, moved = outcomes[len(seen['starts'])]
        seen['starts'].append(np.array(point))
        reached = np.array(point)+(.01 if moved else 0.)
        return dict(model=model, residual_sum_squares=cost, converged=converged, evaluations=199,
                    normalized_parameters=reached.tolist(), parameters=dict(note=len(seen['starts'])))
    monkeypatch.setattr(checks, 'run_fit', run)


def test_a_search_repeats_the_published_fit_from_where_it_stopped(tmp_path, monkeypatch):
    clean = np.zeros((5, 3))
    track, seen, saved = clean+.5, {}, {}
    _patched(monkeypatch, track, clean, seen)
    _fits(monkeypatch, seen, [(9., False, True)]*8)
    task = _task()
    done = search._evaluate(task, _context(tmp_path, saved, _case()))
    assert seen['gps'] is track and seen['covariance'] == ('covariance', id(track)) and seen['fit'] == task['fit']
    assert len(seen['starts']) == 5 and done['rounds_run'] == 5 and done['stopped'] == 'round limit'
    assert np.array_equal(seen['starts'][0], [0., 0., 0., .3, 0., 0., 0., 0., 0., 0.])
    assert all(np.allclose(later, earlier+.01) for earlier, later in zip(seen['starts'], seen['starts'][1:]))
    assert done['passed'] is True and done['evaluations'] == 5*199 and done['made_track_fit_starts'] == 5
    assert done['known_settings_cost'] == pytest.approx(15*.25) and done['observed_fit_starts'] == 0
    assert {f'round-{index}.json' for index in range(1, 6)} <= set(saved)
    assert [row['residual_sum_squares'] for row in saved['search.json']['rounds']] == [9.]*5
    assert saved['search.json']['made_track_sha256'] == 'h-'+DISC and saved['search.json']['search'] == 'published'

    saved.clear()
    _fits(monkeypatch, seen, [(9., False, True), (4., True, True), (1., True, True)])
    done = search._evaluate(task, _context(tmp_path, saved, _case()))
    assert done['rounds_run'] == 2 and done['stopped'] == 'stopping check met' and done['converged'] is True
    assert done['residual_sum_squares'] == 4. and 'round-3.json' not in saved

    saved.clear()
    _fits(monkeypatch, seen, [(9., False, True), (9., False, False), (1., True, True)])
    done = search._evaluate(task, _context(tmp_path, saved, _case()))
    assert done['rounds_run'] == 2 and done['stopped'] == 'no progress' and done['converged'] is False

    saved.clear()
    _fits(monkeypatch, seen, [(9., False, True)]*8)
    done = search._evaluate(_task(kind='known-settings'), _context(tmp_path, saved, _case()))
    assert done['rounds_run'] == 1 and len(seen['starts']) == 1
    assert np.allclose(seen['starts'][0], [0., 0., 0., .6, -.5, -.3, 1., .25, -.125, .5])


def test_a_blind_search_is_not_given_the_known_settings(tmp_path, monkeypatch):
    clean = np.zeros((5, 3))
    seen, saved, asked = {}, {}, []
    _patched(monkeypatch, clean+.5, clean, seen)
    _fits(monkeypatch, seen, [(9., True, True)]*4)
    real = search.start

    def watched(active, point, kind, *, segment_id, saved, allowance):
        asked.append((kind, saved))
        return real(active, point, kind, segment_id=segment_id, saved=saved, allowance=allowance)
    monkeypatch.setattr(search, 'start', watched)
    for kind in search.SEARCHES:
        search._evaluate(_task(kind=kind), _context(tmp_path, saved, _case()))
    assert [(kind, given is None) for kind, given in asked] == [
        ('published', True), ('shifted-1', True), ('shifted-2', True), ('known-settings', False)]
    assert set(seen['extra']) == {'kernel', 'tangent', 'reserve'}


def test_a_remade_track_must_match_the_sealed_one(tmp_path, monkeypatch):
    clean = np.zeros((5, 3))
    seen, saved = {}, {}
    _patched(monkeypatch, clean+.5, clean, seen)
    _fits(monkeypatch, seen, [(9., True, True)])
    case = _case()
    case['made_track_sha256'][DISC] = 'another'
    with pytest.raises(ValueError, match='differs from the one sealed'):
        search._evaluate(_task(), _context(tmp_path, saved, case))
    assert seen['starts'] == [] and 'search.json' not in saved


def test_a_fit_error_is_kept_and_a_stop_is_passed_on(tmp_path, monkeypatch):
    clean = np.zeros((5, 3))
    seen, saved = {}, {}
    _patched(monkeypatch, clean+.5, clean, seen)
    task = _task()
    count = []

    def second_round_fails(problem, point, model):
        count.append(1)
        if len(count) == 2:
            raise FloatingPointError('fit diverged')
        return dict(model=model, residual_sum_squares=7., converged=False, evaluations=199,
                    normalized_parameters=(np.array(point)+.01).tolist(), parameters={})
    monkeypatch.setattr(checks, 'run_fit', second_round_fails)
    failed = search._evaluate(task, _context(tmp_path, saved, _case()))
    assert failed['passed'] is False and failed['error'] == 'fit diverged' and failed['stopped'] == 'fit error'
    assert failed['rounds_run'] == 1 and failed['residual_sum_squares'] == 7.
    assert 'round-1.json' in saved and saved['search.json']['error'] == 'fit diverged'

    def stop(problem, point, model):
        raise runner.BudgetStopped('original cooperative deadline exhausted')
    monkeypatch.setattr(checks, 'run_fit', stop)
    saved.clear()
    with pytest.raises(runner.BudgetStopped):
        search._evaluate(task, _context(tmp_path, saved, _case()))
    assert 'search.json' not in saved

    with pytest.raises(ValueError, match='unchanged declared study'):
        search._evaluate(dict(task, limits=dict(task['limits'], native_calls=202)),
                         _context(tmp_path, saved, _case()))
    with pytest.raises(ValueError, match='unchanged declared study'):
        search._evaluate(dict(task, search='elsewhere'), _context(tmp_path, saved, _case()))
    with pytest.raises(ValueError, match='unchanged declared study'):
        search._evaluate(dict(task, fit=dict(task['fit'], model=GLOBE)), _context(tmp_path, saved, _case()))
    assert search.evaluate is not search._evaluate


def test_the_saved_cases_match_the_published_known_answer_tables():
    cases = json.loads((ROOT/search.CASES).read_bytes())
    source = json.loads((ROOT/known.CASES).read_bytes())
    assert cases['source'] == known.ID and len(cases['cases']) == 4
    names = {'globe': GLOBE, 'disc': DISC, 'disc_field': DISC_FIELD}
    with (ROOT/known.FOLDER/'fits.csv').open(newline='') as stream:
        published = {(row['segment_id'], names[row['origin']], f"{float(row['allowance_dph']):g}"): row
                     for row in csv.DictReader(stream)}
    assert len(published) == 24
    for case, original in zip(cases['cases'], source['cases']):
        assert {key: case[key] for key in original} == original
        assert set(case['made_track_sha256']) == set(known.ORIGINS)
        assert all(len(value) == 64 for value in case['made_track_sha256'].values())
        for origin in known.ORIGINS:
            for allowance, first in case['first_fits'][origin].items():
                row = published[case['segment_id'], origin, allowance]
                own = {GLOBE: 'globe', DISC: 'disc', DISC_FIELD: 'disc_field'}[origin]
                assert first['residual_sum_squares'] == pytest.approx(float(row[own+'_cost']), rel=1e-12)
                assert first['known_settings_cost'] == pytest.approx(float(row['known_settings_cost']), rel=1e-12)
    assert len(search.tasks(cases)) == 96
    assert sum(row['limits']['native_calls'] for row in search.tasks(cases)) == 24*(3*1006+202)
