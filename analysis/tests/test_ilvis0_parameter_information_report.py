# SPDX-License-Identifier: AGPL-3.0-or-later
import math

import numpy as np
import pytest

from lll import ilvis0_parameter_information_report as report

NAMES = ['attitude_x', 'velocity_x', 'gyro_bias_x', 'gyro_bias_y', 'gyro_bias_z', 'gyro_gain_y', 'lever_x',
         'earth_removal', 'turning', 'size']


def _value(left_over=1e-3):
    """Sensitivities in which turning is a pitch-gyro offset plus a small part no other setting can make."""
    rng = np.random.default_rng(11)
    matrix = rng.standard_normal((60, len(NAMES)))
    others = matrix[:, :NAMES.index('turning')]
    alone = rng.standard_normal(60)
    alone -= others@np.linalg.lstsq(others, alone, rcond=None)[0]
    matrix[:, NAMES.index('turning')] = -2.5*matrix[:, NAMES.index('gyro_bias_y')]+left_over*alone
    norms = np.linalg.norm(matrix, axis=0)
    return matrix, dict(columns=NAMES, triangle=np.linalg.qr(matrix/norms, mode='r').tolist(),
                        column_norms=norms.tolist(), residuals=60, reproduced_saved_cost=2.,
                        second_difference_share=dict(turning=1e-5, size=2e-5))


def _standard_error(matrix, free, target, cost):
    design = matrix[:, [NAMES.index(name) for name in free+[target]]]
    noise = cost/(matrix.shape[0]-len(free)-1)
    return math.sqrt(noise*np.linalg.inv(design.T@design)[-1, -1])


def test_the_uncertainty_is_the_least_squares_error_with_the_other_two_multipliers_held():
    matrix, value = _value()
    free = [name for name in NAMES if name not in report.COLUMN.values()]
    for quantity, column in report.COLUMN.items():
        found = report.determination(value, quantity)
        assert found['free_settings'] == 7 and found['rank'] == 7
        assert found['uncertainty'] == pytest.approx(
            report.PER_UNIT[quantity]*_standard_error(matrix, free, column, 2.), rel=1e-6)
        assert found['imitated_share']+found['not_imitated_share'] == pytest.approx(1.)
        # with all three free together the other two multipliers join the settings that can imitate
        together = report.determination(value, quantity, others_free=True)
        both = free+[name for name in report.COLUMN.values() if name != column]
        assert together['free_settings'] == 9 and together['uncertainty'] >= found['uncertainty']
        assert together['uncertainty'] == pytest.approx(
            report.PER_UNIT[quantity]*_standard_error(matrix, both, column, 2.), rel=1e-6)


def test_the_exchange_rate_uses_offsets_and_starting_state_only():
    _, value = _value()
    narrow = report.determination(value, 'turning', restricted=True)
    assert set(narrow['exchange']) == {'attitude_x', 'velocity_x', 'gyro_bias_x', 'gyro_bias_y', 'gyro_bias_z'}
    assert narrow['exchange']['gyro_bias_y'] == pytest.approx(-2.5, abs=1e-6)
    assert narrow['exchange']['gyro_bias_z'] == pytest.approx(0., abs=1e-6)
    assert narrow['not_imitated_share'] < 1e-5
    known = report.determination(value, 'turning', offsets_known=True)
    assert known['free_settings'] == 4 and known['not_imitated_share'] > .5
    assert known['uncertainty'] < report.determination(value, 'turning')['uncertainty']/100


def test_a_stretch_row_reports_offsets_in_degrees_an_hour_and_spread_takes_the_middle():
    _, value = _value()
    value.update(saved_cost=2., saved_converged=True)
    row = report.stretch_row(dict(segment_id='a', date='2010-04-09'), value, -7.5)
    assert row['speed_over_radius_dph'] == 7.5 and row['receiver_coordinates'] == 60
    assert row['turning_exchange_right_dph'] == pytest.approx(-2.5*report.OFFSET_DPH, abs=1e-6)
    assert row['turning_exchange_forward_dph'] == pytest.approx(0., abs=1e-6)
    assert 'size_exchange_right_dph' not in row and 'rotation_exchange_down_dph' in row
    assert row['size_second_difference_share'] == 2e-5 and 'rotation_second_difference_share' not in row
    assert report.spread([3., 1., 2.]) == dict(smallest=1., median=2., largest=3.)
