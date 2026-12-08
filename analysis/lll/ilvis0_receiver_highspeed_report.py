# SPDX-License-Identifier: AGPL-3.0-or-later
"""Report all sealed files, including empty scans and unsupported positions."""
from collections import Counter
from contextlib import closing
import csv
import json
from pathlib import Path

from . import ilvis0_receiver_highspeed as scan
from .ilvis0_matched_observed_inputs import _write_equal
from .ilvis0_slower_legs_report import _table
from .studies.artifacts import encoded
from .studies.closed import ClosedStudy


def report(root):
    with (root/scan.motion.OTHER).open() as stream:
        recovered = list(csv.DictReader(stream))
    with closing(ClosedStudy(root, 'data/'+scan.ID)) as study:
        if set(study.rows) != set(study.tasks) or len(study.rows) != 83:
            raise ValueError('all 83 original dispositions required')
        files = []
        candidates = []
        for identity, task in study.tasks.items():
            result = study.envelope(identity)['result']
            rows = result.get('candidates', [])
            files.append(dict(identity=identity, date=task['date'], filename=task['filename'],
                              source_sha256=task['source_sha256'], candidates=len(rows),
                              passed=result['passed'], state=result.get('state', study.rows[identity]['status']),
                              reason=result.get('reason', ''), receipt=study.rows[identity]['artifact_sha256']))
            for row in rows:
                overlaps = [r for r in recovered if r['task'] == identity and
                            max(row['start_s'], float(r['start_week_s'])) < min(row['end_s'], float(r['end_week_s']))]
                candidates.append(dict(row, source_task=identity, date=task['date'], filename=task['filename'],
                                       overlaps_earlier_recovered=bool(overlaps)))
        result = dict(manifest=study.completion['manifest_sha256'], summary=study.completion['summary_sha256'],
                      charged=study.summary['charged'], states=dict(Counter(f['state'] for f in files)), files=files,
                      candidates=candidates, fits=0)
    _write_equal(root/(scan.FOLDER+'result.json'), encoded(result))
    columns = ['source_task','date','filename','segment_id','start_s','end_s','duration_s','receiver_distance_m',
               'minimum_receiver_ground_speed_kmh','inside_published_range','overlaps_earlier_recovered',
               *scan.motion.RATES,'minimum_speed_kmh','profile_error']
    _write_equal(root/(scan.FOLDER+'candidates.csv'),
                 _table([{**(r['profile'] or {}), **r} for r in candidates], columns))
    return dict(states=result['states'], files=len(files), passed=sum(f['passed'] for f in files),
                with_candidates=sum(f['candidates']>0 for f in files), candidates=len(candidates),
                dates=len({r['date'] for r in candidates}), minutes=sum(r['duration_s'] for r in candidates)/60,
                inside=sum(r['inside_published_range'] is True for r in candidates),
                unprofiled=sum(r['inside_published_range'] is None for r in candidates),
                overlapping=sum(r['overlaps_earlier_recovered'] for r in candidates),
                new_inside=sum(not r['overlaps_earlier_recovered'] and r['inside_published_range'] is True
                               for r in candidates))


if __name__ == '__main__':
    print(json.dumps(report(Path.cwd()), indent=2))
