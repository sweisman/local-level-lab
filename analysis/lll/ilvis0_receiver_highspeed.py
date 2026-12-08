# SPDX-License-Identifier: AGPL-3.0-or-later
"""Receiver-only high-speed selection of the 83 distinct retention-list originals."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from . import ilvis0_distance_inventory_study as inventory
from . import ilvis0_interval_receiver_motion as motion
from . import ilvis0_review_study as review
from . import ilvis0_segments as segments
from .studies import recoverable
from .studies.artifacts import safe_path

ID = 'ilvis0-receiver-highspeed-v1'
FOLDER = 'docs/ilvis0-receiver-highspeed/'
ADAPTER = 'analysis/lll/ilvis0_receiver_highspeed.py'
TEST = 'analysis/tests/test_ilvis0_receiver_highspeed.py'
RETENTION = 'docs/ilvis0-retention-84-20261007/inventory.csv'
REFERENCE = motion.FOLDER + 'receiver-motion.csv'
SCOPE = 'four-minute receiver-only selection across all 83 distinct retention-list originals'
POLICY = dict(segments.RECEIVER_RAW_INVENTORY_POLICY, version=ID, minimum_speed_mps=700/3.6,
              minimum_window_s=240., minimum_distance_m=240*(700/3.6))
TESTS = ('test_all_distinct_originals_are_frozen_once', 'test_speed_distance_and_duration_after_trimming',
         'test_unprofiled_candidate_is_retained')


def tasks(root):
    with (root/RETENTION).open() as stream:
        rows = list(csv.DictReader(stream))
    kept = {r['task_id']: r for r in rows if r['storage_decision'] == 'keep'}
    duplicates = [r for r in rows if r['storage_decision'] == 'discard_duplicate']
    if (len(rows) != 84 or len(kept) != 83 or len(duplicates) != 1 or
            duplicates[0]['source_sha256'] != kept[duplicates[0]['canonical_task_id']]['source_sha256'] or
            len({r['source_sha256'] for r in kept.values()}) != len(kept)):
        raise ValueError('the complete 84-entry retention list and its single duplicate are required')
    corpus = {r['task']: r for r in inventory._entries((root/inventory.INVENTORY).read_bytes(), root)}
    selected = []
    for identity, row in sorted(kept.items()):
        source = corpus[identity]
        if row['source_sha256'] != source['source_sha256'] or row['filename'] != source['filename']:
            raise ValueError('retention and corpus identities differ')
        selected.append(dict(identity=identity, input_key='contexts', date=row['actual_dates'],
                             source_path=source['source_path'], source_sha256=source['source_sha256'],
                             compressed_bytes=int(source['compressed_bytes']), filename=row['filename'],
                             limits=dict(review.NO_MODEL_WORK)))
    return selected


def profile(segment, reference):
    row = {key: value for key, value in segment.items() if key != 'receiver_fixes'}
    try:
        metrics = motion.profile_fixes(segment['receiver_fixes'])
    except ValueError as error:
        return dict(row, profile_error=str(error), profile=None, inside_published_range=None)
    return dict(row, profile=metrics, inside_published_range=motion.inside_published_range(metrics, reference))


def _evaluate(task, context):
    if context.manifest['scope'] != SCOPE:
        raise ValueError('fixed retention-list scope required')
    prior, = [r for r in json.loads(context.input_path('contexts').read_bytes())['results']
              if r['task_id'] == task['identity']]
    path = safe_path(recoverable.project_root(context.root), task['source_path'])
    if prior['inspection']['source_sha256'] != task['source_sha256'] or path.stat().st_size != task['compressed_bytes']:
        raise ValueError('original differs from frozen source')
    with context.input_path('reference').open() as stream:
        reference = [{k: float(r[k]) for k in (*motion.RATES, 'minimum_speed_kmh')}
                     for r in csv.DictReader(stream) if r['kind'] == 'published' and r['profiled'] == 'True']
    if len(reference) != 53:
        raise ValueError('all 53 published profiles are required')
    try:
        scan = segments.scan(path, prior, policy=POLICY)
    except (ValueError, KeyError, OSError, EOFError) as error:
        with path.open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != task['source_sha256']:
                raise ValueError('original hash changed') from error
        return dict(passed=False, state='unsupported_or_invalid', reason=str(error), candidates=[],
                    earth_model_fits=0, scientific_decision='abstain')
    candidates = [profile(row, reference) for row in scan['segments']]
    return dict(passed=True, state=scan['state'], candidates=candidates, rejections=scan['rejections'],
                receiver_speed_samples=scan['receiver_speed_samples'], earth_model_fits=0, scientific_decision='abstain')


evaluate = recoverable.guarded(_evaluate)


def setup(root, action):
    sources = review.code_sources(root, ADAPTER, TEST)
    qualification = FOLDER+'qualification.json'
    if action == 'request':
        return review.request(root, sources=sources, output=qualification, report=FOLDER+'tests.xml')
    return review.prepare(root, identity=ID, scope=SCOPE, adapter=ADAPTER, plan=FOLDER+'PLAN.md',
                          sources=sources, qualification=qualification, tests=TESTS, tasks=tasks(root),
                          inputs=dict(retention=RETENTION, corpus=inventory.INVENTORY, contexts=inventory.CONTEXTS,
                                      reference=REFERENCE), wall_s=3600)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('request', 'prepare'))
    print(json.dumps(setup(Path.cwd(), parser.parse_args().action)))
