# SPDX-License-Identifier: AGPL-3.0-or-later
"""Audit the native timing and installation before evaluating the 11 new GPS stretches."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from . import applanix as ap
from . import ilvis0 as il
from . import ilvis0_fit_phases as phases
from . import ilvis0_installation as install
from . import ilvis0_receiver_highspeed as scan
from . import ilvis0_recovered_information as info
from . import ilvis0_review_study as review
from . import ilvis0_segments as segments
from . import ilvis0_stretch_checks as checks
from .ilvis0_matched_observed_inputs import _write_equal
from .studies import recoverable
from .studies.artifacts import encoded, safe_path

ID = 'ilvis0-receiver-information-v1'
FOLDER = 'docs/ilvis0-receiver-information/'
ADAPTER = 'analysis/lll/ilvis0_receiver_information.py'
TEST = 'analysis/tests/test_ilvis0_receiver_information.py'
TABLE = scan.FOLDER+'result.json'
SCOPE = 'installation, timing and eight starting-point information checks on the eleven additional GPS stretches'
TESTS = ('test_all_eleven_preselected_identities_have_finite_limits',
         'test_missing_unusable_and_changed_installations_fail',
         'test_a_duplicate_direction_and_a_zero_column_remain_unidentified',
         'test_reboot_resume_skips_sealed_and_preserves_charges')


def tasks(root):
    result = json.loads((root/TABLE).read_bytes())
    sources = {r['identity']:r for r in scan.tasks(root)}
    files = {r['identity']:r for r in result['files']}
    rows = []
    for chosen in result['candidates']:
        if chosen['inside_published_range'] is not True or chosen['overlaps_earlier_recovered']:
            continue
        source = sources[chosen['source_task']]
        if (files[source['identity']]['source_sha256'] != source['source_sha256'] or
                chosen['filename']!=source['filename'] or chosen['date']!=source['date']):
            raise ValueError('GPS selection differs from original')
        packets = math.ceil((chosen['end_s']-chosen['start_s']+2*chosen['raw_guard_s'])/.0025)+1
        rows.append(dict(identity=chosen['segment_id'],input_key='candidates',chosen=chosen,
                         source_path=source['source_path'],source_sha256=source['source_sha256'],
                         compressed_bytes=source['compressed_bytes'],maximum_packets=packets,
                         limits=phases.limits(len(info.GRID),packets)))
    if len(rows)!=11 or len({t['identity'] for t in rows})!=11:
        raise ValueError('all eleven GPS-selected stretches required')
    return rows


def verified_mount(frames, offsets, signature):
    """Check the actual message in effect at every extracted Group 4 packet."""
    selected = iter(offsets)
    wanted = next(selected)
    current = None
    first = None
    for frame in frames:
        if frame.offset>wanted:
            raise ValueError('selected native packet missing in installation replay')
        if frame.tag=='$MSG' and frame.group in (1,20):
            current = install.installation_message(frame)
            current['signature'] = frame.packet[10:-4].hex()
        if frame.offset!=wanted:
            continue
        if (frame.tag!='$GRP' or frame.group!=4 or not current or not current['usable']
                or current['signature']!=signature):
            raise ValueError('missing, unusable or changed native installation')
        if first is None:
            first = current
        if first['message_id']!=current['message_id'] or first['layout_status']!=current['layout_status']:
            raise ValueError('installation layout changed')
        wanted = next(selected,None)
        if wanted is None:
            return first
    raise ValueError('native installation replay truncated')


def audit(task, context):
    chosen = task['chosen']
    prior, = [r for r in json.loads(context.input_path('contexts').read_bytes())['results']
              if r['task_id']==chosen['source_task']]
    source = safe_path(recoverable.project_root(context.root),task['source_path'])
    if (prior['inspection']['source_sha256']!=task['source_sha256'] or
            source.stat().st_size!=task['compressed_bytes']):
        raise ValueError('original size or source binding changed')
    scanned = segments.scan(source,prior,policy=scan.POLICY)
    segment, = [r for r in scanned['segments'] if r['segment_id']==task['identity']]
    with context.input_path('reference').open() as stream:
        reference = [{k:float(r[k]) for k in (*scan.motion.RATES,'minimum_speed_kmh')}
                     for r in csv.DictReader(stream) if r['kind']=='published' and r['profiled']=='True']
    repeated = scan.profile(segment,reference)
    if (len(reference)!=53 or segment['imu_type']!=6 or segment['time_types']!=2 or
            any(chosen[k]!=v for k,v in repeated.items()) or
            len(segment['receiver_fixes'])!=chosen['profile']['receiver_fixes']):
        raise ValueError('original selection, timing or GPS profile changed')
    values,times,gps,provenance = segments.extract_segment(source,prior,segment)
    if not 0<len(values)<=task['maximum_packets']:
        raise ValueError('native packet count outside physical duration bound')
    with il.open_source(source) as stream:
        mount = verified_mount(ap.frames(stream),values[:,0].astype(np.int64),chosen['signature'])
    margins = {key:min(times[0]-.15,provenance[key]-times[-1]-.15)
               for key in ('duration_nominal_s','duration_header_s')}
    if min(margins.values()) < -1e-10:
        raise ValueError('latency support differs from extraction')
    record = dict(provenance=provenance,installation=mount,timing=scanned['timing'],
                  header_interval_range_s=[float(values[:,2].min()),float(values[:,2].max())],
                  margin_after_latency_s=margins)
    return values,times,gps,record


def _evaluate(task,context):
    if context.manifest['scope']!=SCOPE:
        raise ValueError('fixed receiver-information scope required')
    try:
        values,times,gps,record = audit(task,context)
    except ValueError as exc:
        return dict(passed=False,audit_passed=False,reason=str(exc),profiles=0,
                    observed_fit_starts=0,scientific_decision='abstain')
    context.save('audit.json',record)
    kernels = phases.kernels(context)
    covariance = checks.receiver_covariance(times,gps)
    for fit in info.GRID:
        label = checks.label(fit)
        problem,point = checks.build_problem(values,times,gps,covariance,fit,**kernels)
        _,jac,_ = problem.prediction_tangent(point,fit['model'])
        context.save(label+'.json',info.column_information(problem.whiten_columns(jac),problem.bounds.active))
    return dict(passed=True,audit_passed=True,profiles=len(info.GRID),observed_fit_starts=0,
                scientific_decision='abstain')


evaluate = recoverable.guarded(_evaluate)


def campaign(root,action,reserved=0):
    sources = review.code_sources(root,ADAPTER,TEST,info.TEST,'analysis/tests/test_task_resume.py',
        'analysis/lll/ilvis0_native.c','analysis/lll/ilvis0_tangent.cpp',TABLE,FOLDER+'PLAN.md')
    request = FOLDER+'qualification.json'
    if action=='request':
        return review.request(root,sources=sources,output=request,report=FOLDER+'tests.xml')
    selected = tasks(root)
    if not (root/'data'/ID).exists() and action!='report':
        review.prepare(root,identity=ID,scope=SCOPE,adapter=ADAPTER,plan=FOLDER+'PLAN.md',sources=sources,
            qualification=request,tests=TESTS,inputs=dict(candidates=TABLE,reference=scan.REFERENCE,
            contexts=checks.CONTEXTS),tasks=selected,wall_s=7200)
    if action=='prepare':
        return dict(study=ID,intervals=len(selected))
    rows = phases.finish_phase(root,ID,tasks=selected,reserved=reserved,execute=action=='run')
    records = []
    for task in selected:
        row = rows[task['identity']]
        names = [Path(name).stem for name in row['artifacts']]
        profiles = {label:phases.artifact(root,row,label+'.json') for label in names if label!='audit'}
        record = dict(segment_id=task['identity'],date=task['chosen']['date'],receipt=row['envelope_sha256'],
                      audit=phases.artifact(root,row,'audit.json') if 'audit' in names else None,
                      outcome=row['result'],charged=row['charged'],profiles=profiles)
        if row['result']['passed'] and set(profiles)!={checks.label(f) for f in info.GRID}:
            raise ValueError('incomplete accepted derivative grid')
        records.append(record)
    result = dict(intervals=len(records),audits_passed=sum(r['audit'] is not None for r in records),
                  profiles=sum(len(r['profiles']) for r in records),observed_fit_starts=0,records=records)
    _write_equal(root/(FOLDER+'result.json'),encoded(result))
    return {k:v for k,v in result.items() if k!='records'}


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('request','prepare','run','report'))
    parser.add_argument('--reserved-threads',type=int,default=0)
    args = parser.parse_args()
    print(json.dumps(campaign(Path.cwd(),args.action,args.reserved_threads)))
