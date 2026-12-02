# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tabulate the sealed repeated-fit searches and apply the allowance rule fixed in the plan.

Reads hash-checked results of the closed study. Nothing is refitted.
"""
import argparse
from contextlib import closing
import json
from pathlib import Path

from . import ilvis0_known_answer as known
from . import ilvis0_known_answer_search as search
from . import ilvis0_stretch_checks as checks
from .ilvis0_known_answer_report import NAMES, RECOVERED_WITHIN
from .ilvis0_matched_observed_inputs import _write_equal
from .ilvis0_slower_legs_report import _table
from .studies.artifacts import encoded
from .studies.closed import ClosedStudy

ROUNDS = range(1, search.ROUNDS+1)
AT_LIMIT = 1-1e-6


def sealed(root):
    """One sealed result per search. A search without one is listed with what happened to it."""
    if (root/'data'/(search.ID+'-recovery')).exists():
        raise ValueError('this report does not read a recovery stage')
    done, missing = {}, {}
    with closing(ClosedStudy(root, 'data/'+search.ID)) as study:
        if study.manifest['scope'] != search.SCOPE:
            raise ValueError('the known-answer search study is required')
        run = dict(study='data/'+search.ID, state=study.completion['state'],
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


def reached(found):
    """The cost at the end of each of the five rounds. A search that stopped early keeps its last cost."""
    costs = [entry['residual_sum_squares'] for entry in found['rounds']] if found else []
    return [costs[min(index, len(costs))-1] if costs else None for index in ROUNDS]


def recovered(cost, known_cost):
    return cost is not None and cost <= RECOVERED_WITHIN*known_cost


def search_row(case, origin, allowance, kind, found, first):
    """One row for one search of one case; a search without a sealed result leaves blanks."""
    point = case['origins'][origin]['normalized_parameters']
    row = dict(segment_id=case['segment_id'], date=case['date'], mean_latitude_deg=case['mean_latitude_deg'],
               origin=NAMES[origin], allowance_dph=allowance, search=kind,
               known_settings_at_limit=sum(abs(value) >= AT_LIMIT for value in point), has_result=found is not None)
    if found is None:
        return row
    if found['made_track_sha256'] != case['made_track_sha256'][origin]:
        raise ValueError('a search was given a different track')
    known_cost, costs = found['known_settings_cost'], [entry['residual_sum_squares'] for entry in found['rounds']]
    by_round = reached(found)
    row.update(known_settings_cost=known_cost, rounds_run=len(costs), stopped=found['stopped'],
               error=found['error'], evaluations=found['evaluations'], met_stopping_check=found['converged'],
               final_cost=by_round[-1], cost_by_round=by_round,
               recovered=recovered(by_round[-1], known_cost),
               recovered_at_round=next((index for index in ROUNDS if recovered(by_round[index-1], known_cost)), None),
               rounds_where_cost_fell=sum(after < before for before, after in zip(costs, costs[1:])),
               rounds_where_cost_did_not_fall=sum(after >= before for before, after in zip(costs, costs[1:])))
    for index, cost in enumerate(costs, 1):
        row[f'cost_round_{index}'] = cost
        row[f'evaluations_round_{index}'] = found['rounds'][index-1]['evaluations']
    if costs:
        row.update(final_cost_over_known=by_round[-1]/known_cost,
                   settings_at_limit=sum(abs(value) >= AT_LIMIT for value in found['normalized_parameters']))
    if kind == 'published' and costs:
        row.update(first_fit_cost=first['residual_sum_squares'],
                   round_one_over_first_fit=costs[0]/first['residual_sum_squares'])
    return row


def case_summary(rows):
    """The four searches of one case, read together."""
    by = {row['search']: row for row in rows}
    blind = [by[kind] for kind in search.BLIND if by[kind].get('final_cost') is not None]
    known_cost = next((row['known_settings_cost'] for row in rows if row['has_result']), None)
    best = [min((row['cost_by_round'][index-1] for row in blind if row['cost_by_round'][index-1] is not None),
                default=None) for index in ROUNDS]
    published, control = by['published'], by[search.CONTROL]
    out = {key: rows[0][key] for key in ('segment_id', 'date', 'mean_latitude_deg', 'origin', 'allowance_dph',
                                         'known_settings_at_limit')}
    out.update(known_settings_cost=known_cost,
               published_by_round=published.get('cost_by_round', [None]*len(ROUNDS)), best_blind_by_round=best,
               control_cost=control.get('final_cost'))
    if known_cost is not None:
        out.update(
            published_over_known=[cost and cost/known_cost for cost in out['published_by_round']],
            best_blind_over_known=[cost and cost/known_cost for cost in best],
            final_over_known={kind: by[kind].get('final_cost_over_known') for kind in search.SEARCHES},
            control_recovered=recovered(control.get('final_cost'), known_cost),
            lowest_blind_search=min(blind, key=lambda row: row['final_cost'])['search'] if blind else None)
    return out


def allowance(cases):
    """The rule fixed in the plan: the published start first, then the best of the three blind starts."""
    for rule, key, starts in (('published start', 'published_by_round', 1),
                              ('best of the three blind starts', 'best_blind_by_round', len(search.BLIND))):
        for index in ROUNDS:
            if all(case['known_settings_cost'] is not None
                   and recovered(case[key][index-1], case['known_settings_cost']) for case in cases):
                return dict(qualifies=True, rule=rule, rounds=index, starts=starts)
    return dict(qualifies=False, rule=None, rounds=None, starts=None)


def counts(cases, key):
    """How many cases have recovered by the end of each round."""
    return [sum(case['known_settings_cost'] is not None
                and recovered(case[key][index-1], case['known_settings_cost']) for case in cases) for index in ROUNDS]


def result(root):
    cases = json.loads((root/search.CASES).read_bytes())
    done, missing, run = sealed(root)
    rows, summaries = [], []
    for case in cases['cases']:
        for origin in known.ORIGINS:
            for value in known.ALLOWANCES_DPH:
                label = checks.label(search.own_fit(origin, value))
                group = [search_row(case, origin, value, kind, done.get(f"{case['segment_id']}-{label}-{kind}"),
                                    case['first_fits'][origin][f'{value:g}']) for kind in search.SEARCHES]
                rows += group
                summaries.append(case_summary(group))
    names = list(NAMES.values())
    have = [row for row in rows if row['has_result']]
    blind = [row for row in have if row['search'] in search.BLIND]
    first = [row for row in have if row['search'] == 'published' and row['rounds_run']]
    control = [case for case in summaries if case['control_cost'] is not None]
    short = [case for case in summaries if case['known_settings_cost'] is None
             or not recovered(case['best_blind_by_round'][-1], case['known_settings_cost'])]

    unrecovered = [row for row in have if not row['recovered']]

    def by_origin(key):
        return {name: counts([case for case in summaries if case['origin'] == name], key) for name in names}

    def by_allowance(key):
        return {f'{value:g}': counts([case for case in summaries if case['allowance_dph'] == value], key)
                for value in known.ALLOWANCES_DPH}

    def fell_last(row):
        last = row['rounds_run']
        return last > 1 and row[f'cost_round_{last}'] < row[f'cost_round_{last-1}']

    value = dict(
        study=search.ID, stretches=len(cases['cases']), cases=len(summaries),
        searches_declared=len(search.tasks(cases)), searches_with_a_result=len(done),
        searches_failed={key: found['error'] for key, found in sorted(done.items()) if found['error'] is not None},
        searches_without_a_result=dict(sorted(missing.items())), recovered_within=RECOVERED_WITHIN,
        rounds_allowed=search.ROUNDS, allowance=allowance(summaries),
        recovered_by_round=dict(published_start=counts(summaries, 'published_by_round'),
                                best_of_three_blind_starts=counts(summaries, 'best_blind_by_round')),
        recovered_by_round_by_origin=dict(published_start=by_origin('published_by_round'),
                                          best_of_three_blind_starts=by_origin('best_blind_by_round')),
        recovered_by_round_by_search={kind: counts([row for row in have if row['search'] == kind], 'cost_by_round')
                                      for kind in search.BLIND},
        searches_not_recovered=[{key: row.get(key) for key in (
            'date', 'origin', 'allowance_dph', 'search', 'final_cost_over_known', 'stopped', 'rounds_run',
            'known_settings_at_limit')} for row in unrecovered],
        globe_searches_not_recovered_in_round_one=[{key: row.get(key) for key in (
            'date', 'allowance_dph', 'search', 'recovered_at_round', 'cost_round_1', 'known_settings_cost')}
            for row in blind if row['origin'] == 'globe' and row['recovered_at_round'] != 1],
        added_after_the_planned_result_was_seen=dict(
            reading='whether a search that met the stopping check had recovered, where the searches that had not '
                    'recovered stopped, and the recovery counts split by allowance',
            searches_that_met_the_stopping_check=sum(row['met_stopping_check'] for row in have),
            of_those_recovered=sum(row['met_stopping_check'] and row['recovered'] for row in have),
            searches_not_recovered=len(unrecovered),
            of_those_stopped_at_the_round_limit=sum(row['stopped'] == 'round limit' for row in unrecovered),
            blind_searches_not_recovered=sum(row['search'] in search.BLIND for row in unrecovered),
            of_those_still_falling_in_the_last_round=sum(
                fell_last(row) for row in unrecovered if row['search'] in search.BLIND),
            recovered_by_round_by_allowance=dict(published_start=by_allowance('published_by_round'),
                                                 best_of_three_blind_starts=by_allowance('best_blind_by_round'))),
        recovered_at_the_end={kind: {name: sum(row['recovered'] for row in have
                                               if row['search'] == kind and row['origin'] == name)
                                     for name in names} for kind in search.SEARCHES},
        control=dict(cases=len(control), recovered=sum(case['control_recovered'] for case in control),
                     cost_over_known={name: sorted(case['final_over_known'][search.CONTROL] for case in control
                                                   if case['origin'] == name) for name in names}),
        stopped={kind: {reason: sum(row['stopped'] == reason for row in have if row['search'] == kind)
                        for reason in sorted({row['stopped'] for row in have})} for kind in search.SEARCHES},
        round_one_of_the_published_start=dict(
            cases=len(first), same_cost_as_the_sealed_first_fit=sum(
                row['round_one_over_first_fit'] == 1. for row in first),
            largest_relative_difference=max((abs(row['round_one_over_first_fit']-1.) for row in first), default=None)),
        expected=dict(
            globe_recovered_in_round_one={kind: sum(row['recovered_at_round'] == 1 for row in blind
                                                    if row['search'] == kind and row['origin'] == 'globe')
                                          for kind in search.BLIND},
            globe_recovered_at_the_end={kind: sum(row['recovered'] for row in blind
                                                  if row['search'] == kind and row['origin'] == 'globe')
                                        for kind in search.BLIND},
            disc_rounds_where_cost_fell=sum(row['rounds_where_cost_fell'] for row in blind
                                            if row['origin'] != 'globe'),
            disc_rounds_where_cost_did_not_fall=sum(row['rounds_where_cost_did_not_fall'] for row in blind
                                                    if row['origin'] != 'globe'),
            disc_cases_recovered_from_the_published_start=sum(
                row['recovered'] for row in have if row['search'] == 'published' and row['origin'] != 'globe'),
            shifted_final_over_published_final=dict(
                where_the_published_start_recovered=sorted(
                    row['final_cost']/case['published_by_round'][-1] for case in summaries
                    for row in blind if row['search'] != 'published' and recovered(
                        case['published_by_round'][-1], case['known_settings_cost'])
                    and (row['segment_id'], row['origin'], row['allowance_dph']) == (
                        case['segment_id'], case['origin'], case['allowance_dph'])),
                where_it_did_not=sorted(
                    row['final_cost']/case['published_by_round'][-1] for case in summaries
                    for row in blind if row['search'] != 'published' and not recovered(
                        case['published_by_round'][-1], case['known_settings_cost'])
                    and case['published_by_round'][-1] is not None
                    and (row['segment_id'], row['origin'], row['allowance_dph']) == (
                        case['segment_id'], case['origin'], case['allowance_dph'])))),
        cases_still_short_after_every_blind_search=[
            {key: case.get(key) for key in ('date', 'origin', 'allowance_dph', 'known_settings_at_limit',
                                            'known_settings_cost', 'final_over_known')} for case in short],
        lowest_blind_search={kind: sum(case.get('lowest_blind_search') == kind for case in summaries)
                             for kind in search.BLIND},
        evaluations=dict(used=sum(row['evaluations'] for row in have), by_search={
            kind: sum(row['evaluations'] for row in have if row['search'] == kind) for kind in search.SEARCHES}),
        case_table=summaries, run=run, evaluations_per_round=checks.EVALUATIONS, refits=0,
        scientific_decision='abstain')
    _write_equal(root/(search.FOLDER+'result.json'), encoded(value))
    columns = ['segment_id', 'date', 'mean_latitude_deg', 'origin', 'allowance_dph', 'search', 'has_result',
               'known_settings_cost', 'known_settings_at_limit', 'rounds_run', 'stopped', 'error', 'evaluations',
               'met_stopping_check', 'final_cost', 'final_cost_over_known', 'recovered', 'recovered_at_round',
               'settings_at_limit', 'first_fit_cost', 'round_one_over_first_fit']
    columns += [f'cost_round_{index}' for index in ROUNDS]+[f'evaluations_round_{index}' for index in ROUNDS]
    _write_equal(root/(search.FOLDER+'searches.csv'), _table(rows, columns))
    return value


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    value = result(Path.cwd().resolve())
    print(json.dumps({key: value[key] for key in (
        'searches_with_a_result', 'searches_failed', 'searches_without_a_result', 'allowance', 'recovered_by_round',
        'recovered_by_round_by_search', 'recovered_at_the_end', 'searches_not_recovered',
        'globe_searches_not_recovered_in_round_one', 'round_one_of_the_published_start',
        'added_after_the_planned_result_was_seen')}, sort_keys=True))


if __name__ == '__main__':
    main()
