# SPDX-License-Identifier: AGPL-3.0-or-later
import pytest

from lll import ilvis0_known_answer as known, ilvis0_known_answer_search as search
from lll import ilvis0_known_answer_search_report as report

GLOBE, DISC, DISC_FIELD = known.ORIGINS
FIRST = dict(residual_sum_squares=9.)
NONE = dict(qualifies=False, rule=None, rounds=None, starts=None)


def _case():
    origins = {model: dict(normalized_parameters=[.1, -1., 1., 0.]) for model in known.ORIGINS}
    return dict(segment_id='a', date='2010-04-14', mean_latitude_deg=72.6, origins=origins,
                made_track_sha256={model: 'h' for model in known.ORIGINS})


def _found(costs, *, stopped='round limit', track='h', error=None):
    """A sealed search whose known settings cost 2."""
    rounds = [dict(residual_sum_squares=cost, evaluations=200, converged=False) for cost in costs]
    return dict(rounds=rounds, known_settings_cost=2., made_track_sha256=track, stopped=stopped, error=error,
                evaluations=200*len(costs), converged=stopped == 'stopping check met',
                normalized_parameters=[1., 0., -1., .2])


def _rows(published, shifted_1, shifted_2, control, origin=DISC):
    found = dict(zip(search.SEARCHES, (published, shifted_1, shifted_2, control)))
    return [report.search_row(_case(), origin, 3., kind, found[kind], FIRST) for kind in search.SEARCHES]


def test_a_search_keeps_its_last_cost_after_an_early_stop():
    row = report.search_row(_case(), DISC, 3., 'published', _found([9., 2.5, 2.1], stopped='stopping check met'),
                            FIRST)
    assert row['cost_by_round'] == [9., 2.5, 2.1, 2.1, 2.1] and row['rounds_run'] == 3
    assert row['recovered'] is True and row['recovered_at_round'] == 3
    assert row['final_cost_over_known'] == pytest.approx(1.05) and row['met_stopping_check'] is True
    assert row['rounds_where_cost_fell'] == 2 and row['rounds_where_cost_did_not_fall'] == 0
    assert row['round_one_over_first_fit'] == 1. and row['first_fit_cost'] == 9.
    assert row['known_settings_at_limit'] == 2 and row['settings_at_limit'] == 2
    assert row['cost_round_3'] == 2.1 and 'cost_round_4' not in row and row['origin'] == 'disc'
    stalled = report.search_row(_case(), DISC, 3., 'shifted-1', _found([5., 5.]), FIRST)
    assert stalled['recovered'] is False and stalled['recovered_at_round'] is None
    assert stalled['rounds_where_cost_did_not_fall'] == 1 and 'first_fit_cost' not in stalled
    failed = report.search_row(_case(), DISC, 3., 'shifted-2', _found([], stopped='fit error', error='diverged'),
                               FIRST)
    assert failed['has_result'] and failed['final_cost'] is None and failed['recovered'] is False
    assert report.search_row(_case(), DISC, 3., 'published', None, FIRST)['has_result'] is False
    with pytest.raises(ValueError, match='different track'):
        report.search_row(_case(), DISC, 3., 'published', _found([2.], track='other'), FIRST)


def test_the_allowance_rule_takes_the_published_start_first():
    easy = report.case_summary(_rows(_found([2.1]), _found([9., 2.]), _found([8., 7.]), _found([2.]), origin=GLOBE))
    slow = report.case_summary(_rows(_found([9., 5., 2.15]), _found([9., 2.1]), _found([9.]), _found([3.])))
    assert easy['best_blind_by_round'] == [2.1, 2., 2., 2., 2.] and easy['lowest_blind_search'] == 'shifted-1'
    assert easy['control_recovered'] is True and slow['control_recovered'] is False
    assert slow['published_over_known'] == pytest.approx([4.5, 2.5, 1.075, 1.075, 1.075])
    assert slow['final_over_known']['shifted-2'] == pytest.approx(4.5)
    assert report.counts([easy, slow], 'published_by_round') == [1, 1, 2, 2, 2]
    assert report.counts([easy, slow], 'best_blind_by_round') == [1, 2, 2, 2, 2]
    assert report.allowance([easy, slow]) == dict(qualifies=True, rule='published start', rounds=3, starts=1)
    # The published start never gets there, so the rule falls back to the best of the three blind starts.
    never = report.case_summary(_rows(_found([9., 5.]), _found([9., 2.1]), _found([9.]), _found([2.])))
    assert report.allowance([easy, never]) == dict(qualifies=True, rule='best of the three blind starts',
                                                   rounds=2, starts=3)
    # A search without a sealed result is left out; one case still short means no allowance qualifies.
    lost = report.case_summary(_rows(_found([9.]), _found([8.]), None, _found([2.])))
    assert lost['best_blind_by_round'] == [8.]*5 and lost['final_over_known']['shifted-2'] is None
    assert report.allowance([easy, lost]) == NONE
