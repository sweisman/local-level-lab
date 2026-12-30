# SPDX-License-Identifier: AGPL-3.0-or-later
"""Validate sealed outputs and counts without launching any studies."""
import csv
import json

import pytest

from lll import flight_rotation_report as report
from lll.studies.artifacts import encoded


def test_rotation_evidence():
    controls = report.read('rotation')
    survey = report.read('rotation-force')
    stats, rows = report.summaries(controls, survey)
    assert encoded(stats) == (report.ROOT/'rotation-summary.json').read_bytes()
    with (report.ROOT/'rotation-stretches.csv').open() as f:
        assert list(csv.DictReader(f)) == [{k:str(v) for k,v in r.items()}
                                           for r in sorted(rows, key=lambda r:r['east'])]
    assert len(rows) == 53 and sum(r['representative'] for r in rows) == 27
    assert stats['windows'] == 401 and stats['packets'] == 5095407
    assert stats['correct'] == {'lateral':22, 'vertical':48, 'together':32}
    assert stats['directions'].get('W',0) == stats['reciprocal_pairs'] == 0
    assert not (stats['lateral'] or stats['vertical'] or stats['free_rate_eligible'])
    assert sum(v['count'] for v in stats['guidance'].values()) == 1440
    assert all(v['final'] < 4.3 for k,v in stats['guidance'].items() if k.startswith('feedback'))
    assert all(r['measured'] > r['conventional'] for r in rows if r['representative'])
    assert stats['median_abs_difference']/stats['medians']['lateral_signal'] == pytest.approx(50,abs=.1)
    for phase, passed in [(controls,24),(survey,53)]:
        assert sum(r['result']['passed'] for r in phase['results'].values()) == passed
        assert phase['inputs']['recovery'] == report.digest(
            (report.ROOT/'rotation-recovery-request.json').read_bytes())
        assert phase['inputs']['recovery_tests'] == report.digest(
            (report.ROOT/'rotation-recovery-tests.xml').read_bytes())
    survey['inputs']['controls'] = 'changed'
    with pytest.raises(ValueError, match='coverage'):
        report.summaries(controls, survey)
