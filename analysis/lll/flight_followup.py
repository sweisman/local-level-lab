# SPDX-License-Identifier: AGPL-3.0-or-later
"""Summaries from sealed flight diagnostics. No optimization."""
from collections import Counter,defaultdict
from statistics import mean,median
from pathlib import Path
import json
import sys
import numpy as np

from .flight_review import DOC,stage
from .flight_solver import LocalControl,METHODS,pair
from .studies import recoverable
from .studies.artifacts import digest

INPUTS={k:DOC+v for k,v in dict(height='height-results.json',solver='solver-results.json',
    source='solver-parent.json',prior='joint-results.json').items()}


def height_summary(rows,old):
    components={}
    labels=defaultdict(list)
    for key,item in rows.items():
        date=item['date']
        gain=old[date]
        starts=list(item['height']['starts'].values())
        if len(starts)!=2 or date in components:
            raise ValueError('expected two starts on each date')
        slow=mean(t['slow_height'] for t in starts)
        total=sum(gain[:4])
        if not np.allclose([total,total],[sum(gain[4:7]),sum(gain[7:])],rtol=1e-6,atol=1e-8):
            raise ValueError('cost partitions differ')
        components[date]=[total,slow,gain[6]-slow,gain[7]-slow,gain[8]-gain[6]+slow]
        for k in starts[0]['comparisons']:
            twins=[s['comparisons'][k] for s in starts]
            labels[k].append(dict(date=date,passed=all(t['qualifies'] for t in twins),
                mismatch=max(t['mismatch'] for t in twins),gain_error=max(t['gain_error'] for t in twins)))
    if len(components)!=27 or set(old)!=set(components) or any(len(v)!=27 for v in labels.values()):
        raise ValueError('require every date and family')
    values=np.array(list(components.values()))
    totals=values.mean(axis=0)
    loo=values.sum(axis=0)-values
    fractions=loo[:,1]/loo[:,0]
    summaries={k:dict(both=sum(v['passed'] for v in arr),median_worst_mismatch=median(v['mismatch'] for v in arr),
                   median_worst_gain_error=median(v['gain_error'] for v in arr)) for k,arr in labels.items()}
    return dict(columns=['total','slow_height','fast_height','slow_horizontal','fast_horizontal'],
        mean=totals.tolist(),by_date=components,positive=(values>0).sum(axis=0).tolist(),
        share=float(totals[1]/totals[0]),omit_one=[float(fractions.min()),float(fractions.max())],
        families=summaries,eligible=[k for k,r in summaries.items() if k!='total' and
                                     r['both']>=24 and summaries['total']['both']>=24])


def endpoints(rows,control):
    for row in rows:
        x=np.array(row['point'])
        r=control.residual_tangent(x,'readback')[0]
        if (not np.isclose(float(r@r),row['cost'],rtol=1e-9,atol=1e-10)
                or not np.allclose(control.rms(x-control.truth),row['rms'],atol=1e-10,rtol=1e-9)
                or bool(max(abs(x))<=1)!=row['feasible']):
            raise ValueError('saved control mismatch')


def solver_summary(height,results):
    designs={key+'-'+label:design for key,row in height.items() for label,design in row['designs'].items()}
    grouped=defaultdict(dict)
    for record in results.values():
        k=record['case_id']
        slot=(record['method'],record['start_index'])
        if slot in grouped[k]:
            raise ValueError('duplicate search')
        grouped[k][slot]=record
    if len(designs)!=72 or set(grouped)!=set(designs)|{'ambiguity'} or len(results)!=364:
        raise ValueError('incomplete solver cohort')
    ambiguous={}
    for method in METHODS:
        a,b=[grouped['ambiguity'][method,i] for i in range(2)]
        endpoints([a,b],LocalControl(None))
        check=pair(LocalControl(None),a,b)
        ambiguous[method]=dict(check,rejected_as_required=bool(a['converged'] and b['converged']
            and check['cost_difference']<=1e-6 and max(check['axis_rms'])>.01 and not check['qualified']))
    cases={}
    for key,design in designs.items():
        control=LocalControl(design)
        batch=grouped[key]
        endpoints(batch.values(),control)
        free=batch['free',0]
        item=dict(free_error=max(free['rms']),free_feasible=free['feasible'])
        for method in METHODS:
            a,b=[batch[method,i] for i in range(2)]
            item[method]=dict(pair(control,a,b),worst=max(*a['rms'],*b['rms']),
                calls=[a['calls'],b['calls']],stopped=sum(t['converged'] for t in (a,b)),
                contacts=sorted(set(a['contacts']+b['contacts'])),cost=max(a['cost'],b['cost']))
        item['between']=pair(control,batch['trust',0],batch['bounded',0])
        cases[key]=item
    summary={}
    for method in METHODS:
        values=[v[method] for v in cases.values()]
        qualified=[v for v in values if v['qualified']]
        summary[method]=dict(pairs_passed=len(qualified),stopped=sum(v['stopped'] for v in values),
            median_calls=median(c for v in values for c in v['calls']),
            within_cm=sum(v['worst']<=.01 for v in values),
            improved=sum(v[method]['worst']<v['free_error'] for v in cases.values()),
            median_worst=median(v['worst'] for v in values),
            median_passing=median(v['worst'] for v in qualified) if qualified else None,
            contacts=Counter(c for v in values for c in v['contacts']),
            touches=sum(bool(v['contacts']) for v in values))
    matched=[v for v in cases.values() if v['trust']['qualified'] and v['bounded']['qualified']]
    worse=sum(v['bounded']['cost']-v['trust']['cost']>1e-6*max(1,v['bounded']['cost'],v['trust']['cost'])
              for v in matched)
    ready=bool(ambiguous['bounded']['rejected_as_required'] and summary['bounded']['pairs_passed']==72
               and not worse and summary['bounded']['median_calls']<summary['trust']['median_calls'])
    return dict(cases=cases,methods=summary,ambiguity=ambiguous,comparable=len(matched),
        comparable_agree=sum(v['between']['qualified'] for v in matched),bounded_worse=worse,
        eligible_for_nonlinear_software_controls=ready,
        free=dict(feasible=sum(v['free_feasible'] for v in cases.values()),
                  median_worst=median(v['free_error'] for v in cases.values()),
                  within_cm=sum(v['free_error']<=.01 for v in cases.values())))


def _evaluate(task,context):
    recoverable.project_root(context.root)
    def inputs(k):
        return json.loads(context.input_path(k).read_bytes())
    def data(k):
        return {i:r['data'] for i,r in inputs(k)['results'].items()}
    if digest(context.input_path('height').read_bytes())!=inputs('source')['sha256']:
        raise ValueError('unmatched original')
    context.charge(bound_calls=1,bound_steps=task['limits']['bound_steps'])
    if task['identity']=='height':
        result=height_summary(data('height'),data('prior')['radius']['gains'])
    else:
        result=solver_summary(data('height'),data('solver'))
    context.save('diagnosis.json',result)
    return dict(passed=True,scientific_decision='abstain',observed_fit_starts=0)


evaluate=recoverable.guarded(_evaluate)


if __name__=='__main__':
    tasks=[dict(identity=k,input_key='height',limits=dict(native_calls=0,packet_visits=0,bound_calls=1,bound_steps=n))
           for k,n in [('height',27),('solver',364)]]
    print(stage(sys.argv[1],'followup','analysis/lll/flight_followup.py',
          ['test_partition','test_endpoints','test_inventory'],'Summarize height and generated solver checks',
          INPUTS,tasks,wall=60))
