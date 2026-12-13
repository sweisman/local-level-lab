# SPDX-License-Identifier: AGPL-3.0-or-later
"""Read the known-path, repeatability and ambiguity decisions from sealed results."""
import json
from pathlib import Path

from . import flight_spatial as spatial
from .flight_review import DOC, keep
from .studies.artifacts import digest, encoded


def summarize(report, control):
    rows = report['results']
    if digest(control) != report['inputs']['ambiguity'] or set(rows) != {t['identity'] for t in spatial.tasks()}:
        raise ValueError('changed control or missing fit')
    ambiguity = spatial.ambiguity(json.loads(control)['results'])
    pairs = {}
    targets = {}
    truth = set()
    for task in spatial.tasks():
        key = task['identity']
        row = rows[key]['data']
        if (any(row[k] != task[k] for k in ('case', 'noisy', 'start_index')) or
                row['passed'] != spatial.qualified(row) or row['passed'] != rows[key]['result']['passed'] or
                row['evaluations'] != 3+len(row['history']) or row['evaluations'] > 203 or
                len(row['names']) != 26+int(spatial.checks.CASES[row['case']]) or
                max(abs(x) for x in row['point']) > 1):
            raise ValueError('inconsistent search record')
        truth.add(row['truth'])
        if targets.setdefault(row['noisy'], row['target']) != row['target']:
            raise ValueError('different targets across processing cases')
        if task['start_index'] == 1:
            pairs[key[:-2]] = spatial.judge(rows[key[:-1]+'0']['data'], row)
    if len(truth) != 1 or truth != {targets[0]} or targets[0] == targets[1]:
        raise ValueError('inconsistent clean path')
    return dict(pairs=pairs, ambiguity=ambiguity, qualified=all(p['passed'] for p in pairs.values()),
                passes=sum(row['data']['passed'] for row in rows.values()),
                native_calls=sum(row['data']['evaluations'] for row in rows.values()))


def figure(report):
    """Plot the first noisy path with fixed removal, in metres at the original epochs."""
    values = [r[2] for r in report['results']['unsubtracted-1-0']['data']['error_m']]
    if len(values) != spatial.SECONDS or not all(-7 <= v <= 0 for v in values):
        raise ValueError('height series outside the displayed range')
    graph = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 424" role="img">',
             '<title>Height error on the generated path with GPS noise</title>',
             '<rect width="850" height="424" fill="#f6f8fc" rx="12"/>',
             '<g font-family="system-ui,sans-serif" font-size="17" fill="#193653">',
             '<text x="36" y="37" font-weight="700" font-size="21">Reconstructed height minus true height (metres)</text>']
    for v in range(8):
        y = 76+38*v
        graph.append(f'<path d="M80 {y}H800" stroke="#c8d4df"/>')
        graph.append(f'<text x="62" y="{y+6}" text-anchor="end">{-v}</text>')
    for t in range(0, 241, 60):
        graph.append(f'<text x="{80+t*3}" y="375" text-anchor="middle">{t}</text>')
    points = ' '.join(f'{80+3*(t+.252):.2f},{76-38*v:.2f}' for t, v in enumerate(values))
    mean_y = 76-38*sum(values)/len(values)
    graph.append(f'<path d="M80 {mean_y:.2f}H800" stroke="#99511c" stroke-dasharray="6 5" stroke-width="2"/>')
    graph.append(f'<text x="94" y="{mean_y-10:.2f}" fill="#824319">Mean {sum(values)/len(values):.2f} m</text>')
    graph.append(f'<polyline fill="none" stroke="#106d68" stroke-width="3" points="{points}"/>')
    graph.append('<text x="440" y="407" text-anchor="middle">Seconds from the start</text></g></svg>')
    return ('\n'.join(graph)+'\n').encode()


if __name__ == '__main__':
    raw = (Path(DOC)/'spatial-results.json').read_bytes()
    results = summarize(json.loads(raw), (Path(DOC)/'solver-results.json').read_bytes())
    keep(Path(DOC)/'spatial-pairs.json', encoded(dict(parent=digest(raw), results=results)))
    keep(Path('docs/img/spatial-height.svg'), figure(json.loads(raw)))
    print(json.dumps(results, indent=2))
