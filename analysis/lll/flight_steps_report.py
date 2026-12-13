# SPDX-License-Identifier: AGPL-3.0-or-later
"""Recount the fixed integration and order checks from sealed date records."""
import json
import math
from pathlib import Path
from statistics import median
import sys

from .flight_review import DOC, keep
from .studies.artifacts import atomic, digest, encoded


def summarize(rows):
    if len(rows) != 27 or not all(r['result']['passed'] for r in rows.values()):
        raise ValueError('incomplete step calculation')
    dates = {}
    for row in rows.values():
        data = row['data']
        starts = data['starts']
        if set(starts) != {'low', 'high'} or data['date'] in dates:
            raise ValueError('repeated date or incomplete pair')
        dates[data['date']] = pair = [starts[k] for k in ('low', 'high')]
        for record in pair:
            order = record['order']
            for first, last in [('globe', 'other'), ('other', 'globe')]:
                if not math.isclose(order[first+'_first']+order[last+'_last'], order['total'],
                                    abs_tol=1e-8, rel_tol=1e-8):
                    raise ValueError('different endpoint totals')
            if (len(record['costs']) != 9 or len(record['departures']) != 8 or
                    record['departures'][-1] != record['matches']['linear']):
                raise ValueError('changed integration grid')
    all_rows = [r for pair in dates.values() for r in pair]
    def both(check):
        return sum(all(check(r) for r in pair) for pair in dates.values())
    def count(check):
        return sum(check(r) for r in all_rows)
    def stats(values):
        return dict(min=min(values), median=median(values), max=max(values))
    matches = {}
    for k in ('linear', '2', '4', '8'):
        def passes(row):
            m = row['matches'][k]
            ok = row['order']['total'] > 0 and m['gain_error'] <= .1 and m['mismatch'] <= .1
            if ok != m['qualifies']:
                raise ValueError('changed match decision')
            return ok
        matches[k] = dict(dates=both(passes), paths=count(passes),
            trace=stats([r['matches'][k]['mismatch'] for r in all_rows]),
            gain=stats([r['matches'][k]['gain_error'] for r in all_rows]))
    def first(r):
        return next((i for i, m in enumerate(r['departures'], 1) if m['mismatch'] > .1), None)
    def reversal(r):
        o = r['order']
        return o['globe_first']*o['globe_last'] < 0
    return dict(matches=matches, qualified=matches['8']['dates'] >= 24,
        nonpositive=count(lambda r: r['order']['total'] <= 0),
        first_miss={str(i):count(lambda r: first(r) == i) for i in [*range(1,9), None]},
        both_miss_first=both(lambda r: first(r) == 1),
        first_error=stats([r['departures'][0]['mismatch'] for r in all_rows]),
        reversals=count(reversal), reversed_dates=both(reversal),
        order={k:stats([r['order'][k] for r in all_rows]) for k in all_rows[0]['order']},
        step_cost_ratios=[stats([r['costs'][i]/r['costs'][0] for r in all_rows]) for i in range(9)])


def figure(results):
    """A fixed scale makes the cost at the two endpoints visible together."""
    values = [v['median'] for v in results['step_cost_ratios']]
    def y(v):
        return 352-5.6*v
    points = [(90+i*85, y(v)) for i, v in enumerate(values)]
    graph = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 432" role="img">',
             '<title>Median total cost across 54 paths</title>',
             '<rect width="850" height="432" fill="#f6f8fc" rx="12"/>',
             '<g font-family="system-ui,sans-serif" font-size="17" fill="#193653">',
             '<text x="36" y="38" font-weight="700" font-size="21">Total cost relative to the standard fit</text>']
    for v in range(0, 51, 10):
        graph.append(f'<path d="M85 {y(v)}H792" stroke="#c8d4df"/>')
        graph.append(f'<text x="68" y="{y(v)+6}" text-anchor="end">{v}×</text>')
    coords = ' '.join(f'{a},{b:.2f}' for a,b in points)
    graph.append(f'<polyline fill="none" stroke="#106d68" stroke-width="3" points="{coords}"/>')
    for i, (x, top) in enumerate(points):
        label = f'{values[i]:.1f}' if 0 < i < 8 else f'{values[i]:.2f}'
        label_x = x+(-18 if 1 <= i <= 3 else 18 if 5 <= i <= 7 else 0)
        graph.append(f'<circle cx="{x}" cy="{top:.2f}" r="6" fill="#106d68"/>')
        graph.append(f'<text x="{label_x}" y="{top-16:.2f}" text-anchor="middle" font-weight="700">{label}×</text>')
        graph.append(f'<text x="{x}" y="381" text-anchor="middle">{i/8:.1%}</text>')
    graph.append('<text x="430" y="414" text-anchor="middle">Fraction of the change in settings</text></g></svg>')
    return ('\n'.join(graph)+'\n').encode()


if __name__ == '__main__':
    raw = (Path(DOC)/'steps-results.json').read_bytes()
    results = summarize(json.loads(raw)['results'])
    keep(Path(DOC)/'steps-summary.json', encoded(dict(parent=digest(raw), results=results)))
    chart = Path('docs/img/height-steps.svg')
    if sys.argv[1:] == ['--draw']:
        atomic(chart, figure(results))
    else:
        keep(chart, figure(results))
    print(json.dumps(results, indent=2))
