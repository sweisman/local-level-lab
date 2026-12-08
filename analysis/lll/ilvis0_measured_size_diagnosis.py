# SPDX-License-Identifier: AGPL-3.0-or-later
"""Describe the 54 closed searches, keeping the two starts paired by flight date."""
from contextlib import closing
import json
from pathlib import Path
from statistics import correlation, mean, median

from . import ilvis0_measured_size_report as report
from .ilvis0_matched_observed_inputs import _write_equal
from .studies.artifacts import digest, encoded
from .studies.closed import ClosedStudy


def paired(case, low, high, used):
    starts = (low, high)
    summary = report.stretch_row(*(report.search_row(case, start, fit)
                                   for start, fit in zip(('low', 'high'), starts, strict=True)))
    if not summary['both_searches_have_a_fit']:
        raise ValueError('two completed fits required')
    reference = case['saved']
    names = reference['active_parameters']
    if any(fit['active_parameters'] != names + list(report.NAMES) for fit in starts):
        raise ValueError('parameter order differs from the reference')
    points = [dict(zip(fit['active_parameters'], fit['normalized_parameters'], strict=True)) for fit in starts]
    baseline = dict(zip(names, reference['normalized_parameters'], strict=True))
    gains = [1 - fit['residual_sum_squares']/reference['residual_sum_squares'] for fit in starts]
    # Use the mean absolute movement, so opposite shifts from two starts cannot cancel.
    movement = {name: mean(abs(p[name]-baseline[name]) for p in points) for name in names}
    return dict(date=case['date'], segment_id=case['segment_id'], used_to_make_tracks=used,
                reported=summary['reported'], standard_met_stop=reference['converged'],
                gain=mean(gains), gain_by_start=gains,
                size_by_start=[fit['fitted']['globe_size'] for fit in starts],
                size_midpoint=mean(fit['fitted']['globe_size'] for fit in starts),
                abs_size_shift=mean(abs(fit['fitted']['globe_size']-1) for fit in starts),
                cost_agrees=summary['cost_difference'] <= report.COST_WITHIN,
                differences=summary['differs_in'].split(),
                mean_abs_move_from_standard=movement,
                abs_move_between_starts={name:abs(points[0][name]-points[1][name]) for name in names})


def describe(rows):
    return dict(stretches=len(rows), typical_gain=median(r['gain'] for r in rows),
                largest_gain=max(r['gain'] for r in rows),
                typical_abs_size_shift=median(r['abs_size_shift'] for r in rows),
                rank_correlation=correlation([r['gain'] for r in rows],
                                             [r['abs_size_shift'] for r in rows], method='ranked'))


def diagnose(root):
    with closing(ClosedStudy(root, 'data/'+report.size.ID)) as study:
        cases = study.input('cases')
        controls = (root/report.measured.CASES).read_bytes()
        used = {c['segment_id'] for c in json.loads(controls)['cases']}
        if len(used) != 9 or len(study.rows) != 54 or set(study.tasks) != set(study.rows):
            raise ValueError('expected the closed 54-search study and nine control stretches')
        rows = []
        for case in cases['cases']:
            pair = [study.artifact(t['identity'], 'search.json')
                    for t in report.size.tasks(dict(cases=[case]))]
            rows.append(paired(case, *pair, case['segment_id'] in used))
        if len(rows) != len({r['date'] for r in rows}) or len(rows) != 27:
            raise ValueError('one pair per flight date required')
        inputs = dict(manifest=study.completion['manifest_sha256'], summary=study.completion['summary_sha256'],
                      cases=study.manifest['inputs']['cases']['sha256'], control_cases=digest(controls))
    accepted = [r for r in rows if r['reported']]
    below = max(r['size_midpoint'] for r in accepted if r['size_midpoint'] < 1)
    above = min(r['size_midpoint'] for r in accepted if r['size_midpoint'] > 1)
    close = [r for r in rows if r['cost_agrees']]
    median_steps = lambda group, field: {name: median(r[field][name] for r in group)
                                         for name in rows[0][field]}
    return dict(inputs=inputs, refits=0, all_dates=describe(rows), reported_dates=describe(accepted),
                by_standard_stopping_check={str(flag):describe([r for r in rows if r['standard_met_stop']==flag])
                                            for flag in (True,False)},
                by_control_use={str(flag):{label:dict(count=len(values), median_midpoint=median(values))
                               for label,group in [('all',rows),('reported',accepted)]
                               if (values := [r['size_midpoint'] for r in group if r['used_to_make_tracks']==flag])}
                               for flag in (True,False)},
                gap=dict(edges=[below,above],
                         other_midpoints_inside=sum(below < r['size_midpoint'] < above for r in rows),
                         endpoints_inside=sum(below < v < above for r in rows for v in r['size_by_start'])),
                cost_agreement_stretches=len(close),
                cost_agreement_other_disagreements={key:sum(key in r['differences'] for r in close)
                                                    for key in ('size','turning','rotation')},
                median_move_from_standard=median_steps(rows,'mean_abs_move_from_standard'),
                median_move_between_similar_costs=median_steps(close,'abs_move_between_starts'), rows=rows)


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[2]
    value = diagnose(root)
    _write_equal(root/'docs/ilvis0-measured-size-diagnosis/result.json', encoded(value))
    print(json.dumps({k:v for k,v in value.items() if k not in ('rows','inputs')}, indent=1))
