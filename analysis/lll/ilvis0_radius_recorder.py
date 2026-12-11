# SPDX-License-Identifier: AGPL-3.0-or-later
"""Relative pitch drift on the source-bound 24 October recorder pair."""
import argparse
import gzip
import json
import math
from pathlib import Path

import numpy as np

from . import applanix, ilvis0
from . import ilvis0_fit_phases as phases
from . import ilvis0_paired_gyro_clock as clock
from . import ilvis0_paired_gyro_intervals as prior
from . import ilvis0_paired_gyro_motion as motion
from . import ilvis0_review_study as review
from .ilvis0_matched_observed_inputs import _write_equal
from .ilvis0_receiver_information import verified_mount
from .ilvis0_stretch_analytics import DPH
from .studies import recoverable
from .studies.artifacts import digest, encoded, safe_path


ID = 'ilvis0-radius-recorder-v2'
SCOPE = 'Relative pitch change across the 24 October 2009 NASA recorder pair'
FOLDER = 'docs/ilvis0-radius-recorder/'
ADAPTER = 'analysis/lll/ilvis0_radius_recorder.py'
TEST = 'analysis/tests/test_ilvis0_radius_recorder.py'
REQUIRED = (*clock.TESTS, 'test_rising_falling_constant_and_common_motion_with_mounting',
            'test_missing_minutes_and_disagreeing_settings_abstain', 'test_worker_reserves_every_operation')
LAYOUT = FOLDER+'layout.json.gz'
LAYOUT_SHA = '1a6a279e2d967a84d2dc108fd9425e165c08983db9952d037d8a0e0f6fc52939'
LIMITS = dict(clock.LIMITS, bound_calls=clock.LIMITS['bound_calls']+6,
              bound_steps=4*clock.MAX_PACKETS)
TASK = dict(identity=prior.LEG, input_key='layout', limits=LIMITS)


def inputs(root):
    raw = gzip.decompress((root/LAYOUT).read_bytes())
    if digest(raw) != LAYOUT_SHA:
        raise ValueError('24 October source-binding layout required')
    layout = json.loads(raw)
    selected = {'layout': LAYOUT}
    for side in layout['sides']:
        key = side['original']
        record = side['context']
        source = f"data/ilvis0-ready/{record['task_id']}/decoded/{record['filename']}.gz"
        if digest(safe_path(root, source).read_bytes()) != layout['compressed_shas'][key]:
            raise ValueError('original paired source differs: '+key)
        selected[key] = source
    return selected


def minute_scores(left, right, duration, width, comparison):
    """Use the same later complete minutes for both fixed earlier alignments."""
    starts = width*np.arange(math.floor(duration/width))
    margin = max(clock.SHIFTS)
    _, later = clock.split_windows(starts, width, duration, margin)
    coverage = left.coverage(starts, width) >= clock.WINDOW_SUPPORT
    for shift in clock.SHIFTS:
        coverage &= right.coverage(starts+shift, width) >= clock.WINDOW_SUPPORT
    count = round(60/width)
    slots = np.flatnonzero(later)
    groups = []
    for start in range(0, len(slots)-count+1, count):
        group = slots[start:start+count]
        if coverage[group].all():
            groups.append(group)
    if len(groups) < 3 or comparison['status'] != 'scored':
        return dict(minutes=len(groups), alignments={})
    times = np.array([starts[g[0]]+30 for g in groups])
    indices = np.concatenate(groups)
    target = left.windows(starts[indices], width)[0]
    ramp = .2*(times-times.mean())/duration
    scores = {}
    for label, shift in (('zero', 0.), ('shifted', comparison['shift_s'])):
        fixed = comparison['later'][label]
        source = right.windows(starts[indices]+shift, width)[0]
        pitch = (target - source @ np.asarray(fixed['rotation']).T - fixed['offset_dph'])[:, 1]
        means = pitch.reshape(len(groups), count).mean(axis=1)
        centered = means-means.mean()
        errors = {name: float(np.sqrt(np.mean((centered-sign*ramp)**2)))
                  for name, sign in (('constant', 0), ('rising', 1), ('falling', -1))}
        best, second, _ = sorted(errors, key=errors.get)
        winner = best if errors[second]-errors[best] > 1e-12 else 'tie'
        mean_pitch = fixed['mean_dph'][1]
        eligible = ((winner == 'rising' and mean_pitch >= .1) or
                    (winner == 'falling' and mean_pitch <= -.1))
        scores[label] = dict(mean_pitch_dph=mean_pitch, minute_pitch_dph=means.tolist(),
                             rms_dph=errors, preferred=winner, meets_scale=eligible)
    return dict(minutes=len(groups), centers_s=times.tolist(), alignments=scores)


def sensitivity_direction(rows):
    expected = {(c, w, s) for c in clock.CLOCKS for w in clock.WIDTHS for s in ('zero','shifted')}
    scores = {(row['clock'],row['width_s'],name): item for row in rows
              for name,item in row['minutes']['alignments'].items()}
    if set(scores) == expected and all(item['meets_scale'] for item in scores.values()):
        directions = {item['preferred'] for item in scores.values()}
        if len(directions) == 1:
            return directions.pop()
    return None


def _evaluate(task, context):
    if context.manifest['scope'] != SCOPE or task['identity'] != prior.LEG or task['limits'] != LIMITS:
        raise ValueError('fixed 24 October recorder check required')
    layout = json.loads(gzip.decompress(context.input_path('layout').read_bytes()))
    sources = list(motion.streams(context, layout))
    clocks = {name: [] for name in clock.CLOCKS}
    records = []
    for i, (_, provenance, angles, timing) in enumerate(sources):
        side = layout['sides'][i]
        if (provenance['segment_id'], provenance['source_sha256']) != (prior.SEGMENTS[i], prior.ORIGINAL_HASHES[i]):
            raise ValueError('original segment identity differs')
        # Extraction already required the identical signature on every selected packet.
        context.charge(bound_calls=1, bound_steps=clock.MAX_PACKETS)
        with ilvis0.open_source(context.input_path(side['original'])) as raw:
            mount = verified_mount(applanix.frames(raw), [provenance['first_packet_offset']], side['segment']['signature'])
        records.append(dict(provenance=provenance, installation=mount))
        for name, (ends, dt) in timing.items():
            clocks[name].append(clock.PacketRates(ends, dt, angles*DPH))
    duration = layout['end']-layout['begin']
    rows = []
    for name, pair in clocks.items():
        for width in clock.WIDTHS:
            result = clock.compare(*pair, duration=duration, width=width,
                                   reserve=lambda: context.charge(bound_calls=1, bound_steps=0))
            context.charge(bound_calls=1, bound_steps=0)
            minutes = minute_scores(*pair, duration, width, result)
            rows.append(dict(clock=name, width_s=width, clock_comparison=result, minutes=minutes))
    context.save('comparison.json', dict(records=records, rows=rows, overlap_utc_week_s=[layout['begin'],layout['end']]))
    return dict(passed=True, sensitivity_direction=sensitivity_direction(rows), earth_model_fits=0,
                reserved_outcome_reads=0, scientific_decision='abstain')


evaluate = recoverable.guarded(_evaluate)


def campaign(root, action):
    if action in ('request', 'prepare'):
        plan = FOLDER+'PLAN.md'
        sources = review.code_sources(root, ADAPTER, TEST, clock.TEST, plan)
        qualification = FOLDER+'qualification.json'
        if action == 'request':
            return review.request(root, sources=sources, output=qualification, report=FOLDER+'tests.xml')
        return review.prepare(root, identity=ID, scope=SCOPE, adapter=ADAPTER, plan=plan, sources=sources,
                              qualification=qualification, tests=REQUIRED, inputs=inputs(root), tasks=[TASK], wall_s=180)
    row = phases.finish_phase(root, ID, tasks=[TASK], reserved=0, execute=action=='run')[prior.LEG]
    result = dict(outcome=row['result'], receipt=row['envelope_sha256'], charged=row['charged'])
    if result['outcome']['passed']:
        result['comparison'] = phases.artifact(root, row, 'comparison.json')
        if row['charged'] != LIMITS or sensitivity_direction(result['comparison']['rows']) != row['result']['sensitivity_direction']:
            raise ValueError('charge or sensitivity readback differs')
    _write_equal(root/(FOLDER+'result.json'), encoded(result))
    return result['outcome']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('request','prepare','run','report'))
    print(json.dumps(campaign(Path.cwd(), parser.parse_args().action)))
