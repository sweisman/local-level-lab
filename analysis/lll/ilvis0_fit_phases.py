# SPDX-License-Identifier: AGPL-3.0-or-later
"""Run dependent fit phases with one sealed task per fit, including on recovery."""
import json
from pathlib import Path

from . import ilvis0_control_shards as runner
from . import ilvis0_review_study as review
from .studies import task_resume
from .studies.artifacts import digest, safe_path


def limits(calls, packets):
    return dict(native_calls=calls, packet_visits=calls*packets, bound_calls=0, bound_steps=0)


def kernels(context):
    from .ilvis0_exploratory import load_kernel
    from .ilvis0_shape import load_tangent

    directory = context.root/'shards'/f'{context.shard:03d}'/'kernels'
    kernel, value = load_kernel(directory)
    tangent, derivative = load_tangent(directory)
    frozen = context.manifest['sources']
    if (value['source_sha256'] != frozen['analysis/lll/ilvis0_native.c'] or
            derivative['source_sha256'] != frozen['analysis/lll/ilvis0_tangent.cpp']):
        raise ValueError('compiled kernels differ from frozen sources')
    return dict(kernel=kernel, tangent=tangent, reserve=context.charge)


def finish_phase(root, identity, *, tasks, reserved, execute=True, recovery_request=review.RECOVERY):
    """Verify the inventory, acquire ordinary runner leases, and recover only technical losses."""
    directory = root/'data'/identity
    manifest = runner.verify(directory)
    expected = runner._tasks(tasks, manifest['allocation']['workers'])
    if manifest['tasks'] != expected:
        raise ValueError('phase tasks differ from their frozen predecessors')
    for name, sha in manifest['sources'].items():
        if digest(safe_path(root, name).read_bytes()) != sha:
            raise ValueError('phase source changed: '+name)
    for row in manifest['inputs'].values():
        if digest(safe_path(root, row['source']).read_bytes()) != row['sha256']:
            raise ValueError('phase input changed: '+row['source'])
    if not (directory/'completion.json').exists():
        if not execute:
            raise ValueError('open phase')
        runner.launch(directory, reserved_threads=reserved)
    summary = runner.verify_completion(directory)
    stages = [directory]
    if summary['completed'] < summary['total'] or any(r['status']=='interrupted' for r in summary['results']):
        recovery = directory.with_name(identity+'-recovery')
        if execute:
            if not recovery.exists():
                policy = json.loads((directory/manifest['inputs']['recovery_policy']['path']).read_bytes())
                task_resume.prepare_campaign(root, directory.relative_to(root), recovery,
                                             qualification_request=recovery_request, **policy)
            state = task_resume.resume_campaign(root, recovery)
            if state['state'] != 'all_tasks_finished':
                raise ValueError('technical recovery stopped: '+str(state))
        if not (recovery/'completion.json').is_file():
            raise ValueError('incomplete technical recovery')
        receipt = json.loads((recovery/'completion.json').read_bytes())
        stages.extend(recovery/f'stage-{i:03d}' for i in range(receipt['stages']))
        if (receipt['parent_manifest_sha256'] != digest((directory/'manifest.json').read_bytes()) or
                receipt['stage_completion_sha256'] != [digest((p/'completion.json').read_bytes()) for p in stages[1:]]):
            raise ValueError('recovery evidence changed')
    rows = {}
    for stage in stages:
        result = summary if stage==directory else runner.verify_completion(stage)
        for row in result['results']:
            if row['status'] != 'complete':
                continue
            key = row['identity']
            if key in rows:
                raise ValueError('duplicate completed fit')
            envelope = json.loads((stage/row['artifact']).read_bytes())
            rows[key] = dict(envelope, envelope_sha256=row['artifact_sha256'],
                             path=stage.relative_to(root).as_posix())
    if set(rows) != {t['identity'] for t in tasks}:
        raise ValueError('incomplete phase')
    return rows


def artifact(root, row, name):
    key = 'artifacts/'+row['identity']+'/'+name
    raw = safe_path(root, row['path']+'/'+key).read_bytes()
    if digest(raw) != row['artifacts'][key]:
        raise ValueError('predecessor artifact differs from its receipt')
    return json.loads(raw)
