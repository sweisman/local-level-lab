# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np

import truthgen
import pytest


from lll.studies.testing import PEAK_MEMORY_MODULES as _PEAK_MEMORY_PATHS

PEAK_MEMORY_MODULES = frozenset(path.rsplit('/',1)[-1]
                                for path in _PEAK_MEMORY_PATHS)


def prioritize_peak_memory_tests(items):
    """Check frozen process-RSS limits before unrelated tests raise peak RSS."""
    items.sort(key=lambda item: item.nodeid.split('::', 1)[0]
               .rsplit('/', 1)[-1] not in PEAK_MEMORY_MODULES)


# The suite can be split into parts that separate machines run side by side. A file's part is fixed
# by its path alone. Each file therefore runs in exactly one part, a new file needs no list to be
# updated, and all of a file's tests stay together in their order.
# Set this to 'K/N', such as '2/4', to run part K of N. Unset, every test runs.
PART = 'LLL_TEST_PART'
# Changing this text deals the files out differently. This one was picked for four parts: on the
# hosted run times of December 2026 its slowest part was within 4% of an even share.
DEAL = 'deal-62:'


def requested_part(text):
    """Read 'K/N'. Anything else stops the run: a misread part must not pass as a complete suite."""
    import re

    found = re.fullmatch(r'([1-9][0-9]*)/([1-9][0-9]*)', text)
    if not found or int(found[1]) > int(found[2]):
        raise pytest.UsageError(f'{PART} must be K/N with 1 <= K <= N, such as 2/4: {text!r}')
    return int(found[1]), int(found[2])


def part_of(name, parts):
    """The part, counted from 1, that runs the test file with this path below the repository."""
    import hashlib

    return int.from_bytes(hashlib.sha256((DEAL+name).encode()).digest()[:8], 'big') % parts+1


def split_parts(items, root, text, everywhere=()):
    """Return the requested part's tests and the tests left to the other parts.

    A file named in `everywhere` runs in every part.
    """
    import os

    part, parts = requested_part(text)
    kept, left = [], []
    for item in items:
        name = os.path.relpath(item.path, root).replace(os.sep, '/')
        mine = item.path.name in everywhere or part_of(name, parts) == part
        (kept if mine else left).append(item)
    return kept, left


def choose_part(config, items, root, everywhere=()):
    """Keep the requested part's tests in a pytest run. Without a request, keep them all."""
    import os

    # Taken out of the environment, so a test that starts its own pytest run gets all of its tests.
    text = os.environ.pop(PART, None)
    if text is None:
        return
    kept, left = split_parts(items, root, text, everywhere)
    config.hook.pytest_deselected(items=left)
    items[:] = kept


_ONE_THREAD_STARTED = []


def one_thread_for_linear_programs():
    """Start the linear-program solver's shared worker pool with one thread, once in this process.

    The solver keeps one pool for the whole process, sized by its first call. A later call that asks
    for a different number of threads returns without solving. The library asks for one thread, so
    its tests passed or failed according to which test had used the solver first.
    """
    if _ONE_THREAD_STARTED:
        return
    _ONE_THREAD_STARTED.append(True)
    import warnings

    from scipy.optimize import OptimizeWarning, linprog

    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', message='Unrecognized options detected', category=OptimizeWarning)
        fit = linprog([1.], bounds=[(0., 1.)], method='highs', options=dict(threads=1))
    if not fit.success:
        raise RuntimeError('the linear-program solver had already started with another number of threads: '
                           + str(fit.message))


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item):
    # Before the test's own fixtures. The peak-memory controls must start without extra memory in use.
    if item.path.name not in PEAK_MEMORY_MODULES:
        one_thread_for_linear_programs()


def pytest_collection_modifyitems(config, items):
    prioritize_peak_memory_tests(items)
    import os
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    # The peak-memory controls are a phase of their own, so they run in every part.
    choose_part(config, items, root, everywhere=PEAK_MEMORY_MODULES)
    if os.environ.get('LLL_PUBLIC_CHECKOUT_TESTS') != '1':
        return

    from closed_evidence_fixtures import missing_by_node
    from lll.studies.readers import evidence

    _, catalog = evidence(str(root))
    missing = missing_by_node(root, catalog['paths'])
    for item in items:
        needed = missing.get((item.path.name, getattr(item, 'originalname', None)))
        if needed:
            item.add_marker(pytest.mark.skip(reason='local closed study evidence absent: '+', '.join(needed)))


@pytest.fixture(autouse=True)
def isolated_recovery_hook(request):
    """Keep generated-study tests from changing later recovery tests' setup."""
    if request.path.name not in {
            'test_prediction_simultaneous_study_v2.py',
            'test_prediction_simultaneous_report.py'}:
        yield
        return
    from lll.studies import task_resume
    previous = (task_resume.runner.prepare,
                task_resume.qualification_sources,
                task_resume.REQUIRED_TESTS)
    try:
        yield
    finally:
        (task_resume.runner.prepare,
         task_resume.qualification_sources,
         task_resume.REQUIRED_TESTS) = previous


@pytest.fixture(autouse=True)
def generated_worker_fixtures(request, monkeypatch, tmp_path_factory):
    """Exercise frozen lifecycle code with public fixtures on any CI machine.

    Emulate the fixture's recorded environment only in these tests. Production
    workers retain their exact-environment checks; no sealed bytes are changed.
    """
    names = {
        'test_ilvis0_acceleration_cover_worker.py',
        'test_ilvis0_acceleration_duration_worker.py',
        'test_ilvis0_acceleration_envelope_worker.py',
        'test_ilvis0_acceleration_native_worker.py',
        'test_ilvis0_constraint_audit_worker.py',
        'test_ilvis0_orientation_cover_worker.py',
        'test_ilvis0_reference_acceleration_worker.py',
        'test_ilvis0_regrouped_cover_worker.py',
        'test_ilvis0_regrouped_worker.py',
        'test_ilvis0_shared_cover_worker.py',
        'test_ilvis0_shared_duration_worker.py',
        'test_ilvis0_shared_envelope_worker.py',
        'test_ilvis0_shared_native_worker.py',
    }
    if request.path.name not in names:
        yield
        return
    import builtins
    import io
    import json
    from pathlib import Path
    from public_fixtures import archived_read_path, qualified_worker, qualified_read_path, read_adapter
    root = Path(__file__).resolve().parents[2]
    original=request.module.worker;public=original.PUBLIC
    destination=tmp_path_factory.mktemp('qualified-worker')
    with archived_read_path(root,destination/'public-fixtures') as archived:
        recorded=json.loads(Path(archived(public/'manifest.json')).read_bytes())['environment']
        prerequisites=[root/'docs/ilvis0-shared-duration-growth'] if request.path.name=='test_ilvis0_reference_acceleration_worker.py' else []
        with qualified_worker(root,public,original.__name__,destination,read_path=archived,
                              prerequisites=prerequisites) as worker:
            monkeypatch.setattr(request.module,'worker',worker)
            monkeypatch.setattr(worker.base,'environment',lambda:recorded)
            relocated=qualified_read_path(root,destination)
            remap=lambda path:archived(relocated(path))
            monkeypatch.setattr(builtins,'open',read_adapter(builtins.open,remap))
            monkeypatch.setattr(io,'open',read_adapter(io.open,remap))
            yield


@pytest.fixture(autouse=True)
def published_worker_fixtures(request,monkeypatch,tmp_path_factory):
    """Use sealed public metadata for the six local-runtime integration tests."""
    from pathlib import Path
    names={'test_ilvis0_final_pair_v2_worker.py','test_ilvis0_last_field_worker.py',
           'test_ilvis0_last_free_time_worker.py','test_ilvis0_last_zero_boundary_worker.py',
           'test_ilvis0_saved_context.py','test_ilvis0_scaled_pair_worker.py'}
    root=Path(__file__).resolve().parents[2]
    if request.path.name not in names:
        yield
        return
    import builtins
    import io
    from public_fixtures import public_read_path,read_adapter,archived_read_path
    snapshots={'test_ilvis0_last_free_time_worker.py':'ilvis0-last-free-time-20261018',
               'test_ilvis0_scaled_pair_worker.py':'ilvis0-scaled-pair-boundary-20261018'}
    freeze=root/'docs'/snapshots[request.path.name]/'source-freeze' if request.path.name in snapshots else None
    relocated=public_read_path(root,temporary_root=tmp_path_factory.getbasetemp(),source_freeze=freeze)
    with archived_read_path(root,tmp_path_factory.mktemp('published-archive')) as archived:
        remap=lambda p:archived(relocated(p))
        monkeypatch.setattr(builtins,'open',read_adapter(builtins.open,remap))
        monkeypatch.setattr(io,'open',read_adapter(io.open,remap))
        if request.path.name=='test_ilvis0_last_free_time_worker.py':
            # Add checkout aliases only after original source validation runs.
            from public_fixtures import source_aliases
            original_worker=request.module.worker
            def worker():
                module=original_worker();original_build=module.build_executor
                def build():
                    executor=original_build();sources=executor.sources
                    executor.sources=lambda:source_aliases(root,sources())
                    return executor
                module.build_executor=build;return module
            monkeypatch.setattr(request.module,'worker',worker)
        yield


def geometric_truth(world):
    """ω_in for synth, from the independent geometric generator rather than lll.models. The
    sampled track is interpolated, so the generator can differentiate the local frame along it."""
    def fn(t, lat, lon, h):
        t, lat, lon, h = (np.atleast_1d(np.asarray(x, float)) for x in (t, lat, lon, h))
        if len(t) == 1:   # a stationary point (ground calibration)
            def traj(tt):
                tt = np.atleast_1d(tt)
                return np.full(tt.shape, lat[0]), np.full(tt.shape, lon[0]), np.full(tt.shape, h[0])
        else:
            def traj(tt):
                return np.interp(tt, t, lat), np.interp(tt, t, lon), np.interp(tt, t, h)
        w, _ = truthgen.truth(world, traj, t)
        return w
    return fn
