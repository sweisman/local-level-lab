# SPDX-License-Identifier: AGPL-3.0-or-later
"""Result tables for the stretch checks, written only from sealed results. Nothing is refitted."""
import argparse
from contextlib import closing
import csv
import io
import json
import math
from pathlib import Path
from statistics import median

from . import ilvis0_stretch_checks as checks
from .ilvis0_matched_observed_inputs import _write_equal
from .studies.artifacts import encoded
from .studies.closed import ClosedStudy

GLOBES = ('sphere_rotating', 'sphere_still')
AXES = ('forward', 'right', 'down')
DPH = math.degrees(1)*3600
EARTH_DPH = 7.2921150e-5*DPH
REASONS = dict(interrupted='the original run was interrupted during this stretch',
               FileNotFoundError='the recovery attempt stopped before any model evaluation, '
                                 'because the software looked for the recording in the wrong folder')


def _table(rows, columns):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, lineterminator='\n', extrasaction='ignore')
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode()


def _spread(values):
    return dict(minimum=min(values), median=median(values), maximum=max(values))


def sealed(root, identity):
    """Hash-checked fits of every stretch, from the original run and any recovery stage.

    A stretch counts as fitted only when one closed run sealed it as complete and
    passing. Fit files left behind by an interrupted attempt are not read.
    """
    campaign = root/'data'/(identity+'-recovery')
    prefixes, recovery = ['data/'+identity], None
    if (campaign/'completion.json').is_file():
        recovery = json.loads((campaign/'completion.json').read_bytes())
        prefixes += [f'data/{identity}-recovery/stage-{index:03d}' for index in range(recovery['stages'])]
    fits, attempts, runs = {}, {}, []
    for position, prefix in enumerate(prefixes):
        with closing(ClosedStudy(root, prefix)) as study:
            if position == 0:
                tasks = [dict(task) for task in study.manifest['tasks']]
                csv.field_size_limit(10**9)
                text = study.input('analytics', raw=True).decode()
                published = {row['segment_id']: row for row in csv.DictReader(io.StringIO(text))}
            runs.append(dict(study=prefix, state=study.completion['state'],
                             manifest_sha256=study.completion['manifest_sha256'],
                             summary_sha256=study.completion['summary_sha256'],
                             stretches=len(study.tasks),
                             charged_native_calls=study.summary['charged']['native_calls'],
                             native_call_limit=sum(task['limits']['native_calls']
                                                   for task in study.manifest['tasks'])))
            for key, row in study.rows.items():
                envelope = study.envelope(key)
                result = envelope['result']
                if row['status'] == 'complete' and row['passed']:
                    if key in fits:
                        raise ValueError('a stretch has two sealed results')
                    fits[key] = {checks.label(fit): study.artifact(key, 'fit-'+checks.label(fit)+'.json')
                                 for fit in study.tasks[key]['fits']}
                else:
                    kind = result.get('error_type') or row['status']
                    attempts.setdefault(key, []).append(dict(
                        run='original' if position == 0 else 'recovery', outcome=kind,
                        charged_native_calls=envelope['charged']['native_calls'],
                        reason=REASONS.get(kind, kind)))
    return tasks, published, fits, attempts, runs, recovery


def disc_field(root):
    """The disc with the specified field against the published globe fits, per stretch and case."""
    study = checks.STUDIES['disc-field']
    tasks, published, fits, attempts, runs, recovery = sealed(root, study['id'])
    rows = []
    for task in tasks:
        key, table = task['identity'], published[task['identity']]
        row = dict(segment_id=key, date=task['date'], filename=task['filename'], fitted=key in fits)
        if key in fits:
            for case in checks.CASES:
                fit = fits[key][checks.label(dict(model=checks.DISC_WITH_FIELD, case=case, offset_dph=1.))]
                globe = {model: float(table[f'bias1_{case}__{model}__cost']) for model in GLOBES}
                best = min(globe, key=globe.get)
                flat = float(table[f'bias1_{case}__flat_still__cost'])
                cost = fit['residual_sum_squares']
                row.update({f'{case}_disc_field_cost': cost, f'{case}_met_stopping_check': fit['converged'],
                            f'{case}_evaluations': fit['evaluations'], f'{case}_globe_cost': globe[best],
                            f'{case}_globe_model': best, f'{case}_ratio_to_globe': cost/globe[best],
                            f'{case}_published_disc_cost': flat, f'{case}_ratio_to_published_disc': cost/flat})
            row.update(
                both_met_stopping_check=all(row[f'{case}_met_stopping_check'] for case in checks.CASES),
                globe_lower_in_both=all(row[f'{case}_ratio_to_globe'] > 1 for case in checks.CASES),
                smallest_ratio_to_globe=min(row[f'{case}_ratio_to_globe'] for case in checks.CASES),
                removal_cost_above_no_removal=(row['profiled_removal_disc_field_cost']
                                               > row['unsubtracted_disc_field_cost']*(1+1e-6)))
        else:
            row['no_result_reason'] = '; then '.join(entry['reason'] for entry in attempts[key])
        rows.append(row)
    fitted = [row for row in rows if row['fitted']]
    resolved = [row for row in fitted if row['both_met_stopping_check']]
    closest = min(fitted, key=lambda row: row['smallest_ratio_to_globe'])
    cases = {}
    for case in checks.CASES:
        ratios = [row[f'{case}_ratio_to_globe'] for row in fitted]
        change = [row[f'{case}_ratio_to_published_disc'] for row in fitted]
        cases[case] = dict(fits=len(fitted),
            met_stopping_check=sum(row[f'{case}_met_stopping_check'] for row in fitted),
            globe_cost_lower=sum(value > 1 for value in ratios), ratio_to_globe=_spread(ratios),
            field_lowered_disc_cost=sum(value < 1 for value in change),
            field_raised_disc_cost=sum(value > 1 for value in change),
            ratio_to_published_disc=_spread(change))
    value = dict(study=study['id'], stretches=len(rows), fitted=len(fitted),
        no_result=[dict(segment_id=row['segment_id'], date=row['date'], attempts=attempts[row['segment_id']])
                   for row in rows if not row['fitted']],
        globe_lower_in_both=sum(row['globe_lower_in_both'] for row in fitted),
        both_fits_met_stopping_check=len(resolved),
        globe_lower_in_both_where_both_met=sum(row['globe_lower_in_both'] for row in resolved),
        smallest_ratio_to_globe=dict(value=closest['smallest_ratio_to_globe'], date=closest['date'],
                                     segment_id=closest['segment_id']),
        smallest_ratio_to_globe_where_both_met=min(row['smallest_ratio_to_globe'] for row in resolved),
        removal_cost_above_no_removal=sum(row['removal_cost_above_no_removal'] for row in fitted),
        cases=cases, new_fits=len(fitted)*len(checks.CASES), refits=0, runs=runs, recovery=recovery,
        gyro_offset_limit_dph=1., evaluations_per_fit=checks.EVALUATIONS, scientific_decision='abstain')
    _write_equal(root/(checks.FOLDER+'disc-field-result.json'), encoded(value))
    columns = ['segment_id', 'date', 'filename', 'fitted', 'no_result_reason', 'globe_lower_in_both',
               'both_met_stopping_check', 'smallest_ratio_to_globe', 'removal_cost_above_no_removal']
    for case in checks.CASES:
        columns += [f'{case}_{name}' for name in ('disc_field_cost', 'met_stopping_check', 'evaluations',
            'globe_cost', 'globe_model', 'ratio_to_globe', 'published_disc_cost', 'ratio_to_published_disc')]
    _write_equal(root/(checks.FOLDER+'disc-field.csv'), _table(rows, columns))
    return {key: value[key] for key in value if key not in ('runs', 'recovery', 'no_result')} | dict(
        no_result=[row['segment_id'] for row in rows if not row['fitted']])


def predicted_offsets(table, *, field):
    """Constant gyro offsets, along the aircraft's axes, that would stand in for the globe's turning.

    On the globe the level frame turns at the Earth rate plus the rate from motion
    over the curved surface. A disc candidate that lacks part of that turning can
    absorb it in a gyro offset equal to the missing rate along each aircraft axis.
    Level flight with the nose along the mean GPS course is assumed.
    """
    course = math.radians(float(table['mean_course_deg']))
    latitude = math.radians(float(table['mean_latitude_deg']))
    earth = (0., 0., 0.) if field else (EARTH_DPH*math.cos(latitude)*math.cos(course),
                                        -EARTH_DPH*math.cos(latitude)*math.sin(course),
                                        -EARTH_DPH*math.sin(latitude))

    def motion(name):
        return (float(table[name+'_transport_along_dph']), -float(table[name+'_transport_across_left_dph']),
                float(table[name+'_transport_down_dph']))
    return [e+g-d for e, g, d in zip(earth, motion('sphere'), motion('disc'))]


def _relation(pairs, allowance):
    """How fitted offsets follow predicted ones across stretches; descriptive only."""
    x, y = [a for a, _ in pairs], [b for _, b in pairs]
    mx, my = sum(x)/len(x), sum(y)/len(y)
    sxx, syy = sum((a-mx)**2 for a in x), sum((b-my)**2 for b in y)
    sxy = sum((a-mx)*(b-my) for a, b in pairs)
    out = dict(predicted=_spread(x), fitted=_spread(y),
               median_abs_difference=median(abs(b-a) for a, b in pairs),
               at_limit=sum(abs(b) >= allowance*(1-1e-6) for b in y))
    if sxx > 1e-9 and syy > 1e-9:
        out.update(correlation=sxy/math.sqrt(sxx*syy), slope=sxy/sxx)
    return out


def gyro_allowance(root):
    """Globe and disc costs, and the gyro offsets each asked for, at three wider allowances."""
    study = checks.STUDIES['gyro-allowance']
    tasks, published, fits, attempts, runs, recovery = sealed(root, study['id'])
    names = {'sphere_rotating': 'globe', 'flat_still': 'disc', checks.DISC_WITH_FIELD: 'disc_field'}
    allowances = (3., 10., 30.)
    rows = []
    for task in tasks:
        key, table = task['identity'], published[task['identity']]
        latitude = float(table['mean_latitude_deg'])
        angle = math.radians(90-latitude)
        base = dict(segment_id=key, date=task['date'], filename=task['filename'], fitted=key in fits,
                    mean_latitude_deg=latitude, mean_course_deg=float(table['mean_course_deg']),
                    disc_east_west_scale=angle/math.sin(angle))
        if key not in fits:
            rows.append(dict(base, no_result_reason='; then '.join(e['reason'] for e in attempts[key])))
            continue
        want = dict(disc=predicted_offsets(table, field=False), disc_field=predicted_offsets(table, field=True))
        for allowance in allowances:
            row = dict(base, allowance_dph=allowance)
            for model, name in names.items():
                fit = fits[key][checks.label(dict(model=model, case='unsubtracted', offset_dph=allowance))]
                row[name+'_cost'] = fit['residual_sum_squares']
                row[name+'_met_stopping_check'] = fit['converged']
                for axis, letter in zip(AXES, 'xyz'):
                    row[f'{name}_offset_{axis}_dph'] = fit['parameters']['gyro_bias_'+letter]*DPH
                for axis, value in zip(AXES, want.get(name, ())):
                    row[f'{name}_predicted_{axis}_dph'] = value
            lower = min(('disc', 'disc_field'), key=lambda name: row[name+'_cost'])
            row.update(lower_disc=lower, ratio_to_globe=row[lower+'_cost']/row['globe_cost'],
                       all_met_stopping_check=all(row[name+'_met_stopping_check'] for name in names.values()))
            rows.append(row)
    summary = {}
    for allowance in allowances:
        part = [row for row in rows if row['fitted'] and row['allowance_dph'] == allowance]
        done = [row for row in part if row['all_met_stopping_check']]
        closest = min(part, key=lambda row: row['ratio_to_globe'])
        entry = dict(stretches=len(part), globe_cost_lower=sum(row['ratio_to_globe'] > 1 for row in part),
            ratio_to_globe=_spread([row['ratio_to_globe'] for row in part]),
            closest=dict(date=closest['date'], segment_id=closest['segment_id'], ratio=closest['ratio_to_globe']),
            within_twice_globe=sum(row['ratio_to_globe'] < 2 for row in part),
            met_stopping_check={name: sum(row[name+'_met_stopping_check'] for row in part)
                                for name in names.values()},
            all_met_stopping_check=len(done),
            smallest_ratio_where_all_met=min((row['ratio_to_globe'] for row in done), default=None),
            hemispheres={}, offsets={})
        for label, sign in (('north', 1), ('south', -1)):
            side = [row for row in part if row['mean_latitude_deg']*sign > 0]
            entry['hemispheres'][label] = dict(stretches=len(side),
                globe_cost_lower=sum(row['ratio_to_globe'] > 1 for row in side),
                ratio_to_globe=_spread([row['ratio_to_globe'] for row in side]),
                disc_east_west_scale=_spread([row['disc_east_west_scale'] for row in side]))
        for name in ('disc', 'disc_field'):
            entry['offsets'][name] = {axis: _relation(
                [(row[f'{name}_predicted_{axis}_dph'], row[f'{name}_offset_{axis}_dph']) for row in part],
                allowance) for axis in AXES}
        entry['offsets']['globe'] = {axis: dict(
            largest=max(abs(row[f'globe_offset_{axis}_dph']) for row in part),
            median=median(abs(row[f'globe_offset_{axis}_dph']) for row in part),
            at_limit=sum(abs(row[f'globe_offset_{axis}_dph']) >= allowance*(1-1e-6) for row in part))
            for axis in AXES}
        summary[f'{allowance:g}'] = entry
    fitted = sum(row['fitted'] for row in rows if row.get('allowance_dph') == allowances[0])
    value = dict(study=study['id'], stretches=len(tasks), fitted=fitted,
        no_result=[dict(segment_id=row['segment_id'], date=row['date'], attempts=attempts[row['segment_id']])
                   for row in rows if not row['fitted']],
        allowances_dph=summary, new_fits=fitted*len(names)*len(allowances), refits=0, runs=runs,
        recovery=recovery, evaluations_per_fit=checks.EVALUATIONS,
        offset_prediction='Earth rate plus globe motion rate minus disc motion rate along the aircraft axes, '
                          'from each stretch\'s mean GPS course, latitude and speed; level flight assumed',
        scientific_decision='abstain')
    _write_equal(root/(checks.FOLDER+'gyro-allowance-result.json'), encoded(value))
    columns = ['segment_id', 'date', 'filename', 'fitted', 'no_result_reason', 'mean_latitude_deg',
               'mean_course_deg', 'disc_east_west_scale', 'allowance_dph', 'lower_disc', 'ratio_to_globe',
               'all_met_stopping_check']
    for name in names.values():
        columns += [name+'_cost', name+'_met_stopping_check']
        columns += [f'{name}_offset_{axis}_dph' for axis in AXES]
        if name != 'globe':
            columns += [f'{name}_predicted_{axis}_dph' for axis in AXES]
    _write_equal(root/(checks.FOLDER+'gyro-allowance.csv'), _table(rows, columns))
    return dict(stretches=value['stretches'], fitted=fitted,
                no_result=[row['segment_id'] for row in rows if not row['fitted']],
                allowances_dph={name: {key: entry[key] for key in (
                    'stretches', 'globe_cost_lower', 'closest', 'within_twice_globe', 'all_met_stopping_check')}
                    for name, entry in summary.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = {'disc-field': disc_field, 'gyro-allowance': gyro_allowance}
    parser.add_argument('action', choices=tuple(actions))
    action = actions[parser.parse_args().action]
    print(json.dumps(action(Path.cwd().resolve()), sort_keys=True))


if __name__ == '__main__':
    main()
