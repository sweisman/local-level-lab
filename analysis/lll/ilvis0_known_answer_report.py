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


def case_rows(case, real, done, attempts):
    """One row per made track and allowance; a missing fit leaves blanks and no verdict."""
    rows = []
    for origin in known.ORIGINS:
        own = NAMES[origin]
        for allowance in known.ALLOWANCES_DPH:
            row = dict(segment_id=case['segment_id'], date=case['date'],
                       mean_latitude_deg=case['mean_latitude_deg'], origin=own, allowance_dph=allowance)
            for axis, value in zip(AXES, known_offsets(case, origin)):
                row[f'known_offset_{axis}_dph'] = value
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
        cases=[{key: row.get(key) for key in (
            'date', 'origin', 'allowance_dph', 'fitted', 'preferred', 'origin_preferred', 'origin_recovered',
            'origin_cost_over_known', 'known_settings_cost', 'globe_cost', 'disc_cost', 'disc_field_cost',
            'all_met_stopping_check')} for row in rows],
        runs=runs, recovery=recovery, evaluations_per_fit=checks.EVALUATIONS, refits=0,
        scientific_decision='abstain')
    _write_equal(root/(known.FOLDER+'result.json'), encoded(value))
    columns = ['segment_id', 'date', 'mean_latitude_deg', 'origin', 'allowance_dph', 'fitted', 'no_result_reason',
               'preferred', 'origin_preferred', 'origin_recovered', 'origin_cost_over_known',
               'known_settings_cost', 'all_met_stopping_check']
    columns += [f'known_offset_{axis}_dph' for axis in AXES]
    for name in NAMES.values():
        columns += [name+'_cost', name+'_over_origin', name+'_met_stopping_check', 'real_'+name+'_cost']
        columns += [f'{name}_offset_{axis}_dph' for axis in AXES]
    _write_equal(root/(known.FOLDER+'fits.csv'), _table(rows, columns))
    return value


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    value = result(Path.cwd().resolve())
    print(json.dumps({key: value[key] for key in (
        'fits_with_a_result', 'fits_failed', 'fits_without_a_result', 'met_stopping_check', 'all_cases',
        'by_origin', 'expected', 'cases')}, sort_keys=True, indent=1))


if __name__ == '__main__':
    main()
