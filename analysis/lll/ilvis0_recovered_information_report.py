# SPDX-License-Identifier: AGPL-3.0-or-later
"""Package every sealed interval, including technical failures, without native model calls."""
import csv
from contextlib import closing
import json
from pathlib import Path

from . import ilvis0_recovered_information as info
from .ilvis0_matched_observed_inputs import _write_equal
from .ilvis0_slower_legs_report import _table
from .studies.artifacts import encoded
from .studies.closed import ClosedStudy


def report(root):
    with (root/(info.ablation.FOLDER+'receiver-motion.csv')).open() as f:
        motion={r['identity']:r for r in csv.DictReader(f) if r['kind']=='recovered'}
    with closing(ClosedStudy(root,'data/'+info.ID)) as study:
        if len(study.tasks)!=16 or set(study.tasks)!=set(study.rows):
            raise ValueError('all sixteen dispositions required')
        cases={c['segment']['segment_id']:c for c in study.input('cases')['cases']}
        rows=[]
        records={}
        for identity,row in study.rows.items():
            case=cases[identity]
            header=dict(segment_id=identity,date=case['date'],source_task=case['source_task'],
                        inside_published_motion_range=motion[case['source_task']]['inside_published_range'])
            if not row['passed']:
                outcome=study.envelope(identity)['result']
                records[identity]=dict(failure=outcome)
                rows.append(dict(header,error=outcome.get('reason',row['status'])))
                continue
            record=study.artifact(identity,'information.json')
            records[identity]=record
            if set(record['profiles'])!={info.checks.label(f) for f in info.GRID}:
                raise ValueError('incomplete sensitivity grid')
            for model,profile in record['profiles'].items():
                columns=profile['columns']
                rows.append(dict(header,model_case=model,columns=profile['count'],
                     rank_1e10=profile['rank_at_1e10'],rank_1e13=profile['rank_at_1e13'],
                     below_one=sum(v['remaining_at_1e13']<1 for v in columns.values()),
                     smallest=min(columns,key=lambda n:columns[n]['remaining_at_1e13']),error=''))
        result=dict(manifest=study.completion['manifest_sha256'],summary=study.completion['summary_sha256'],
                    charged=study.summary['charged'],intervals=len(records),
                    passed=sum(row['passed'] for row in study.rows.values()),observed_fit_starts=0,
                    records=records)
    _write_equal(root/(info.FOLDER+'result.json'),encoded(result))
    _write_equal(root/(info.FOLDER+'profiles.csv'),_table(rows,[
        'segment_id','date','source_task','inside_published_motion_range','model_case','columns',
        'rank_1e10','rank_1e13','below_one','smallest','error']))
    return {k:v for k,v in result.items() if k!='records'}


if __name__=='__main__':
    print(json.dumps(report(Path.cwd()),indent=1))
