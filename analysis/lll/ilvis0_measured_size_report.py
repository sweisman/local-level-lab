# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tabulate the sealed searches of the globe's size on real stretches and apply the plan's rule.

Reads hash-checked results of the closed study. Nothing is refitted.
"""
import argparse
from contextlib import closing
import json
from pathlib import Path
from statistics import median, quantiles

from . import ilvis0_measured_globe as measured
from . import ilvis0_measured_size as size
from . import ilvis0_stretch_checks as checks
from .ilvis0_matched_observed_inputs import _write_equal
from .ilvis0_measured_globe_report import COST_WITHIN, MET, SHORT, VALUE_WITHIN, at_limit, brief
from .ilvis0_slower_legs_report import _table
from .studies.artifacts import encoded
from .studies.closed import ClosedStudy

NAMES = size.NAMES
ROUNDS = range(1, size.CAP+1)
# A median and a spread are given only if this many stretches are reported.
NEEDED = 9
# What the plan expected before any fit.
EXPECTED_AGREEING = 14
EXPECTED_MEDIAN_WITHIN = .02
EXPECTED_MIDDLE_HALF = .05
NO_FIT = 'a search returned no fit'
UNFINISHED = 'a search ended above the standard globe\'s saved cost'
SEARCH_BRIEF = ('date', 'hemisphere', 'start', 'has_fit', 'stopped', 'rounds_run', 'final_cost_over_standard',
                'known_unfinished', 'fitted_size')
STRETCH = ('segment_id', 'date', 'mean_latitude_deg', 'hemisphere', 'saved_standard_globe_cost')
STRETCH_BRIEF = ('date', 'hemisphere', 'reported', 'not_reported_because', 'low_cost_over_standard',
                 'high_cost_over_standard', 'cost_difference', 'low_size', 'high_size', 'size_difference', 'size')


def sealed(root):
    """One sealed result per search. A search without one is listed with what happened to it."""
    if (root/'data'/(size.ID+'-recovery')).exists():
        raise ValueError('this report does not read a recovery stage')
    done, missing = {}, {}
    with closing(ClosedStudy(root, 'data/'+size.ID)) as study:
        if study.manifest['scope'] != size.SCOPE:
            raise ValueError('the study of the globe\'s size on real stretches is required')
        run = dict(study='data/'+size.ID, state=study.completion['state'],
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


def search_row(case, start, found):
    """One row for one search; a search without a sealed result leaves blanks."""
    saved = case['saved']['residual_sum_squares']
    row = dict(segment_id=case['segment_id'], date=case['date'], mean_latitude_deg=case['mean_latitude_deg'],
               hemisphere='north' if case['mean_latitude_deg'] > 0 else 'south', saved_standard_globe_cost=saved,
               start=start, has_result=found is not None, has_fit=False, known_unfinished=False)
    if found is None:
        return row
    if (found['offset_dph'], found['start'], found['start_values'], found['saved_standard_globe_cost']) != (
            size.ALLOWANCE, start, size.STARTS[start], saved):
        raise ValueError('a search was given a different case')
    costs = [entry['residual_sum_squares'] for entry in found['rounds']]
    row.update(standard_globe_cost=found['standard_globe_cost'], rounds_run=len(costs), stopped=found['stopped'],
               error=found['error'], evaluations=found['evaluations'], met_stopping_check=found['stopped'] == MET)
    for index, cost in enumerate(costs, 1):
        row[f'cost_round_{index}'] = cost
    if costs:
        final = costs[-1]
        # The fit includes the standard globe, so a finished search cannot end above its saved cost.
        row.update(has_fit=True, final_cost=final, final_cost_over_standard=final/saved,
                   below_standard=1.-final/saved, known_unfinished=final > saved,
                   first_cost_over_standard=costs[0]/saved,
                   multipliers_at_limit=sum(at_limit(name, found['fitted'][name]) for name in NAMES),
                   **{'fitted_'+SHORT[name]: found['fitted'][name] for name in NAMES})
    return row


def stretch_row(low, high):
    """The two searches of one stretch: whether its size is reported, and why not if it is not."""
    if any(low[key] != high[key] for key in STRETCH) or (low['start'], high['start']) != ('low', 'high'):
        raise ValueError('the low and the high search of one stretch are required')
    row = {key: low[key] for key in STRETCH}
    both = low['has_fit'] and high['has_fit']
    unfinished = sum(search['known_unfinished'] for search in (low, high))
    reasons = ([] if both else [NO_FIT])+([UNFINISHED] if unfinished else [])
    row.update(both_searches_have_a_fit=both, searches_known_unfinished=unfinished, agree=False, differs_in='')
    if both:
        costs = (low['final_cost'], high['final_cost'])
        row.update(low_cost_over_standard=low['final_cost_over_standard'],
                   high_cost_over_standard=high['final_cost_over_standard'], low_stopped=low['stopped'],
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
        row.update(agree=not differs, differs_in=' '.join(differs))
        if differs:
            reasons.append('the two searches differ in '+', '.join(differs))
    row.update(reported=not reasons, not_reported_because='; '.join(reasons))
    if row['reported']:
        row['size'] = (row['low_size']+row['high_size'])/2
    return row


def spread(values):
    """The median, the lowest, the highest and the range that holds the middle half of the reported sizes.

    Given only if enough stretches are reported. The plan did not say how the
    middle half is cut. The usual rule is used, and the other common rule is
    given beside it.
    """
    ordered = sorted(values)
    if len(ordered) < NEEDED:
        return dict(stretches=len(ordered), needed=NEEDED, given=False)
    lower, _, upper = quantiles(ordered, n=4, method='inclusive')
    other = quantiles(ordered, n=4, method='exclusive')
    return dict(stretches=len(ordered), needed=NEEDED, given=True, median=median(ordered), lowest=ordered[0],
                highest=ordered[-1], middle_half=[lower, upper], middle_half_span=upper-lower,
                middle_half_rule='quartiles by linear interpolation between the ordered sizes, ends included',
                middle_half_by_the_other_common_rule=[other[0], other[2]],
                middle_half_span_by_the_other_common_rule=other[2]-other[0])


def expectations(rows, stretches, found):
    """What the plan expected before any fit, beside what was found."""
    agree = sum(row['agree'] for row in stretches)
    given = found['given']
    return dict(
        every_search_returned_a_fit=dict(searches=len(rows), with_a_fit=sum(row['has_fit'] for row in rows),
                                         met=all(row['has_fit'] for row in rows)),
        none_known_to_be_unfinished=dict(known_unfinished=sum(row['known_unfinished'] for row in rows),
                                         met=not any(row['known_unfinished'] for row in rows)),
        stretches_that_agree=dict(agree=agree, stretches=len(stretches), expected_at_least=EXPECTED_AGREEING,
                                  met=agree >= EXPECTED_AGREEING),
        median_size=dict(median=found.get('median'), expected_within=EXPECTED_MEDIAN_WITHIN, of=1.,
                         met=abs(found['median']-1.) <= EXPECTED_MEDIAN_WITHIN if given else None),
        middle_half=dict(span=found.get('middle_half_span'), expected_at_most=EXPECTED_MIDDLE_HALF,
                         met=found['middle_half_span'] <= EXPECTED_MIDDLE_HALF if given else None,
                         met_by_the_other_common_rule=(found['middle_half_span_by_the_other_common_rule']
                                                       <= EXPECTED_MIDDLE_HALF) if given else None))


def endings(rows):
    reasons = sorted({row['stopped'] for row in rows if row['has_result']})
    return {reason: sum(row.get('stopped') == reason for row in rows) for reason in reasons}


def _three(values):
    return dict(count=len(values), median=median(values) if values else None, lowest=min(values, default=None),
                highest=max(values, default=None))


def added(rows, stretches, check_stretches, check_error, check_lowest_cost):
    """Readings that are not in the plan. None of them changes the planned result.

    `check_error` is the size error of the known-answer check's agreeing cases at this allowance.
    `check_lowest_cost` is the lowest final cost of any search of the check, over the known cost.
    """
    have = [row for row in rows if row['has_fit']]
    both = [row for row in stretches if row['both_searches_have_a_fit']]
    apart = [row for row in both if not row['agree']]
    reported = [row for row in stretches if row['reported']]
    away = [abs(row['size']-1.) for row in reported]
    typical, largest = check_error['median_error_size'], check_error['largest_error_size']
    return dict(
        reading='how far the reported sizes lie from 1 beside the errors of the known-answer check, the fitted '
                'size of every search whether or not its stretch is reported, how far apart the two '
                'searches of a stretch are, which values differ where they do not agree, and how the reported '
                'stretches divide by hemisphere and by use in the known-answer check',
        distance_of_reported_sizes_from_one=dict(
            median=median(away) if away else None, largest=max(away, default=None),
            above_one=sum(row['size'] > 1. for row in reported), below_one=sum(row['size'] < 1. for row in reported),
            check_typical_error=typical, check_largest_error=largest,
            within_the_checks_typical_error=sum(value <= typical for value in away),
            beyond_the_checks_largest_error=sum(value > largest for value in away)),
        cost_beside_the_check=dict(
            check_lowest_final_cost_over_known=check_lowest_cost, searches=len(have),
            searches_further_below_the_standard_globe=sum(
                row['final_cost_over_standard'] < check_lowest_cost for row in have),
            reported_stretches_with_both_searches_further_below=sum(
                max(row['low_cost_over_standard'], row['high_cost_over_standard']) < check_lowest_cost
                for row in reported),
            sizes_within_the_limit_in_stretches_not_reported=sum(
                row['size_difference'] <= VALUE_WITHIN['globe_size'] for row in both if not row['reported'])),
        fitted_size_of_every_search=dict(all=_three([row['fitted_size'] for row in have]), by_start={
            start: _three([row['fitted_size'] for row in have if row['start'] == start]) for start in size.STARTS}),
        size_difference_between_the_two_searches=_three([row['size_difference'] for row in both]),
        what_differs_where_two_searches_do_not_agree=dict(stretches=len(apart), **{
            key: sum(key in row['differs_in'].split() for row in apart) for key in ('cost', *SHORT.values())}),
        by_hemisphere={name: dict(stretches=sum(row['hemisphere'] == name for row in stretches),
                                  **_three([row['size'] for row in reported if row['hemisphere'] == name]))
                       for name in ('south', 'north')},
        stretches_whose_recordings_made_the_checks_tracks=dict(
            stretches=sum(row['segment_id'] in check_stretches for row in stretches),
            **_three([row['size'] for row in reported if row['segment_id'] in check_stretches])),
        other_stretches=dict(
            stretches=sum(row['segment_id'] not in check_stretches for row in stretches),
            **_three([row['size'] for row in reported if row['segment_id'] not in check_stretches])))


def result(root):
    cases = json.loads((root/size.CASES).read_bytes())
    check_stretches = {case['segment_id'] for case in json.loads((root/measured.CASES).read_bytes())['cases']}
    check = json.loads((root/(measured.FOLDER+'result.json')).read_bytes())
    check_error = check['added_after_the_planned_result_was_seen']['cases_that_agree'][f'{size.ALLOWANCE:g}']['size']
    done, missing, run = sealed(root)
    by_case = {case['segment_id']: case for case in cases['cases']}
    rows = [search_row(by_case[task['segment_id']], task['start'], done.get(task['identity']))
            for task in size.tasks(cases)]
    have = [row for row in rows if row['has_fit']]
    stretches = [stretch_row(low, high) for low, high in zip(rows[::2], rows[1::2])]
    reported = [row for row in stretches if row['reported']]
    found = spread([row['size'] for row in reported])
    below = [row['below_standard'] for row in have]
    value = dict(
        study=size.ID, allowance_dph=size.ALLOWANCE, stretches=len(stretches), searches_declared=len(rows),
        searches_with_a_result=len(done),
        searches_failed={key: entry['error'] for key, entry in sorted(done.items()) if entry['error'] is not None},
        searches_without_a_result=dict(sorted(missing.items())),
        rule=dict(cost_within=COST_WITHIN, of='the lower of the two final costs',
                  values_within={SHORT[name]: VALUE_WITHIN[name] for name in NAMES},
                  known_unfinished='a final cost above the standard globe\'s saved cost',
                  reported='both searches returned a fit, neither is known to be unfinished and the two agree',
                  size_of_a_stretch='the mean of its two searches', stretches_needed_for_a_median=NEEDED,
                  stretches_whose_agreement_changes_if_the_higher_cost_is_used=sum(
                      (row['cost_difference'] > COST_WITHIN) != (row['cost_difference_of_the_higher'] > COST_WITHIN)
                      for row in stretches if row['both_searches_have_a_fit'])),
        reported=dict(stretches=len(reported), of=len(stretches), agree=sum(row['agree'] for row in stretches),
                      not_reported=[brief(row, STRETCH_BRIEF) for row in stretches if not row['reported']],
                      sizes=[dict(date=row['date'], hemisphere=row['hemisphere'], size=row['size'],
                                  low_size=row['low_size'], high_size=row['high_size'])
                             for row in sorted(reported, key=lambda row: row['date'])]),
        size=found, expected=expectations(rows, stretches, found),
        cost_below_the_standard_globe=dict(
            searches=len(below), lowest=min(below, default=None), median=median(below) if below else None,
            highest=max(below, default=None), searches_above=sum(row['known_unfinished'] for row in have)),
        endings=dict(all=endings(rows), by_start={start: endings([row for row in rows if row['start'] == start])
                                                  for start in size.STARTS},
                     of_reported_stretches=endings([row for row in rows if row['segment_id'] in {
                         entry['segment_id'] for entry in reported}])),
        searches_with_a_multiplier_at_its_limit=[brief(row, SEARCH_BRIEF) for row in have
                                                 if row['multipliers_at_limit']],
        not_in_the_plan=added(rows, stretches, check_stretches, check_error,
                              check['recovered']['final_cost_over_known']['lowest']),
        rounds=dict(allowed=size.CAP, run=sum(row['rounds_run'] for row in have),
                    most=max((row['rounds_run'] for row in have), default=None),
                    searches_of_one_round=sum(row['rounds_run'] == 1 for row in have)),
        evaluations=dict(in_fits=sum(row['evaluations'] for row in rows if row['has_result']),
                         to_confirm_saved_costs=size.RUNS_TO_CONFIRM*len(done)),
        run=run, evaluations_per_round=checks.EVALUATIONS, refits=0, scientific_decision='abstain')
    _write_equal(root/(size.FOLDER+'result.json'), encoded(value))
    columns = ['segment_id', 'date', 'mean_latitude_deg', 'hemisphere', 'start', 'has_result', 'has_fit',
               'saved_standard_globe_cost', 'standard_globe_cost', 'rounds_run', 'stopped', 'error', 'evaluations',
               'met_stopping_check', 'final_cost', 'first_cost_over_standard', 'final_cost_over_standard',
               'below_standard', 'known_unfinished', 'fitted_size', 'fitted_turning', 'fitted_rotation',
               'multipliers_at_limit']
    columns += [f'cost_round_{index}' for index in ROUNDS]
    _write_equal(root/(size.FOLDER+'searches.csv'), _table(rows, columns))
    columns = list(STRETCH)+['both_searches_have_a_fit', 'searches_known_unfinished', 'agree', 'differs_in',
                             'reported', 'not_reported_because', 'size', 'low_cost_over_standard',
                             'high_cost_over_standard', 'cost_difference', 'low_stopped', 'high_stopped',
                             'low_rounds_run', 'high_rounds_run']
    for name in NAMES:
        short = SHORT[name]
        columns += ['low_'+short, 'high_'+short, short+'_difference']
    _write_equal(root/(size.FOLDER+'stretches.csv'), _table(stretches, columns))
    return value


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    value = result(Path.cwd().resolve())
    print(json.dumps(dict(searches_with_a_result=value['searches_with_a_result'], reported=value['reported'],
                          size=value['size'], expected=value['expected'],
                          cost_below_the_standard_globe=value['cost_below_the_standard_globe'],
                          endings=value['endings'], not_in_the_plan=value['not_in_the_plan'], run=value['run']),
                     sort_keys=True, indent=1))


if __name__ == '__main__':
    main()
