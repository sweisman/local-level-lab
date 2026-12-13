# SPDX-License-Identifier: AGPL-3.0-or-later
"""Recount all paired nonlinear height controls from sealed numbers only."""
from statistics import median
from pathlib import Path
import json

from .flight_nonlinear import DOC, METHODS, judge, tasks
from .flight_review import keep
from .studies.artifacts import digest, encoded


def summarize(saved):
    rows=saved['results']
    if set(rows)!={t['identity'] for t in tasks()}:
        raise ValueError('incomplete nonlinear control grid')
    result={}
    for method in METHODS:
        pairs={}
        endpoints=[]
        for t in tasks():
            if t['method']!=method or t['start_index']!=0:
                continue
            prefix=t['identity'][:-1]
            a,b=[rows[prefix+str(i)]['data'] for i in (0,1)]
            for row in [a,b]:
                if (len(row['path'])!=400 or row['evaluations']>201
                    or row['passed']!=bool(row['stopped'] and row['relative_gradient']<=1e-4 and
                        row['replayed'] and row['cost']<=row['reference']+max(1e-7,1e-6*row['reference']))):
                    raise ValueError('different stopping check')
            endpoints.extend([a,b])
            pairs[prefix[:-1]]=dict(judge(a,b),max_rms_m=max(a['height_rms'],b['height_rms']))
        result[method]=dict(pairs=pairs,passes=sum(p['passed'] for p in pairs.values()),
            stopped=sum(r['stopped'] for r in endpoints),passed=sum(r['passed'] for r in endpoints),
            median_evaluations=median(r['evaluations'] for r in endpoints))
    result['advantage_in_control']=bool(result['bounded']['passes']==8 and
        result['bounded']['median_evaluations']<result['trust']['median_evaluations'])
    return result


if __name__=='__main__':
    raw=(Path(DOC)/'nonlinear-results.json').read_bytes()
    data=summarize(json.loads(raw))
    keep(Path(DOC)/'nonlinear-pairs.json',encoded(dict(parent=digest(raw),results=data)))
    print({k:data[k]['passes'] for k in METHODS})
