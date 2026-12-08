# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np
import pytest
from lll import ilvis0_recovered_information as recovered
from lll import ilvis0_stretch_checks as checks


def test_a_duplicate_direction_and_a_zero_column_remain_unidentified():
    j=np.array([[1.,1.,0.,0.],[0.,0.,3.,0.],[0.,0.,0.,0.],[0.,0.,0.,0.]])
    info=recovered.column_information(j,['a','b','c','d'])
    assert info['rank_at_1e10']==info['rank_at_1e13']==2
    assert info['count']==4
    for name,remaining in zip('abcd',[0.,0.,3.,0.]):
        for key in ('remaining_at_1e10','remaining_at_1e13'):
            assert info['columns'][name][key]==pytest.approx(remaining)


def test_every_recorder_and_processing_case_keeps_all_its_columns():
    assert len({(f['model'],f['case']) for f in recovered.GRID})==8
    assert {f['offset_dph'] for f in recovered.GRID}=={1.}
    for case in checks.CASES:
        assert {f['model'] for f in recovered.GRID if f['case']==case}==set(checks.MATCHED_MODELS)
