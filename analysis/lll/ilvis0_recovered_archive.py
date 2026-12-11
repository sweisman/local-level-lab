# SPDX-License-Identifier: AGPL-3.0-or-later
"""Build and read back one release archive from the closed December follow-ups."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import tarfile

from .studies.artifacts import atomic, digest, safe_path

FIRST = 'ilvis0-standard-continuation-v1-round-'
LATER = ('ilvis0-receiver-information-v1','ilvis0-recovered-fits-v1-primary','ilvis0-recovered-fits-v1-repeat')
STUDY_REPORTS = ('ilvis0-standard-continuation','ilvis0-receiver-information','ilvis0-recovered-fits')
PACK = 'recovered-flight-studies.tar.zst'


def inventory(root):
    for name in STUDY_REPORTS:
        if not (root/'docs'/name/'RESULT.md').is_file():
            raise ValueError('all three verified result pages required before packaging')
    first = json.loads((root/'docs'/STUDY_REPORTS[0]/'result.json').read_bytes())
    last = json.loads((root/'docs'/STUDY_REPORTS[2]/'result.json').read_bytes())
    if first['complete_dates']!=3 or last['primary_tasks']!=128 or not 0<=last['repeat_tasks']<=128:
        raise ValueError('closed inventories required')
    rounds = sorted({r['round'] for c in first['cases'] for r in c['rounds']})
    if rounds!=list(range(2,max(rounds)+1)) or max(rounds)>15:
        raise ValueError('inconsistent standard-globe round history')
    roots = [root/'data'/(FIRST+f'{i:02d}') for i in rounds]
    roots.extend(root/'data'/s for s in (LATER if last['repeat_tasks'] else LATER[:2]))
    return phase_members(root,roots)


def phase_members(root,roots):
    """List the closed phase folders, recovery stages and required input aliases."""
    names = set()
    for directory in roots:
        if not (directory/'completion.json').is_file():
            raise ValueError('open phase cannot be archived')
        manifest = json.loads((directory/'manifest.json').read_bytes())
        folders = [directory,directory.with_name(directory.name+'-inputs')]
        recovery = directory.with_name(directory.name+'-recovery')
        if recovery.exists():
            if not (recovery/'completion.json').is_file():
                raise ValueError('open recovery campaign cannot be archived')
            folders.append(recovery)
        for folder in folders:
            for path in folder.rglob('*'):
                if path.is_symlink() or not (path.is_file() or path.is_dir()):
                    raise ValueError('unexpected archive member type')
                if path.is_file():
                    names.add(path.relative_to(root).as_posix())
        # Supply the input aliases needed by a clean checkout to verify and repackage.
        for value in manifest['inputs'].values():
            name = value['source']
            if name.startswith('data/'):
                path = safe_path(root,name)
                if digest(path.read_bytes())!=value['sha256']:
                    raise ValueError('released input differs from its phase manifest')
                names.add(name)
    return sorted(names)


def screen(root,name,raw):
    # The interpreter and project checkout paths are already part of the public
    # environment receipts. Source copies must exactly match the published source.
    p = Path(name)
    if 'source-freeze' in p.parts:
        index = p.parts.index('source-freeze')
        original = Path(*p.parts[index+1:])
        if '__pycache__' not in original.parts:
            if (root/original).read_bytes()!=raw:
                raise ValueError('frozen source differs from checkout: '+name)
    content = gzip.decompress(raw) if raw.startswith(b'\x1f\x8b') else raw
    scrubbed = content.replace(b'/home/sweisman/venv/bin/python',b'')
    scrubbed = scrubbed.replace(b'/site/repo/local-level-lab',b'')
    scrubbed = scrubbed.replace(b'https://github.com/sweisman/',b'')
    scrubbed = scrubbed.replace(b'github.com/sweisman/',b'')
    scrubbed = scrubbed.replace(b'https://sweisman.github.io/',b'')
    scrubbed = scrubbed.replace(b'hostname="'+socket.gethostname().encode()+b'"',b'')
    if re.search(rb'/home/|@gmail\.com|/site/repo/|sweisman|'+re.escape(socket.gethostname().encode()),scrubbed,re.I):
        raise ValueError('review possible private identifier before release: '+name)


def readback(path,expected):
    seen = set()
    with subprocess.Popen(['zstd','-dc',str(path)],stdout=subprocess.PIPE) as reader:
        with tarfile.open(fileobj=reader.stdout,mode='r|') as archive:
            for member in archive:
                if (not member.isfile() or member.uid or member.gid or member.name in seen or
                        member.name not in expected):
                    raise ValueError('unexpected or duplicate tar member')
                with archive.extractfile(member) as stream:
                    found = hashlib.file_digest(stream,'sha256').hexdigest()
                if found!=expected[member.name]:
                    raise ValueError('archive hash differs: '+member.name)
                seen.add(member.name)
        # Drain the tar end padding so the decompressor can exit normally.
        while reader.stdout.read(65536):
            pass
        if reader.wait()!=0 or seen!=expected.keys():
            raise ValueError('archive is incomplete')


def build(root,directory):
    return build_archive(root,directory,inventory(root),PACK)


def build_archive(root,directory,names,pack):
    directory.mkdir(parents=True,exist_ok=True)
    hashes = {}
    total = 0
    for name in names:
        raw = safe_path(root,name).read_bytes()
        screen(root,name,raw)
        total += len(raw)
        hashes[name] = digest(raw)
    file_sums = directory/'SHA256SUMS-files.txt'
    sums = ''.join(f'{h}  {name}\n' for name,h in hashes.items()).encode()
    if file_sums.exists() and file_sums.read_bytes()!=sums:
        raise ValueError('existing archive inventory changed')
    if not file_sums.exists():
        atomic(file_sums,sums)
    target = directory/pack
    if not target.exists():
        partial = directory/(pack+'.partial')
        subprocess.run(['tar','-cf',str(partial),'--use-compress-program=zstd -8 -T1','--mtime=@0',
            '--owner=0','--group=0','--numeric-owner','--no-recursion','--verbatim-files-from',
            '--files-from=-'],input=('\n'.join(names)+'\n').encode(),cwd=root,check=True)
        readback(partial,hashes)
        os.replace(partial,target)
    else:
        readback(target,hashes)
    receipts = ''.join(f'{digest(p.read_bytes())}  {p.name}\n' for p in (target,file_sums)).encode()
    archive_sums = directory/'SHA256SUMS-archives.txt'
    if archive_sums.exists() and archive_sums.read_bytes()!=receipts:
        raise ValueError('existing release checksums changed')
    if not archive_sums.exists():
        atomic(archive_sums,receipts)
    return dict(files=len(names),bytes=total,compressed_bytes=target.stat().st_size)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    print(json.dumps(build(Path.cwd(),args.output.resolve())))
