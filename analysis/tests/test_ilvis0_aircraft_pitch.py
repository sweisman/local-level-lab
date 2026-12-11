# SPDX-License-Identifier: AGPL-3.0-or-later
import csv
from pathlib import Path

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from lll import ilvis0_aircraft_pitch as screen


def test_three_independent_injection_arms_and_constant_rate():
    # Both instruments see the same steady pitch motion. The survey unit also
    # has a constant offset. Each injected trace has to identify its own label.
    seconds = 20
    dt = np.full((seconds+6)*200, .005)
    edges = np.arange(len(dt)+1)*.005
    angles = np.zeros((len(dt), 3))
    angles[:, 1] = np.deg2rad(.015+.7/3600)*dt
    reference = Rotation.from_euler('y', np.full((seconds, 1), .015), degrees=True)
    starts = np.arange(seconds+1)+2
    for label, sign in screen.ARMS.items():
        changed = screen.inject(angles, edges[1:], dt, 2, seconds, sign)
        prefix = screen.prefix_rotations(changed)
        for offsets in screen.MODES.values():
            curve = screen.pitch_curve(prefix,edges,reference,starts,0.,offsets)
            result = screen.classify(curve+.03)
            assert result['choice'] == label
            assert abs(result['amplitude']-sign) < .02
    np.testing.assert_allclose(angles[:, 1], np.deg2rad(.015+.7/3600)*dt)


def test_nearest_boundaries_and_average_over_fifty_phases():
    edges = np.arange(1601)/200
    assert screen.nearest_edges(np.array([0., .004, .008]), np.array([.002])).tolist() == [0]
    with pytest.raises(ValueError, match='outside'):
        screen.nearest_edges(edges, np.array([-.01]))
    with pytest.raises(ValueError, match='missing'):
        screen.nearest_edges(np.array([0., .02]), np.array([.01]))
    t = edges
    pitch = np.sin(2*t)*3
    prefix = Rotation.from_euler('y', pitch[:, None], degrees=True)
    starts = np.arange(2, 6)
    ref = Rotation.identity(len(starts)-1)
    phases = screen.MODES['averaged']
    assert len(phases) == 50
    actual = screen.pitch_curve(prefix,edges,ref,starts,.49,phases)
    indices = np.rint((starts[None, :]+.49+phases[:, None])*200).astype(int)
    expected = np.diff(pitch[indices], axis=1).mean(axis=0)
    np.testing.assert_allclose(np.diff(actual),expected,atol=1e-12)
    assert not np.allclose(actual,screen.pitch_curve(prefix,edges,ref,starts,.49,screen.MODES['center']))


def test_controls_are_disjoint_and_have_ten_supported_windows(monkeypatch):
    root = Path(__file__).resolve().parents[2]
    with (root/'docs/ncar-aircraft-records/motion-match.csv').open() as stream:
        rows = [dict(identity=r['segment_id'],date=r['date'],seconds=int(r['seconds']),native_packets=1000)
                for r in csv.DictReader(stream) if r['compared']=='True']
    monkeypatch.setattr(screen.lag, 'tasks', lambda root: rows)
    targets, controls = screen.inventory(root)
    assert len(targets) == 5 and len(controls) == 6
    assert not set(screen.TARGET_DATES).intersection(r['date'] for r in controls)
    assert sum(len(r['lengths']) for r in controls) == 10
    assert sum(r['limits']['bound_calls'] for r in controls) == 276


def test_all_arms_and_settings_required():
    rows = [dict(seconds=400,arm=a,choice=a,clock=c,shift=s,sampling=m)
            for a in screen.ARMS for c in screen.lag.CLOCKS for s in ('gps_lag','midpoint') for m in screen.MODES]
    assert screen.qualifies(rows,[400])
    rows[0]['choice'] = 'unjudged'
    assert not screen.qualifies(rows,[400])
    with pytest.raises(ValueError,match='incomplete'):
        screen.qualifies(rows[1:], [400])


def test_window_worker_recovers_all_labels_with_fixed_charges():
    n = 5000
    values = np.zeros((n,15))
    values[:,1] = 123+np.arange(1,n+1)*.005
    values[:,2] = .005
    task = dict(native_packets=n,gps_lag_s=.44)
    calls = []

    def reserve(*, bound_calls, bound_steps):
        assert bound_calls == 1 and isinstance(bound_steps,int)
        calls.append(bound_steps)

    rows = screen.window_rows(values,Rotation.identity(25),123.,task,20,reserve)
    assert screen.qualifies(rows,[20])
    assert len(calls) == 27 and sum(calls) == 3*(n+4*51*21)
