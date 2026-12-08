# SPDX-License-Identifier: AGPL-3.0-or-later
from pathlib import Path

from lll import ilvis0_receiver_highspeed as study


def test_all_distinct_originals_are_frozen_once():
    tasks = study.tasks(Path(__file__).resolve().parents[2])
    assert len(tasks) == len({t['source_sha256'] for t in tasks}) == 83
    assert all(t['limits']['native_calls'] == 0 for t in tasks)


def test_speed_distance_and_duration_after_trimming():
    policy = study.POLICY
    run = dict(start_s=-1., end_s=300., signature='a', imu_type=6, time_types=33)
    receiver = [dict(utc_week_s=i, speed_mps=200.) for i in range(261)]
    select = study.segments.select_receiver_raw_segments
    row, = select(receiver, [run], policy=policy)
    assert (row['start_s'], row['end_s'], row['receiver_distance_m']) == (10., 250., 48000.)
    assert not row['selection_used_group1_motion']
    assert select(receiver[:-1], [run], policy=policy) == []
    receiver[130]['speed_mps'] = 190.
    assert select(receiver, [run], policy=policy) == []


def test_unprofiled_candidate_is_retained():
    row = study.profile(dict(segment_id='abc', receiver_fixes=[]), [])
    assert row['segment_id'] == 'abc' and row['inside_published_range'] is None and row['profile_error']
