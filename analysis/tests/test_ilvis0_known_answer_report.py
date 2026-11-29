# SPDX-License-Identifier: AGPL-3.0-or-later
import pytest

from lll import ilvis0_known_answer as known, ilvis0_known_answer_report as report
from lll import ilvis0_stretch_checks as checks
from lll.ilvis0_stretch_checks_report import DPH

GLOBE, DISC, DISC_FIELD = known.ORIGINS


def _case():
    origins = {model: dict(active_parameters=['gyro_bias_x', 'gyro_bias_y', 'gyro_bias_z', 'time_offset'],
                           normalized_parameters=[.1, -1., .5, 0.], residual_sum_squares=2.)
               for model in known.ORIGINS}
    return dict(segment_id='a', date='2010-04-14', mean_latitude_deg=72.6, origins=origins)


def _fit(cost, *, track='h', converged=True, right=0.):
    return dict(residual_sum_squares=cost, converged=converged, made_track_sha256=track,
                known_settings_cost=2., parameters=dict(gyro_bias_x=0., gyro_bias_y=right/DPH, gyro_bias_z=0.))


def _key(origin, model, allowance):
    return f"a-from-{origin}-{checks.label(dict(model=model, case='unsubtracted', offset_dph=allowance))}"


# Offsets each disc would need to imitate a globe: the disc with the field lacks 7 degrees/hour of pitch turning.
MOTION = dict(disc_predicted_forward_dph='7.5', disc_predicted_right_dph='-7', disc_predicted_down_dph='-14',
              disc_field_predicted_forward_dph='0', disc_field_predicted_right_dph='-7',
              disc_field_predicted_down_dph='-1')
REAL = {allowance: dict(MOTION, globe_cost='0.6', disc_cost='4082', disc_field_cost='430')
        for allowance in (3., 10.)}


def test_rows_name_the_preferred_candidate_and_whether_the_origin_was_recovered():
    done = {_key(DISC_FIELD, GLOBE, 3.): _fit(900., right=3.), _key(DISC_FIELD, DISC, 3.): _fit(50.),
            _key(DISC_FIELD, DISC_FIELD, 3.): _fit(2.1, right=-3.),
            _key(DISC_FIELD, GLOBE, 10.): _fit(2.0, converged=False), _key(DISC_FIELD, DISC, 10.): _fit(60.),
            _key(DISC_FIELD, DISC_FIELD, 10.): _fit(2.5),
            _key(GLOBE, GLOBE, 3.): _fit(1.9), _key(GLOBE, DISC, 3.): dict(_fit(0.), error='fit diverged')}
    attempts = {_key(GLOBE, DISC_FIELD, 3.): [dict(outcome='BudgetStopped')]}
    rows = report.case_rows(_case(), REAL, done, attempts)
    assert len(rows) == 6
    by = {(row['origin'], row['allowance_dph']): row for row in rows}
    won = by['disc_field', 3.]
    assert won['fitted'] and won['preferred'] == 'disc_field' and won['origin_preferred'] is True
    assert won['origin_recovered'] is True and won['origin_cost_over_known'] == pytest.approx(1.05)
    assert won['globe_over_origin'] == pytest.approx(900/2.1) and 'disc_field_over_origin' not in won
    assert won['globe_offset_right_dph'] == pytest.approx(3.) and won['real_disc_cost'] == 4082.
    assert [won[f'known_offset_{axis}_dph'] for axis in ('forward', 'right', 'down')] == pytest.approx([.3, -3., 1.5])
    assert won['known_settings'] == 4 and won['known_settings_at_limit'] == 1
    # A globe needs the known offset minus the 7 degrees/hour that the disc with the field was standing in for.
    assert [won[f'globe_needed_{axis}_dph'] for axis in ('forward', 'right', 'down')] == pytest.approx([.3, 4., 2.5])
    assert won['disc_needed_forward_dph'] == pytest.approx(.3+7.5) and 'disc_field_needed_right_dph' not in won
    assert by['globe', 3.]['disc_field_needed_right_dph'] == pytest.approx(-3.-7.)
    pitch = report.pitch_offsets(rows)
    assert pitch['3']['wrong_fits'] == 2 and pitch['10']['wrong_fits'] == 2
    globe = next(entry for entry in pitch['3']['entries'] if entry['candidate'] == 'globe')
    assert globe['needed_dph'] == pytest.approx(4.) and globe['fitted_dph'] == pytest.approx(3.)
    assert globe['needed_is_within_allowance'] is False and globe['fitted_at_limit'] is True
    assert pitch['3']['fitted_at_limit_when_needed_is_outside'] == 1
    tied = by['disc_field', 10.]
    assert tied['preferred'] == 'globe' and tied['origin_preferred'] is False
    assert tied['origin_recovered'] is False and tied['all_met_stopping_check'] is False
    partial = by['globe', 3.]
    assert partial['fitted'] is False and 'preferred' not in partial and partial['globe_cost'] == 1.9
    assert partial['no_result_reason'] == 'disc: fit diverged | disc_field: BudgetStopped'
    assert by['disc', 3.]['no_result_reason'] == 'globe: not run | disc: not run | disc_field: not run'
    counts = report.tally(rows)
    assert counts == dict(cases=6, with_all_three_fits=2, origin_preferred=1, origin_recovered=1,
                          all_met_stopping_check=1)


def test_fits_of_one_made_track_must_have_been_given_the_same_track():
    done = {_key(GLOBE, GLOBE, 3.): _fit(1.9), _key(GLOBE, DISC, 3.): _fit(50., track='other')}
    with pytest.raises(ValueError, match='different tracks'):
        report.case_rows(_case(), REAL, done, {})
