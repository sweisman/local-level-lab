# SPDX-License-Identifier: AGPL-3.0-or-later
"""Publish paired GPS and height errors directly from the checked endpoints."""
import csv
import io
import json
import math
from pathlib import Path

from .flight_review import DOC, keep
from .flight_errors_report import readback, study


def table(results):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(['motion', 'noise', 'processing', 'repeated', 'accurate', 'passed',
                     'injected_height_rms_m', 'height_rms_start_1_m', 'height_rms_start_2_m',
                     'centered_height_rms_start_1_m', 'centered_height_rms_start_2_m',
                     'north_gap_m', 'east_gap_m', 'height_gap_m', 'stop_1', 'stop_2'])
    for flight in study.FLIGHTS:
        for kind in study.TARGETS:
            for case in study.CASES:
                p = results['pairs'][f'{flight}-{kind}-{case}']
                writer.writerow([flight, kind, case, p['repeated'], p['accurate'], p['passed'],
                                 p['injected']['rms_m'], *(x[2] for x in p['rms_m']),
                                 *(x[2] for x in p['centered_rms_m']), *p['gap_m'], *p['stop_reasons']])
    return out.getvalue().encode()


def figure(report):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 810" role="img">',
             '<title>Height error across four minutes on the two generated flights</title>',
             '<rect width="900" height="810" rx="12" fill="#f6f8fc"/>',
             '<g font-family="system-ui,sans-serif" fill="#193653" font-size="16">',
             '<text x="30" y="36" font-weight="700" font-size="22">Height errors in metres</text>',
             '<path d="M330 29h44" stroke="#ad6429" stroke-width="3"/>',
             '<text x="384" y="35">GPS input</text>',
             '<path d="M535 29h44" stroke="#075f61" stroke-width="3" stroke-dasharray="7 4"/>',
             '<text x="589" y="35">Fitted path</text>']
    names = dict(independent='Independent', offset='Offset', drift='Drift',
                 correlated='60-second', all='Combined')
    for x, name in [(350,'Gentler motion'), (706,'Stronger turns')]:
        parts.append(f'<text x="{x}" y="79" text-anchor="middle" font-weight="700">{name}</text>')
    for i, (kind, label) in enumerate(names.items()):
        y = 153+131*i
        parts.append(f'<text x="20" y="{y+5}" font-weight="600">{label}</text>')
        series = []
        for flight in study.FLIGHTS:
            item = report['results'][f'{flight}-{kind}-unsubtracted-0']['data']
            series.append([[r[2] for r in item[key]] for key in ('injected_m', 'error_m')])
        limit = max(1, math.ceil(max(abs(v) for pair in series for path in pair for v in path)))
        for n, lines in enumerate(series):
            x = 191+356*n
            parts.append(f'<rect x="{x}" y="{y-57}" width="318" height="114" fill="#fff"/>')
            parts.append(f'<path d="M{x} {y}h318" stroke="#8298aa"/>')
            if n == 0:
                for v in (-1,0,1):
                    parts.append(f'<text x="{x-10}" y="{y-52*v+5}" text-anchor="end">{v*limit}</text>')
            for line, style in zip(lines, ['stroke="#ad6429" stroke-width="1.6"',
                                           'stroke="#075f61" stroke-width="2.6" stroke-dasharray="7 4"']):
                if len(line) != study.spatial.SECONDS:
                    raise ValueError('missing epochs')
                coords = ' '.join(f'{x+318*(t+.252)/240:.2f},{y-52*v/limit:.2f}' for t,v in enumerate(line))
                parts.append(f'<polyline points="{coords}" fill="none" {style}/>')
    for x in (191,547):
        for t in (0, 60, 120, 180, 240):
            parts.append(f'<text x="{x+318*t/240}" y="760" text-anchor="middle">{t}</text>')
    parts.append('<text x="528" y="791" text-anchor="middle">Seconds from the start</text></g></svg>')
    return ('\n'.join(parts)+'\n').encode()


if __name__ == '__main__':
    folder = Path(DOC)
    checked = readback(folder)
    if checked != json.loads((folder/'errors-summary.json').read_bytes()):
        raise ValueError('unverified summary')
    keep(folder/'errors-pairs.csv', table(checked['results']))
    keep(Path('docs/img/gps-error-components.svg'), figure(json.loads((folder/'errors-results.json').read_bytes())))
