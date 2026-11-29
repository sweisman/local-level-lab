# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tabulate what one steady stretch can measure, from the sealed sensitivities. Nothing is refitted.

For each of three physical multipliers the report gives the share of its
effect on the track that the nuisance settings can imitate, its uncertainty
with and without the gyro offsets taken as known, and the gyro offset that
stands in for the globe's turning. The analysis is linear and local.
"""
import argparse
from contextlib import closing
import csv
import json
import math
from pathlib import Path

import numpy as np

from . import ilvis0_known_answer as known
from . import ilvis0_parameter_information as information
from .ilvis0_matched_observed_inputs import _write_equal
from .ilvis0_slower_legs_report import _table
from .studies.artifacts import encoded
from .studies.closed import ClosedStudy

COLUMN = dict(rotation='earth_removal', turning='turning', size='size')
# One normalized unit of rotation removal is half of the rotation multiplier.
PER_UNIT = dict(rotation=.5, turning=1., size=1.)
OFFSETS = dict(forward='gyro_bias_x', right='gyro_bias_y', down='gyro_bias_z')
OFFSET_DPH = information.SAVED_FIT['offset_dph']


def offsets_and_start(names):
    """Sensor offsets and the aircraft's starting state; scale errors, antenna and timing stay fixed."""
    return [name for name in names if name.startswith((
        'gyro_bias_', 'accel_bias_', 'attitude_', 'velocity_', 'position_', 'gravity_delta'))]


def determination(value, quantity, *, offsets_known=False, restricted=False, others_free=False):
    """Imitated share and uncertainty of one multiplier. The other two are held at 1 unless others_free."""
    names = value['columns']
    triangle = np.array(value['triangle'])
    norms = dict(zip(names, value['column_norms']))
    free = [name for name in names if name != COLUMN[quantity] and (others_free or name not in COLUMN.values())
            and not (offsets_known and name in OFFSETS.values())]
    if restricted:
        free = offsets_and_start(free)
    target = triangle[:, names.index(COLUMN[quantity])]
    design = triangle[:, [names.index(name) for name in free]]
    weights, _, rank, _ = np.linalg.lstsq(design, target, rcond=1e-13)
    left = target-design@weights
    unexplained = float(left@left)/float(target@target)
    noise = value['reproduced_saved_cost']/(value['residuals']-len(free)-1)
    spread = math.sqrt(noise/unexplained)/norms[COLUMN[quantity]]*PER_UNIT[quantity] if unexplained > 0 else math.inf
    # A unit change of the multiplier is imitated by this change of each free setting, in normalized units.
    exchange = {name: float(weight)*norms[COLUMN[quantity]]/norms[name]/PER_UNIT[quantity]
                for name, weight in zip(free, weights)}
    return dict(imitated_share=1-unexplained, not_imitated_share=unexplained, uncertainty=spread,
                free_settings=len(free), rank=int(rank), exchange=exchange)


def stretch_row(case, value, needed_dph):
    row = dict(segment_id=case['segment_id'], date=case['date'], saved_cost=value['saved_cost'],
               saved_fit_met_stopping_check=value['saved_converged'], receiver_coordinates=value['residuals'],
               speed_over_radius_dph=abs(needed_dph))
    for quantity in COLUMN:
        free = determination(value, quantity, offsets_known=False)
        fixed = determination(value, quantity, offsets_known=True)
        row.update({quantity+'_imitated_share': free['imitated_share'],
                    quantity+'_not_imitated_share': free['not_imitated_share'],
                    quantity+'_uncertainty': free['uncertainty'],
                    quantity+'_imitated_share_offsets_known': fixed['imitated_share'],
                    quantity+'_uncertainty_offsets_known': fixed['uncertainty']})
        if quantity != 'size':
            # Not unique when every setting is free, so the exchange rate uses offsets and starting state only.
            narrow = determination(value, quantity, restricted=True)
            row[quantity+'_not_imitated_share_by_offsets_and_start'] = narrow['not_imitated_share']
            for axis, name in OFFSETS.items():
                row[f'{quantity}_exchange_{axis}_dph'] = narrow['exchange'][name]*OFFSET_DPH
        if quantity in value['second_difference_share']:
            row[quantity+'_second_difference_share'] = value['second_difference_share'][quantity]
    return row


def spread(values):
    values = sorted(values)
    return dict(smallest=values[0], median=values[len(values)//2], largest=values[-1])


def result(root):
    cases = json.loads((root/information.CASES).read_bytes())
    with (root/known.TABLE).open(newline='') as stream:
        needed = {row['segment_id']: float(row['disc_field_predicted_right_dph'])
                  for row in csv.DictReader(stream) if row['fitted'] == 'True'}
    rows, missing = [], {}
    with closing(ClosedStudy(root, 'data/'+information.ID)) as study:
        if study.manifest['scope'] != information.SCOPE:
            raise ValueError('the parameter-information study is required')
        run = dict(state=study.completion['state'], manifest_sha256=study.completion['manifest_sha256'],
                   summary_sha256=study.completion['summary_sha256'],
                   charged_native_calls=study.summary['charged']['native_calls'],
                   native_call_limit=sum(task['limits']['native_calls'] for task in study.manifest['tasks']))
        for case in cases['cases']:
            key = case['segment_id']
            status = study.rows[key]
            if status['status'] == 'complete' and status['passed']:
                rows.append(stretch_row(case, study.artifact(key, 'sensitivities.json'), needed[key]))
            else:
                missing[key] = study.envelope(key)['result'].get('error_type') or status['status']
    summary = {}
    for quantity in COLUMN:
        summary[quantity] = {name: spread([row[f'{quantity}_{name}'] for row in rows]) for name in (
            'imitated_share', 'not_imitated_share', 'uncertainty', 'imitated_share_offsets_known',
            'uncertainty_offsets_known')}
    ratio = [row['turning_exchange_right_dph']/row['speed_over_radius_dph'] for row in rows]
    summary['turning']['exchange_right_dph'] = spread([row['turning_exchange_right_dph'] for row in rows])
    summary['turning']['exchange_right_over_speed_over_radius'] = spread(ratio)
    summary['turning']['exchange_forward_dph'] = spread([row['turning_exchange_forward_dph'] for row in rows])
    for quantity in ('rotation', 'turning'):
        summary[quantity]['not_imitated_share_by_offsets_and_start'] = spread(
            [row[quantity+'_not_imitated_share_by_offsets_and_start'] for row in rows])
    value = dict(study=information.ID, stretches=len(cases['cases']), stretches_with_a_result=len(rows),
                 stretches_without_a_result=missing, summary=summary, steps=information.STEPS,
                 largest_second_difference_share={name: max(row[name+'_second_difference_share'] for row in rows)
                                                  for name in information.STEPS},
                 saved_fits_that_met_the_stopping_check=sum(row['saved_fit_met_stopping_check'] for row in rows),
                 run=run, fits=0, scientific_decision='abstain')
    _write_equal(root/(information.FOLDER+'result.json'), encoded(value))
    columns = list(rows[0]) if rows else []
    _write_equal(root/(information.FOLDER+'stretches.csv'), _table(rows, columns))
    return value


def joint(root):
    """Uncertainty of each multiplier with all three free together. Added after the planned result was seen."""
    cases = json.loads((root/information.CASES).read_bytes())
    rows = []
    with closing(ClosedStudy(root, 'data/'+information.ID)) as study:
        if study.manifest['scope'] != information.SCOPE:
            raise ValueError('the parameter-information study is required')
        for case in cases['cases']:
            key = case['segment_id']
            if study.rows[key]['status'] != 'complete' or not study.rows[key]['passed']:
                continue
            value = study.artifact(key, 'sensitivities.json')
            row = dict(segment_id=key, date=case['date'])
            for quantity in COLUMN:
                for label, known_offsets in (('', False), ('_offsets_known', True)):
                    row[f'{quantity}_uncertainty{label}'] = determination(
                        value, quantity, offsets_known=known_offsets, others_free=True)['uncertainty']
            rows.append(row)
    summary = {name: spread([row[name] for row in rows]) for name in rows[0] if name.endswith(('y', 'known'))
               and name not in ('segment_id', 'date')}
    value = dict(study=information.ID, added_after_the_planned_result_was_seen=True, stretches=len(rows),
                 summary=summary, rows=rows, fits=0, scientific_decision='abstain')
    _write_equal(root/(information.FOLDER+'joint-uncertainty.json'), encoded(value))
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--joint', action='store_true', help='also tabulate all three multipliers free together')
    args = parser.parse_args()
    value = result(Path.cwd().resolve())
    shown = {key: value[key] for key in (
        'stretches_with_a_result', 'stretches_without_a_result', 'summary', 'largest_second_difference_share',
        'saved_fits_that_met_the_stopping_check')}
    if args.joint:
        shown = joint(Path.cwd().resolve())['summary']
    print(json.dumps(shown, sort_keys=True, indent=1))


if __name__ == '__main__':
    main()
