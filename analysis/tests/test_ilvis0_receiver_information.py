# SPDX-License-Identifier: AGPL-3.0-or-later
from pathlib import Path
from types import SimpleNamespace

import pytest

from lll import ilvis0_receiver_information as study


def test_all_eleven_preselected_identities_have_finite_limits():
    tasks = study.tasks(Path(__file__).resolve().parents[2])
    assert len(tasks)==len({r['identity'] for r in tasks})==11
    assert sum(r['limits']['native_calls'] for r in tasks)==88
    for r in tasks:
        assert r['chosen']['inside_published_range'] and not r['chosen']['overlaps_earlier_recovered']
        assert r['limits']['packet_visits']==8*r['maximum_packets']
        assert r['maximum_packets']>r['chosen']['duration_s']/.005


def test_missing_unusable_and_changed_installations_fail():
    def frame(tag, group, offset, size):
        return SimpleNamespace(tag=tag,group=group,offset=offset,packet=bytes(size))
    mount = frame('$MSG',1,0,80)
    broken = frame('$MSG',1,150,76)
    one,two = [frame('$GRP',4,off,72) for off in (100,200)]
    signature = mount.packet[10:-4].hex()
    assert study.verified_mount([mount,one,two],[100,200],signature)['usable']
    for frames in ([one,two],[mount,one,broken,two],[mount,one]):
        with pytest.raises(ValueError):
            study.verified_mount(frames,[100,200],signature)
    with pytest.raises(ValueError):
        study.verified_mount([mount,one,two],[100,200],'ff')
