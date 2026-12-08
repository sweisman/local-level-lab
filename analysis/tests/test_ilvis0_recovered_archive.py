# SPDX-License-Identifier: AGPL-3.0-or-later
import json
import shutil

import pytest

from lll import ilvis0_recovered_archive as release


def test_archive_keeps_every_named_stage_and_checks_the_bytes(tmp_path):
    if not shutil.which('zstd'):
        pytest.skip('zstd required for a release build')
    for name in release.STUDY_REPORTS:
        folder = tmp_path/'docs'/name
        folder.mkdir(parents=True)
        (folder/'RESULT.md').write_text('closed')
    (tmp_path/'docs'/release.STUDY_REPORTS[0]/'result.json').write_text(json.dumps(
        dict(complete_dates=3,cases=[dict(rounds=[dict(round=2)]) for _ in range(3)])))
    (folder/'result.json').write_text(json.dumps(dict(primary_tasks=128,repeat_tasks=128)))
    for name in (release.FIRST+'02',*release.LATER):
        path = tmp_path/'data'/name
        path.mkdir(parents=True)
        path.with_name(name+'-inputs').mkdir()
        (path/'completion.json').write_text('{}')
        (path/'manifest.json').write_text('{"inputs":{}}')
    out = tmp_path/'release'
    first = release.build(tmp_path,out)
    assert first['files']==8 and release.build(tmp_path,out)==first
    (path/'completion.json').write_text('changed')
    with pytest.raises(ValueError,match='inventory changed'):
        release.build(tmp_path,out)
    with pytest.raises(ValueError,match='private identifier'):
        release.screen(tmp_path,'data/study/artifact',b'/home/personal/unpublished')
