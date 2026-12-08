# SPDX-License-Identifier: AGPL-3.0-or-later
"""Local information at the ordinary starting settings on the 16 recovered intervals."""
import argparse
from contextlib import closing
import csv
import json
from pathlib import Path

import numpy as np

from . import ilvis0_highspeed_alignment_ablation as ablation
from . import ilvis0_review_study as review
from . import ilvis0_segments as segments
from . import ilvis0_stretch_checks as checks
from .ilvis0_exploratory import load_kernel
from .ilvis0_shape import load_tangent
from .ilvis0_matched_observed_inputs import _write_equal
from .studies import recoverable
from .studies.artifacts import encoded,safe_path
from .studies.closed import ClosedStudy

ID='ilvis0-recovered-information-v1'
FOLDER='docs/ilvis0-recovered-information/'
ADAPTER='analysis/lll/ilvis0_recovered_information.py'
TEST='analysis/tests/test_ilvis0_recovered_information.py'
SCOPE='pre-fit information for the 16 intervals from the fixed alignment ablation'
TESTS=('test_a_duplicate_direction_and_a_zero_column_remain_unidentified',
       'test_every_recorder_and_processing_case_keeps_all_its_columns')
GRID=[dict(model=model,case=case,offset_dph=1.) for case in checks.CASES for model in checks.MATCHED_MODELS]


def cases(root):
    with (root/(ablation.FOLDER+'other-intervals.csv')).open() as f:
        intervals=list(csv.DictReader(f))
    with closing(ClosedStudy(root,'data/'+ablation.ID)) as parent:
        rows=[]
        for row in intervals:
            identity=row['task']
            original=parent.tasks[identity]
            saved=parent.artifact(identity,'inventory.json')
            start,end=float(row['start_week_s']),float(row['end_week_s'])
            segment,=[s for s in saved['segments'] if (s['start_s'],s['end_s'])==(start,end)]
            if (saved['source_sha256']!=original['source_sha256'] or segment['imu_type']!=6
                    or segment['receiver_fixes_count']<2):
                raise ValueError('interval differs from sealed type-6 inventory')
            rows.append(dict(source_task=identity, date=row['file_dates'], segment=segment,
                             maximum_packets=saved['frame_counts']['$GRP:4'],
                             **{key:original[key] for key in ('source_path','filename','compressed_bytes','source_sha256')}))
        if len(rows)!=16 or len({r['segment']['segment_id'] for r in rows})!=16:
            raise ValueError('all sixteen recovered intervals required')
        return dict(selection_manifest=parent.completion['manifest_sha256'],cases=rows)


def column_information(jac,names):
    if jac.ndim!=2 or jac.shape[1]!=len(names) or len(set(names))!=len(names) or not np.isfinite(jac).all():
        raise ValueError('one finite derivative column per named setting required')
    # QR preserves all inner products while reducing the row count before the projections.
    small=np.linalg.qr(jac,mode='r')
    norms=np.linalg.norm(small,axis=0)
    normalized=small/np.where(norms>0,norms,1.)
    singular=np.linalg.svd(normalized,compute_uv=False)
    rows={}
    for i,name in enumerate(names):
        other=np.delete(normalized,i,axis=1)
        remaining=[]
        for tolerance in (1e-10,1e-13):
            weights=np.linalg.lstsq(other,small[:,i],rcond=tolerance)[0]
            remaining.append(float(np.linalg.norm(small[:,i]-other@weights)))
        rows[name]=dict(full=float(norms[i]),remaining_at_1e10=remaining[0],remaining_at_1e13=remaining[1])
    return dict(columns=rows,rank_at_1e10=int(sum(singular>singular[0]*1e-10)),
                rank_at_1e13=int(sum(singular>singular[0]*1e-13)),count=len(names))


def extract(case,context):
    root=recoverable.project_root(context.root)
    source=safe_path(root,case['source_path'])
    prior,=[c for c in json.loads(context.input_path('contexts').read_bytes())['results']
            if c['task_id']==case['source_task']]
    if prior['inspection']['source_sha256']!=case['source_sha256'] or source.stat().st_size!=case['compressed_bytes']:
        raise ValueError('retained source differs from selection')
    selection=segments.scan(source,prior,policy=ablation.POLICY)
    segment,=[s for s in selection['segments'] if s['segment_id']==case['segment']['segment_id']]
    if any(segment[k]!=case['segment'][k] for k in ('start_s','end_s','signature','imu_type','time_types')):
        raise ValueError('selected interval or installation changed')
    if (len(segment['receiver_fixes'])!=case['segment']['receiver_fixes_count'] or
            segment['receiver_fixes'][0]!=case['segment']['first_receiver_fix'] or
            segment['receiver_fixes'][-1]!=case['segment']['last_receiver_fix']):
        raise ValueError('receiver support differs from selection')
    return segments.extract_segment(source,prior,segment)


def _evaluate(task,context):
    if context.manifest['scope']!=SCOPE or task['limits']['native_calls']!=len(GRID):
        raise ValueError('fixed eight-case sensitivity grid required')
    case=next(c for c in json.loads(context.input_path('cases').read_bytes())['cases']
              if c['segment']['segment_id']==task['identity'])
    values,times,gps,provenance=extract(case,context)
    if len(values)>case['maximum_packets']:
        raise ValueError('interval exceeds entire recorded source')
    directory=context.root/'shards'/f'{context.shard:03d}'/'kernels'
    kernel,build=load_kernel(directory)
    tangent,tbuild=load_tangent(directory)
    frozen=context.manifest['sources']
    if build['source_sha256']!=frozen['analysis/lll/ilvis0_native.c'] or tbuild['source_sha256']!=frozen['analysis/lll/ilvis0_tangent.cpp']:
        raise ValueError('frozen derivative sources required')
    covariance=checks.receiver_covariance(times,gps)
    profiles={}
    for fit in GRID:
        problem,point=checks.build_problem(values,times,gps,covariance,fit,kernel=kernel,tangent=tangent,
                                            reserve=context.charge)
        _,jac,_=problem.prediction_tangent(point,fit['model'])
        profiles[checks.label(fit)]=column_information(problem.whiten_columns(jac),problem.bounds.active)
    context.save('information.json',dict(date=case['date'],source_task=case['source_task'],
                                        provenance=provenance,profiles=profiles))
    return dict(passed=True,profiles=len(profiles),observed_fit_starts=0,scientific_decision='abstain')


evaluate=recoverable.guarded(_evaluate)


def sources(root):
    return review.code_sources(root,ADAPTER,TEST,'analysis/lll/ilvis0_native.c','analysis/lll/ilvis0_tangent.cpp')


def prepare(root):
    selected=cases(root)
    _write_equal(root/(FOLDER+'cases.json'),encoded(selected))
    tasks=[dict(identity=c['segment']['segment_id'],input_key='cases',native_kind='tangent',
                limits=dict(native_calls=len(GRID),packet_visits=len(GRID)*c['maximum_packets'],
                            bound_calls=0,bound_steps=0)) for c in selected['cases']]
    return review.prepare(root,identity=ID,scope=SCOPE,adapter=ADAPTER,plan=FOLDER+'PLAN.md',
                          sources=sources(root),qualification=FOLDER+'qualification.json',tests=TESTS,
                          inputs=dict(cases=FOLDER+'cases.json',contexts=checks.CONTEXTS),tasks=tasks,wall_s=3600)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('request','prepare'))
    root=Path.cwd()
    if parser.parse_args().action=='request':
        print(review.request(root,sources=sources(root),output=FOLDER+'qualification.json',report=FOLDER+'tests.xml'))
    else:
        print(prepare(root))
