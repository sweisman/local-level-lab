# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tabulate the sealed known-answer fits: was the origin preferred, and was it recovered?

Reads hash-checked results of the closed study and of any recovery stage.
Nothing is refitted. The reading rules are those fixed in the plan.
"""
import argparse
from contextlib import closing
import csv
import json
from pathlib import Path
from statistics import median

from . import ilvis0_known_answer as known
from . import ilvis0_stretch_checks as checks
from .ilvis0_matched_observed_inputs import _write_equal
from .ilvis0_slower_legs_report import _table
from .ilvis0_stretch_checks_report import AXES, DPH
from .studies.artifacts import encoded
from .studies.closed import ClosedStudy

NAMES = {'sphere_rotating': 'globe', 'flat_still': 'disc', checks.DISC_WITH_FIELD: 'disc_field'}
RECOVERED_WITHIN = 1.10


def sealed(root):
    """One sealed result per fit, from the original run and any recovery stage."""
    campaign = root/'data'/(known.ID+'-recovery')
    prefixes, recovery = ['data/'+known.ID], None
    if (campaign/'completion.json').is_file():
        recovery = json.loads((campaign/'completion.json').read_bytes())
        prefixes += [f'data/{known.ID}-recovery/stage-{index:03d}' for index in range(recovery['stages'])]
    done, attempts, runs = {}, {}, []
    for position, prefix in enumerate(prefixes):
        with closing(ClosedStudy(root, prefix)) as study:
            if study.manifest['scope'] != known.SCOPE:
                raise ValueError('the known-answer study is required')
            runs.append(dict(study=prefix, state=study.completion['state'],
                             manifest_sha256=study.completion['manifest_sha256'],
                             summary_sha256=study.completion['summary_sha256'], fits=len(study.tasks),
                             charged_native_calls=study.summary['charged']['native_calls'],
                             native_call_limit=sum(task['limits']['native_calls']
                                                   for task in study.manifest['tasks'])))
            for key, row in study.rows.items():
                envelope = study.envelope(key)
                if row['status'] == 'complete':
                    if key in done:
                        raise ValueError('a fit has two sealed results')
                    done[key] = study.artifact(key, 'fit.json')
                else:
                    attempts.setdefault(key, []).append(dict(
                        run='original' if position == 0 else 'recovery',
                        outcome=envelope['result'].get('error_type') or row['status'],
                        charged_native_calls=envelope['charged']['native_calls']))
    return done, attempts, runs, recovery


def known_offsets(case, origin):
    """Gyro offsets of the known settings in degrees/hour, forward, right and down."""
    saved = case['origins'][origin]
    point = dict(zip(saved['active_parameters'], saved['normalized_parameters']))
    return [point['gyro_bias_'+letter]*known.ORIGIN_DPH for letter in 'xyz']


def needed_offsets(table, hidden, origin):
    """Gyro offsets each wrong candidate would need to imitate the origin, in degrees/hour.

    A candidate that lacks part of the origin's steady turning can absorb it in a
    constant offset. The offsets a disc needs to imitate a globe are those of the
    wider-gyro-offset check, read from its table; the needed value is the known
    offset plus the difference between the two candidates' steady rates along the
    aircraft axes.
    """
    stand_in = dict(globe=[0., 0., 0.]) | {
        name: [float(table[f'{name}_predicted_{axis}_dph']) for axis in AXES] for name in ('disc', 'disc_field')}
    return {name: [value-own+other for value, own, other in zip(hidden, stand_in[origin], stand_in[name])]
            for name in NAMES.values() if name != origin}


def case_rows(case, real, done, attempts):
    """One row per made track and allowance; a missing fit leaves blanks and no verdict."""
    rows = []
    for origin in known.ORIGINS:
        own = NAMES[origin]
        for allowance in known.ALLOWANCES_DPH:
            row = dict(segment_id=case['segment_id'], date=case['date'],
                       mean_latitude_deg=case['mean_latitude_deg'], origin=own, allowance_dph=allowance)
            hidden = known_offsets(case, origin)
            point = case['origins'][origin]['normalized_parameters']
            row.update(known_settings=len(point), known_settings_at_limit=sum(abs(value) >= 1-1e-6 for value in point))
            for axis, value in zip(AXES, hidden):
                row[f'known_offset_{axis}_dph'] = value
            for name, values in needed_offsets(real[allowance], hidden, own).items():
                for axis, value in zip(AXES, values):
                    row[f'{name}_needed_{axis}_dph'] = value
            missing, tracks, left = [], set(), []
            for model, name in NAMES.items():
                fit_label = checks.label(dict(model=model, case='unsubtracted', offset_dph=allowance))
                key = f"{case['segment_id']}-from-{origin}-{fit_label}"
                fit = done.get(key)
                row['real_'+name+'_cost'] = float(real[allowance][name+'_cost'])
                if fit is not None:
                    tracks.add(fit['made_track_sha256'])
                    left.append(fit['known_settings_cost'])
                if fit is None or fit.get('error') is not None:
                    reason = fit['error'] if fit else '; then '.join(
                        entry['outcome'] for entry in attempts.get(key, [])) or 'not run'
                    missing.append(f'{name}: {reason}')
                    continue
                row[name+'_cost'] = fit['residual_sum_squares']
                row[name+'_met_stopping_check'] = fit['converged']
                for axis, letter in zip(AXES, 'xyz'):
                    row[f'{name}_offset_{axis}_dph'] = fit['parameters']['gyro_bias_'+letter]*DPH
            if len(tracks) > 1:
                raise ValueError('fits of one made track were given different tracks')
            row.update(fitted=not missing, no_result_reason=' | '.join(missing),
                       known_settings_cost=left[0] if left else None)
            if not missing:
                preferred = min(NAMES.values(), key=lambda name: row[name+'_cost'])
                row.update(preferred=preferred, origin_preferred=preferred == own,
                           origin_cost_over_known=row[own+'_cost']/row['known_settings_cost'],
                           origin_recovered=row[own+'_cost'] <= RECOVERED_WITHIN*row['known_settings_cost'],
                           all_met_stopping_check=all(row[name+'_met_stopping_check'] for name in NAMES.values()))
                for name in NAMES.values():
                    if name != own:
                        row[name+'_over_origin'] = row[name+'_cost']/row[own+'_cost']
            rows.append(row)
    return rows


def tally(rows):
    done = [row for row in rows if row['fitted']]
    return dict(cases=len(rows), with_all_three_fits=len(done),
                origin_preferred=sum(row['origin_preferred'] for row in done),
                origin_recovered=sum(row['origin_recovered'] for row in done),
                all_met_stopping_check=sum(row['all_met_stopping_check'] for row in done))


def pitch_offsets(rows):
    """Fitted against needed pitch-gyro offset for every wrong candidate with a fit, per allowance."""
    out = {}
    for allowance in known.ALLOWANCES_DPH:
        entries = []
        for row in rows:
            if row['allowance_dph'] != allowance:
                continue
            for name in NAMES.values():
                fitted = row.get(f'{name}_offset_right_dph')
                if name == row['origin'] or fitted is None:
                    continue
                needed = row[f'{name}_needed_right_dph']
                entries.append(dict(date=row['date'], origin=row['origin'], candidate=name, needed_dph=needed,
                                    fitted_dph=fitted, needed_is_within_allowance=abs(needed) <= allowance,
                                    fitted_at_limit=abs(fitted) >= allowance*(1-1e-6)))
        inside = [entry for entry in entries if entry['needed_is_within_allowance']]
        out[f'{allowance:g}'] = dict(
            wrong_fits=len(entries), needed_within_allowance=len(inside),
            fitted_at_limit=sum(entry['fitted_at_limit'] for entry in entries),
            fitted_at_limit_when_needed_is_outside=sum(
                entry['fitted_at_limit'] and entry['fitted_dph']*entry['needed_dph'] > 0
                for entry in entries if not entry['needed_is_within_allowance']),
            median_abs_difference_when_needed_is_within=(
                median(abs(entry['fitted_dph']-entry['needed_dph']) for entry in inside) if inside else None),
            entries=entries)
    return out


def result(root):
    cases = json.loads((root/known.CASES).read_bytes())
    with (root/known.TABLE).open(newline='') as stream:
        table = list(csv.DictReader(stream))
    done, attempts, runs, recovery = sealed(root)
    rows = []
    for case in cases['cases']:
        real = {float(row['allowance_dph']): row for row in table if row['segment_id'] == case['segment_id']}
        rows += case_rows(case, real, done, attempts)
    failed = {key: fit['error'] for key, fit in sorted(done.items()) if fit.get('error') is not None}
    north = [row for row in rows if row['mean_latitude_deg'] > 0]
    south = [row for row in rows if row['mean_latitude_deg'] < 0]
    pair = [dict(date=row['date'], origin=row['origin'], globe_cost=row['globe_cost'],
                 disc_field_cost=row['disc_field_cost'],
                 other_over_origin=row[('disc_field' if row['origin'] == 'globe' else 'globe')+'_over_origin'])
            for row in north if row['allowance_dph'] == 10. and row['fitted'] and row['origin'] != 'disc']
    value = dict(study=known.ID, stretches=len(cases['cases']), made_tracks=len(cases['cases'])*len(known.ORIGINS),
        fits_declared=len(known.tasks(cases)), fits_with_a_result=len(done)-len(failed), fits_failed=failed,
        fits_without_a_result={key: entries for key, entries in sorted(attempts.items()) if key not in done},
        met_stopping_check=sum(bool(fit.get('converged')) for fit in done.values()),
        recovered_within=RECOVERED_WITHIN, all_cases=tally(rows),
        by_origin={name: tally([row for row in rows if row['origin'] == name]) for name in NAMES.values()},
        expected=dict(southern=tally(south),
                      northern_at_3dph=tally([row for row in north if row['allowance_dph'] == 3.]),
                      northern_at_10dph_globe_and_disc_with_field=pair),
        own_fit_cost_over_known={name: sorted(row['origin_cost_over_known'] for row in rows
                                              if row['fitted'] and row['origin'] == name)
                                 for name in NAMES.values()},
        own_fits_that_met_the_stopping_check={
            name: sum(bool(row.get(name+'_met_stopping_check')) for row in rows if row['origin'] == name)
            for name in NAMES.values()},
        globe_over_lowest_disc_on_disc_made_tracks=sorted(
            row['globe_cost']/min(row['disc_cost'], row['disc_field_cost'])
            for row in rows if row['fitted'] and row['origin'] != 'globe'),
        lowest_disc_over_globe_on_globe_made_tracks=sorted(
            min(row['disc_cost'], row['disc_field_cost'])/row['globe_cost']
            for row in rows if row['fitted'] and row['origin'] == 'globe'),
        pitch_gyro_offsets=pitch_offsets(rows),
        added_after_the_planned_result_was_seen=dict(
            reading='known settings that sit at a limit, beside the cost of the origin\'s own fit over the known cost',
            tracks=[dict(date=row['date'], origin=row['origin'], known_settings=row['known_settings'],
                         known_settings_at_limit=row['known_settings_at_limit'],
                         own_fit_cost_over_known={f"{other['allowance_dph']:g}": other['origin_cost_over_known']
                                                  for other in rows if other['fitted'] and other['date'] == row['date']
                                                  and other['origin'] == row['origin']})
                    for row in rows if row['allowance_dph'] == known.ALLOWANCES_DPH[0]]),
        offset_prediction='known offset of the origin plus the difference between the two candidates\' steady '
                          'rates along the aircraft axes, from each stretch\'s mean GPS course, latitude and '
                          'speed; level flight assumed',
        cases=[{key: row.get(key) for key in (
            'date', 'origin', 'allowance_dph', 'fitted', 'preferred', 'origin_preferred', 'origin_recovered',
            'origin_cost_over_known', 'known_settings_cost', 'globe_cost', 'disc_cost', 'disc_field_cost',
            'all_met_stopping_check')} for row in rows],
        runs=runs, recovery=recovery, evaluations_per_fit=checks.EVALUATIONS, refits=0,
        scientific_decision='abstain')
    _write_equal(root/(known.FOLDER+'result.json'), encoded(value))
    columns = ['segment_id', 'date', 'mean_latitude_deg', 'origin', 'allowance_dph', 'fitted', 'no_result_reason',
               'preferred', 'origin_preferred', 'origin_recovered', 'origin_cost_over_known',
               'known_settings_cost', 'all_met_stopping_check', 'known_settings', 'known_settings_at_limit']
    columns += [f'known_offset_{axis}_dph' for axis in AXES]
    for name in NAMES.values():
        columns += [name+'_cost', name+'_over_origin', name+'_met_stopping_check', 'real_'+name+'_cost']
        columns += [f'{name}_offset_{axis}_dph' for axis in AXES]
        columns += [f'{name}_needed_{axis}_dph' for axis in AXES]
    _write_equal(root/(known.FOLDER+'fits.csv'), _table(rows, columns))
    return value


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    value = result(Path.cwd().resolve())
    print(json.dumps({key: value[key] for key in (
        'fits_with_a_result', 'fits_failed', 'fits_without_a_result', 'met_stopping_check', 'all_cases',
        'by_origin', 'own_fit_cost_over_known', 'own_fits_that_met_the_stopping_check',
        'globe_over_lowest_disc_on_disc_made_tracks', 'lowest_disc_over_globe_on_globe_made_tracks',
        'added_after_the_planned_result_was_seen')}, sort_keys=True, indent=1))


if __name__ == '__main__':
    main()
