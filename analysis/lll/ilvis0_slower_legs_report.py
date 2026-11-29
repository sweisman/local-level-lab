# SPDX-License-Identifier: AGPL-3.0-or-later
"""Tabulate the level-flight intervals below 700 km/h from the closed selection scan.

Reads sealed, hash-checked scan results only. No gyro value is read and no fit is run.
"""
import argparse
from collections import Counter
from contextlib import closing
import csv
import datetime
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import median

from . import ilvis0_slower_legs as slower
from .ilvis0_matched_observed_inputs import _write_equal
from .studies.artifacts import encoded
from .studies.closed import ClosedStudy

DPH = math.degrees(1)*3600
EARTH_RADIUS_M = 6371000.
PUBLISHED = 'docs/ilvis0-current-findings-20261015/stretch-analytics.csv'
FITTED = 'docs/ilvis0-stretch-checks/gyro-allowance.csv'
RULES = ('below_ground_speed', 'at_or_above_speed_ceiling', 'excessive_course_rate',
         'excessive_vertical_speed', 'excessive_roll', 'incomplete_alignment',
         'short_after_buffers_or_raw_intersection')
COLUMNS = ['group', 'longest_in_group', 'date', 'start_utc', 'end_utc', 'duration_s',
           'minimum_speed_kmh', 'mean_speed_kmh', 'median_speed_kmh', 'maximum_speed_kmh',
           'speed_over_earth_radius_dph', 'start_latitude_deg', 'end_latitude_deg',
           'start_longitude_deg', 'end_longitude_deg', 'imu_type', 'filename', 'task', 'segment_id']


def _table(rows, columns):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, lineterminator='\n', extrasaction='ignore')
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode()


def _spread(values):
    values = list(values)
    return dict(minimum=min(values), median=median(values), maximum=max(values)) if values else None


def week_start(dates):
    """The Sunday that starts a recording's week, from its dated receiver sentences."""
    days = [datetime.date.fromisoformat(value) for value in dates]
    starts = {day-datetime.timedelta(days=(day.weekday()+1) % 7) for day in days}
    if len(starts) != 1:
        raise ValueError('one recording week required')
    return datetime.datetime.combine(starts.pop(), datetime.time(), datetime.timezone.utc)


def offset_dph(speed_kmh):
    """Ground speed divided by Earth's mean radius, in degrees per hour."""
    return speed_kmh/3.6/EARTH_RADIUS_M*DPH


def trend(x, y):
    """Least-squares slope of y on x, its standard error and the scatter about the line."""
    count = len(x)
    mean_x, mean_y = sum(x)/count, sum(y)/count
    spread = sum((value-mean_x)**2 for value in x)
    slope = sum((a-mean_x)*(b-mean_y) for a, b in zip(x, y))/spread
    scatter = math.sqrt(sum((b-mean_y-slope*(a-mean_x))**2 for a, b in zip(x, y))/(count-2))
    return dict(slope=round(slope, 2), standard_error=round(scatter/math.sqrt(spread), 2),
                scatter_dph=round(scatter, 2))


def fitted_trend(raw):
    """How the published fitted pitch-axis offsets change with the speed-based prediction.

    Descriptive only. It reads the published table of the wider-gyro-offset
    check and treats the fitted stretches as separate points.
    """
    rows = [row for row in csv.DictReader(io.StringIO(raw.decode())) if row['fitted'] == 'True']
    value = {}
    for allowance in sorted({float(row['allowance_dph']) for row in rows}):
        part = [row for row in rows if float(row['allowance_dph']) == allowance]
        predicted = [float(row['disc_field_predicted_right_dph']) for row in part]
        entry = dict(stretches=len(part), predicted_dph=dict(minimum=min(predicted), maximum=max(predicted)))
        for name in ('globe', 'disc_field'):
            fitted = [float(row[name+'_offset_right_dph']) for row in part]
            entry[name] = dict(trend(predicted, fitted), minimum_dph=min(fitted), maximum_dph=max(fitted))
        value[f'{allowance:g}'] = entry
    return value


def number_groups(rows):
    """Give intervals whose UTC times overlap one group number and flag the longest of each."""
    rows.sort(key=lambda row: (row['start'], row['end'], row['segment_id']))
    group, end = 0, None
    for row in rows:
        if end is None or row['start'] >= end:
            group, end = group+1, row['end']
        else:
            end = max(end, row['end'])
        row['group'] = group
    for index in range(1, group+1):
        members = [row for row in rows if row['group'] == index]
        longest = max(members, key=lambda row: (row['duration_s'], row['segment_id']))
        for row in members:
            row['longest_in_group'] = row is longest
    return group


def _interval(segment, task, week):
    start = week+datetime.timedelta(seconds=segment['start_s'])
    end = week+datetime.timedelta(seconds=segment['end_s'])
    first, last = segment['first_receiver_fix'], segment['last_receiver_fix']
    mean = segment['mean_receiver_ground_speed_kmh']
    return dict(start=start, end=end, date=start.date().isoformat(),
                start_utc=start.strftime('%Y-%m-%dT%H:%M:%SZ'), end_utc=end.strftime('%Y-%m-%dT%H:%M:%SZ'),
                duration_s=round(segment['duration_s'], 1),
                minimum_speed_kmh=round(segment['minimum_receiver_ground_speed_kmh'], 1),
                mean_speed_kmh=round(mean, 1),
                median_speed_kmh=round(segment['median_receiver_ground_speed_kmh'], 1),
                maximum_speed_kmh=round(segment['maximum_receiver_ground_speed_kmh'], 1),
                speed_over_earth_radius_dph=round(offset_dph(mean), 2),
                start_latitude_deg=round(math.degrees(first['latitude_rad']), 3),
                end_latitude_deg=round(math.degrees(last['latitude_rad']), 3),
                start_longitude_deg=round(math.degrees(first['longitude_rad']), 3),
                end_longitude_deg=round(math.degrees(last['longitude_rad']), 3),
                imu_type=segment['imu_type'], filename=task['filename'], task=task['identity'],
                segment_id=segment['segment_id'])


def _part(rows):
    return dict(intervals=len(rows), minutes=round(sum(row['duration_s'] for row in rows)/60, 1),
                flight_dates=sorted({row['date'] for row in rows}),
                northern=sum(row['start_latitude_deg'] > 0 for row in rows),
                southern=sum(row['start_latitude_deg'] < 0 for row in rows),
                by_imu_type=dict(sorted(Counter(str(row['imu_type']) for row in rows).items())),
                duration_s=_spread(row['duration_s'] for row in rows),
                mean_speed_kmh=_spread(row['mean_speed_kmh'] for row in rows),
                speed_over_earth_radius_dph=_spread(row['speed_over_earth_radius_dph'] for row in rows))


def result(root):
    csv.field_size_limit(10**9)
    files, rows, rejections = [], [], Counter()
    with closing(ClosedStudy(root, 'data/'+slower.ID)) as study:
        if study.manifest['scope'] != slower.SCOPE:
            raise ValueError('the slower-leg selection study is required')
        contexts = {row['task_id']: row for row in study.input('contexts')['results']}
        for identity, task in sorted(study.tasks.items()):
            entry = dict(task=identity, filename=task['filename'], state='not_scanned', intervals=0, reason='')
            row = study.rows.get(identity)
            if row is not None and row['status'] != 'complete':
                entry.update(state='interrupted', reason=study.envelope(identity)['result'].get('reason', ''))
            elif row is not None:
                saved = study.artifact(identity, 'inventory.json')
                entry.update(state=saved['state'], intervals=len(saved['segments']),
                             reason=saved.get('reason', ''),
                             receiver_speed_samples=saved.get('receiver_speed_samples', 0),
                             navigation_samples=saved.get('frame_counts', {}).get('$GRP:1', 0))
                entry.update({name: saved.get('rejections', {}).get(name, 0) for name in RULES})
                rejections.update(saved.get('rejections', {}))
                if saved['segments']:
                    week = week_start(contexts[identity]['timing']['dates'])
                    rows += [_interval(segment, task, week) for segment in saved['segments']]
            files.append(entry)
        completion = study.completion
    groups = number_groups(rows)
    # Files with at least four minutes of one-second speed samples inside the band,
    # and how many of those the navigation-status flag removed almost entirely.
    in_band = [entry for entry in files if entry.get('receiver_speed_samples', 0)
               - entry.get('below_ground_speed', 0) - entry.get('at_or_above_speed_ceiling', 0) >= 240]
    unflagged = [entry for entry in in_band
                 if 2*entry['incomplete_alignment'] > entry['navigation_samples']]
    published_raw = (root/PUBLISHED).read_bytes()
    published = list(csv.DictReader(io.StringIO(published_raw.decode())))
    speeds = [float(row['median_ground_speed_kmh']) for row in published]
    fitted_raw = (root/FITTED).read_bytes()
    value = dict(study=slower.ID, state=completion['state'], manifest_sha256=completion['manifest_sha256'],
        summary_sha256=completion['summary_sha256'], files=len(files),
        files_by_state=dict(sorted(Counter(entry['state'] for entry in files).items())),
        samples_rejected_by_rule=dict(sorted(rejections.items())), groups=groups,
        files_with_four_minutes_in_speed_band=dict(files=len(in_band),
            navigation_flag_unset_on_most_samples=len(unflagged),
            flag_set=len(in_band)-len(unflagged),
            with_an_interval=sum(entry['intervals'] > 0 for entry in in_band)),
        all_intervals=_part(rows), longest_per_group=_part([row for row in rows if row['longest_in_group']]),
        published_stretches=dict(source=PUBLISHED, sha256=hashlib.sha256(published_raw).hexdigest(),
            stretches=len(published), median_speed_kmh=_spread(round(speed, 1) for speed in speeds),
            speed_over_earth_radius_dph=_spread(round(offset_dph(speed), 2) for speed in speeds)),
        published_fitted_pitch_offsets=dict(source=FITTED, sha256=hashlib.sha256(fitted_raw).hexdigest(),
            by_allowance_dph=fitted_trend(fitted_raw),
            note='slope of the fitted pitch-axis gyro offset against the offset a disc with the field needs; '
                 'descriptive, from fits already published'),
        earth_radius_m=EARTH_RADIUS_M, earth_model_fits=0, gyro_values_read=False,
        scientific_decision='abstain')
    _write_equal(root/(slower.FOLDER+'result.json'), encoded(value))
    _write_equal(root/(slower.FOLDER+'intervals.csv'), _table(rows, COLUMNS))
    _write_equal(root/(slower.FOLDER+'files.csv'), _table(
        files, ['task', 'filename', 'state', 'intervals', 'receiver_speed_samples', 'navigation_samples',
                *RULES, 'reason']))
    return value


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    value = result(Path.cwd().resolve())
    print(json.dumps(dict(files_by_state=value['files_by_state'], groups=value['groups'],
                          intervals=value['all_intervals']['intervals'],
                          minutes=value['all_intervals']['minutes'],
                          in_speed_band=value['files_with_four_minutes_in_speed_band']), sort_keys=True))


if __name__ == '__main__':
    main()
