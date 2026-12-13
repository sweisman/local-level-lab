# SPDX-License-Identifier: AGPL-3.0-or-later
"""Render the signed slow-height improvement against total improvement in the fixed 27 groups."""
from argparse import ArgumentParser
from datetime import date
import json
from math import floor,ceil
from pathlib import Path
from .flight_review import DOC,keep


def chart(rows):
    if len(rows)!=27:
        raise ValueError('one row for every date required')
    values=[(date.fromisoformat(d),100*r[0],100*r[1]) for d,r in sorted(rows.items())]
    low=5*floor(min(0,min(min(t,h) for d,t,h in values))/5)
    high=5*ceil(max(5,max(max(t,h) for d,t,h in values))/5)
    def x(v):
        return round(155+510*(v-low)/(high-low),2)
    lines=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 700 905" role="img" aria-labelledby="title desc">',
        '<title id="title">Total reduction in cost and the contribution from slow changes in height</title>',
        '<desc id="desc">Each row shows one NASA flight date. Values are percentages of the original cost. A negative value means an increase.</desc>',
        '<rect width="700" height="905" rx="12" fill="#f6f9fa"/>',
        '<style>text{font:17px system-ui,sans-serif;fill:#203343}.axis{text-anchor:middle}.date{text-anchor:end;font-variant-numeric:tabular-nums}</style>',
        '<circle cx="45" cy="34" r="6" fill="#00685c"/><text x="60" y="40">Slow changes in height</text>',
        '<rect x="366" y="28" width="12" height="12" fill="#a74412"/><text x="390" y="40">Total change in cost</text>']
    for i in range(low,high+1,5 if high-low<=45 else 10):
        lines.append(f'<path d="M{x(i)} 86V865" stroke="#c1ced0"/><text class="axis" x="{x(i)}" y="77">{i}%</text>')
    lines.append(f'<path d="M{x(0)} 86V865" stroke="#334f5b" stroke-width="1.7"/>')
    for i,(d,total,height) in enumerate(values):
        y=100+29*i
        lines.extend([f'<g><title>{d} · total {total:.2f}% · slow height {height:.2f}%</title>',
            f'<text class="date" x="133" y="{y+6}">{d}</text>',
            f'<path d="M{x(height)} {y-3} L{x(total)} {y+3}" stroke="#668791" stroke-width="2"/>',
            f'<rect x="{x(total)-5}" y="{y-2}" width="10" height="10" fill="#a74412"/>',
            f'<circle cx="{x(height)}" cy="{y-3}" r="5.5" fill="#00685c" stroke="white"/></g>'])
    lines.append('<text class="axis" x="350" y="890">Reduction as a percentage of each date’s original cost</text></svg>')
    return ('\n'.join(lines)+'\n').encode()


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    data=json.loads((Path(DOC)/'followup-results.json').read_bytes())
    svg=chart(data['results']['height']['data']['by_date'])
    dest=Path('docs/img/height-by-date.svg')
    if parser.parse_args().write:
        keep(dest,svg)
    if dest.read_bytes()!=svg:
        raise ValueError('height chart differs from results')
    print('Verified all 27 chart rows')
