# SPDX-License-Identifier: AGPL-3.0-or-later
import datetime

import pytest

from lll import ilvis0_slower_legs_report as report


def _row(name, start, end):
    return dict(segment_id=name, start=start, end=end, duration_s=end-start)


def test_week_start_is_the_sunday_before_the_recording():
    monday = report.week_start(['2010-04-05'])
    assert monday == datetime.datetime(2010, 4, 4, tzinfo=datetime.timezone.utc)
    assert report.week_start(['2010-04-04', '2010-04-05']) == monday
    with pytest.raises(ValueError, match='one recording week'):
        report.week_start(['2010-04-03', '2010-04-04'])


def test_offset_is_speed_over_earth_radius():
    assert report.offset_dph(830.) == pytest.approx(7.46, abs=.01)
    assert report.offset_dph(500.) == pytest.approx(4.50, abs=.01)


def test_trend_recovers_a_slope_and_reports_its_scatter():
    exact = report.trend([1., 2., 3., 4.], [2., 4., 6., 8.])
    assert exact == dict(slope=2., standard_error=0., scatter_dph=0.)
    noisy = report.trend([0., 1., 2., 3.], [0., 1., 0., 1.])
    assert noisy['slope'] == pytest.approx(.2) and noisy['scatter_dph'] > 0 and noisy['standard_error'] > 0


def test_fitted_trend_reads_only_fitted_rows_by_allowance():
    lines = ['fitted,allowance_dph,disc_field_predicted_right_dph,globe_offset_right_dph,disc_field_offset_right_dph']
    lines += [f'True,3,{-6-step},0.1,{-6-step}' for step in range(4)]
    lines += ['False,3,-9,,']
    value = report.fitted_trend('\n'.join(lines).encode())
    assert list(value) == ['3'] and value['3']['stretches'] == 4
    assert value['3']['globe']['slope'] == 0. and value['3']['disc_field']['slope'] == 1.


def test_overlapping_intervals_share_a_group_and_the_longest_is_flagged():
    rows = [_row('c', 900, 1300), _row('a', 0, 300), _row('b', 100, 500), _row('d', 500, 800)]
    assert report.number_groups(rows) == 3
    assert {row['segment_id']: (row['group'], row['longest_in_group']) for row in rows} == dict(
        a=(1, False), b=(1, True), d=(2, True), c=(3, True))
