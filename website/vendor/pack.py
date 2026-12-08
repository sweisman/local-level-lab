"""Build the offline browser bundle from the two upstream npm release archives."""
import argparse
import base64
import hashlib
from pathlib import Path
import tarfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


RELEASES = {
    'mathjax': ('3.2.2', 'Bt+SSVU8eBG27zChVewOicYs7Xsdt40qm4+UpHyX7k0/O9NliPc+x77k1/FEsPsjKPZGJvtRZM1vO+geW0OhGw=='),
    'mermaid': ('11.12.0', 'ZudVx73BwrMJfCFmSSJT84y6u5brEoV8DOItdHomNLz32uBjNrelm7mg95X7g+C6UoQH/W6mBLGDEDv73JdxBg=='),
}


def runtime_file(package, name):
    if name == 'LICENSE':
        return name
    if package == 'mermaid':
        return 'mermaid.min.js' if name == 'dist/mermaid.min.js' else None
    if name.startswith('es5/'):
        component = name.removeprefix('es5/')
        if component in ('tex-mml-chtml.js', 'core.js', 'startup.js', 'loader.js') or component.startswith(
                ('a11y/', 'adaptors/', 'input/', 'output/', 'sre/', 'ui/')):
            return component


def pack(paths):
    resources = {}
    for (name, (version, expected)), path in zip(RELEASES.items(), paths, strict=True):
        if hashlib.sha512(path.read_bytes()).digest() != base64.b64decode(expected):
            raise ValueError(f'{name} {version} archive differs from its npm integrity digest')
        with tarfile.open(path) as archive:
            for member in archive:
                target = runtime_file(name, member.name.removeprefix('package/'))
                if member.isfile() and target:
                    resources[f'{name}-{version}/{target}'] = archive.extractfile(member).read()
    with ZipFile(Path(__file__).with_name('browser-libraries.zip'), 'w') as bundle:
        for name, data in sorted(resources.items()):
            bundle.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED, compresslevel=9)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives', type=Path, nargs=2, metavar=('MATHJAX', 'MERMAID'))
    pack(parser.parse_args().archives)
