# SPDX-License-Identifier: AGPL-3.0-or-later
"""Which pre-fit properties transfer between dates?"""
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from statistics import mean, median, pstdev
from .flight_review import stage, keep, DOC
from .studies import recoverable
from .studies.artifacts import encoded
from .studies.closed import ClosedStudy

INPUTS = dict(original='current-findings-20261015/stretch-analytics.csv',
              motion='highspeed-alignment-ablation/receiver-motion.csv',
              extra='receiver-highspeed/result.json', fast='stretch-checks/gyro-allowance.csv',
              slow='slower-legs/fits.csv', legs='slower-legs/intervals.csv',
              recovered='recovered-fits/result.json', receiver='receiver-fits/result.json',
              info16='recovered-information/result.json', info11='receiver-information/result.json')
INPUTS={k:'docs/ilvis0-'+v for k,v in INPUTS.items()}
INPUTS['coordinates']=DOC+'receiver-summary.json'
FEATURES=['duration_s','median_speed_kmh','p95_abs_climb_mps','p95_abs_course_rate_deg_s',
          'latitude','sin_course','cos_course','clock_difference_s']


def coordinates(root):
    """Bind the public pair inventory to both sealed phases and use only GPS for geography."""
    out={}
    for group,version in [('recovered','v1'),('receiver','v2')]:
        for phase in ['primary','repeat']:
            with closing(ClosedStudy(root,f'data/ilvis0-{group}-fits-{version}-{phase}')) as parent:
                for r in json.loads((root/INPUTS[group]).read_bytes())['intervals']:
                    key=r['segment_id']
                    for f in r['fits']:
                        task=f"{key}-{f['model']}-{f['case']}-1dph"
                        if parent.rows[task]['artifact_sha256']!=f[phase+'_receipt']:
                            raise ValueError('unmatched receipt')
                        saved=parent.artifact(task,'fit.json')
                        if any(saved[k]!=v for k,v in f[phase].items()):
                            raise ValueError('different saved endpoint')
                    if phase=='primary':
                        track=parent.artifact(key+'-sphere_rotating-unsubtracted-1dph','track.json')
                        gps=track['gps']
                        a,b=gps[0][0],gps[-1][0]
                        dl=gps[-1][1]-gps[0][1]
                        course=math.atan2(math.sin(dl)*math.cos(b),
                            math.cos(a)*math.sin(b)-math.sin(a)*math.cos(b)*math.cos(dl))
                        out[key]=dict(latitude=math.degrees(mean(p[0] for p in gps)),
                                      sin_course=math.sin(course),cos_course=math.cos(course),
                                      course_deg=math.degrees(course)%360)
    keep(root/INPUTS['coordinates'],encoded(out))


def classify(f):
    a=f['agreement']
    fits=[f[k] for k in ('primary','repeat')]
    cost=[r['residual_sum_squares'] for r in fits]
    diff=abs(cost[0]-cost[1])/max(1,*cost)
    if not math.isclose(diff,a['relative_cost_difference'],abs_tol=1e-15):
        raise ValueError('inconsistent cost')
    if any(not r['converged'] for r in fits):
        result='convergence'
    elif any(not r['endpoint_replay_agrees'] or r['exact_projected_gradient_relative']>1e-4 for r in fits):
        result='gradient_or_replay'
    elif diff>1e-6:
        result='cost'
    elif max(a['track_rms_neu_m'])>.01:
        result='track'
    else:
        result='pass'
    if (result=='pass')!=a['qualified']:
        raise ValueError('published repeat mismatch')
    return result


def predict(rows,features):
    errors=[]
    for r in rows:
        train=[s for s in rows if s['date']!=r['date']]
        if features:
            scales={k:pstdev(s[k] for s in train) or 1 for k in features}
            train=sorted(train,key=lambda s:sum(((s[k]-r[k])/scales[k])**2 for k in features))[:5]
        fraction=mean(s['passes']/8 for s in train)
        all8=mean(s['passes']==8 for s in train)
        errors.append((abs(fraction-r['passes']/8),(all8-(r['passes']==8))**2))
    return dict(fraction_mae=mean(x for x,y in errors),all_eight_mse=mean(y for x,y in errors))


def selection(data):
    motion={r['identity']:r for r in data['motion']}
    originals=[]
    for r in data['original']:
        m=motion[r['segment_id']]
        originals.append(dict(segment_id=r['segment_id'],date=r['start_utc'][:10],
            filename=r['filename'],imu_type=int(r['imu_type']),course_deg=float(r['mean_course_deg']),
            latitude=float(r['mean_latitude_deg']),shared_leg=r['shared_leg_id'],
            clock_difference_s=float(r['cumulative_clock_difference_s']),
            **{k:float(m[k]) for k in FEATURES[:4]}))
    info={**data['info16']['records'],**{r['segment_id']:r for r in data['info11']['records']}}
    candidates={r['segment_id']:r for r in data['extra']['candidates']}
    rows=[]
    counts={}
    by_model=defaultdict(Counter)
    for group,n in [('recovered',16),('receiver',11)]:
        counts[group]=Counter()
        if len(data[group]['intervals'])!=n:
            raise ValueError('missing intervals')
        for r in data[group]['intervals']:
            key=r['segment_id']
            meta=info[key]
            if group=='recovered':
                m=motion[meta['source_task']]
                p=meta['provenance']
                source=m
                overlap=not r['additional_leg']
            else:
                source=candidates[key]
                m=source['profile']
                p=meta['audit']['provenance']
                overlap=False
            if int(source['imu_type'])!=6 or p['segment_id']!=key:
                raise ValueError('wrong recording')
            pairs=[]
            for f in r['fits']:
                label=f['model']+'-'+f['case']+'-1dph'
                columns=meta['profiles'][label]['columns']
                weak=sum(c['remaining_at_1e10']<1 for c in columns.values())
                reason=classify(f)
                counts[group][reason]+=1
                by_model[label][reason]+=1
                pairs.append(dict(label=label,reason=reason,weak=weak,
                    cost_disagrees=f['agreement']['relative_cost_difference']>1e-6,
                    path_disagrees=max(f['agreement']['track_rms_neu_m'])>.01,
                    exhausted=[k for k in ['primary','repeat'] if not f[k]['converged'] and f[k]['evaluations']>=200]))
            if len(set(p['label'] for p in pairs))!=8:
                raise ValueError('incomplete pair grid')
            rows.append(dict(date=r['date'],group=group,segment_id=key,filename=source['filename'],imu_type=6,
                overlaps_original=overlap,pairs=pairs,weak=mean(t['weak'] for t in pairs),
                passes=sum(t['reason']=='pass' for t in pairs),
                clock_difference_s=abs(p['duration_header_s']-p['duration_nominal_s']),
                **data['coordinates'][key], **{k:float(m[k]) for k in FEATURES[:4]}))
    if len(originals)!=53 or len({r['date'] for r in rows})!=27 or [v['pass'] for v in counts.values()]!=[77,34]:
        raise ValueError('different public inventory')
    return dict(originals=originals,extended=rows,counts=counts,by_model=dict(by_model),
                holdout={k:predict(rows,f) for k,f in [('mean',[]),('motion',FEATURES),('information',FEATURES+['weak'])]})


def transfer(data):
    types={r['segment_id']:int(r['imu_type']) for r in data['original']+data['legs']}
    output=[]
    for allowance in [10,30]:
        for model in ['globe','disc','disc_field']:
            rows=[]
            for r in data['fast']+data['slow']:
                if float(r['allowance_dph'])!=allowance:
                    continue
                rows.append(dict(date=r['date'],segment_id=r['segment_id'],imu=types[r['segment_id']],
                    observed=float(r[model+'_offset_right_dph']),
                    predicted=0 if model=='globe' else float(r[model+'_predicted_right_dph']),
                    stopped=r[model+'_met_stopping_check']=='True'))
            if len(rows)!=29 or len(set(r['date'] for r in rows))!=29:
                raise ValueError('expected 29 distinct control dates')
            for r in rows:
                train=[t for t in rows if t['date']!=r['date']]
                same=[t for t in train if t['imu']==r['imu']] or train
                r['common']=median(t['observed'] for t in train)
                r['instrument']=median(t['observed'] for t in same)
                r['geometry']=r['predicted']+median(t['observed']-t['predicted'] for t in train)
            output.append(dict(model=model,allowance=allowance,stops=sum(t['stopped'] for t in rows),rows=rows,
                mae={k:mean(abs(r[k]-r['observed']) for r in rows) for k in ('common','instrument','geometry')}))
    return output


def _evaluate(task, context):
    recoverable.project_root(context.root)
    data={}
    for key,path in INPUTS.items():
        with context.input_path(key).open() as f:
            data[key]=list(csv.DictReader(f)) if path.endswith('.csv') else json.load(f)
    context.charge(bound_calls=1,bound_steps=task['limits']['bound_steps'])
    context.save('diagnosis.json',{'selection':selection,'transfer':transfer}[task['identity']](data))
    return dict(passed=True,scientific_decision='abstain',observed_fit_starts=0)


evaluate=recoverable.guarded(_evaluate)


if __name__=='__main__':
    action=sys.argv[1]
    if action=='bind':
        coordinates(Path.cwd())
    else:
        tasks=[dict(identity=k,input_key='original',limits=dict(native_calls=0,packet_visits=0,bound_calls=1,
                bound_steps=n)) for k,n in [('selection',216),('transfer',174)]]
        print(stage(action,'selection','analysis/lll/flight_selection.py',
              ['test_disagreement','test_holdout','test_transfer_grid'],
              'Saved repeat qualification and cross-date offset diagnostics',INPUTS,tasks))
