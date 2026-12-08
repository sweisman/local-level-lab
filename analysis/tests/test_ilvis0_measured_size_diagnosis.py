# SPDX-License-Identifier: AGPL-3.0-or-later
"""Check the paired diagnosis against the public stretch table, without restoring a search."""
import csv
import json
from pathlib import Path
from statistics import correlation, mean, median

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_all_dates_and_the_published_reporting_rule_stay_intact():
    value = json.loads((ROOT/'docs/ilvis0-measured-size-diagnosis/result.json').read_bytes())
    with (ROOT/'docs/ilvis0-measured-size/stretches.csv').open() as stream:
        published = {row['segment_id']:row for row in csv.DictReader(stream)}
    rows = value['rows']
    assert len(rows) == len(published) == len({row['date'] for row in rows}) == 27
    counts = []
    for row in rows:
        old = published[row['segment_id']]
        radii = [float(old[s+'_size']) for s in ('low','high')]
        gains = [1-float(old[s+'_cost_over_standard']) for s in ('low','high')]
        assert row['reported'] == (old['reported']=='True')
        assert row['size_by_start'] == radii
        assert row['gain_by_start'] == pytest.approx(gains)
        counts.append((mean(gains), mean(abs(r-1) for r in radii)))
    gains, shifts = zip(*counts)
    assert sum(r['reported'] for r in rows) == 14
    assert value['all_dates']['rank_correlation'] == pytest.approx(correlation(gains,shifts,method='ranked'))
    assert value['all_dates']['typical_gain'] == pytest.approx(median(gains))
    assert value['refits'] == 0
