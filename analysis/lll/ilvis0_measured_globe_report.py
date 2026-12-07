# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tabulate the sealed searches with the globe's size, turning and rotation free and apply the plan's rule.

Reads hash-checked results of the closed study. Nothing is refitted.
"""
import argparse
from contextlib import closing
import json
from pathlib import Path
from statistics import median

from . import ilvis0_measured_globe as measured
from . import ilvis0_stretch_checks as checks
from .ilvis0_known_answer_report import RECOVERED_WITHIN
from .ilvis0_matched_observed_inputs import _write_equal
from .ilvis0_slower_legs_report import _table
from .studies.artifacts import encoded
from .studies.closed import ClosedStudy

NAMES = measured.NAMES
SHORT = {name: name.removeprefix('globe_') for name in NAMES}
ALLOWANCES = (1., 3., 10.)
ROUNDS = range(1, measured.CAP+1)
# Two searches agree if their final costs differ by no more than this fraction of the lower one
# and each fitted multiplier differs by no more than its entry.
COST_WITHIN = .01
VALUE_WITHIN = dict(globe_size=.02, globe_turning=.05, globe_rotation=.05)
# A multiplier is judged at an allowance only if this many of the nine cases agree at every level.
NEEDED_AT_A_LEVEL = 6
# What one stretch can hold with all three free, from the calculation without fits.
INFORMATION = dict(globe_size=.07, globe_turning=.17, globe_rotation=.19)
# What the plan expected before any fit.
EXPECTED_ERROR_SIZE = dict(globe_size=.08, globe_turning=.20, globe_rotation=.20)
EXPECTED_AGREEING = 20
EXPECTED_FOLLOWED = dict(globe_size=ALLOWANCES, globe_turning=(1., 3.), globe_rotation=(1., 3.))
AT_LIMIT = 1e-6
MET = 'stopping check met'
SEARCH_BRIEF = ('date', 'set', 'track_made_at_dph', 'allowance_dph', 'start', 'has_result', 'stopped', 'rounds_run',
                'final_cost_over_known', 'recovered', 'fitted_size', 'fitted_turning', 'fitted_rotation')
CASE = ('segment_id', 'date', 'mean_latitude_deg', 'set', 'chosen_size', 'chosen_turning', 'chosen_rotation',
        'track_made_at_dph', 'allowance_dph')
CASE_BRIEF = ('date', 'set', 'chosen_size', 'chosen_turning', 'chosen_rotation', 'track_made_at_dph',
              'allowance_dph', 'agree', 'differs_in', 'searches_recovered', 'low_cost_over_known',
              'high_cost_over_known', 'low_size', 'high_size', 'low_turning', 'high_turning', 'low_rotation',
              'high_rotation')


def sealed(root):
    """One sealed result per search. A search without one is listed with what happened to it."""
    if (root/'data'/(measured.ID+'-recovery')).exists():
        raise ValueError('this report does not read a recovery stage')
    done, missing = {}, {}
    with closing(ClosedStudy(root, 'data/'+measured.ID)) as study:
        if study.manifest['scope'] != measured.SCOPE:
            raise ValueError('the study with the globe\'s size, turning and rotation free is required')
        run = dict(study='data/'+measured.ID, state=study.completion['state'],
                   manifest_sha256=study.completion['manifest_sha256'],
                   summary_sha256=study.completion['summary_sha256'], searches=len(study.tasks),
                   charged_native_calls=study.summary['charged']['native_calls'],
                   native_call_limit=sum(task['limits']['native_calls'] for task in study.manifest['tasks']))
        for key, row in study.rows.items():
            if row['status'] == 'complete':
                done[key] = study.artifact(key, 'search.json')
            else:
                envelope = study.envelope(key)
                missing[key] = dict(outcome=envelope['result'].get('error_type') or row['status'],
                                    charged_native_calls=envelope['charged']['native_calls'])
    return done, missing, run


def recovered(cost, known_cost):
    return cost is not None and cost <= RECOVERED_WITHIN*known_cost


def at_limit(name, value):
    low, high = measured.RANGES[name]
    return min(value-low, high-value) <= AT_LIMIT*(high-low)


def search_row(case, chosen, made_at, allowance, start, found):
    """One row for one search; a search without a sealed result leaves blanks."""
    row = dict(segment_id=case['segment_id'], date=case['date'], mean_latitude_deg=case['mean_latitude_deg'],
               set=chosen['name'], track_made_at_dph=made_at, allowance_dph=allowance, start=start,
               has_result=found is not None, **{'chosen_'+SHORT[name]: chosen['chosen'][name] for name in NAMES})
    if found is None:
        return row
    if ((found['set'], found['chosen'], found['origin_dph'], found['offset_dph'], found['start'],
         found['start_values']) != (chosen['name'], chosen['chosen'], made_at, allowance, start,
                                    measured.STARTS[start])):
        raise ValueError('a search was given a different case')
    known_cost, costs = found['known_settings_cost'], [entry['residual_sum_squares'] for entry in found['rounds']]
    final = costs[-1] if costs else None
    row.update(known_settings_cost=known_cost, rounds_run=len(costs), stopped=found['stopped'], error=found['error'],
               evaluations=found['evaluations'], met_stopping_check=found['stopped'] == MET, final_cost=final,
               recovered=recovered(final, known_cost), made_track_sha256=found['made_track_sha256'],
               recovered_at_round=next((index for index, cost in enumerate(costs, 1)
                                        if recovered(cost, known_cost)), None))
    for index, cost in enumerate(costs, 1):
        row[f'cost_round_{index}'] = cost
    if costs:
        row.update(final_cost_over_known=final/known_cost, first_cost_over_known=costs[0]/known_cost,
                   multipliers_at_limit=sum(at_limit(name, found['fitted'][name]) for name in NAMES),
                   **{'fitted_'+SHORT[name]: found['fitted'][name] for name in NAMES})
    return row


def case_row(low, high):
    """The two searches of one case: whether they agree, and the case's values if they do."""
    if any(low[key] != high[key] for key in CASE) or (low['start'], high['start']) != ('low', 'high'):
        raise ValueError('the low and the high search of one case are required')
    row = {key: low[key] for key in CASE}
    both = low.get('final_cost') is not None and high.get('final_cost') is not None
    row.update(both_searches_have_a_fit=both, agree=False, both_recovered=False,
               searches_recovered=sum(bool(search.get('recovered')) for search in (low, high)))
    if not both:
        return row
    if (low['made_track_sha256'], low['known_settings_cost']) != (high['made_track_sha256'],
                                                                  high['known_settings_cost']):
        raise ValueError('the two searches of one case were given different tracks')
    costs = (low['final_cost'], high['final_cost'])
    row.update(known_settings_cost=low['known_settings_cost'], low_cost_over_known=low['final_cost_over_known'],
               high_cost_over_known=high['final_cost_over_known'], low_stopped=low['stopped'],
               high_stopped=high['stopped'], low_rounds_run=low['rounds_run'], high_rounds_run=high['rounds_run'],
               cost_difference=abs(costs[0]-costs[1])/min(costs),
               cost_difference_of_the_higher=abs(costs[0]-costs[1])/max(costs))
    differs = ['cost'] if row['cost_difference'] > COST_WITHIN else []
    for name in NAMES:
        short = SHORT[name]
        pair = (low['fitted_'+short], high['fitted_'+short])
        row.update({'low_'+short: pair[0], 'high_'+short: pair[1], short+'_difference': abs(pair[0]-pair[1])})
        if row[short+'_difference'] > VALUE_WITHIN[name]:
            differs.append(short)
    row.update(agree=not differs, differs_in=' '.join(differs), both_recovered=row['searches_recovered'] == 2)
    if row['agree']:
        for name in NAMES:
            short = SHORT[name]
            row['value_'+short] = (row['low_'+short]+row['high_'+short])/2
            row['error_'+short] = row['value_'+short]-row['chosen_'+short]
    return row


def brief(row, keys):
    return {key: row.get(key) for key in keys}


def followed(cases, name, allowance):
    """Whether the median fitted value of one multiplier rises with its three chosen levels at one allowance."""
    short = SHORT[name]
    chosen = [row for row in cases if row['allowance_dph'] == allowance]
    levels = []
    for level in measured.LEVELS[name]:
        at = [row for row in chosen if row['chosen_'+short] == level]
        values = [row['value_'+short] for row in at if row['agree']]
        levels.append(dict(chosen=level, cases=len(at), agree=len(values),
                           median=median(values) if values else None,
                           lowest=min(values, default=None), highest=max(values, default=None)))
    judged = all(entry['agree'] >= NEEDED_AT_A_LEVEL for entry in levels)
    medians = [entry['median'] for entry in levels]
    errors = [row['error_'+short] for row in chosen if row['agree']]
    rise = medians[0] < medians[1] < medians[2] if None not in medians else None
    return dict(levels=levels, judged=judged, followed=rise if judged else None, medians_rise=rise,
                cases_that_agree=len(errors), median_error=median(errors) if errors else None,
                median_error_size=median(abs(error) for error in errors) if errors else None,
                information=INFORMATION[name])


def rule(cases):
    """The two-part rule fixed in the plan.

    Part 1: in every case where the two searches agree, both must have
    recovered. Part 2: each multiplier at each allowance is followed if the
    median of its fitted values rises with its chosen levels. The turning and
    the rotation may be measured only where both are followed.
    """
    agree = [row for row in cases if row['agree']]
    failures = [row for row in agree if not row['both_recovered']]
    passes = not failures
    part_two = {f'{allowance:g}': {SHORT[name]: followed(cases, name, allowance) for name in NAMES}
                for allowance in ALLOWANCES}
    may = {}
    for key, found in part_two.items():
        pair = found['turning']['followed'] is True and found['rotation']['followed'] is True
        may[key] = dict(size=passes and found['size']['followed'] is True, turning=passes and pair,
                        rotation=passes and pair)
    return dict(part_one=dict(passes=passes, cases_that_agree=len(agree),
                              of_those_both_recovered=len(agree)-len(failures),
                              failures=[brief(row, CASE_BRIEF) for row in failures]),
                part_two=part_two, may_be_measured=may)


def endings(rows):
    reasons = sorted({row['stopped'] for row in rows if row['has_result']})
    return {reason: dict(searches=sum(row.get('stopped') == reason for row in rows),
                         recovered=sum(row.get('stopped') == reason and row['recovered'] for row in rows))
            for reason in reasons}


def agreement(cases):
    agree = [row for row in cases if row['agree']]
    apart = [row for row in cases if row['both_searches_have_a_fit'] and not row['agree']]
    return dict(cases=len(cases), agree=len(agree),
                agree_and_both_recovered=sum(row['both_recovered'] for row in agree), do_not_agree=len(apart), do_not_agree_and_both_recovered=sum(row['both_recovered'] for row in apart),
                do_not_agree_and_one_recovered=sum(row['searches_recovered'] == 1 for row in apart),
                do_not_agree_and_neither_recovered=sum(row['searches_recovered'] == 0 for row in apart),
                without_two_fits=sum(not row['both_searches_have_a_fit'] for row in cases))


def errors(rows, prefix):
    """The error of each multiplier over rows: its median, the median of its size and its largest size."""
    out = {}
    for name in NAMES:
        short = SHORT[name]
        found = [row[prefix+short]-row['chosen_'+short] for row in rows]
        out[short] = dict(median_error=median(found), median_error_size=median(abs(error) for error in found),
                          largest_error_size=max(abs(error) for error in found)) if found else None
    return out


def added(paired, have):
    """Readings chosen after the planned result was seen. None of them changes the rule's outcome."""
    agree = [row for row in paired if row['agree']]
    apart = [row for row in paired if not row['agree']]

    def at(allowance, chosen):
        return [row for row in chosen if row['allowance_dph'] == allowance]

    far = []
    for row in agree:
        beyond = [SHORT[name] for name in NAMES if abs(row['error_'+SHORT[name]]) > INFORMATION[name]]
        if beyond:
            far.append(dict(brief(row, CASE_BRIEF), beyond=beyond,
                            **{key: row[key] for key in ('value_size', 'value_turning', 'value_rotation')}))
    return dict(
        reading='how far the fitted values lie from the chosen ones in every search and in the cases that agree, '
                'which values differ where two searches do not agree, and how agreement varies by stretch',
        every_search={f'{allowance:g}': errors(at(allowance, have), 'fitted_') for allowance in ALLOWANCES},
        cases_that_agree={f'{allowance:g}': errors(at(allowance, agree), 'value_') for allowance in ALLOWANCES},
        cases_that_agree_with_an_error_beyond_the_calculation=far,
        cases_that_agree_by_stretch={date: sum(row['date'] == date for row in agree)
                                     for date in sorted({row['date'] for row in paired})},
        what_differs_where_two_searches_do_not_agree={
            f'{allowance:g}': dict(cases=len(at(allowance, apart)), **{
                key: sum(key in row.get('differs_in', '').split() for row in at(allowance, apart))
                for key in ('cost', *SHORT.values())}) for allowance in ALLOWANCES},
        searches_that_ended_below_the_known_cost=sum(row['final_cost_over_known'] < 1. for row in have))


def result(root):
    cases = json.loads((root/measured.CASES).read_bytes())
    done, missing, run = sealed(root)
    by_case = {case['segment_id']: case for case in cases['cases']}
    rows = []
    for task in measured.tasks(cases):
        case = by_case[task['segment_id']]
        chosen = next(entry for entry in case['sets'] if entry['name'] == task['set'])
        rows.append(search_row(case, chosen, task['origin_dph'], task['offset_dph'], task['start'],
                               done.get(task['identity'])))
    have = [row for row in rows if row['has_result']]
    for row in have:
        # Every search of one made track must have been given the same track.
        same = {other['made_track_sha256'] for other in have
                if (other['segment_id'], other['set'], other['track_made_at_dph']) == (
                    row['segment_id'], row['set'], row['track_made_at_dph'])}
        if len(same) != 1:
            raise ValueError('two searches of one track were given different tracks')
    paired = [case_row(low, high) for low, high in zip(rows[::2], rows[1::2])]
    found = rule(paired)
    agree = [row for row in paired if row['agree']]

    def at(allowance, chosen=paired):
        return [row for row in chosen if row['allowance_dph'] == allowance]

    part_two = found['part_two']
    standard = [row for row in paired if row['set'] == 'r1t1']
    value = dict(
        study=measured.ID, stretches=len(cases['cases']), cases=len(paired), searches_declared=len(rows),
        searches_with_a_result=len(done),
        searches_failed={key: entry['error'] for key, entry in sorted(done.items()) if entry['error'] is not None},
        searches_without_a_result=dict(sorted(missing.items())), recovered_within=RECOVERED_WITHIN,
        agreement_rule=dict(cost_within=COST_WITHIN, of='the lower of the two final costs',
                            values_within={SHORT[name]: VALUE_WITHIN[name] for name in NAMES},
                            cases_whose_agreement_changes_if_the_higher_cost_is_used=sum(
                                (row['cost_difference'] > COST_WITHIN) != (
                                    row['cost_difference_of_the_higher'] > COST_WITHIN)
                                for row in paired if row['both_searches_have_a_fit'])),
        rounds_allowed=measured.CAP, rule=found,
        to_report_at_the_top=dict(
            part_one_failures=found['part_one']['failures'],
            searches_not_recovered=[brief(row, SEARCH_BRIEF) for row in rows if not row.get('recovered')],
            not_followed=[dict(quantity=short, allowance_dph=float(key)) for key, entry in part_two.items()
                          for short, state in entry.items() if state['followed'] is False],
            not_judged=[dict(quantity=short, allowance_dph=float(key)) for key, entry in part_two.items()
                        for short, state in entry.items() if not state['judged']]),
        agreement=dict(all=agreement(paired),
                       by_allowance={f'{allowance:g}': agreement(at(allowance)) for allowance in ALLOWANCES},
                       cases_that_do_not_agree=[brief(row, CASE_BRIEF) for row in paired if not row['agree']]),
        recovered=dict(all=sum(row['recovered'] for row in have),
                       by_allowance={f'{allowance:g}': sum(row['recovered'] for row in at(allowance, have))
                                     for allowance in ALLOWANCES},
                       by_start={start: sum(row['recovered'] for row in have if row['start'] == start)
                                 for start in measured.STARTS},
                       in_round_one=sum(row['recovered_at_round'] == 1 for row in have),
                       final_cost_over_known=dict(
                           lowest=min((row['final_cost_over_known'] for row in have), default=None),
                           highest_recovered=max((row['final_cost_over_known'] for row in have if row['recovered']),
                                                 default=None),
                           highest=max((row['final_cost_over_known'] for row in have), default=None))),
        endings=dict(all=endings(rows),
                     by_allowance={f'{allowance:g}': endings(at(allowance, rows)) for allowance in ALLOWANCES},
                     by_start={start: endings([row for row in rows if row['start'] == start])
                               for start in measured.STARTS}),
        searches_with_a_multiplier_at_its_limit=[brief(row, SEARCH_BRIEF) for row in have
                                                 if row.get('multipliers_at_limit')],
        expected=dict(
            part_one_passes=found['part_one']['passes'],
            cases_that_agree={f'{allowance:g}': dict(agree=len(at(allowance, agree)), cases=len(at(allowance)),
                                                     expected_at_least=EXPECTED_AGREEING if allowance < 10. else None)
                              for allowance in ALLOWANCES},
            followed={SHORT[name]: {f'{allowance:g}': dict(
                followed=part_two[f'{allowance:g}'][SHORT[name]]['followed'],
                median_error_size=part_two[f'{allowance:g}'][SHORT[name]]['median_error_size'],
                expected_under=EXPECTED_ERROR_SIZE[name]) for allowance in EXPECTED_FOLLOWED[name]}
                for name in NAMES},
            standard_globe_tracks=[dict(brief(row, CASE_BRIEF), **{key: row.get(key) for key in (
                'value_size', 'value_turning', 'value_rotation')}) for row in standard]),
        added_after_the_planned_result_was_seen=added(paired, have),
        rounds=dict(run=sum(row['rounds_run'] for row in have),
                    most=max((row['rounds_run'] for row in have), default=None),
                    searches_of_one_round=sum(row['rounds_run'] == 1 for row in have)),
        evaluations=dict(used=sum(row['evaluations'] for row in have),
                         by_allowance={f'{allowance:g}': sum(row['evaluations'] for row in at(allowance, have))
                                       for allowance in ALLOWANCES}),
        run=run, evaluations_per_round=checks.EVALUATIONS, refits=0, scientific_decision='abstain')
    _write_equal(root/(measured.FOLDER+'result.json'), encoded(value))
    columns = ['segment_id', 'date', 'mean_latitude_deg', 'set', 'chosen_size', 'chosen_turning', 'chosen_rotation',
               'track_made_at_dph', 'allowance_dph', 'start', 'has_result', 'known_settings_cost', 'rounds_run',
               'stopped', 'error', 'evaluations', 'met_stopping_check', 'final_cost', 'first_cost_over_known',
               'final_cost_over_known', 'recovered', 'recovered_at_round', 'fitted_size', 'fitted_turning',
               'fitted_rotation', 'multipliers_at_limit']
    columns += [f'cost_round_{index}' for index in ROUNDS]
    _write_equal(root/(measured.FOLDER+'searches.csv'), _table(rows, columns))
    columns = list(CASE)+['both_searches_have_a_fit', 'agree', 'differs_in', 'searches_recovered', 'both_recovered',
                          'known_settings_cost', 'low_cost_over_known', 'high_cost_over_known', 'cost_difference',
                          'low_stopped', 'high_stopped', 'low_rounds_run', 'high_rounds_run']
    for name in NAMES:
        short = SHORT[name]
        columns += ['low_'+short, 'high_'+short, short+'_difference', 'value_'+short, 'error_'+short]
    _write_equal(root/(measured.FOLDER+'agreement.csv'), _table(paired, columns))
    return value


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    value = result(Path.cwd().resolve())
    print(json.dumps(dict(searches_with_a_result=value['searches_with_a_result'],
                          top=value['to_report_at_the_top'], part_one=value['rule']['part_one'],
                          may_be_measured=value['rule']['may_be_measured'], agreement=value['agreement']['all'],
                          run=value['run']), sort_keys=True))


if __name__ == '__main__':
    main()
