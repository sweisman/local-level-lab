# SPDX-License-Identifier: AGPL-3.0-or-later
"""The suite's split into parts, and the one condition that had made tests depend on their order."""
import os
import re
import warnings
from pathlib import Path
from types import SimpleNamespace

import pytest

import conftest

ROOT = Path(__file__).resolve().parents[2]
NAMES = [f'analysis/tests/test_example_{index}.py' for index in range(300)]+['server/tests/test_server.py']


def _tests(names, root=ROOT, each=1):
    return [SimpleNamespace(path=root/name, name=f'{name}::{index}') for name in names for index in range(each)]


def _names(tests, root=ROOT):
    return [test.path.relative_to(root).as_posix() for test in tests]


@pytest.mark.parametrize('parts', [1, 2, 4, 7])
def test_every_file_runs_in_exactly_one_part(parts):
    ran = []
    for part in range(1, parts+1):
        kept, left = conftest.split_parts(_tests(NAMES), ROOT, f'{part}/{parts}')
        assert sorted(_names(kept)+_names(left)) == sorted(NAMES)
        assert kept
        ran += _names(kept)
    assert sorted(ran) == sorted(NAMES)


def test_the_tests_of_one_file_stay_together_in_their_order():
    tests = _tests(NAMES, each=3)
    kept, left = conftest.split_parts(tests, ROOT, '2/4')
    assert not set(_names(kept)) & set(_names(left))
    assert [test.name for test in kept] == [test.name for test in tests if test in kept]


def test_a_file_named_for_every_part_runs_in_each_of_them():
    for part in range(1, 5):
        kept, _ = conftest.split_parts(_tests(NAMES), ROOT, f'{part}/4', everywhere={'test_example_7.py'})
        assert 'analysis/tests/test_example_7.py' in _names(kept)


def test_a_files_part_does_not_depend_on_where_the_checkout_is(tmp_path):
    here, _ = conftest.split_parts(_tests(NAMES), ROOT, '3/4')
    there, _ = conftest.split_parts(_tests(NAMES, tmp_path), tmp_path, '3/4')
    assert _names(here) == _names(there, tmp_path)


@pytest.mark.parametrize('text', ['', '0/4', '5/4', '2', '2/0', 'a/b', '1/4 ', '-1/4', '1/4/2', '1.0/4'])
def test_a_misread_part_stops_the_run(text):
    with pytest.raises(pytest.UsageError, match=conftest.PART):
        conftest.requested_part(text)


class _Config:
    def __init__(self):
        self.deselected = []
        self.hook = SimpleNamespace(pytest_deselected=lambda items: self.deselected.extend(items))


def test_a_requested_part_is_reported_and_then_hidden_from_runs_that_tests_start(monkeypatch):
    monkeypatch.setenv(conftest.PART, '1/4')
    config, tests = _Config(), _tests(NAMES)
    kept, left = conftest.split_parts(tests, ROOT, '1/4')
    conftest.choose_part(config, tests, ROOT)
    assert tests == kept and config.deselected == left and left
    assert conftest.PART not in os.environ


def test_without_a_requested_part_every_test_runs(monkeypatch):
    monkeypatch.delenv(conftest.PART, raising=False)
    config, tests = _Config(), _tests(NAMES)
    conftest.choose_part(config, tests, ROOT)
    assert _names(tests) == NAMES and not config.deselected


def test_the_hosted_run_starts_every_part_once():
    """A part left out of the hosted run would skip its files without any failure."""
    text = (ROOT/'.github/workflows/tests.yml').read_text()
    parts = [int(value) for value in re.search(r'^ +part: \[([0-9, ]+)\]$', text, re.M)[1].split(',')]
    total = int(re.search(r'^ +parts: \[([0-9]+)\]$', text, re.M)[1])
    assert parts == list(range(1, total+1))
    assert text.count(conftest.PART+': ${{ matrix.part }}/${{ matrix.parts }}') == 1
    assert 'fail-fast: false' in text


def test_a_one_thread_linear_program_runs_whatever_used_the_solver_before():
    """Found when the suite was first split: a solver call with default threads, made first in a
    process, left every later one-thread call unsolved. The test configuration starts the solver's
    pool with one thread, so the first test to use the solver no longer decides the others."""
    from scipy.optimize import OptimizeWarning, linprog

    default = linprog([1.], bounds=[(0., 1.)], method='highs')
    with warnings.catch_warnings():
        warnings.filterwarnings('ignore', message='Unrecognized options detected', category=OptimizeWarning)
        one = linprog([1.], bounds=[(0., 1.)], method='highs', options=dict(threads=1))
    assert default.success and one.success, (default.message, one.message)
