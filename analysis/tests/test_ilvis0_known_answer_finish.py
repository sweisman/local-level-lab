# SPDX-License-Identifier: AGPL-3.0-or-later
import csv
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from lll import ilvis0_control_shards as runner, ilvis0_known_answer as known
from lll import ilvis0_known_answer_finish as finish, ilvis0_known_answer_search as search
from lll import ilvis0_stretch_checks as checks

ROOT = Path(__file__).resolve().parents[2]
GLOBE, DISC, DISC_FIELD = known.ORIGINS
ACTIVE = ['attitude_x', 'velocity_x', 'position_y', 'accel_gain_x', 'accel_bias_x', 'gyro_bias_y', 'gyro_gain_z',
          'lever_x', 'gravity_delta', 'time_offset']
KNOWN = [.9, -.8, .7, .6, -.5, -1., 1., .25, -.125, .5]
START = [0., 0., 0., .3, 0., 0., 0., 0., 0., 0.]


def _stretch(name, packets):
    return dict(segment_id=name, date='2010-04-14', source_task='task-'+name, filename=name+'.013',
                source_path=f'data/ilvis0-ready/task-{name}/decoded/{name}.013.gz', source_sha256='s'*64,
                compressed_bytes=5, native_packets=packets)


def _origins():
    return {model: dict(active_parameters=list(ACTIVE), normalized_parameters=list(KNOWN),
                        residual_sum_squares=2.+index) for index, model in enumerate(known.ORIGINS)}


def _cases():
    earlier = dict(_stretch('a', 10), noise_cost=2., origins=_origins(),
                   made_track_sha256={model: 'h-'+model for model in known.ORIGINS})
    new = dict(_stretch('n', 7), settings={'1': dict(noise_cost=2., origins=_origins()),
                                           '3': dict(noise_cost=3., origins=_origins())})
    return {finish.EARLIER: dict(cases=[earlier]), finish.NEW: dict(cases=[new])}


def _task(group=finish.NEW, origin=DISC, allowance=1.):
    return next(row for row in finish.tasks(_cases())
                if row['group'] == group and row['origin'] == origin and row['fit']['offset_dph'] == allowance)


def test_each_task_is_one_search_of_one_made_track():
    rows = finish.tasks(_cases())
    assert len(rows) == 3*2+3*3 and len({row['identity'] for row in rows}) == len(rows)
    assert all(runner.IDENTITY.fullmatch(row['identity']) for row in rows)
    assert {(row['group'], row['origin_dph'], row['fit']['offset_dph']) for row in rows} == {
        (finish.EARLIER, 3., 3.), (finish.EARLIER, 3., 10.), (finish.NEW, 1., 1.), (finish.NEW, 3., 3.),
        (finish.NEW, 3., 10.)}
    assert all(row['fit'] == dict(model=row['origin'], case='unsubtracted', offset_dph=row['fit']['offset_dph'])
               for row in rows)
    first = rows[0]
    assert first['identity'] == 'a-sphere_rotating-unsubtracted-3dph' and first['group'] == finish.EARLIER
    assert first['limits'] == dict(native_calls=1+15*201, packet_visits=(1+15*201)*10, bound_calls=0, bound_steps=0)
    assert rows[-1]['group'] == finish.NEW and rows[-1]['limits']['packet_visits'] == 3016*7
    longest = '0'*24+'-'+checks.label(dict(model=DISC_FIELD, case='unsubtracted', offset_dph=10.))
    assert runner.IDENTITY.fullmatch(longest)


def _row(name, date, latitude, allowance='3'):
    return dict(segment_id=name, date=date, mean_latitude_deg=str(latitude), allowance_dph=allowance,
                fitted='True', ratio_to_globe='1')


def test_the_new_stretches_are_chosen_by_date_and_hemisphere_alone():
    table = [_row('n1', '2010-03-29', 75.3), _row('n0', '2010-03-22', 42.3), _row('u', '2010-04-14', 72.6),
             _row('s9b', '2009-10-24', -62.7), _row('s9a', '2009-10-20', -62.9), _row('s9a', '2009-10-20', -62.9, '10'),
             _row('s11', '2011-10-08', -61.4), _row('s15b', '2015-09-26', -62.7), _row('s15a', '2015-09-24', -60.9),
             _row('s15u', '2015-09-22', -60.)]
    picks = finish.choose(table, {'u', 's15u'})
    assert [pick['segment_id'] for pick in picks] == ['n0', 'n1', 's9a', 's11', 's15a']
    assert picks[0] == dict(segment_id='n0', date='2010-03-22', role='northern stretch not used before',
                            mean_latitude_deg=42.3)
    assert picks[2]['role'] == 'first unused flight date of the 2009 southern campaign'
    # Fit results in the table play no part.
    changed = [dict(row, fitted='False', ratio_to_globe='99') for row in table]
    assert finish.choose(changed, {'u', 's15u'}) == picks
    with pytest.raises(ValueError, match='two unused northern'):
        finish.choose(table, {'s15u'})


def test_published_settings_are_scaled_to_the_published_allowance():
    bounds = checks.limits(1.)
    names = ['gyro_bias_x', 'accel_bias_x', 'time_offset']
    physical = dict(gyro_bias_x=bounds['gyro_bias_x'], accel_bias_x=-.5*bounds['accel_bias_x'],
                    time_offset=1.5*bounds['time_offset'], earth_removal=0.)
    table = dict(a={'bias1_unsubtracted__flat_still__cost': '41767.5'})

    def record(cost, parameters, **changes):
        return dict(dict(segment_id='a', case_id='bias1_unsubtracted', model=DISC, cost=cost,
                         parameters=json.dumps(parameters)), **changes)
    records = [record('9.', dict(physical, gyro_bias_x=0.)), record('41767.5', physical, model=GLOBE),
               record('41767.5', physical, case_id='bias1_profiled_removal'), record('41767.5', physical),
               record('41767.5', dict(physical, gyro_bias_x=0.))]
    saved = finish.published_settings(records, table, 'a', DISC, names)
    assert saved['active_parameters'] == names and saved['residual_sum_squares'] == 41767.5
    # A setting saved beyond its limit is clipped to the limit.
    assert saved['normalized_parameters'] == pytest.approx([1., -.5, 1.])
    with pytest.raises(ValueError, match='published fit with saved settings'):
        finish.published_settings(records[:3], table, 'a', DISC, names)


class _Made:
    """A stand-in whose error law is the identity and whose run returns the sum of the settings everywhere."""

    def __init__(self, gps):
        self.gps = gps
        self.bounds = SimpleNamespace(active=list(ACTIVE))

    def prediction_tangent(self, point, model):
        return np.full(self.gps.shape, float(np.sum(point))), None, None

    def whiten(self, difference):
        return np.asarray(difference).ravel()

    def unwhiten_stacked(self, vector):
        return np.asarray(vector)


def test_a_new_track_is_the_saved_run_plus_a_new_noise_draw(monkeypatch):
    gps, seen = np.zeros((4, 3)), {}

    def build(values, times, track, covariance, fit, **kwargs):
        seen.update(fit=fit, extra=kwargs)
        return _Made(track), None
    monkeypatch.setattr(checks, 'build_problem', build)
    monkeypatch.setattr(checks, 'receiver_covariance', lambda times, gps: 'covariance')
    case, total = _cases()[finish.NEW]['cases'][0], sum(KNOWN)
    for chosen in case['settings'].values():
        for row in chosen['origins'].values():
            row['residual_sum_squares'] = 12*total**2

    def make(origin=DISC, made=1.):
        return finish.made_track('values', 'times', gps, case, origin, made, kernel='k', tangent='t', reserve='r')
    track, clean, made = make()
    assert seen['fit'] == dict(model=DISC, case='unsubtracted', offset_dph=1.)
    assert seen['extra'] == dict(kernel='k', tangent='t', reserve='r')
    assert np.allclose(clean, total) and made['origin_dph'] == 1. and made['noise_cost_requested'] == 2.
    assert made['reproduced_saved_cost'] == pytest.approx(12*total**2) and len(made['made_track_sha256']) == 64
    assert not np.allclose(track, clean) and np.array_equal(track, make()[0])
    # The three candidates of one stretch share a draw; the two origin allowances do not.
    assert np.array_equal(make(GLOBE)[0], track) and not np.allclose(make(DISC, 3.)[0], track)
    assert make(DISC, 3.)[2]['noise_cost_requested'] == 3.
    case['settings']['1']['origins'][DISC]['residual_sum_squares'] *= 1.001
    with pytest.raises(ValueError, match='do not reproduce'):
        make()
    case['settings']['1']['origins'][DISC]['active_parameters'] = ACTIVE[1:]
    with pytest.raises(ValueError, match='do not match'):
        make()


class _Problem:
    """A stand-in whose error law is the identity."""

    def __init__(self, gps):
        self.gps = gps
        self.bounds = SimpleNamespace(active=list(ACTIVE))

    def whiten(self, difference):
        return np.asarray(difference).ravel()


def _context(tmp_path, saved, cases=None):
    manifest = dict(scope=finish.SCOPE, sources={'analysis/lll/ilvis0_native.c': 'v',
                                                 'analysis/lll/ilvis0_tangent.cpp': 't'})
    path = tmp_path/'cases.json'
    path.write_text(json.dumps(cases or _cases()))
    return SimpleNamespace(root=tmp_path, shard=0, manifest=manifest, finished=False, charge=None,
                           input_path=lambda key: path, save=lambda name, value: saved.update({name: value}))


def _patched(monkeypatch, track, clean, seen):
    from lll import ilvis0_exploratory as exploratory, ilvis0_shape as shape

    seen['made'] = []
    monkeypatch.setattr(known, 'load_stretch', lambda task, context: ('values', 'times', 'real', dict(note='p')))
    monkeypatch.setattr(exploratory, 'load_kernel', lambda directory: ('kernel', dict(source_sha256='v')))
    monkeypatch.setattr(shape, 'load_tangent', lambda directory: ('tangent', dict(source_sha256='t')))
    monkeypatch.setattr(checks, 'receiver_covariance', lambda times, gps: ('covariance', id(gps)))

    def earlier(values, times, gps, case, made_by, **kwargs):
        seen['made'].append((finish.EARLIER, made_by))
        return track, clean, dict(origin=made_by, origin_dph=3., made_track_sha256='h-'+made_by)

    def new(values, times, gps, case, made_by, made_at, **kwargs):
        seen['made'].append((finish.NEW, made_by, made_at))
        return track, clean, dict(origin=made_by, origin_dph=made_at, made_track_sha256='n-'+made_by)
    monkeypatch.setattr(known, 'made_track', earlier)
    monkeypatch.setattr(finish, 'made_track', new)

    def build(values, times, gps, covariance, fit, **kwargs):
        seen.update(gps=gps, covariance=covariance, fit=fit, extra=kwargs)
        return _Problem(gps), np.array(START)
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


def test_a_search_repeats_the_published_fit_until_its_stopping_check_is_met(tmp_path, monkeypatch):
    clean = np.zeros((5, 3))
    track, seen, saved = clean+.5, {}, {}
    _patched(monkeypatch, track, clean, seen)
    _fits(monkeypatch, seen, [(9., False, True)]*20)
    task = _task()
    done = finish._evaluate(task, _context(tmp_path, saved))
    assert seen['made'] == [(finish.NEW, DISC, 1.)] and seen['gps'] is track and seen['fit'] == task['fit']
    assert seen['covariance'] == ('covariance', id(track)) and set(seen['extra']) == {'kernel', 'tangent', 'reserve'}
    assert len(seen['starts']) == 15 and done['rounds_run'] == 15 and done['stopped'] == 'round limit'
    assert np.array_equal(seen['starts'][0], START)
    assert all(np.allclose(later, earlier+.01) for earlier, later in zip(seen['starts'], seen['starts'][1:]))
    assert done['passed'] is True and done['evaluations'] == 15*199 and done['made_track_fit_starts'] == 15
    assert done['known_settings_cost'] == pytest.approx(15*.25) and done['observed_fit_starts'] == 0
    assert {f'round-{index:02d}.json' for index in range(1, 16)} <= set(saved)
    summary = saved['search.json']
    assert summary['group'] == finish.NEW and summary['origin_dph'] == 1. and summary['rounds_allowed'] == 15
    assert [row['residual_sum_squares'] for row in summary['rounds']] == [9.]*15

    saved.clear()
    _fits(monkeypatch, seen, [(9., False, True)]*6+[(4., True, True), (1., True, True)])
    done = finish._evaluate(task, _context(tmp_path, saved))
    assert done['rounds_run'] == 7 and done['stopped'] == 'stopping check met' and done['converged'] is True
    assert done['residual_sum_squares'] == 4. and 'round-08.json' not in saved

    saved.clear()
    _fits(monkeypatch, seen, [(9., False, True), (9., False, False), (1., True, True)])
    done = finish._evaluate(task, _context(tmp_path, saved))
    assert done['rounds_run'] == 2 and done['stopped'] == 'no progress' and done['converged'] is False


def test_an_earlier_track_must_match_the_sealed_one(tmp_path, monkeypatch):
    clean = np.zeros((5, 3))
    seen, saved = {}, {}
    _patched(monkeypatch, clean+.5, clean, seen)
    _fits(monkeypatch, seen, [(9., True, True)]*2)
    task = _task(finish.EARLIER, DISC, 10.)
    done = finish._evaluate(task, _context(tmp_path, saved))
    assert seen['made'] == [(finish.EARLIER, DISC)] and done['stopped'] == 'stopping check met'
    assert saved['search.json']['made_track_sha256'] == 'h-'+DISC and done['group'] == finish.EARLIER
    cases = _cases()
    cases[finish.EARLIER]['cases'][0]['made_track_sha256'][DISC] = 'another'
    saved.clear()
    with pytest.raises(ValueError, match='differs from the one sealed'):
        finish._evaluate(task, _context(tmp_path, saved, cases))
    assert len(seen['starts']) == 1 and 'search.json' not in saved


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
    failed = finish._evaluate(task, _context(tmp_path, saved))
    assert failed['passed'] is False and failed['error'] == 'fit diverged' and failed['stopped'] == 'fit error'
    assert failed['rounds_run'] == 1 and failed['residual_sum_squares'] == 7.
    assert 'round-01.json' in saved and saved['search.json']['error'] == 'fit diverged'

    def stop(problem, point, model):
        raise runner.BudgetStopped('original cooperative deadline exhausted')
    monkeypatch.setattr(checks, 'run_fit', stop)
    saved.clear()
    with pytest.raises(runner.BudgetStopped):
        finish._evaluate(task, _context(tmp_path, saved))
    assert 'search.json' not in saved

    for changed in (dict(task, limits=dict(task['limits'], native_calls=1006)), dict(task, group='elsewhere'),
                    dict(task, fit=dict(task['fit'], model=GLOBE)), dict(task, fit=dict(task['fit'], offset_dph=3.)),
                    dict(task, origin_dph=3.)):
        with pytest.raises(ValueError, match='unchanged declared study'):
            finish._evaluate(changed, _context(tmp_path, saved))
    assert finish.evaluate is not finish._evaluate


def test_the_saved_cases_follow_the_plan():
    cases = json.loads((ROOT/finish.CASES).read_bytes())
    earlier, new = cases[finish.EARLIER], cases[finish.NEW]
    source = json.loads((ROOT/search.CASES).read_bytes())
    assert earlier['source'] == search.ID and len(earlier['cases']) == 4
    names = {GLOBE: 'globe', DISC: 'disc', DISC_FIELD: 'disc_field'}
    with (ROOT/search.FOLDER/'searches.csv').open(newline='') as stream:
        published = {(row['segment_id'], row['origin'], f"{float(row['allowance_dph']):g}"): row
                     for row in csv.DictReader(stream) if row['search'] == 'published'}
    assert len(published) == 24
    for case, original in zip(earlier['cases'], source['cases']):
        assert {key: case[key] for key in original} == original
        for origin in known.ORIGINS:
            for allowance, rounds in case['saved_rounds'][origin].items():
                row = published[case['segment_id'], names[origin], allowance]
                assert len(rounds['costs']) == int(row['rounds_run']) and rounds['stopped'] == row['stopped']
                assert rounds['costs'][-1] == pytest.approx(float(row['final_cost']), rel=1e-12)
    assert [case['date'] for case in new['cases']] == ['2010-03-22', '2010-03-29', '2009-10-20', '2011-10-08',
                                                       '2015-09-24']
    assert not {case['segment_id'] for case in earlier['cases']} & {case['segment_id'] for case in new['cases']}
    for case in new['cases']:
        assert set(case['settings']) == {'1', '3'}
        for chosen in case['settings'].values():
            assert set(chosen['origins']) == set(known.ORIGINS)
            assert chosen['noise_cost'] == min(row['residual_sum_squares'] for row in chosen['origins'].values())
            for row in chosen['origins'].values():
                assert len(row['active_parameters']) == len(row['normalized_parameters']) == 26
                assert all(abs(value) <= 1. for value in row['normalized_parameters'])
    rows = finish.tasks(cases)
    assert len(rows) == 69 and sum(row['limits']['native_calls'] for row in rows) == 69*3016 == 208104
    assert sum(row['group'] == finish.NEW for row in rows) == 45


def test_saved_settings_of_the_new_tracks_reproduce_their_saved_costs(tmp_path):
    """One derivative sweep at every saved setting of the five new stretches must return its saved cost."""
    from lll import ilvis0_shape as shape
    from lll.ilvis0_exploratory import load_kernel

    cases = json.loads((ROOT/finish.CASES).read_bytes())[finish.NEW]['cases']
    if not all((ROOT/case['source_path']).is_file() for case in cases):
        pytest.skip('the original recordings are required')
    kernel, _ = load_kernel(tmp_path)
    tangent, _ = shape.load_tangent(tmp_path)

    class Context:
        root = ROOT/'data'/'replay'

        def input_path(self, key):
            return ROOT/dict(selection=checks.SELECTION, contexts=checks.CONTEXTS)[key]

    for case in cases:
        task = finish.tasks({finish.EARLIER: dict(cases=[]), finish.NEW: dict(cases=[case])})[0]
        values, times, gps, _ = known.load_stretch(task, Context())
        for made in finish.TRACKS[finish.NEW]:
            for origin in known.ORIGINS:
                charged = []
                track, _, record = finish.made_track(values, times, gps, case, origin, made, kernel=kernel,
                    tangent=tangent, reserve=lambda **work: charged.append(work))
                assert record['reproduced_saved_cost'] == pytest.approx(record['saved_cost'], rel=1e-6)
                assert charged == [dict(native_calls=1, packet_visits=case['native_packets'])]
                assert track.shape == gps.shape
