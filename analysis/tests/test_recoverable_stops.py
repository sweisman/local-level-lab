"""A stop with no numerical outcome stays recoverable; a fit that ran and failed does not."""
from pathlib import Path

import pytest

from lll import ilvis0_control_shards as runner
from lll.studies import recoverable
from lll.studies.dependencies import source_closure
from lll.studies.task_continuation import plan_closed_parent

ROOT = Path(__file__).resolve().parents[2]
ADAPTER = 'analysis/lll/toy_recoverable_adapter.py'
# The stop here comes from the runner's own check inside a charge, as in a real fit.
ADAPTER_TEXT = '''\
from . import ilvis0_control_shards as runner
from .studies import recoverable


def _evaluate(task, context):
    kind = task['payload']['kind']
    if kind == 'missing_input':
        raise FileNotFoundError('no recording under '+str(recoverable.project_root(context.root)))
    context.charge(native_calls=1, packet_visits=1)
    if kind == 'failed_fit':
        raise FloatingPointError('fit diverged')
    if kind == 'stopped_mid_fit':
        runner._request_stop(context.root, 'toy stop request')
        context.charge(native_calls=1, packet_visits=1)
    return dict(passed=True, scientific_decision='abstain', converged=True)


evaluate = recoverable.guarded(_evaluate)
'''


def _task(name):
    return dict(identity=name, input_key='recipe', payload=dict(kind=name), native_kind='tangent',
                limits=dict(native_calls=3, packet_visits=9, bound_calls=0, bound_steps=0))


def _evaluate(task, context):
    kind = task['payload']['kind']
    if kind == 'missing_input':
        raise FileNotFoundError('recording not found')
    if kind == 'stopped_mid_fit':
        context.charge(native_calls=1, packet_visits=1)
        raise runner.BudgetStopped('original cooperative deadline exhausted')
    if kind == 'failed_fit':
        context.charge(native_calls=1, packet_visits=1)
        raise FloatingPointError('fit diverged')
    return dict(passed=True, scientific_decision='abstain', converged=True)


def _run(tmp_path, monkeypatch, evaluate):
    project = tmp_path
    (project/'adapter.py').write_text('# toy adapter; the test passes evaluate directly\n')
    (project/'recipe.json').write_text('{}')
    study = project/'data/study'
    runner.prepare(study, project_root=project,
                   tasks=[_task(name) for name in ('missing_input', 'stopped_mid_fit', 'failed_fit', 'good')],
                   sources=['adapter.py'], inputs={'recipe': 'recipe.json'}, adapter='adapter.py',
                   workers=1, threads=1, maximum_wall_s=3600, environment=runner.runtime_environment(),
                   accounting_format='sqlite-v1', scope='toy recoverable-stop check')
    manifest = runner.verify(study)
    for key, value in manifest['numerical_environment'].items():
        monkeypatch.setenv(key, value)
    runner.run_shard(study, 0, evaluate=evaluate)
    runner._finish_study(study, manifest)
    merged = runner.merge(study)
    rows = {row['identity']: row for row in merged['results']}
    envelopes = {name: runner._load(study/row['artifact']) for name, row in rows.items()}
    return study, manifest, merged, rows, envelopes


def test_stops_without_a_numerical_outcome_are_sealed_as_interrupted(tmp_path, monkeypatch):
    study, manifest, merged, rows, envelopes = _run(tmp_path, monkeypatch, recoverable.guarded(_evaluate))
    assert {name: (row['status'], row['passed']) for name, row in rows.items()} == dict(
        missing_input=('interrupted', False), stopped_mid_fit=('interrupted', False),
        failed_fit=('complete', False), good=('complete', True))
    assert envelopes['missing_input']['result']['error_type'] == 'FileNotFoundError'
    assert envelopes['missing_input']['result']['recoverable'] is True
    assert envelopes['missing_input']['charged']['native_calls'] == 0
    assert envelopes['stopped_mid_fit']['result']['error_type'] == 'BudgetStopped'
    assert envelopes['stopped_mid_fit']['charged']['native_calls'] == 1
    assert envelopes['failed_fit']['result']['error_type'] == 'FloatingPointError'
    assert 'recoverable' not in envelopes['failed_fit']['result']
    assert all(envelopes[name]['artifacts'] == {} for name in ('missing_input', 'stopped_mid_fit'))
    plan = plan_closed_parent(manifest, merged, runner._load(study/'completion.json'))
    assert {task['identity'] for task in plan['tasks']} == {'missing_input', 'stopped_mid_fit'}
    assert plan['completed_failures'] == 1


def test_without_the_guard_the_same_stops_are_completed_failures(tmp_path, monkeypatch):
    study, manifest, merged, rows, _ = _run(tmp_path, monkeypatch, _evaluate)
    assert {row['status'] for row in rows.values()} == {'complete'}
    plan = plan_closed_parent(manifest, merged, runner._load(study/'completion.json'))
    assert plan['tasks'] == [] and plan['completed_failures'] == 3


def test_a_frozen_worker_in_a_recovery_stage_folder_seals_recoverable_stops(tmp_path):
    project = tmp_path
    sources = source_closure(ROOT, ('analysis/lll/studies/recoverable.py', runner.RUNNER))
    for name in sources:
        target = project/name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT/name).read_bytes())
    (project/ADAPTER).write_text(ADAPTER_TEXT)
    (project/'AGENTS.md').touch()
    (project/'recipe.json').write_text('{}')
    study = project/'data/study-recovery/stage-000'
    runner.prepare(study, project_root=project,
                   tasks=[_task(name) for name in ('failed_fit', 'good', 'missing_input', 'stopped_mid_fit')],
                   sources=[ADAPTER, *sources], inputs={'recipe': 'recipe.json'}, adapter=ADAPTER,
                   workers=1, threads=1, maximum_wall_s=3600, environment=runner.runtime_environment(),
                   accounting_format='sqlite-v1', scope='toy frozen-worker check')
    runner.launch(study, reserved_threads=0)
    merged = runner.merge(study)
    rows = {row['identity']: row for row in merged['results']}
    assert {name: (row['status'], row['passed']) for name, row in rows.items()} == dict(
        missing_input=('interrupted', False), stopped_mid_fit=('interrupted', False),
        failed_fit=('complete', False), good=('complete', True))
    missing = runner._load(study/rows['missing_input']['artifact'])['result']
    stopped = runner._load(study/rows['stopped_mid_fit']['artifact'])
    assert missing['reason'] == 'no recording under '+str(project.resolve())
    assert stopped['result']['error_type'] == 'BudgetStopped'
    assert stopped['result']['reason'] == 'toy stop request' and stopped['charged']['native_calls'] == 1


def test_project_root_is_found_from_an_original_and_a_recovery_stage_folder(tmp_path):
    (tmp_path/'analysis/lll').mkdir(parents=True)
    (tmp_path/'analysis/lll/__init__.py').touch()
    (tmp_path/'AGENTS.md').touch()
    original = tmp_path/'data/study'
    stage = tmp_path/'data/study-recovery/stage-000'
    frozen = original/'source-freeze/analysis/lll'
    for folder in (original, stage, frozen):
        folder.mkdir(parents=True)
    (frozen/'__init__.py').touch()
    assert recoverable.project_root(original) == tmp_path.resolve()
    assert recoverable.project_root(stage) == tmp_path.resolve()
    assert recoverable.project_root(frozen) == tmp_path.resolve()
    with pytest.raises(ValueError, match='repository root not found'):
        recoverable.project_root(tmp_path.parent)
