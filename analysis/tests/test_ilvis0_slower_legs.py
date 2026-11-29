# SPDX-License-Identifier: AGPL-3.0-or-later
from pathlib import Path
from types import SimpleNamespace

import pytest

from lll import ilvis0_segments as segments, ilvis0_slower_legs as slower

ROOT = Path(__file__).resolve().parents[2]


def _nav(count=400):
    return [dict(utc_week_s=float(t), velocity_north_mps=150., velocity_east_mps=0., velocity_down_mps=0.,
                 roll_deg=0., alignment_status=0) for t in range(count)]


def _receiver(speed, count=400):
    return [dict(utc_week_s=float(t), speed_mps=speed(t)) for t in range(count)]


def _runs(count=400):
    return [dict(start_s=0., end_s=count-1., signature='s', imu_type=21, time_types=33)]


def test_policy_changes_only_the_speed_band():
    published = dict(segments.POLICY)
    changed = dict(slower.POLICY)
    assert changed.pop('maximum_speed_mps') == published['minimum_speed_mps'] == 700/3.6
    assert changed.pop('minimum_speed_mps') == 180/3.6 and published.pop('minimum_speed_mps') == 700/3.6
    assert changed.pop('version') == slower.ID and published.pop('version') == segments.VERSION
    assert changed == published


def test_a_slower_level_interval_is_selected_and_a_fast_sample_splits_it():
    steady = _receiver(lambda t: 150.)
    assert segments.select_segments(_nav(), steady, _runs()) == []
    found = segments.select_segments(_nav(), steady, _runs(), policy=slower.POLICY)
    assert len(found) == 1 and found[0]['start_s'] == 11. and found[0]['end_s'] == 388.
    assert found[0]['maximum_receiver_ground_speed_kmh'] == pytest.approx(540.)
    assert found[0]['mean_receiver_ground_speed_kmh'] == pytest.approx(540.)
    fast = _receiver(lambda t: 200. if t == 200 else 150.)
    assert segments.select_segments(_nav(), fast, _runs(), policy=slower.POLICY) == []
    taxi = _receiver(lambda t: 40. if t == 200 else 150.)
    assert segments.select_segments(_nav(), taxi, _runs(), policy=slower.POLICY) == []


def test_slower_and_published_intervals_never_overlap():
    count = 1200
    receiver = _receiver(lambda t: 180. if t < 600 else 205., count)
    published = segments.select_segments(_nav(count), receiver, _runs(count))
    slow = segments.select_segments(_nav(count), receiver, _runs(count), policy=slower.POLICY)
    assert len(published) == 1 and len(slow) == 1
    assert slow[0]['end_s'] < published[0]['start_s']
    assert slow[0]['maximum_receiver_ground_speed_kmh'] < 700 <= published[0]['minimum_receiver_ground_speed_kmh']
    assert 'maximum_receiver_ground_speed_kmh' not in published[0]
    edge = _receiver(lambda t: 700/3.6)
    assert len(segments.select_segments(_nav(), edge, _runs())) == 1
    assert segments.select_segments(_nav(), edge, _runs(), policy=slower.POLICY) == []


def test_tasks_are_the_232_sealed_sources_with_no_model_allowance():
    rows = slower.tasks(ROOT)
    assert len(rows) == 232 and rows == sorted(rows, key=lambda row: row['identity'])
    assert all(row['limits'] == dict(native_calls=0, packet_visits=0, bound_calls=0, bound_steps=0)
               and len(row['source_sha256']) == 64 for row in rows)


def test_evaluate_finds_the_repository_root_from_a_recovery_stage_folder(tmp_path, monkeypatch):
    (tmp_path/'analysis/lll').mkdir(parents=True)
    (tmp_path/'analysis/lll/__init__.py').touch()
    (tmp_path/'AGENTS.md').touch()
    stage = tmp_path/'data'/(slower.ID+'-recovery')/'stage-000'
    stage.mkdir(parents=True)
    seen = {}

    def scan(task, context, policy, *, root):
        seen.update(policy=policy, root=root)
        return dict(passed=True)

    monkeypatch.setattr(slower, 'evaluate_task', scan)
    context = SimpleNamespace(root=stage, manifest=dict(scope=slower.SCOPE), finished=False)
    assert slower.evaluate(dict(identity='one-file'), context) == dict(passed=True)
    assert seen == dict(policy=slower.POLICY, root=tmp_path.resolve())
