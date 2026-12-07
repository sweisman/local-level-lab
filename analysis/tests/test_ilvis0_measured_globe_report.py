# SPDX-License-Identifier: AGPL-3.0-or-later
import pytest

from lll import ilvis0_measured_globe as measured, ilvis0_measured_globe_report as report

SIZE, TURNING, ROTATION = measured.NAMES
CHOSEN = dict(name='r1t2', chosen={SIZE: 1.15, TURNING: 1.3, ROTATION: 1.})
CASE = dict(segment_id='a', date='2010-03-22', mean_latitude_deg=42.3)


def _found(costs, start='low', fitted=(1.14, 1.31, .98), known_cost=10., **changes):
    return dict(dict(set='r1t2', chosen=CHOSEN['chosen'], origin_dph=3., offset_dph=10., start=start,
                     start_values=measured.STARTS[start], known_settings_cost=known_cost, stopped=report.MET,
                     error=None, evaluations=199*len(costs), made_track_sha256='h',
                     rounds=[dict(residual_sum_squares=cost) for cost in costs],
                     fitted=dict(zip(measured.NAMES, fitted)) if costs else None), **changes)


def _search(start, costs=(12., 10.5), **changes):
    return report.search_row(CASE, CHOSEN, 3., 10., start, _found(list(costs), start, **changes))


def test_a_search_row_keeps_the_chosen_and_fitted_values_and_refuses_another_case():
    row = _search('low', (30., 11.5, 10.5))
    assert row['recovered'] is True and row['recovered_at_round'] == 3 and row['rounds_run'] == 3
    assert row['final_cost_over_known'] == 1.05 and row['first_cost_over_known'] == 3.
    assert (row['chosen_size'], row['chosen_turning'], row['chosen_rotation']) == (1.15, 1.3, 1.)
    assert (row['fitted_size'], row['fitted_turning'], row['fitted_rotation']) == (1.14, 1.31, .98)
    assert row['multipliers_at_limit'] == 0 and row['met_stopping_check'] is True and row['cost_round_2'] == 11.5
    # Ten per cent above the known cost is the last cost that counts as recovered.
    assert _search('low', (11.,))['recovered'] is True and _search('low', (11.01,))['recovered'] is False
    assert _search('high', fitted=(2., -1., 1.))['multipliers_at_limit'] == 2
    blank = report.search_row(CASE, CHOSEN, 3., 10., 'low', None)
    assert blank['has_result'] is False and blank['chosen_size'] == 1.15 and 'stopped' not in blank
    failed = _search('low', (), stopped='fit error', error='failed')
    assert failed['recovered'] is False and failed['final_cost'] is None and 'fitted_size' not in failed
    for change in (dict(set='r0t0'), dict(origin_dph=1.), dict(start_values=measured.STARTS['high']),
                   dict(chosen={SIZE: 1., TURNING: 1.3, ROTATION: 1.})):
        with pytest.raises(ValueError, match='different case'):
            _search('low', **change)


def test_two_searches_agree_only_within_the_fixed_cost_and_value_limits():
    low = _search('low', (10.,), fitted=(1.14, 1.30, 1.00))
    case = report.case_row(low, _search('high', (10.09,), fitted=(1.158, 1.34, .96)))
    assert case['agree'] is True and case['differs_in'] == '' and case['both_recovered'] is True
    assert case['cost_difference'] == pytest.approx(.009) and case['searches_recovered'] == 2
    assert case['value_size'] == pytest.approx(1.149) and case['error_size'] == pytest.approx(-.001)
    assert case['value_turning'] == pytest.approx(1.32) and case['error_turning'] == pytest.approx(.02)
    assert case['error_rotation'] == pytest.approx(-.02)
    # Each limit on its own stops agreement, and a case that does not agree has no value.
    for high, differs in ((_search('high', (10.11,), fitted=(1.14, 1.30, 1.00)), 'cost'),
                          (_search('high', (10.,), fitted=(1.161, 1.30, 1.00)), 'size'),
                          (_search('high', (10.,), fitted=(1.14, 1.351, 1.00)), 'turning'),
                          (_search('high', (10.,), fitted=(1.14, 1.30, .949)), 'rotation'),
                          (_search('high', (10.2,), fitted=(1.17, 1.30, 1.06)), 'cost size rotation')):
        case = report.case_row(low, high)
        assert case['agree'] is False and case['differs_in'] == differs and 'value_size' not in case
        assert case['both_recovered'] is True
    # Agreement does not need recovery: the rule's first part reads that separately.
    case = report.case_row(_search('low', (12.,)), _search('high', (12.05,)))
    assert case['agree'] is True and case['both_recovered'] is False and case['searches_recovered'] == 0
    case = report.case_row(low, _search('high', (), stopped='fit error', error='failed'))
    assert case['both_searches_have_a_fit'] is False and case['agree'] is False and case['searches_recovered'] == 1
    with pytest.raises(ValueError, match='different tracks'):
        report.case_row(low, _search('high', made_track_sha256='another'))
    with pytest.raises(ValueError, match='low and the high'):
        report.case_row(low, low)


def _cases(allowance, agree=lambda index, levels: True, value=lambda name, chosen: chosen[name]):
    """The 27 cases of one allowance: nine stretches with three sets each, as the study declares them."""
    out = []
    for index in range(9):
        for chosen in measured.design(index):
            row = dict(allowance_dph=allowance, date=f'stretch {index}', set=chosen['name'],
                       agree=agree(index, chosen['levels']), both_recovered=True, searches_recovered=2)
            for name in measured.NAMES:
                short = report.SHORT[name]
                row['chosen_'+short] = chosen['chosen'][name]
                if row['agree']:
                    row['value_'+short] = value(name, chosen['chosen'])
                    row['error_'+short] = row['value_'+short]-row['chosen_'+short]
            out.append(row)
    return out


def test_a_multiplier_is_followed_where_its_medians_rise_and_six_of_nine_cases_agree_at_every_level():
    found = report.rule(_cases(3., value=lambda name, chosen: chosen[name]+(.01 if name == SIZE else -.02)))
    assert found['part_one'] == dict(passes=True, cases_that_agree=27, of_those_both_recovered=27, failures=[])
    assert found['may_be_measured']['3'] == dict(size=True, turning=True, rotation=True)
    size = found['part_two']['3']['size']
    assert size['judged'] is True and size['followed'] is True and size['cases_that_agree'] == 27
    assert [level['agree'] for level in size['levels']] == [9, 9, 9]
    assert [level['median'] for level in size['levels']] == pytest.approx([.86, 1.01, 1.16])
    assert size['median_error'] == pytest.approx(.01) and size['median_error_size'] == pytest.approx(.01)
    assert found['part_two']['3']['turning']['median_error'] == pytest.approx(-.02)
    assert found['part_two']['3']['turning']['median_error_size'] == pytest.approx(.02)
    # An allowance with no agreeing case is not judged, and nothing may be measured there.
    assert found['part_two']['1']['size']['judged'] is False and found['part_two']['1']['size']['followed'] is None
    assert found['may_be_measured']['1'] == dict(size=False, turning=False, rotation=False)


def test_five_of_nine_at_one_level_leaves_a_multiplier_unjudged_and_turning_needs_rotation():
    # Four stretches lose the case with the lowest rotation: five of nine remain at that level.
    cases = _cases(1., agree=lambda index, levels: not (index < 4 and levels[ROTATION] == 0))
    found = report.rule(cases)
    rotation, turning = found['part_two']['1']['rotation'], found['part_two']['1']['turning']
    assert [level['agree'] for level in rotation['levels']] == [5, 9, 9]
    assert rotation['judged'] is False and rotation['followed'] is None and rotation['medians_rise'] is True
    assert turning['judged'] is True and turning['followed'] is True
    assert min(level['agree'] for level in turning['levels']) >= report.NEEDED_AT_A_LEVEL
    # The size stands alone. The turning is measured only where the rotation is followed too.
    assert found['may_be_measured']['1'] == dict(size=True, turning=False, rotation=False)
    # Six of nine is enough.
    cases = _cases(1., agree=lambda index, levels: not (index < 3 and levels[ROTATION] == 0))
    assert report.rule(cases)['may_be_measured']['1'] == dict(size=True, turning=True, rotation=True)


def test_medians_that_do_not_rise_are_not_followed():
    flat = report.rule(_cases(10., value=lambda name, chosen: 1. if name == TURNING else chosen[name]))
    turning = flat['part_two']['10']['turning']
    assert turning['judged'] is True and turning['followed'] is False and turning['medians_rise'] is False
    assert flat['may_be_measured']['10'] == dict(size=True, turning=False, rotation=False)
    fallen = report.rule(_cases(10., value=lambda name, chosen: 2.-chosen[name] if name == SIZE else chosen[name]))
    assert fallen['part_two']['10']['size']['followed'] is False
    assert fallen['may_be_measured']['10'] == dict(size=False, turning=True, rotation=True)


def test_one_agreeing_case_with_a_search_that_did_not_recover_fails_part_one():
    cases = _cases(3.)
    cases[5].update(both_recovered=False, searches_recovered=1)
    found = report.rule(cases)
    assert found['part_one']['passes'] is False and found['part_one']['of_those_both_recovered'] == 26
    assert found['part_one']['failures'][0]['set'] == cases[5]['set']
    assert found['part_two']['3']['size']['followed'] is True
    assert found['may_be_measured']['3'] == dict(size=False, turning=False, rotation=False)
    # A case that does not agree is not read by part one, whether or not its searches recovered.
    cases = _cases(3.)
    cases[5].update(agree=False, both_recovered=False, searches_recovered=0)
    assert report.rule(cases)['part_one'] == dict(passes=True, cases_that_agree=26, of_those_both_recovered=26,
                                                  failures=[])


def test_errors_and_endings_are_tallied_over_the_rows_given():
    rows = [_search('low', (10.,), fitted=(1.16, 1.30, 1.00)), _search('high', (10.,), fitted=(1.12, 1.30, 1.10)),
            _search('high', (12.,), fitted=(1.15, 1.20, 1.00), stopped='no progress')]
    found = report.errors(rows, 'fitted_')
    assert found['size'] == pytest.approx(dict(median_error=0., median_error_size=.01, largest_error_size=.03))
    assert found['turning']['largest_error_size'] == pytest.approx(.1)
    assert found['rotation']['median_error'] == pytest.approx(0.)
    assert report.errors([], 'fitted_') == dict(size=None, turning=None, rotation=None)
    assert report.endings(rows) == {report.MET: dict(searches=2, recovered=2),
                                    'no progress': dict(searches=1, recovered=0)}
