# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tabulate the sealed repeat-until-finished searches and apply the two-part rule fixed in the plan.

Reads hash-checked results of the closed study. Nothing is refitted.
"""
import argparse
from contextlib import closing
import json
from pathlib import Path

from . import ilvis0_known_answer_finish as finish
from . import ilvis0_stretch_checks as checks
from .ilvis0_known_answer_report import NAMES, RECOVERED_WITHIN
from .ilvis0_matched_observed_inputs import _write_equal
from .ilvis0_slower_legs_report import _table
from .studies.artifacts import encoded
from .studies.closed import ClosedStudy

ROUNDS = range(1, finish.CAP+1)
AT_LIMIT = 1-1e-6
MET, LIMIT = 'stopping check met', 'round limit'
EXPECTED_WITHIN = 5
BRIEF = ('date', 'group', 'origin', 'track_made_at_dph', 'allowance_dph', 'has_result', 'stopped', 'rounds_run',
         'final_cost_over_known', 'recovered', 'fell_in_last_round', 'known_settings_at_limit')


def sealed(root):
    """One sealed result per search. A search without one is listed with what happened to it."""
    if (root/'data'/(finish.ID+'-recovery')).exists():
        raise ValueError('this report does not read a recovery stage')
    done, missing = {}, {}
    with closing(ClosedStudy(root, 'data/'+finish.ID)) as study:
        if study.manifest['scope'] != finish.SCOPE:
            raise ValueError('the repeat-until-finished study is required')
        run = dict(study='data/'+finish.ID, state=study.completion['state'],
                   manifest_sha256=study.completion['manifest_sha256'],
                   summary_sha256=study.completion['summary_sha256'], searches=len(study.tasks),
                   charged_native_calls=study.summary['charged']['native_calls'],
                   native_call_limit=sum(task['limits']['native_calls'] for task in study.manifest['tasks']))
        for key, row in study.rows.items():
            if row['status'] == 'complete':
                found = study.artifact(key, 'search.json')
                if found['rounds']:
                    # The quantity the stopping check tests, as the last round saved it.
                    last = study.artifact(key, f"round-{len(found['rounds']):02d}.json")
                    found = dict(found, stopping_measure=last['exact_projected_gradient_relative'],
                                 stopping_tolerance=last['stationarity_tolerance'])
                done[key] = found
            else:
                envelope = study.envelope(key)
                missing[key] = dict(outcome=envelope['result'].get('error_type') or row['status'],
                                    charged_native_calls=envelope['charged']['native_calls'])
    return done, missing, run


def recovered(cost, known_cost):
    return cost is not None and cost <= RECOVERED_WITHIN*known_cost


def repeats(costs, stopped, saved):
    """Whether a search gives the costs its first rounds already have in the sealed repeated search.

    The saved search ran at most five rounds. Where it ended before its round
    limit, this search must have ended at the same round for the same reason.
    """
    before = saved['costs']
    if costs[:len(before)] != before:
        return False
    return saved['stopped'] == LIMIT or (len(costs) == len(before) and stopped == saved['stopped'])


def search_row(case, group, origin, made_at, allowance, found):
    """One row for one search; a search without a sealed result leaves blanks."""
    settings = case if group == finish.EARLIER else case['settings'][f'{made_at:g}']
    point = settings['origins'][origin]['normalized_parameters']
    row = dict(segment_id=case['segment_id'], date=case['date'], mean_latitude_deg=case['mean_latitude_deg'],
               group=group, origin=NAMES[origin], track_made_at_dph=made_at, allowance_dph=allowance,
               known_settings_at_limit=sum(abs(value) >= AT_LIMIT for value in point), has_result=found is not None)
    if found is None:
        return row
    if group == finish.EARLIER and found['made_track_sha256'] != case['made_track_sha256'][origin]:
        raise ValueError('a search was given a different track')
    known_cost, costs = found['known_settings_cost'], [entry['residual_sum_squares'] for entry in found['rounds']]
    final = costs[-1] if costs else None
    row.update(known_settings_cost=known_cost, rounds_run=len(costs), stopped=found['stopped'], error=found['error'],
               evaluations=found['evaluations'], met_stopping_check=found['stopped'] == MET, final_cost=final,
               recovered=recovered(final, known_cost), made_track_sha256=found['made_track_sha256'],
               recovered_at_round=next((index for index, cost in enumerate(costs, 1)
                                        if recovered(cost, known_cost)), None),
               rounds_where_cost_fell=sum(after < before for before, after in zip(costs, costs[1:])),
               rounds_where_cost_did_not_fall=sum(after >= before for before, after in zip(costs, costs[1:])),
               fell_in_last_round=len(costs) > 1 and costs[-1] < costs[-2])
    for index, cost in enumerate(costs, 1):
        row[f'cost_round_{index}'] = cost
        row[f'evaluations_round_{index}'] = found['rounds'][index-1]['evaluations']
    if costs:
        row.update(final_cost_over_known=final/known_cost, first_cost_over_known=costs[0]/known_cost,
                   settings_at_limit=sum(abs(value) >= AT_LIMIT for value in found['normalized_parameters']),
                   stopping_measure=found.get('stopping_measure'), stopping_tolerance=found.get('stopping_tolerance'))
    if group == finish.EARLIER:
        saved = case['saved_rounds'][origin][f'{allowance:g}']
        shared = list(zip(costs, saved['costs']))
        row.update(saved_rounds=len(saved['costs']), saved_stopped=saved['stopped'],
                   saved_final_cost_over_known=saved['costs'][-1]/saved['known_settings_cost'],
                   saved_recovered=recovered(saved['costs'][-1], saved['known_settings_cost']),
                   same_known_cost=known_cost == saved['known_settings_cost'],
                   first_rounds_repeat=repeats(costs, found['stopped'], saved),
                   largest_relative_difference_from_saved=max(
                       (abs(new/old-1.) for new, old in shared), default=None))
    return row


def brief(row):
    return {key: row.get(key) for key in BRIEF}


def rule(rows):
    """The two-part rule fixed in the plan.

    Part 1 reads all cases: every search that met its stopping check must have
    recovered. Part 2 counts, on the new cases only, how many met it.
    """
    met = [row for row in rows if row.get('stopped') == MET]
    failures = [row for row in met if not row['recovered']]
    new = [row for row in rows if row['group'] == finish.NEW]
    other = [row for row in new if row.get('stopped') != MET]
    outcome = 'not adopted' if failures else 'adopted with a label' if other else 'adopted as it stands'
    return dict(outcome=outcome,
                part_one=dict(passes=not failures, searches_that_met_the_stopping_check=len(met),
                              of_those_recovered=len(met)-len(failures), failures=[brief(row) for row in failures]),
                part_two=dict(new_cases=len(new), met_the_stopping_check=len(new)-len(other),
                              ended_another_way=[brief(row) for row in other]))


def endings(rows):
    reasons = sorted({row['stopped'] for row in rows if row['has_result']})
    return {reason: dict(searches=sum(row.get('stopped') == reason for row in rows),
                         recovered=sum(row.get('stopped') == reason and row['recovered'] for row in rows))
            for reason in reasons}


def result(root):
    cases = json.loads((root/finish.CASES).read_bytes())
    done, missing, run = sealed(root)
    by_case = {(group, case['segment_id']): case for group in (finish.EARLIER, finish.NEW)
               for case in cases[group]['cases']}
    rows = [search_row(by_case[task['group'], task['segment_id']], task['group'], task['origin'], task['origin_dph'],
                       task['fit']['offset_dph'], done.get(task['identity'])) for task in finish.tasks(cases)]
    have = [row for row in rows if row['has_result']]
    earlier = [row for row in have if row['group'] == finish.EARLIER]
    for row in have:
        # The two allowances fitted on one new track must have been given the same track.
        same = [other for other in have if (other['segment_id'], other['origin'], other['track_made_at_dph'],
                                            other['group']) == (row['segment_id'], row['origin'],
                                                                row['track_made_at_dph'], row['group'])]
        if len({other['made_track_sha256'] for other in same}) != 1:
            raise ValueError('two searches of one track were given different tracks')
    allowances = sorted({row['allowance_dph'] for row in rows})
    finished = [row for row in have if row['stopped'] == MET]
    stuck = [row for row in have if row['stopped'] == 'no progress']

    def measures(chosen):
        return sorted(row['stopping_measure'] for row in chosen)

    def split(key, values):
        return {str(value): endings([row for row in rows if row[key] == value]) for value in values}

    def within(value):
        chosen = [row for row in rows if row['allowance_dph'] == value]
        return dict(searches=len(chosen), met_the_stopping_check=sum(row.get('stopped') == MET for row in chosen),
                    met_it_within_five_rounds=sum(row.get('stopped') == MET and row['rounds_run'] <= EXPECTED_WITHIN
                                                  for row in chosen),
                    most_rounds=max((row['rounds_run'] for row in chosen if row['has_result']), default=None))

    value = dict(
        study=finish.ID, stretches={group: len(cases[group]['cases']) for group in (finish.EARLIER, finish.NEW)},
        cases=len(rows), searches_declared=len(rows), searches_with_a_result=len(done),
        searches_failed={key: found['error'] for key, found in sorted(done.items()) if found['error'] is not None},
        searches_without_a_result=dict(sorted(missing.items())), recovered_within=RECOVERED_WITHIN,
        rounds_allowed=finish.CAP, rule=rule(rows),
        to_report_at_the_top=dict(
            part_one_failures=[brief(row) for row in have if row['stopped'] == MET and not row['recovered']],
            searches_at_the_round_limit=[brief(row) for row in have if row['stopped'] == LIMIT],
            earlier_cases_whose_first_rounds_do_not_repeat=[brief(row) for row in earlier
                                                            if not row['first_rounds_repeat']]),
        endings=dict(all=endings(rows), by_group=split('group', (finish.EARLIER, finish.NEW)),
                     by_allowance={f'{value:g}': endings([row for row in rows if row['allowance_dph'] == value])
                                   for value in allowances},
                     by_origin=split('origin', NAMES.values()),
                     new_by_allowance={f'{value:g}': endings([row for row in rows if row['group'] == finish.NEW
                                                              and row['allowance_dph'] == value])
                                       for value in allowances}),
        recovered=dict(all=sum(row['recovered'] for row in have),
                       by_group={group: sum(row['recovered'] for row in have if row['group'] == group)
                                 for group in (finish.EARLIER, finish.NEW)}),
        searches_not_recovered=[brief(row) for row in have if not row['recovered']],
        searches_that_did_not_meet_the_stopping_check=[brief(row) for row in rows if row.get('stopped') != MET],
        rounds_run_where_the_stopping_check_was_met={
            f'{value:g}': sorted(row['rounds_run'] for row in have
                                 if row['stopped'] == MET and row['allowance_dph'] == value) for value in allowances},
        expected=dict(
            part_one_passes=not any(row['stopped'] == MET and not row['recovered'] for row in have),
            by_allowance={f'{value:g}': within(value) for value in allowances},
            earlier_cases_not_recovered_in_five_rounds=[
                dict(brief(row), saved_final_cost_over_known=row['saved_final_cost_over_known'])
                for row in earlier if not row['saved_recovered']],
            earlier_rounds=dict(cases=len(earlier), repeat=sum(row['first_rounds_repeat'] for row in earlier),
                                same_known_cost=sum(row['same_known_cost'] for row in earlier),
                                largest_relative_difference=max(
                                    (row['largest_relative_difference_from_saved'] for row in earlier
                                     if row['largest_relative_difference_from_saved'] is not None), default=None))),
        added_after_the_planned_result_was_seen=dict(
            reading='the quantity the stopping check tests in the last round of each search, how the searches '
                    'that ended with no progress compare with the known cost, and the globe searches alone',
            stopping_tolerance=sorted({row['stopping_tolerance'] for row in have}),
            stopping_measure=dict(
                met_without_recovering=measures([row for row in finished if not row['recovered']]),
                met_and_recovered=measures([row for row in finished if row['recovered']]),
                no_progress=measures(stuck),
                round_limit=measures([row for row in have if row['stopped'] == LIMIT])),
            no_progress=dict(searches=len(stuck), recovered=sum(row['recovered'] for row in stuck),
                             final_cost_over_known=sorted(row['final_cost_over_known'] for row in stuck)),
            final_cost_over_known=dict(lowest=min(row['final_cost_over_known'] for row in have),
                                       highest=max(row['final_cost_over_known'] for row in have),
                                       highest_recovered=max(row['final_cost_over_known'] for row in have
                                                             if row['recovered'])),
            globe=dict(searches=sum(row['origin'] == 'globe' for row in have),
                       recovered_in_round_one=sum(row['origin'] == 'globe' and row['recovered_at_round'] == 1
                                                  for row in have),
                       most_rounds=max(row['rounds_run'] for row in have if row['origin'] == 'globe')),
            disc_candidates=dict(
                searches=sum(row['origin'] != 'globe' for row in have),
                recovered_in_round_one=sum(row['origin'] != 'globe' and row['recovered_at_round'] == 1
                                           for row in have),
                recovered_at_the_end=sum(row['origin'] != 'globe' and row['recovered'] for row in have))),
        rounds=dict(run=sum(row['rounds_run'] for row in have),
                    later_rounds_where_cost_fell=sum(row['rounds_where_cost_fell'] for row in have),
                    later_rounds_where_cost_did_not_fall=sum(row['rounds_where_cost_did_not_fall'] for row in have)),
        evaluations=dict(used=sum(row['evaluations'] for row in have),
                         by_group={group: sum(row['evaluations'] for row in have if row['group'] == group)
                                   for group in (finish.EARLIER, finish.NEW)}),
        run=run, evaluations_per_round=checks.EVALUATIONS, refits=0, scientific_decision='abstain')
    _write_equal(root/(finish.FOLDER+'result.json'), encoded(value))
    columns = ['segment_id', 'date', 'mean_latitude_deg', 'group', 'origin', 'track_made_at_dph', 'allowance_dph',
               'has_result', 'known_settings_cost', 'known_settings_at_limit', 'rounds_run', 'stopped', 'error',
               'evaluations', 'met_stopping_check', 'final_cost', 'first_cost_over_known', 'final_cost_over_known',
               'recovered', 'recovered_at_round', 'settings_at_limit', 'fell_in_last_round', 'stopping_measure',
               'stopping_tolerance', 'saved_rounds', 'saved_stopped', 'saved_final_cost_over_known',
               'first_rounds_repeat']
    columns += [f'cost_round_{index}' for index in ROUNDS]+[f'evaluations_round_{index}' for index in ROUNDS]
    _write_equal(root/(finish.FOLDER+'searches.csv'), _table(rows, columns))
    return value


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    value = result(Path.cwd().resolve())
    print(json.dumps(dict(searches_with_a_result=value['searches_with_a_result'], outcome=value['rule']['outcome'],
                          added=value['added_after_the_planned_result_was_seen'], run=value['run']), sort_keys=True))


if __name__ == '__main__':
    main()
