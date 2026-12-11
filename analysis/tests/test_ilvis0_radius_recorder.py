# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np
import gzip
import json
from contextlib import nullcontext

from lll import ilvis0_radius_recorder as study


def test_rising_falling_constant_and_common_motion_with_mounting():
    dt = .005
    duration = 400.
    ends = np.arange(1, int(duration/dt)+1)*dt
    t = ends-dt/2
    aircraft = np.column_stack([5*np.sin(t*.5), 4*np.cos(t*.8), 3*np.sin(t*1.7)])
    rotation = np.array([[0., -1., 0.], [1., 0., 0.], [0., 0., 1.]])
    offset = [1., -2., .5]

    def stream(rate):
        return study.clock.PacketRates(ends, np.full(ends.shape, dt), rate*dt)

    for label, amplitude, common in [('rising', .125, False), ('falling', -.125, False),
                                     ('constant', 0., False), ('constant', .125, True)]:
        pitch = amplitude*(2*t/duration-1)
        left = aircraft.copy()
        left[:, 1] += pitch
        right = (left if common else aircraft) @ rotation + offset
        pair = (stream(left), stream(right))
        aligned = study.clock.compare(*pair, duration=duration, width=1., reserve=lambda: None)
        scores = study.minute_scores(*pair, duration, 1., aligned)
        assert scores['minutes'] == 3
        for row in scores['alignments'].values():
            assert row['preferred'] == label
            assert row['meets_scale'] == (label != 'constant')


def test_missing_minutes_and_disagreeing_settings_abstain():
    dt = .005
    ends = dt*np.arange(1, 32_001)
    packets = study.clock.PacketRates(ends, np.full(len(ends), dt), np.zeros((len(ends), 3)))
    scores = study.minute_scores(packets, packets, 160., 1., {'status': 'unresolved_zero_shift_alignment'})
    assert scores == {'minutes': 1, 'alignments': {}}
    rows = [dict(clock=c, width_s=w, minutes=dict(alignments={
        key: dict(meets_scale=True, preferred='rising') for key in ('zero', 'shifted')}))
        for c in study.clock.CLOCKS for w in study.clock.WIDTHS]
    assert study.sensitivity_direction(rows) == 'rising'
    assert study.sensitivity_direction(rows[:-1]) is None
    rows[0]['minutes']['alignments']['zero']['preferred'] = 'falling'
    assert study.sensitivity_direction(rows) is None


def test_worker_reserves_every_operation(tmp_path, monkeypatch):
    dt = .005
    ends = dt*np.arange(1, 32_001)
    rates = np.column_stack([np.cos(ends), np.sin(.5*ends), np.cos(.7*ends)])
    layout = dict(begin=0., end=160., sides=[dict(original=k, segment=dict(signature='checked'))
                                             for k in ('left', 'right')])
    path = tmp_path/'layout.gz'
    path.write_bytes(gzip.compress(json.dumps(layout).encode()))

    class Context:
        manifest = {'scope': study.SCOPE}
        calls = steps = 0

        def charge(self, *, bound_calls, bound_steps):
            assert bound_calls == 1
            self.calls += bound_calls
            self.steps += bound_steps

        def input_path(self, key):
            return path

        def save(self, name, value):
            assert name == 'comparison.json' and len(value['rows']) == 4

    def sources(context, layout):
        for segment, sha in zip(study.prior.SEGMENTS, study.prior.ORIGINAL_HASHES, strict=True):
            context.charge(bound_calls=1, bound_steps=study.clock.MAX_PACKETS)
            provenance = dict(segment_id=segment, source_sha256=sha, first_packet_offset=0)
            yield 0, provenance, rates*dt, {c:(ends, np.full(len(ends), dt)) for c in study.clock.CLOCKS}

    monkeypatch.setattr(study.motion, 'streams', sources)
    monkeypatch.setattr(study.ilvis0, 'open_source', lambda path: nullcontext(None))
    monkeypatch.setattr(study, 'verified_mount', lambda *args: {'usable': True})
    context = Context()
    result = study._evaluate(study.TASK, context)
    assert result['passed'] and result['sensitivity_direction'] is None
    assert (context.calls, context.steps) == (study.LIMITS['bound_calls'], study.LIMITS['bound_steps'])
