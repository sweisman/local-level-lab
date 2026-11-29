# SPDX-License-Identifier: AGPL-3.0-or-later
import math

import pytest

from lll import ilvis0_slower_leg_fits_report as report, ilvis0_stretch_checks as checks

RADIUS = 6371000.


def _chosen():
    fixes = [dict(time_s=float(t), latitude_rad=math.radians(80.)+150.*t/RADIUS, longitude_rad=-2.,
                  height_m=9000.) for t in range(6)]
    return dict(filename='f.013', segment=dict(segment_id='s', receiver_fixes=fixes))


def _fit(cost, right_dph):
    return dict(residual_sum_squares=cost, converged=True,
                parameters=dict(gyro_bias_x=0., gyro_bias_y=right_dph/report.DPH, gyro_bias_z=0.))


def _key(model, allowance):
    return 's-'+checks.label(dict(model=model, case='unsubtracted', offset_dph=allowance))


def test_rows_hold_costs_and_offsets_and_blanks_for_a_missing_fit():
    done = {_key('sphere_rotating', 3.): _fit(2., .1), _key('flat_still', 3.): _fit(90., -1.),
            _key(checks.DISC_WITH_FIELD, 3.): _fit(6., -3.),
            _key('sphere_rotating', 10.): dict(error='fit diverged')}
    attempts = {_key('flat_still', 10.): [dict(outcome='BudgetStopped')]}
    rows = report.interval_rows(_chosen(), dict(date='2010-04-05', mean_speed_kmh='540.0'), done, attempts)
    first, second, third = rows
    needed = -150./RADIUS*report.DPH
    assert first['fitted'] and first['lower_disc'] == 'disc_field' and first['ratio_to_globe'] == 3.
    assert first['globe_offset_right_dph'] == pytest.approx(.1)
    assert first['disc_field_predicted_right_dph'] == pytest.approx(needed)
    assert first['mean_course_deg'] == pytest.approx(0., abs=1e-6) and first['mean_speed_kmh'] == 540.
    assert not second['fitted'] and 'ratio_to_globe' not in second
    assert second['no_result_reason'] == 'globe: fit diverged | disc: BudgetStopped | disc_field: not run'
    assert not third['fitted'] and third['no_result_reason'].count('not run') == 3


def test_speed_trend_adds_the_new_intervals_to_the_published_stretches():
    header = 'fitted,allowance_dph,disc_field_predicted_right_dph,globe_offset_right_dph,disc_field_offset_right_dph'
    lines = [header]+[f'True,{allowance},{-7-step},0.1,{-7-step}' for allowance in (3, 10, 30) for step in range(3)]
    new = [dict(allowance_dph=3., date='2010-04-05', disc_field_predicted_right_dph=-5.,
                globe_offset_right_dph=.1, disc_field_offset_right_dph=-5.)]
    value = report.speed_trends('\n'.join(lines).encode(), new)
    entry = value['3']
    assert entry['fixed_offset_implied_by_published_dph'] == -8.
    assert entry['globe']['with_new_intervals']['slope'] == 0.
    assert entry['disc_field']['with_new_intervals']['slope'] == 1.
    assert entry['globe']['new_intervals'][0]['globe_if_one_fixed_disc_offset_dph'] == -3.
    assert value['10']['globe']['with_new_intervals'] is None
