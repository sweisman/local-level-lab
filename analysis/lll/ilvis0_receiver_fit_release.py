# SPDX-License-Identifier: AGPL-3.0-or-later
"""Package the original control failures and both observed phases after verified closure."""
import argparse
import json
from pathlib import Path

from . import ilvis0_recovered_archive as archive


STAGES = ('ilvis0-receiver-fits-v1-control','ilvis0-receiver-fits-v2-primary','ilvis0-receiver-fits-v2-repeat')
PACK = 'receiver-fit-evidence.tar.zst'


def members(root):
    docs = root/'docs'/'ilvis0-receiver-fits'
    if not all((docs/name).is_file() for name in ('RESULT.md','CONTROL_RESULT.md')):
        raise ValueError('verified control and observed results required')
    result = json.loads((docs/'result.json').read_bytes())
    control = json.loads((docs/'verified-replays.json').read_bytes())
    intervals = result['intervals']
    if (control['original_nonpassing']!=15 or len(control['verified'])!=15 or result['primary_tasks']!=88 or
            len(intervals)!=11 or len({r['segment_id'] for r in intervals})!=11 or
            any(len(r['fits'])!=8 for r in intervals)):
        raise ValueError('incomplete control or primary inventory')
    fits = [f for interval in intervals for f in interval['fits']]
    repeats = result['repeat_tasks']
    if (repeats!=sum('primary' in f for f in fits) or
            repeats!=sum('repeat' in f or 'repeat_failure' in f for f in fits)):
        raise ValueError('incomplete repeat inventory')
    roots = [root/'data'/key for key in (STAGES if repeats else STAGES[:2])]
    return archive.phase_members(root,roots)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    root = Path.cwd()
    print(json.dumps(archive.build_archive(root,args.output.resolve(),members(root),PACK)))
