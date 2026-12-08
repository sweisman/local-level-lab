# SPDX-License-Identifier: AGPL-3.0-or-later
"""The plan's rule for reading the globe's size on real stretches, on made-up searches."""
import pytest

from lll import ilvis0_measured_size as size
from lll import ilvis0_measured_size_report as report

CASE = dict(segment_id='a', date='2010-04-09', mean_latitude_deg=-70., saved=dict(residual_sum_squares=10.))


def _found(start, costs, fitted=(1., 1., 1.), saved=10., stopped=report.MET, error=None):
    names = dict(zip(size.NAMES, fitted))
    return dict(offset_dph=size.ALLOWANCE, start=start, start_values=size.STARTS[start],
                saved_standard_globe_cost=saved, standard_globe_cost=saved, stopped=stopped, error=error,
                evaluations=201*len(costs), fitted=names if costs else None,
                rounds=[dict(residual_sum_squares=cost) for cost in costs])


def _pair(low=(1., 1., 1.), high=(1., 1., 1.), costs=(9., 9.), case=CASE):
    return report.stretch_row(report.search_row(case, 'low', _found('low', [12., costs[0]], low)),
                              report.search_row(case, 'high', _found('high', [costs[1]], high)))


def test_a_search_is_read_against_the_standard_globes_saved_cost():
    row = report.search_row(CASE, 'low', _found('low', [12., 9.], (1.01, .9, 1.2)))
    assert (row['hemisphere'], row['has_fit'], row['rounds_run'], row['final_cost']) == ('south', True, 2, 9.)
    assert row['final_cost_over_standard'] == pytest.approx(.9) and row['below_standard'] == pytest.approx(.1)
    assert not row['known_unfinished'] and row['first_cost_over_standard'] == pytest.approx(1.2)
    assert (row['fitted_size'], row['fitted_turning'], row['fitted_rotation']) == (1.01, .9, 1.2)
    above = report.search_row(CASE, 'high', _found('high', [10.5]))
    assert above['known_unfinished'] and above['below_standard'] == pytest.approx(-.05)
    north = report.search_row(dict(CASE, mean_latitude_deg=75.), 'low', _found('low', [9.]))
    assert north['hemisphere'] == 'north'


def test_a_search_without_a_fit_or_given_another_case_is_not_read_as_a_fit():
    assert not report.search_row(CASE, 'low', None)['has_fit']
    failed = report.search_row(CASE, 'low', _found('low', [], stopped='fit error', error='singular'))
    assert failed['has_result'] and not failed['has_fit'] and not failed['known_unfinished']
    with pytest.raises(ValueError, match='different case'):
        report.search_row(CASE, 'low', _found('high', [9.]))
    with pytest.raises(ValueError, match='different case'):
        report.search_row(CASE, 'low', _found('low', [9.], saved=11.))


def test_a_stretch_is_reported_when_both_searches_fit_finish_and_agree():
    row = _pair(low=(1.004, 1.01, .98), high=(1.018, 1.04, 1.02), costs=(9., 9.08))
    assert row['agree'] and row['reported'] and row['not_reported_because'] == ''
    assert row['size'] == pytest.approx(1.011) and row['size_difference'] == pytest.approx(.014)
    assert row['cost_difference'] == pytest.approx(.08/9.)


@pytest.mark.parametrize('low,high,costs,differs', [
    ((1., 1., 1.), (1.03, 1., 1.), (9., 9.), 'size'),
    ((1., 1., 1.), (1., 1.06, 1.), (9., 9.), 'turning'),
    ((1., 1., 1.), (1., 1., .94), (9., 9.), 'rotation'),
    ((1., 1., 1.), (1., 1., 1.), (9., 9.1), 'cost'),
    ((1., 1., 1.), (1.03, 1., 1.2), (9., 9.2), 'cost size rotation'),
])
def test_a_stretch_whose_searches_differ_is_not_reported_and_says_in_what(low, high, costs, differs):
    row = _pair(low, high, costs)
    assert not row['agree'] and not row['reported'] and 'size' not in row
    assert row['differs_in'] == differs
    assert row['not_reported_because'] == 'the two searches differ in '+', '.join(differs.split())


def test_agreement_does_not_report_a_stretch_with_a_search_known_to_be_unfinished():
    row = _pair(costs=(10.02, 10.03))
    assert row['agree'] and row['searches_known_unfinished'] == 2 and not row['reported']
    assert row['not_reported_because'] == report.UNFINISHED and 'size' not in row
    one = _pair(costs=(9.99, 10.01))
    assert one['agree'] and one['searches_known_unfinished'] == 1 and not one['reported']


def test_a_stretch_with_a_search_that_returned_no_fit_is_not_reported():
    low = report.search_row(CASE, 'low', _found('low', [9.]))
    failed = report.search_row(CASE, 'high', _found('high', [], stopped='fit error', error='singular'))
    for other in (failed, report.search_row(CASE, 'high', None)):
        row = report.stretch_row(low, other)
        assert not row['both_searches_have_a_fit'] and not row['agree'] and not row['reported']
        assert row['not_reported_because'] == report.NO_FIT
    with pytest.raises(ValueError, match='low and the high'):
        report.stretch_row(failed, low)


def test_a_median_is_given_only_from_nine_reported_stretches():
    few = report.spread([1.]*8)
    assert few == dict(stretches=8, needed=9, given=False)
    found = report.spread([1.08, 1., 1.02, .96, 1.04, .98, 1.06, .94, .92])
    assert found['given'] and found['stretches'] == 9 and found['median'] == pytest.approx(1.)
    assert (found['lowest'], found['highest']) == (.92, 1.08)
    assert found['middle_half'] == pytest.approx([.96, 1.04]) and found['middle_half_span'] == pytest.approx(.08)
    assert found['middle_half_by_the_other_common_rule'] == pytest.approx([.95, 1.05])


def test_the_expectations_are_set_beside_what_was_found():
    rows, stretches = [], []
    for index in range(14):
        case = dict(CASE, segment_id=str(index), date=f'2010-04-{index+1:02d}')
        pair = [report.search_row(case, start, _found(start, [9.], (1.+index/1000., 1., 1.))) for start in size.STARTS]
        rows += pair
        stretches.append(report.stretch_row(*pair))
    found = report.spread([row['size'] for row in stretches if row['reported']])
    expected = report.expectations(rows, stretches, found)
    assert all(entry['met'] for entry in expected.values())
    assert expected['stretches_that_agree'] == dict(agree=14, stretches=14, expected_at_least=14, met=True)
    case = dict(CASE, segment_id='x', date='2010-05-01')
    pair = [report.search_row(case, 'low', _found('low', [10.5], (1.5, 1., 1.))),
            report.search_row(case, 'high', _found('high', [], stopped='fit error', error='singular'))]
    worse = report.expectations(rows+pair, stretches[:13]+[report.stretch_row(*pair)], report.spread([1.]*3))
    assert not worse['every_search_returned_a_fit']['met'] and not worse['none_known_to_be_unfinished']['met']
    assert not worse['stretches_that_agree']['met']
    assert worse['median_size']['met'] is None and worse['middle_half']['met'] is None


def test_readings_outside_the_plan_count_stretches_by_hemisphere_and_by_use_in_the_check():
    north = dict(CASE, segment_id='n', date='2011-03-20', mean_latitude_deg=75.)
    pairs = [[report.search_row(case, start, _found(start, [9.], fitted)) for start in size.STARTS]
             for case, fitted in ((CASE, (1.01, 1., 1.)), (north, (.99, 1., 1.)))]
    apart = dict(CASE, segment_id='b', date='2010-04-10')
    pairs.append([report.search_row(apart, 'low', _found('low', [9.], (1., 1., 1.))),
                  report.search_row(apart, 'high', _found('high', [9.], (1.1, 1., 1.3)))])
    rows = [row for pair in pairs for row in pair]
    found = report.added(rows, [report.stretch_row(*pair) for pair in pairs], {'a'},
                         dict(median_error_size=.008, largest_error_size=.024), .95)
    beside = found['cost_beside_the_check']
    assert (beside['searches_further_below_the_standard_globe'],
            beside['reported_stretches_with_both_searches_further_below']) == (6, 2)
    assert beside['sizes_within_the_limit_in_stretches_not_reported'] == 0
    away = found['distance_of_reported_sizes_from_one']
    assert away['median'] == pytest.approx(.01) and (away['above_one'], away['below_one']) == (1, 1)
    assert (away['within_the_checks_typical_error'], away['beyond_the_checks_largest_error']) == (0, 0)
    assert found['by_hemisphere']['south'] == dict(stretches=2, count=1, median=1.01, lowest=1.01, highest=1.01)
    assert found['by_hemisphere']['north']['count'] == 1
    assert found['what_differs_where_two_searches_do_not_agree'] == dict(stretches=1, cost=0, size=1, turning=0,
                                                                         rotation=1)
    assert found['stretches_whose_recordings_made_the_checks_tracks']['stretches'] == 1
    assert found['other_stretches']['stretches'] == 2 and found['fitted_size_of_every_search']['all']['count'] == 6
