# SPDX-License-Identifier: AGPL-3.0-or-later
from lll import ilvis0_known_answer_finish as finish, ilvis0_known_answer_finish_report as report

GLOBE = 'sphere_rotating'


def _row(group, stopped, recovered, **changes):
    return dict(dict(group=group, stopped=stopped, recovered=recovered, has_result=True, date='2010-03-22',
                     origin='disc', allowance_dph=3.), **changes)


def test_the_rule_reads_every_case_for_part_one_and_the_new_cases_for_part_two():
    met, limit = report.MET, report.LIMIT
    rows = [_row(finish.EARLIER, met, True), _row(finish.NEW, met, True), _row(finish.NEW, met, True)]
    found = report.rule(rows)
    assert found['outcome'] == 'adopted as it stands' and found['part_one']['passes'] is True
    assert found['part_two'] == dict(new_cases=2, met_the_stopping_check=2, ended_another_way=[])
    # An earlier case that ends another way is not counted in part two.
    assert report.rule(rows+[_row(finish.EARLIER, limit, False)])['outcome'] == 'adopted as it stands'
    # A new case that ends another way, recovered or not, gives the labelled outcome.
    for other in (_row(finish.NEW, limit, False), _row(finish.NEW, 'no progress', True),
                  dict(group=finish.NEW, has_result=False)):
        found = report.rule(rows+[other])
        assert found['outcome'] == 'adopted with a label' and found['part_one']['passes'] is True
        assert found['part_two']['met_the_stopping_check'] == 2 and len(found['part_two']['ended_another_way']) == 1
    # One search anywhere that met its stopping check without recovering fails part one.
    for group in (finish.EARLIER, finish.NEW):
        found = report.rule(rows+[_row(group, met, False, allowance_dph=10.)])
        assert found['outcome'] == 'not adopted' and found['part_one']['passes'] is False
        assert found['part_one']['of_those_recovered'] == 3
        assert found['part_one']['failures'][0]['allowance_dph'] == 10.


def _found(costs, stopped, known_cost=10.):
    return dict(made_track_sha256='h', known_settings_cost=known_cost, stopped=stopped, error=None,
                evaluations=199*len(costs), normalized_parameters=[1., -1., .5], stopping_measure=5e-5,
                stopping_tolerance=1e-4,
                rounds=[dict(residual_sum_squares=cost, evaluations=199) for cost in costs])


def _earlier(saved_costs, saved_stopped):
    return dict(segment_id='a', date='2009-10-29', mean_latitude_deg=-63., made_track_sha256={GLOBE: 'h'},
                origins={GLOBE: dict(normalized_parameters=[1., 0., -1.])},
                saved_rounds={GLOBE: {'10': dict(costs=saved_costs, stopped=saved_stopped, known_settings_cost=10.)}})


def test_an_earlier_search_is_compared_with_its_saved_rounds():
    case = _earlier([30., 20., 15., 14., 13.], report.LIMIT)

    def row(costs, stopped):
        return report.search_row(case, finish.EARLIER, GLOBE, 3., 10., _found(costs, stopped))
    longer = row([30., 20., 15., 14., 13., 11.5, 10.5], report.MET)
    assert longer['first_rounds_repeat'] is True and longer['largest_relative_difference_from_saved'] == 0.
    assert longer['saved_recovered'] is False and longer['recovered'] is True and longer['recovered_at_round'] == 7
    assert longer['rounds_run'] == 7 and longer['final_cost_over_known'] == 1.05 and longer['origin'] == 'globe'
    assert longer['known_settings_at_limit'] == 2 and longer['settings_at_limit'] == 2
    assert longer['fell_in_last_round'] is True and longer['rounds_where_cost_fell'] == 6
    assert longer['first_cost_over_known'] == 3. and longer['stopping_measure'] == 5e-5
    assert row([30., 20., 15., 14., 13.0001, 11.5], report.MET)['first_rounds_repeat'] is False
    assert row([30., 20., 15.], report.MET)['first_rounds_repeat'] is False
    # Where the saved search ended early, this one must have ended at the same round for the same reason.
    case = _earlier([30., 10.5], report.MET)
    assert row([30., 10.5], report.MET)['first_rounds_repeat'] is True
    assert row([30., 10.5, 10.4], report.MET)['first_rounds_repeat'] is False
    assert row([30., 10.5], 'no progress')['first_rounds_repeat'] is False
    blank = report.search_row(case, finish.EARLIER, GLOBE, 3., 10., None)
    assert blank['has_result'] is False and 'stopped' not in blank
    case['made_track_sha256'][GLOBE] = 'another'
    try:
        row([30., 10.5], report.MET)
    except ValueError as failure:
        assert 'different track' in str(failure)
    else:
        raise AssertionError('a changed track must be refused')


def test_a_new_search_uses_the_settings_of_the_allowance_its_track_was_made_at():
    case = dict(segment_id='n', date='2010-03-22', mean_latitude_deg=42.3, settings={
        '1': dict(origins={GLOBE: dict(normalized_parameters=[1., 1., 1.])}),
        '3': dict(origins={GLOBE: dict(normalized_parameters=[0., 0., 1.])})})
    one = report.search_row(case, finish.NEW, GLOBE, 1., 1., _found([12., 10.2], report.MET))
    three = report.search_row(case, finish.NEW, GLOBE, 3., 10., _found([12., 11.5], report.LIMIT))
    assert one['known_settings_at_limit'] == 3 and three['known_settings_at_limit'] == 1
    assert one['met_stopping_check'] is True and one['recovered'] is True and 'first_rounds_repeat' not in one
    assert three['met_stopping_check'] is False and three['recovered'] is False and three['track_made_at_dph'] == 3.
    assert report.endings([one, three]) == {report.MET: dict(searches=1, recovered=1),
                                            report.LIMIT: dict(searches=1, recovered=0)}
