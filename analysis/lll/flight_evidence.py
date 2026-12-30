# SPDX-License-Identifier: AGPL-3.0-or-later
"""Bundle only verified publication inventories. Never launch a worker or restore over a study."""
from argparse import ArgumentParser
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from . import ilvis0_control_publication as publication
from .flight_review import DOC, keep
from .studies.artifacts import digest,encoded

BUNDLE=Path(DOC)/'evidence.zip'
FOLLOWUP=Path(DOC)/'followup-evidence.zip'
NONLINEAR=Path(DOC)/'nonlinear-evidence.zip'
THIRD={'nonlinear':'data/ilvis0-nonlinear-v1/'}
SECOND={k:'data/ilvis0-'+k+'-v1/' for k in ('height','solver','followup')}
STUDIES={k:'data/ilvis0-'+k+'-v1/' for k in ('selection','replay','path-controls','joint')}
RECOVERY=STUDIES['path-controls'].rstrip('/')+'-recovery/'
STUDIES['recovery']=RECOVERY+'stage-000/'
EXTRA=[RECOVERY+n+'.json' for n in ('policy','plan','freeze','completion')]+[STUDIES['replay']+'stop-request.json',DOC+'recovery.md']
INDIVIDUAL = ('steps', 'spatial', 'errors', 'rotation', 'rotation-force', 'rotation-gyro',
              'rotation-link', 'rotation-check', 'rotation-frame')


def inventory(followup, nonlinear, study):
    if study is not None:
        if study not in INDIVIDUAL or followup or nonlinear:
            raise ValueError('unknown or conflicting evidence selection')
        return Path(DOC)/(study+'-evidence.zip'), {study:'data/ilvis0-'+study+'-v1/'}
    if nonlinear:
        return NONLINEAR, THIRD
    if followup:
        return FOLLOWUP, SECOND
    return BUNDLE, STUDIES


def verify(path,receipt,*,followup=False,nonlinear=False,study=None):
    _, studies=inventory(followup, nonlinear, study)
    followup=studies is not STUDIES
    if set(receipt['studies']) != set(studies):
        raise ValueError('wrong study inventory')
    if path.stat().st_size!=receipt['bytes'] or digest(path.read_bytes())!=receipt['sha256']:
        raise ValueError('bundle changed')
    with ZipFile(path) as z:
        seen=set() if followup else set(EXTRA)
        for name in seen:
            if digest(z.read(name))!=receipt['extra'][name]:
                raise ValueError('recovery inventory changed')
        recovered=None if followup else json.loads(z.read(RECOVERY+'completion.json'))
        if recovered and (recovered['stage_completion_sha256']!=[digest(z.read(STUDIES['recovery']+'completion.json'))]
                or recovered['policy_sha256']!=digest(z.read(RECOVERY+'policy.json'))
                or recovered['parent_manifest_sha256']!=digest(z.read(STUDIES['path-controls']+'manifest.json'))):
            raise ValueError('recovery does not match parent')
        collected=set()
        for name,prefix in studies.items():
            raw=z.read(prefix+'evidence-receipt.json')
            if digest(raw)!=receipt['studies'][name]:
                raise ValueError('unverified publication')
            seen.add(prefix+'evidence-receipt.json')
            for key,expected in json.loads(raw)['artifacts'].items():
                if Path(key).is_absolute() or '..' in Path(key).parts or digest(z.read(prefix+key))!=expected:
                    raise ValueError('invalid artifact '+key)
                seen.add(prefix+key)
            final=json.loads(z.read(prefix+'completion.json'))
            for key in ['manifest','summary']:
                if digest(z.read(prefix+key+'.json'))!=final[key+'_sha256']:
                    raise ValueError('completion differs')
            source='path-controls' if name=='recovery' else name
            public=Path(DOC)/(source+('-terminal.json' if name=='replay' else '-results.json'))
            report=json.loads(public.read_bytes())
            if name!='recovery' and report['completion']!=final:
                raise ValueError('public completion differs')
            if name=='replay':
                if report['summary']!=json.loads(z.read(prefix+'summary.json')):
                    raise ValueError('terminal summary changed')
            else:
                manifest=json.loads(z.read(prefix+'manifest.json'))
                for item in (('environment',) if name=='recovery' else ('sources','environment','allocation','limits')):
                    if report[item]!=manifest[item]:
                        raise ValueError('different public '+item)
                if report['inputs']!={k:r['sha256'] for k,r in manifest['inputs'].items()
                                      if not k.startswith('continuation-')}:
                    raise ValueError('different public inputs')
                if study:
                    for label,suffix in [('plan','plan.md'),('qualification','qualification.json'),
                                         ('qualification_tests','tests.xml')]:
                        linked=Path(DOC)/(name+'-'+suffix)
                        if digest(linked.read_bytes())!=report['inputs'][label]:
                            raise ValueError('different public '+label)
                rows=json.loads(z.read(prefix+'summary.json'))['results']
                if name not in ('path-controls','recovery') and {r['identity'] for r in rows}!=set(report['results']):
                    raise ValueError('different task inventory')
                for row in rows:
                    if row['status']!='complete':
                        continue
                    key=row['identity']
                    if name in ('path-controls','recovery'):
                        if key in collected:
                            raise ValueError('repeated completed date')
                        collected.add(key)
                    entry=report['results'][key]
                    envelope=json.loads(z.read(prefix+row['artifact']))
                    data=json.loads(z.read(prefix+'artifacts/'+key+'/diagnosis.json'))
                    if (entry['data']!=data or entry['result']!=envelope['result']
                            or entry['receipt']!=row['artifact_sha256']):
                        raise ValueError('public output differs')
        if not followup and len(collected)!=27:
            raise ValueError('incomplete date coverage')
        if len(seen)!=len(z.namelist()) or seen!=set(z.namelist()) or receipt.get('files',len(seen))!=len(seen):
            raise ValueError('unexpected entries')
        return len(seen)


def package(*,followup=False,nonlinear=False,study=None):
    bundle, studies=inventory(followup, nonlinear, study)
    receipts={}
    with TemporaryDirectory(dir='/tmp') as folder:
        out=Path(folder)/'bundle.zip'
        with ZipFile(out,'w') as z:
            extra={}
            for key in (EXTRA if studies is STUDIES else []):
                value=Path(key).read_bytes()
                z.writestr(ZipInfo(key),value,compress_type=ZIP_DEFLATED)
                extra[key]=digest(value)
            for name,prefix in studies.items():
                folder_path=Path(prefix).resolve()
                public=Path(folder)/name
                plan=DOC+('path-controls' if name=='recovery' else name)+'-plan.md'
                publication.publish(folder_path,public,'# Frozen evidence for '+name,plan=plan)
                publication.check(folder_path,public)
                raw=(public/'evidence-receipt.json').read_bytes()
                receipts[name]=digest(raw)
                for key in sorted([*json.loads(raw)['artifacts'],'evidence-receipt.json']):
                    z.writestr(ZipInfo(prefix+key),(public/key).read_bytes(),compress_type=ZIP_DEFLATED)
        raw=out.read_bytes()
        receipt=dict(studies=receipts,extra=extra,sha256=digest(raw),bytes=len(raw))
        receipt['files']=verify(out,receipt,followup=followup,nonlinear=nonlinear,study=study)
        keep(bundle,raw)
        keep(bundle.with_suffix('.json'),encoded(receipt))
    return receipt


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--package',action='store_true')
    which=parser.add_mutually_exclusive_group()
    which.add_argument('--followup',action='store_true')
    which.add_argument('--nonlinear',action='store_true')
    which.add_argument('--study',choices=INDIVIDUAL)
    args=parser.parse_args()
    options=dict(followup=args.followup,nonlinear=args.nonlinear,study=args.study)
    if args.package:
        print(package(**options))
    else:
        bundle,_=inventory(**options)
        receipt=json.loads(bundle.with_suffix('.json').read_bytes())
        print('Verified files:',verify(bundle,receipt,**options))
