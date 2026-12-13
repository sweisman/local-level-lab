# SPDX-License-Identifier: AGPL-3.0-or-later
"""Wait for the closed height study, then run only its two dependent diagnostic stages."""
import argparse
from pathlib import Path
import subprocess
import sys
import time

from .studies.validation_resume import _other_threads


def invoke(module,action):
    subprocess.run([sys.executable,'-B','-m','lll.flight_'+module,action],check=True)


def run(root,*,execute):
    # The waiting controller imports no numerical engines. The guarded service
    # runs exactly one numerical subprocess at a time after the parent closes.
    height=root/'data/ilvis0-height-v1/completion.json'
    deadline=time.monotonic()+1260
    while execute and not height.is_file() and time.monotonic()<deadline:
        time.sleep(10)
    if not height.is_file():
        raise ValueError('height study is not closed')
    _other_threads(root,1)
    invoke('height','report')
    for name,workers in [('solver',2),('followup',1)]:
        directory=root/'data'/('ilvis0-'+name+'-v1')
        if execute and not (directory/'completion.json').exists():
            if not directory.exists():
                invoke(name,'prepare')
            reserved=_other_threads(root,workers)
            subprocess.run([sys.executable,'-B','-m','lll.studies','run',
                            str(directory.relative_to(root)),'--reserved-threads',str(reserved)],check=True,
                           stdout=subprocess.DEVNULL)
        invoke(name,'report')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['run','report'])
    run(Path.cwd(),execute=parser.parse_args().action=='run')
