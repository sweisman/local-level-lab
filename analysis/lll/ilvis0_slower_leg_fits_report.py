# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tabulate the sealed fits of the two steady intervals below 700 km/h.

Reads hash-checked results of the closed fit study and of any recovery stage.
Nothing is refitted. Offsets and costs are reported next to the published
wider-gyro-offset table so the two can be read together.
"""
import argparse
from contextlib import closing
import csv
import hashlib
import io
import json
import math
from pathlib import Path

from . import ilvis0_slower_leg_fits as fits
from . import ilvis0_stretch_analytics as analytics
from . import ilvis0_stretch_checks as checks
from .ilvis0_matched_observed_inputs import _write_equal
from .ilvis0_slower_legs_report import FITTED, _table, trend
from .ilvis0_stretch_checks_report import AXES, DPH, predicted_offsets
from .studies.artifacts import encoded
from .studies.closed import ClosedStudy

NAMES = {'sphere_rotating': 'globe', 'flat_still': 'disc', checks.DISC_WITH_FIELD: 'disc_field'}
ALLOWANCES = (3., 10., 30.)
INTERVALS = fits.FOLDER+'intervals.csv'


def sealed(root):
    """One sealed result per fit, from the original run and any recovery stage."""
    campaign = root/'data'/(fits.ID+'-recovery')
    prefixes, recovery = ['data/'+fits.ID], None
    if (campaign/'completion.json').is_file():
        recovery = json.loads((campaign/'completion.json').read_bytes())
        prefixes += [f'data/{fits.ID}-recovery/stage-{index:03d}' for index in range(recovery['stages'])]
    done, attempts, runs = {}, {}, []
    for position, prefix in enumerate(prefixes):
        with closing(ClosedStudy(root, prefix)) as study:
            if study.manifest['scope'] != fits.SCOPE:
                raise ValueError('the slower-interval fit study is required')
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


def motion(chosen):
    """Mean GPS course, latitude and motion rates of one interval, as in the published table."""
    fixes = chosen['segment']['receiver_fixes']
    table, _ = analytics.trajectory(fixes)
    course = math.degrees(math.atan2(table['mean_east_velocity_mps'], table['mean_north_velocity_mps'])) % 360
    latitude = math.degrees(sum(fix['latitude_rad'] for fix in fixes)/len(fixes))
    return dict(table, mean_course_deg=course, mean_latitude_deg=latitude)


def interval_rows(chosen, published, done, attempts):
    """Costs and gyro offsets of one interval at each allowance; a missing fit leaves blanks."""
    identity = chosen['segment']['segment_id']
    table = motion(chosen)
    angle = math.radians(90-table['mean_latitude_deg'])
    want = dict(disc=predicted_offsets(table, field=False), disc_field=predicted_offsets(table, field=True))
    rows = []
    for allowance in ALLOWANCES:
        row = dict(segment_id=identity, date=published['date'], filename=chosen['filename'],
                   mean_speed_kmh=float(published['mean_speed_kmh']),
                   mean_latitude_deg=table['mean_latitude_deg'], mean_course_deg=table['mean_course_deg'],
                   disc_east_west_scale=angle/math.sin(angle), allowance_dph=allowance)
        missing = []
        for model, name in NAMES.items():
            key = identity+'-'+checks.label(dict(model=model, case='unsubtracted', offset_dph=allowance))
            fit = done.get(key)
            for axis, value in zip(AXES, want.get(name, ())):
                row[f'{name}_predicted_{axis}_dph'] = value
            if fit is None or fit.get('error') is not None:
                reason = fit['error'] if fit else '; then '.join(
                    entry['outcome'] for entry in attempts.get(key, [])) or 'not run'
                missing.append(f'{name}: {reason}')
                continue
            row[name+'_cost'] = fit['residual_sum_squares']
            row[name+'_met_stopping_check'] = fit['converged']
            for axis, letter in zip(AXES, 'xyz'):
                row[f'{name}_offset_{axis}_dph'] = fit['parameters']['gyro_bias_'+letter]*DPH
        row.update(fitted=not missing, no_result_reason=' | '.join(missing))
        if not missing:
            lower = min(('disc', 'disc_field'), key=lambda name: row[name+'_cost'])
            row.update(lower_disc=lower, ratio_to_globe=row[lower+'_cost']/row['globe_cost'],
                       all_met_stopping_check=all(row[name+'_met_stopping_check'] for name in NAMES.values()))
        rows.append(row)
    return rows


def speed_trends(published, rows):
    """Slope of the fitted pitch-axis offset against the disc's needed offset, without and with the new intervals."""
    earlier = [row for row in csv.DictReader(io.StringIO(published.decode())) if row['fitted'] == 'True']
    value = {}
    for allowance in ALLOWANCES:
        old = [row for row in earlier if float(row['allowance_dph']) == allowance]
        new = [row for row in rows if row['allowance_dph'] == allowance]
        implied = sorted(float(row['disc_field_predicted_right_dph']) for row in old)[len(old)//2]
        entry = dict(published_stretches=len(old), fixed_offset_implied_by_published_dph=implied)
        for name in ('globe', 'disc_field'):
            column = name+'_offset_right_dph'
            x = [float(row['disc_field_predicted_right_dph']) for row in old]
            y = [float(row[column]) for row in old]
            added = [row for row in new if row.get(column) is not None]
            entry[name] = dict(
                published=trend(x, y),
                with_new_intervals=trend(x+[row['disc_field_predicted_right_dph'] for row in added],
                                         y+[row[column] for row in added]) if added else None,
                new_intervals=[dict(date=row['date'], needed_by_disc_dph=row['disc_field_predicted_right_dph'],
                                    fitted_dph=row[column],
                                    globe_if_one_fixed_disc_offset_dph=implied-row['disc_field_predicted_right_dph'])
                               for row in added])
        value[f'{allowance:g}'] = entry
    return value


def result(root):
    selection = json.loads((root/fits.SELECTION).read_bytes())
    with (root/INTERVALS).open(newline='') as stream:
        published = {row['segment_id']: row for row in csv.DictReader(stream)}
    done, attempts, runs, recovery = sealed(root)
    rows = []
    for chosen in selection['selected']:
        rows += interval_rows(chosen, published[chosen['segment']['segment_id']], done, attempts)
    fitted_raw = (root/FITTED).read_bytes()
    failed = {key: fit['error'] for key, fit in sorted(done.items()) if fit.get('error') is not None}
    value = dict(study=fits.ID, intervals=len(selection['selected']), fits_declared=18,
        fits_with_a_result=len(done)-len(failed), fits_failed=failed,
        fits_without_a_result={key: entries for key, entries in sorted(attempts.items()) if key not in done},
        met_stopping_check=sum(bool(fit.get('converged')) for fit in done.values()),
        by_allowance_dph={f'{allowance:g}': [
            {key: row.get(key) for key in ('date', 'ratio_to_globe', 'lower_disc', 'all_met_stopping_check',
                                           'globe_cost', 'disc_cost', 'disc_field_cost',
                                           'globe_offset_right_dph', 'disc_field_offset_right_dph',
                                           'disc_field_predicted_right_dph')}
            for row in rows if row['allowance_dph'] == allowance] for allowance in ALLOWANCES},
        pitch_offset_against_speed=speed_trends(fitted_raw, rows),
        published_table=dict(source=FITTED, sha256=hashlib.sha256(fitted_raw).hexdigest()),
        runs=runs, recovery=recovery, evaluations_per_fit=checks.EVALUATIONS, refits=0,
        scientific_decision='abstain')
    _write_equal(root/(fits.FOLDER+'fit-result.json'), encoded(value))
    columns = ['segment_id', 'date', 'filename', 'fitted', 'no_result_reason', 'mean_speed_kmh',
               'mean_latitude_deg', 'mean_course_deg', 'disc_east_west_scale', 'allowance_dph', 'lower_disc',
               'ratio_to_globe', 'all_met_stopping_check']
    for name in NAMES.values():
        columns += [name+'_cost', name+'_met_stopping_check']
        columns += [f'{name}_offset_{axis}_dph' for axis in AXES]
        if name != 'globe':
            columns += [f'{name}_predicted_{axis}_dph' for axis in AXES]
    _write_equal(root/(fits.FOLDER+'fits.csv'), _table(rows, columns))
    return value


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    value = result(Path.cwd().resolve())
    print(json.dumps({key: value[key] for key in ('fits_with_a_result', 'fits_failed', 'fits_without_a_result',
                                                  'met_stopping_check', 'by_allowance_dph',
                                                  'pitch_offset_against_speed')}, sort_keys=True, indent=1))


if __name__ == '__main__':
    main()
