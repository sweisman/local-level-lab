# SPDX-License-Identifier: AGPL-3.0-or-later
"""Group-level summaries of sealed local sensitivities and known-path controls."""
import csv
import json
import sys
from statistics import correlation, mean, median
import numpy as np
from .flight_review import DOC, stage
from .studies import recoverable

INPUTS=dict(paths=DOC+'path-controls-results.json', inventory=DOC+'selection-results.json',
            groups='docs/analysis-provenance/nasa-group-evidence-current.csv',
            real='docs/ilvis0-measured-size-diagnosis/result.json')


def inventory(inputs,groups):
    paths=inputs['paths']['results']
    originals={r['segment_id']:r for r in inputs['inventory']['results']['selection']['data']['originals']}
    real={r['segment_id']:r for r in inputs['real']['rows']}
    if len(groups)!=27 or len(paths)!=27 or set(paths)!=set(real) or len(set(g['group_id'] for g in groups))!=27:
        raise ValueError('incomplete flight inventory')
    rows=[]
    for group in groups:
        key,=set(group['members'].split(';'))&set(paths)
        row=paths[key]
        a=row['data']
        if (not row['result']['passed'] or a['date']!=real[key]['date'] or a['date']!=group['dates']
                or a['provenance']['segment_id']!=key or a['date']!=originals[key]['date']
                or bool(a['distortions'])!=real[key]['used_to_make_tracks']):
            raise ValueError('incorrect date or diagnostic')
        rows.append(dict(a,meta=originals[key],real=real[key],group=group['group_id']))
    if len({r['date'] for r in rows})!=27 or sum(bool(r['distortions']) for r in rows)!=9:
        raise ValueError('different coverage')
    return rows


def discrepancy(rows,reference):
    gains=[]
    for r in rows:
        base=r['endpoints']['standard']
        energy=np.array(base['energy'])
        changes=[]
        for start,expected in zip(['low','high'],r['real']['gain_by_start'],strict=True):
            new=r['endpoints'][start]
            delta=(energy-np.array(new['energy']))/base['cost']
            if not np.allclose([sum(delta[:4]),sum(delta[4:7]),sum(delta[7:])],expected,atol=3e-6,rtol=0):
                raise ValueError('saved gains do not reconcile')
            changes.append(delta)
        gains.append(np.mean(changes,axis=0))
    groups={}
    for name,flag in [('all',None),('reported',True),('unreported',False)]:
        subset=np.array([g for r,g in zip(rows,gains) if flag is None or r['real']['reported']==flag])
        groups[name]=dict(dates=len(subset),mean=subset.mean(axis=0).tolist(),
            median_total=float(np.median(subset[:,:4].sum(axis=1))),
            improving=(subset>0).sum(axis=0).tolist())
    shifts={}
    for key in rows[0]['real']['mean_abs_move_from_standard']:
        moves=[r['real']['mean_abs_move_from_standard'][key] for r in rows]
        shifts[key]=correlation(moves,[r['real']['gain'] for r in rows],method='ranked') if min(moves)!=max(moves) else None
    controls=[r['distortions'] for r in rows if r['distortions']]
    injections={}
    for name in controls[0]:
        block=[c[name] for c in controls]
        size=median(abs(r['size']) for r in block)
        gain=median(r['gain'] for r in block)
        valid=sum(r['admissible'] for r in block)
        injections[name]=dict(size=size,gain=gain,admissible=valid,
            qualifies=valid==len(block) and size>=reference['typical_abs_size_shift'] and gain>=reference['typical_gain'])
    return dict(components=['Q1','Q2','Q3','Q4','north','east','up','slow','fast'],groups=groups,
                gains={r['date']:g.tolist() for r,g in zip(rows,gains)},rank_correlations=shifts,injections=injections)


def recovery(rows):
    output=[]
    for case in rows[0]['modes']:
        for model in rows[0]['modes'][case]['controls']:
            for freedom in ['all','fixed_gyros']:
                group=[r['modes'][case]['controls'][model][freedom] for r in rows]
                analytic=np.sqrt(np.mean(np.square([g['expected_m'] for g in group]),axis=0))
                for noise in ['clean','half','full','independent']:
                    values=[g['draws'][noise] for g in group]
                    output.append(dict(case=case,model=model,freedom=freedom,noise=noise,
                        expected_full_m=analytic.tolist(),
                        pooled_m=np.sqrt(np.mean(np.square([v['error_m'] for v in values]),axis=0)).tolist(),
                        fits_in_bounds=sum(v['admissible'] for v in values),
                        rank_pass=sum(g['rank']==g['columns'] for g in group),
                        within_cm=sum(max(v['error_m'])<=.01 for v in values),
                        repeats=sum(v['max_repeat']<=1e-6 and max(v['repeat_m'])<=.01 for v in values),
                        median_parameter_move=median(v['max_step'] for v in values),
                        median_remaining_cost=median(v['cost']/v['generating_cost'] for v in values) if noise!='clean' else None))
    return output


def best(costs):
    first,second=sorted(costs,key=costs.get)[:2]
    if costs[second]-costs[first]<=1e-6*max(1,costs[second]):
        return 'tie'
    return first


def comparison(rows):
    result={}
    for case in rows[0]['modes']:
        votes={}
        for r in rows:
            for model,costs in r['modes'][case]['costs'].items():
                votes.setdefault(model,{})[r['date']]=best(costs)
        result[case]=votes
    return result


def solve(h,b):
    if not np.allclose(h,h.T) or not np.isfinite(h).all() or not np.isfinite(b).all():
        raise ValueError('invalid information')
    values,v=np.linalg.eigh(h)
    tol=1e-12*max(0,values[-1])
    if values[0]<-max(tol,1e-15):
        raise ValueError('indefinite information')
    ok=values>tol
    inv=(v[:,ok]/values[ok])@v[:,ok].T
    missing=np.linalg.norm(v[:,~ok],axis=1)>1e-6
    se=[None if m else float(np.sqrt(d)) for m,d in zip(missing,np.diag(inv))]
    return dict(rank=int(ok.sum()),se=se,eigenvalues=values.tolist(),
                noiseless=(inv@h).tolist(),noisy_zero=(inv@b).tolist(),
                noisy_units=(inv@(h+b[:,None])).tolist())


def joint(rows,name):
    subsets={'all':rows}
    for r in rows:
        subsets['omit_'+r['date']]=[s for s in rows if s is not r]
    for label,key in [('imu',lambda r:r['meta']['imu_type']),('hemisphere',lambda r:'N' if r['meta']['latitude']>0 else 'S')]:
        for r in rows:
            subsets.setdefault(label+'_'+str(key(r)),[]).append(r)
    result={}
    for case in rows[0]['modes']:
        result[case]={}
        for label,subset in subsets.items():
            infos=[r['modes'][case][name] for r in subset]
            h=np.sum([a['matrix'] for a in infos],axis=0)
            b=np.sum([a['score'] for a in infos],axis=0)
            solved=solve(h,b)
            result[case][label]=dict(solved,count=len(subset),matrix=h.tolist(),score=b.tolist(),
                nuisance_deficient=sum(i['rank']!=i['columns'] for i in infos))
            if name=='field' and label=='all':
                result[case][label]['with_arbitrary_removal']=solve(np.block([[h,-h],[-h,h]]),np.r_[b,-b])
    return result


def _evaluate(task,context):
    recoverable.project_root(context.root)
    inputs={k:json.loads(context.input_path(k).read_bytes()) for k in INPUTS if k!='groups'}
    with context.input_path('groups').open() as f:
        rows=inventory(inputs,list(csv.DictReader(f)))
    context.charge(bound_calls=1,bound_steps=27)
    key=task['identity']
    if key=='radius':
        output=discrepancy(rows,inputs['real']['all_dates'])
    elif key in ('size','field'):
        output=joint(rows,key)
    else:
        output={'recovery':recovery,'comparison':comparison}[key]([r for r in rows if r['distortions']])
    context.save('diagnosis.json',output)
    return dict(passed=True,scientific_decision='abstain',observed_fit_starts=0)


evaluate=recoverable.guarded(_evaluate)


if __name__=='__main__':
    tasks=[dict(identity=k,input_key='paths',limits=dict(native_calls=0,packet_visits=0,bound_calls=1,bound_steps=27))
           for k in ['radius','recovery','size','field','comparison']]
    print(stage(sys.argv[1],'joint','analysis/lll/flight_joint.py',
        ['test_identifiable','test_confounded','test_cost_tie','test_invalid_inventory'],
        'Summarize sealed local experiments, no observed estimates or nonlinear fits',INPUTS,tasks))
