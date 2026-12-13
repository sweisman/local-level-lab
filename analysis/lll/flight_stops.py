# SPDX-License-Identifier: AGPL-3.0-or-later
"""Correct the ancillary exhaustion flag using solver messages in the same sealed sources."""
import json
from collections import Counter
from pathlib import Path
from .flight_review import DOC, keep
from .studies.artifacts import digest,encoded


def readback(root):
    parent=json.loads((root/DOC/'selection-results.json').read_bytes())
    out={}
    for group in ['recovered','receiver']:
        raw=(root/f'docs/ilvis0-{group}-fits/result.json').read_bytes()
        if digest(raw)!=parent['inputs'][group]:
            raise ValueError('different phase report')
        pairs={}
        stops=Counter()
        for row in json.loads(raw)['intervals']:
            for f in row['fits']:
                if f['primary']['converged'] and f['repeat']['converged']:
                    continue
                label='-'.join((row['segment_id'],f['model'],f['case']))
                messages={k:f[k]['message'] for k in ('primary','repeat') if not f[k]['converged']}
                stops.update(messages.values())
                pairs[label]=[k for k,m in messages.items() if 'maximum number of function evaluations' in m]
        if len(pairs)!=parent['results']['selection']['data']['counts'][group]['convergence']:
            raise ValueError('pair inventory changed')
        out[group]=dict(messages=stops,exhausted_pairs=sum(map(bool,pairs.values())),phases=pairs)
    return out


if __name__=='__main__':
    result=readback(Path.cwd())
    keep(Path(DOC)/'stops.json',encoded(result))
    for group,value in result.items():
        print(group,value['exhausted_pairs'],value['messages'])
