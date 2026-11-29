# SPDX-License-Identifier: AGPL-3.0-or-later
"""Keep a stop that produced no numerical outcome recoverable.

The shared runner seals any exception from an adapter as a completed failure,
and a completed failure is never retried. That is right for a fit that ran and
failed. It is wrong for a task cut off by the study's time limit or a stop
request, and for a task that failed before its first model evaluation, for
example because a recording was not found. `guarded` seals those as
interrupted, so the task-recovery procedure may retry them under its own
finite limits. The start stays charged either way.

This module imports no numerical library and sends no process signals.
"""
from pathlib import Path

from lll import ilvis0_control_shards as runner

MARKERS = ('AGENTS.md', 'analysis/lll/__init__.py')


def project_root(start):
    """The repository root above `start`, found by its marker files.

    A study folder is `data/<study>` in an original run and
    `data/<study>-recovery/stage-NNN` in a recovery run, so the root must not
    be found by counting parent folders.
    """
    path = Path(start).resolve()
    for folder in (path, *path.parents):
        if all((folder/name).is_file() for name in MARKERS):
            return folder
    raise ValueError('repository root not found above '+str(start))


def no_numerical_outcome(context, error):
    """A time-limit or stop-request stop, or an error before any charged evaluation."""
    if isinstance(error, runner.BudgetStopped):
        return True
    return not any(runner._counts(context.journal, context.task).values())


def guarded(evaluate):
    """Wrap an adapter's `evaluate` so such stops are sealed as interrupted, not as failed fits.

    An error after the task's first charged evaluation is left to the runner,
    which preserves it as a completed failure.
    """
    def wrapper(task, context):
        try:
            return evaluate(task, context)
        except Exception as error:
            if not context.finished and no_numerical_outcome(context, error):
                result = dict(passed=False, scientific_decision='abstain', recoverable=True,
                              error_type=type(error).__name__, reason=str(error))
                runner._seal(context.root, context.manifest, context.shard, context.task,
                             result, 'interrupted', {})
                context.finished = True
            raise
    return wrapper
