# SPDX-License-Identifier: AGPL-3.0-or-later
import csv
import json
from pathlib import Path

import numpy as np
import pytest

from lll import flight_error_chart as chart, flight_errors_report as report, flight_evidence as evidence

DOC = Path(__file__).resolve().parents[2]/report.DOC


def test_clean_baseline_counts_once():
    base = np.arange(10.)+.5
    series = dict(clean=base)
    for i, name in enumerate(report.study.COMPONENTS):
        series[name] = base+i
    series['all'] = base+6
    assert report.interaction(series)['rms_m'] == 0.
    series['all'] += .123
    error = report.interaction(series)
    assert error['rms_m'] == pytest.approx(.123) and error['centered_m'] < 1e-12


def test_linear_and_actual_tests_are_separate():
    small = dict(cost=1., signed_change=0., residual_step=1e-7)
    large = dict(small, residual_step=2e-6)
    probe = dict(stationarity=1e-8, cost=1., fresh_stationarity=1e-7, passed=False)
    report.check_probe(dict(probe, linear=large, actual=small, reason='linear_correction_not_stable'))
    report.check_probe(dict(probe, linear=small, actual=large, reason='fresh_probe_not_stable'))
    with pytest.raises(ValueError):
        report.check_probe(dict(probe, linear=small, actual=large, reason='fresh_stability_verified', passed=True))
    with pytest.raises(ValueError):
        report.check_probe(dict(probe, linear=dict(small, cost=2.), actual=large, reason='fresh_probe_not_stable'))


def test_full_report_and_evidence():
    saved = report.readback(DOC)
    assert saved == json.loads((DOC/'errors-summary.json').read_bytes())
    data = saved['results']
    assert data['searches'] == 48 and len(data['pairs']) == 24 and len(data['fixed']) == 4
    assert sum(data['stop_reasons'].values()) == 48
    assert not data['ambiguity']['qualified']
    assert data['qualified'] == (data['verified'] and all(r['passed'] for r in data['pairs'].values()))
    receipt = json.loads((DOC/'errors-evidence.json').read_bytes())
    assert evidence.verify(DOC/'errors-evidence.zip', receipt, study='errors') == receipt['files']
    assert (DOC/'errors-pairs.csv').read_bytes() == chart.table(data)
    with (DOC/'errors-pairs.csv').open() as f:
        pairs = list(csv.DictReader(f))
    assert len(pairs) == 24 and all(None not in p for p in pairs)
    figure = chart.figure(json.loads((DOC/'errors-results.json').read_bytes()))
    assert (DOC.parent/'img/gps-error-components.svg').read_bytes() == figure


def test_corrupt_inputs_and_removed_failures_rejected():
    raw = json.loads((DOC/'errors-results.json').read_bytes())
    old = (DOC/'spatial-results.json').read_bytes()
    control = (DOC/'solver-results.json').read_bytes()
    with pytest.raises(ValueError, match='inventory'):
        report.summarize(raw, old+b' ', control)
    row = raw['results']['prior-profiled_removal-0']['data']
    assert not row['original_pass']
    row['original_pass'] = True
    with pytest.raises(ValueError, match='original'):
        report.summarize(raw, old, control)
    row['original_pass'] = False
    raw['results']['gentle-clean-unsubtracted-0']['data']['injected_m'][0][0] = 2.
    with pytest.raises(ValueError, match='unmatched'):
        report.summarize(raw, old, control)
