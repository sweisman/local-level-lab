# SPDX-License-Identifier: AGPL-3.0-or-later
"""A page listed in a study folder's evidence receipt must not be edited afterwards.

The check needs no restored archive files, so CI runs it before the long suite.
"""
import hashlib
import json
from pathlib import Path

DOCS = Path(__file__).resolve().parents[2]/'docs'


def changed_pages(docs):
    """Sealed Markdown pages present on disk whose bytes differ from their receipt."""
    checked, changed = 0, []
    for receipt in sorted(Path(docs).glob('*/evidence-receipt.json')):
        for name, wanted in json.loads(receipt.read_bytes()).get('artifacts', {}).items():
            path = receipt.parent/name
            if name.endswith('.md') and path.is_file():
                checked += 1
                if hashlib.sha256(path.read_bytes()).hexdigest() != wanted:
                    changed.append(path.relative_to(docs).as_posix())
    return checked, changed


def test_an_edited_sealed_page_is_reported(tmp_path):
    folder = tmp_path/'study'
    folder.mkdir()
    (folder/'RESULT.md').write_text('sealed text\n')
    (folder/'table.csv').write_text('a,b\n')
    sealed = hashlib.sha256(b'sealed text\n').hexdigest()
    (folder/'evidence-receipt.json').write_text(json.dumps(dict(artifacts={
        'RESULT.md': sealed, 'ARCHIVED.md': sealed, 'table.csv': 'not checked'})))
    assert changed_pages(tmp_path) == (1, [])
    (folder/'RESULT.md').write_text('sealed text\n\nAn added section.\n')
    assert changed_pages(tmp_path) == (1, ['study/RESULT.md'])


def test_sealed_pages_in_this_checkout_are_unchanged():
    checked, changed = changed_pages(DOCS)
    assert checked and not changed, 'sealed pages edited after their receipt: '+', '.join(changed[:10])
