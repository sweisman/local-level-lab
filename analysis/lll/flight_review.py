# SPDX-License-Identifier: AGPL-3.0-or-later
"""Freeze, run and read back the bounded NASA diagnostics using shared study tools."""
import json
from pathlib import Path
from . import ilvis0_review_study as review, ilvis0_fit_phases as phases
from .studies.artifacts import digest, encoded, atomic

DOC = 'docs/flight-diagnostics/'


def keep(path, raw):
    if path.exists():
        if raw != path.read_bytes():
            raise ValueError('existing evidence differs: '+str(path))
    else:
        atomic(path, raw)


def stage(action, name, adapter, tests, scope, inputs, tasks, *, seeds=(), workers=1, wall=120,
          recovery_request=review.RECOVERY):
    root = Path.cwd()
    identity = 'ilvis0-'+name+'-v1'
    prefix = DOC+name+'-'
    request = prefix+'qualification.json'
    sources = review.code_sources(root, adapter, 'analysis/tests/test_'+Path(adapter).name, *seeds)
    if action == 'request':
        return review.request(root, sources=sources, output=request, report=prefix+'tests.xml')
    if action == 'prepare':
        return review.prepare(root, identity=identity, scope=scope, adapter=adapter, plan=prefix+'plan.md',
                              sources=sources, qualification=request, tests=tests, inputs=inputs,
                              tasks=tasks, wall_s=wall, workers=workers, recovery_request=recovery_request)
    if action not in ('run','report'):
        raise ValueError('expected request, prepare, run or report')
    rows = phases.finish_phase(root, identity, tasks=tasks, reserved=0, execute=action=='run',
                               recovery_request=recovery_request)
    directory = root/'data'/identity
    manifest = json.loads((directory/'manifest.json').read_bytes())
    receipt = dict(study=identity, completion=json.loads((directory/'completion.json').read_bytes()),
                   sources=manifest['sources'], environment=manifest['environment'],
                   inputs={k:r['sha256'] for k,r in manifest['inputs'].items()},
                   limits=manifest['limits'], allocation=manifest['allocation'], results={})
    for key,row in rows.items():
        value=phases.artifact(root,row,'diagnosis.json')
        receipt['results'][key]=dict(receipt=row['envelope_sha256'], result=row['result'], data=value)
    keep(root/(prefix+'results.json'), encoded(receipt))
    return dict(study=identity, tasks=len(rows), results=digest(encoded(receipt)))
