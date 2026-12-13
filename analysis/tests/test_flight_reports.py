# SPDX-License-Identifier: AGPL-3.0-or-later
import json
from pathlib import Path

import pytest

from lll import flight_evidence, flight_spatial_report, flight_steps_report
from lll.flight_review import DOC
from lll.studies.artifacts import digest


def test_receipt_selection():
    for name in ('steps', 'spatial'):
        bundle, studies = flight_evidence.inventory(False, False, name)
        assert bundle.name == name+'-evidence.zip'
        assert list(studies) == [name]
        with pytest.raises(ValueError):
            flight_evidence.inventory(False, True, name)


def test_step_summary():
    good = dict(gain_error=.02, mismatch=.01, qualifies=True)
    bad = dict(good, mismatch=.11, qualifies=False)
    order = dict(total=.5, globe_first=-1., other_last=1.5, other_first=.2, globe_last=.3)
    start = dict(order=order, matches={'linear':bad, '2':good, '4':good, '8':good},
                 costs=[1.]*9, departures=[good]*7+[bad])
    rows = {i:dict(result=dict(passed=True), data=dict(date=str(i), starts=dict(low=start, high=start)))
            for i in range(27)}
    out = flight_steps_report.summarize(rows)
    assert out['first_miss']['8'] == 54 and out['reversals'] == 54 and out['qualified']
    fail = dict(start, matches=dict(start['matches'], **{'8':bad}))
    for i in range(4):
        rows[i]['data']['starts']['high'] = fail
    assert not flight_steps_report.summarize(rows)['qualified']
    rows.pop(0)
    with pytest.raises(ValueError):
        flight_steps_report.summarize(rows)


def test_spatial_summary():
    control = (Path(__file__).resolve().parents[2]/DOC/'solver-results.json').read_bytes()
    report = dict(inputs=dict(ambiguity=digest(control)), results={})
    for task in flight_spatial_report.spatial.tasks():
        row = dict(task, target=str(task['noisy']), truth='0', stopped=True, relative_gradient=0.,
                   replayed=True, cost=1., reference=1., history=[{}], evaluations=4, passed=True,
                   names=list(range(26+int(task['case']=='profiled_removal'))), point=[0.],
                   error_m=[[0., 0., 0.]]*240)
        report['results'][task['identity']] = dict(data=row, result=dict(passed=True))
    assert flight_spatial_report.summarize(report, control)['qualified']
    row['error_m'] = [[.05, 0., 0.]]*240
    assert not flight_spatial_report.summarize(report, control)['qualified']
    row['history'] = []
    with pytest.raises(ValueError):
        flight_spatial_report.summarize(report, control)


@pytest.mark.parametrize('study', ['steps', 'spatial'])
def test_published_evidence(study):
    folder = Path(__file__).resolve().parents[2]/DOC
    source = (folder/(study+'-results.json')).read_bytes()
    if study == 'steps':
        result = flight_steps_report.summarize(json.loads(source)['results'])
        assert (folder.parent/'img/height-steps.svg').read_bytes() == flight_steps_report.figure(result)
        suffix = 'summary'
    else:
        result = flight_spatial_report.summarize(json.loads(source), (folder/'solver-results.json').read_bytes())
        assert (folder.parent/'img/spatial-height.svg').read_bytes() == flight_spatial_report.figure(json.loads(source))
        suffix = 'pairs'
    assert json.loads((folder/(study+'-'+suffix+'.json')).read_bytes()) == dict(parent=digest(source), results=result)
    receipt = json.loads((folder/(study+'-evidence.json')).read_bytes())
    archive = folder/(study+'-evidence.zip')
    assert flight_evidence.verify(archive, receipt, study=study) == receipt['files']
    with pytest.raises(ValueError):
        flight_evidence.verify(archive, dict(receipt, bytes=0), study=study)
