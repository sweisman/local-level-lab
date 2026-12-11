# SPDX-License-Identifier: AGPL-3.0-or-later
import json

import pytest

from lll import ilvis0_receiver_fit_release as release


def test_release_requires_closed_controls_and_all_observed_tasks(tmp_path):
    docs=tmp_path/'docs'/'ilvis0-receiver-fits'
    docs.mkdir(parents=True)
    for name in ('RESULT.md','CONTROL_RESULT.md'):
        (docs/name).write_text('saved report')
    for key in release.STAGES:
        path=tmp_path/'data'/key
        path.mkdir(parents=True)
        path.with_name(key+'-inputs').mkdir()
        (path/'completion.json').write_text('{}')
        (path/'manifest.json').write_text('{"inputs":{}}')
    (docs/'verified-replays.json').write_text(json.dumps(dict(original_nonpassing=15,verified=[{}]*15)))
    result=dict(primary_tasks=88,repeat_tasks=88,intervals=[
        dict(segment_id=str(i),fits=[dict(primary={},repeat={}) for _ in range(8)]) for i in range(11)])
    (docs/'result.json').write_text(json.dumps(result))
    assert len(release.members(tmp_path))==6
    result['primary_tasks']=87
    (docs/'result.json').write_text(json.dumps(result))
    with pytest.raises(ValueError):
        release.members(tmp_path)
