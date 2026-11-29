# SPDX-License-Identifier: AGPL-3.0-or-later
import json
from types import SimpleNamespace

import pytest

from lll import ilvis0_control_shards as runner, ilvis0_segments as segments
from lll import ilvis0_slower_leg_fits as fits, ilvis0_stretch_checks as checks


def _chosen(name, packets):
    return dict(task='task-'+name, filename=name+'.013', source_path=f'data/ilvis0-ready/task-{name}/{name}.gz',
                source_sha256=name*64, compressed_bytes=5, native_packets=packets,
                segment=dict(segment_id=name*24, start_s=0., end_s=300.))


def _task(name='a', packets=10):
    return next(task for task in fits.tasks(dict(selected=[_chosen(name, packets)]))
                if task['fit'] == checks.allowance_fits()[0])


def test_each_task_is_one_fit_of_the_wider_offset_grid():
    rows = fits.tasks(dict(selected=[_chosen('a', 10), _chosen('b', 20)]))
    grid = checks.allowance_fits()
    assert len(rows) == 18 and len({row['identity'] for row in rows}) == 18
    assert all(runner.IDENTITY.fullmatch(row['identity']) for row in rows)
    for name, packets in (('a', 10), ('b', 20)):
        part = [row for row in rows if row['segment_id'] == name*24]
        assert [row['fit'] for row in part] == grid
        assert all(row['identity'] == name*24+'-'+checks.label(row['fit']) for row in part)
        assert all(row['limits'] == dict(native_calls=201, packet_visits=201*packets, bound_calls=0,
                                         bound_steps=0) for row in part)
    assert {row['segment_id'] for row in rows[0::2]} == {'a'*24}
    assert {row['segment_id'] for row in rows[1::2]} == {'b'*24}


def test_a_rescanned_interval_must_equal_the_sealed_one():
    fixes = [dict(time_s=float(t), latitude_rad=1.4, longitude_rad=-2., height_m=9000.) for t in range(3)]
    fresh = [dict(segment_id='s', start_s=0., end_s=2., duration_s=2., receiver_fixes=fixes)]
    sealed = [dict(segment_id='s', start_s=0., end_s=2., duration_s=2., receiver_fixes_count=3,
                   first_receiver_fix=fixes[0], last_receiver_fix=fixes[2])]
    assert fits.matched(sealed, fresh) is fresh
    with pytest.raises(ValueError, match='differs from the sealed scan'):
        fits.matched([dict(sealed[0], end_s=2.5)], fresh)
    with pytest.raises(ValueError, match='differs from the sealed scan'):
        fits.matched(sealed, fresh+fresh)


def _context(tmp_path, saved):
    manifest = dict(scope=fits.SCOPE, sources={'analysis/lll/ilvis0_native.c': 'v',
                                                'analysis/lll/ilvis0_tangent.cpp': 't'})
    return SimpleNamespace(root=tmp_path, shard=0, manifest=manifest, finished=False, charge=None,
                           save=lambda name, value: saved.update({name: value}))


def test_a_fit_error_is_kept_and_a_stop_is_passed_on(tmp_path, monkeypatch):
    from lll import ilvis0_exploratory as exploratory, ilvis0_shape as shape

    monkeypatch.setattr(fits, 'load_interval', lambda task, context: ('values', 'times', 'gps', dict(note='p')))
    monkeypatch.setattr(exploratory, 'load_kernel', lambda directory: ('kernel', dict(source_sha256='v')))
    monkeypatch.setattr(shape, 'load_tangent', lambda directory: ('tangent', dict(source_sha256='t')))
    monkeypatch.setattr(checks, 'receiver_covariance', lambda times, gps: 'covariance')
    monkeypatch.setattr(checks, 'build_problem', lambda *args, **kwargs: ('problem', 'point'))
    task, saved = _task(), {}

    monkeypatch.setattr(checks, 'run_fit', lambda problem, point, model: dict(
        model=model, residual_sum_squares=2.5, converged=True, evaluations=40))
    done = fits._evaluate(task, _context(tmp_path, saved))
    assert done['passed'] is True and done['residual_sum_squares'] == 2.5 and done['observed_fit_starts'] == 1
    assert saved['fit.json']['label'] == checks.label(task['fit']) and 'provenance.json' in saved

    def diverge(problem, point, model):
        raise FloatingPointError('fit diverged')
    monkeypatch.setattr(checks, 'run_fit', diverge)
    saved.clear()
    failed = fits._evaluate(task, _context(tmp_path, saved))
    assert failed['passed'] is False and failed['error'] == 'fit diverged'
    assert saved['fit.json']['error'] == 'fit diverged'

    def stop(problem, point, model):
        raise runner.BudgetStopped('original cooperative deadline exhausted')
    monkeypatch.setattr(checks, 'run_fit', stop)
    saved.clear()
    with pytest.raises(runner.BudgetStopped):
        fits._evaluate(task, _context(tmp_path, saved))
    assert 'fit.json' not in saved

    with pytest.raises(ValueError, match='unchanged declared study'):
        fits._evaluate(dict(task, limits=dict(task['limits'], native_calls=999)), _context(tmp_path, saved))
    assert fits.evaluate is not fits._evaluate


def test_the_interval_is_loaded_from_a_recovery_stage_folder(tmp_path, monkeypatch):
    (tmp_path/'analysis/lll').mkdir(parents=True)
    (tmp_path/'analysis/lll/__init__.py').touch()
    (tmp_path/'AGENTS.md').touch()
    chosen, task = _chosen('a', 10), _task()
    source = tmp_path/task['source_path']
    source.parent.mkdir(parents=True)
    source.write_bytes(b'12345')
    stage = tmp_path/'data'/(fits.ID+'-recovery')/'stage-000'
    stage.mkdir(parents=True)
    inputs = dict(selection=stage/'selection.json', contexts=stage/'contexts.json')
    inputs['selection'].write_text(json.dumps(dict(selected=[chosen])))
    inputs['contexts'].write_text(json.dumps(dict(results=[
        dict(task_id=task['source_task'], inspection=dict(source_sha256=task['source_sha256']))])))
    seen = {}

    def extract(path, context, segment):
        seen.update(path=path, segment=segment)
        return list(range(10)), 'times', 'gps', dict(source_sha256=task['source_sha256'])

    monkeypatch.setattr(segments, 'extract_segment', extract)
    context = SimpleNamespace(root=stage, input_path=lambda key: inputs[key])
    values, times, gps, provenance = fits.load_interval(task, context)
    assert seen == dict(path=source.resolve(), segment=chosen['segment']) and len(values) == 10
    with pytest.raises(ValueError, match='differs from the selected one'):
        fits.load_interval(dict(task, native_packets=11), context)
