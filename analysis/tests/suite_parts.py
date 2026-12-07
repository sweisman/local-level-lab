# SPDX-License-Identifier: AGPL-3.0-or-later
"""Split the test suite into parts that separate machines run side by side.

A file's part is fixed by its path alone. Each file therefore runs in exactly one part, and a new
file needs no list to be updated. All of a file's tests stay together and keep their order.
"""
import hashlib
import os
import re

import pytest

# Set to 'K/N', such as '2/4', to run part K of N. Unset, every test runs.
PART = 'LLL_TEST_PART'
# Changing this text deals the files out differently. This one was picked for four parts: on the
# hosted run times of December 2026 its slowest part was within 4% of an even share.
DEAL = 'deal-62:'


def requested(text):
    """Read 'K/N'. Anything else stops the run: a misread part must not pass as a complete suite."""
    found = re.fullmatch(r'([1-9][0-9]*)/([1-9][0-9]*)', text)
    if not found or int(found[1]) > int(found[2]):
        raise pytest.UsageError(f'{PART} must be K/N with 1 <= K <= N, such as 2/4: {text!r}')
    return int(found[1]), int(found[2])


def part_of(name, parts):
    """The part, counted from 1, that runs the test file with this path below the repository."""
    return int.from_bytes(hashlib.sha256((DEAL+name).encode()).digest()[:8], 'big') % parts+1


def split(items, root, text, everywhere=()):
    """Return the requested part's tests and the tests left to the other parts.

    A file named in `everywhere` runs in every part.
    """
    part, parts = requested(text)
    kept, left = [], []
    for item in items:
        name = os.path.relpath(item.path, root).replace(os.sep, '/')
        mine = item.path.name in everywhere or part_of(name, parts) == part
        (kept if mine else left).append(item)
    return kept, left


def choose(config, items, root, everywhere=()):
    """Keep the requested part's tests in a pytest run. Without a request, keep them all."""
    # Taken out of the environment, so a test that starts its own pytest run gets all of its tests.
    text = os.environ.pop(PART, None)
    if text is None:
        return
    kept, left = split(items, root, text, everywhere)
    config.hook.pytest_deselected(items=left)
    items[:] = kept
