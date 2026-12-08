# SPDX-License-Identifier: AGPL-3.0-or-later
"""Run the two preregistered follow-ups after the fixed-globe comparison closes."""
import argparse
import json
from pathlib import Path
import time

from . import ilvis0_receiver_information as audit
from . import ilvis0_recovered_fits as fits
from . import ilvis0_standard_continuation as standard
from .ilvis0_matched_observed_inputs import _write_equal
from .studies.validation_resume import _other_threads


def page(root,folder,lines):
    _write_equal(root/(folder+'RESULT.md'),('\n'.join(lines)+'\n').encode())


def standard_page(root,result):
    lines = ['# What further fitting changed on the three standard-globe tracks','',
        'The earlier fixed-globe endpoint was the starting point on each recording. The two free-globe costs come from the archived low and high starts. A fraction of 100% means the fixed fit closed the entire earlier cost gap. Negative values mean the gap grew.','',
        '| Flight date | New rounds | Original fixed cost | Final fixed cost | Old gap to low / high | Remaining gap to low / high | Gap closed, low / high |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for row in result['cases']:
        history = row['rounds']
        cost = history[-1].get('residual_sum_squares')
        gaps = row['gaps']
        def pair(key,fmt):
            if not gaps:
                return 'unavailable'
            return ' / '.join(format(gaps[start][key],fmt) if gaps[start][key] is not None else 'undefined'
                              for start in ('low','high'))
        lines.append(f"| {row['date']} | {len(history)} | {row['original']:.7g} | "+
            (f'{cost:.7g}' if cost is not None else 'unavailable')+
            f" | {pair('original_gap','.6g')} | {pair('remaining_gap','.6g')} | {pair('fraction_closed','.2%')} |")
    lines.extend(['','The March reference had already met its stopping check and received one repeat. '+
        'The other dates followed the stopping rules used for the earlier free searches.',''])
    for row in result['cases']:
        last = row['rounds'][-1]
        lines.append(f"- {row['date']} ended with {last.get('stopped') or last.get('failure',{}).get('reason','an unavailable fit')}.")
    lines.extend(['','These comparisons describe three particular flight recordings. The free fits also changed turning and rotation, which limits what the remaining gaps say about radius.',
        '','[Fixed plan](PLAN.md) · [Per-round costs, both comparisons and receipts](result.json)'])
    page(root,standard.FOLDER,lines)


def audit_page(root):
    result = json.loads((root/(audit.FOLDER+'result.json')).read_bytes())
    lines = ['# Installation, timing and information on the 11 additional stretches','',
        f"{result['audits_passed']} of {result['intervals']} stretches passed the installation and timing audit. The study completed {result['profiles']} of 88 possible derivative checks and ran zero observed fits.",'',
        '| Flight date and stretch | Installation | Native packets / GPS epochs | Minimum timing margin after latency (s) | Full rank at both cutoffs | Weak settings per check |',
        '| --- | --- | ---: | ---: | ---: | ---: |']
    for r in result['records']:
        a = r['audit']
        head = f"| {r['date']} · {r['segment_id'][:8]} |"
        if a is None:
            lines.append(head+f" {r['outcome'].get('reason','audit failed')} | — | — | — | — |")
            continue
        p = list(r['profiles'].values())
        weak = [sum(v['remaining_at_1e13']<1 for v in x['columns'].values()) for x in p]
        full = sum(x['rank_at_1e10']==x['rank_at_1e13']==x['count'] for x in p)
        prov = a['provenance']
        lines.append(head+f" Message {a['installation']['message_id']} | {prov['native_packets']:,} / {prov['receiver_epochs']} | "+
            f"{min(a['margin_after_latency_s'].values()):.5f} | {full} / 8 | "+
            (f'{min(weak)}–{max(weak)}' if weak else 'unavailable')+' |')
    lines.extend(['','The timing margin is the time left after reserving 0.15 seconds for latency on both clocks. The installation check verified the message in effect at each native packet. Legacy Message 1 mounting angles have an empirically inferred layout.',
        '','A setting is counted as weak here when a full normalized unit changes the weighted GPS residual by less than one unit after other settings compensate at the finer cutoff. The assumed GPS errors and the derivatives at one starting point limit the interpretation.',
        '','[Fixed plan](PLAN.md) · [Installation details, timing, parameter sensitivities and receipts](result.json)'])
    page(root,audit.FOLDER,lines)


def fit_page(root):
    result = json.loads((root/(fits.FOLDER+'result.json')).read_bytes())
    records = result['intervals']
    cases = [f for r in records for f in r['fits']]
    qualified = sum(r.get('agreement',{}).get('qualified',False) for r in cases)
    judged = sum(r['comparison']['conditional_shape_preference']!='unresolved' for r in records)
    lines = ['# Primary and repeat fits on the 16 recovered stretches','',
        f"The campaign sealed {result['primary_tasks']} primary tasks and {result['repeat_tasks']} repeat tasks. Across 128 pairs, {qualified} met all convergence, cost and predicted-track checks. The complete comparison could be judged on {judged} of 16 stretches.",'',
        '| Flight date | Recorder coverage | GPS motion | Qualified pairs | Shape comparison |',
        '| --- | --- | --- | ---: | --- |']
    for r in sorted(records,key=lambda r:r['date']):
        n = sum(f.get('agreement',{}).get('qualified',False) for f in r['fits'])
        lines.append(f"| {r['date']} | "+('Additional leg' if r['additional_leg'] else 'Overlapping recorder')+
            ' | '+('Outside reference range' if r['motion_exception'] else 'Inside reference range')+
            f" | {n} / 8 | {r['comparison']['conditional_shape_preference']} |")
    lines.extend(['','Each pair had to agree within one centimetre RMS on each axis and within the published relative cost tolerance. Both fits had to pass their stationarity checks. Each shape comparison needed both processing assumptions. The saved tables give field differences only where the globe passed that comparison, and retain the disc with the specified field as a control.',
        '','Two legs add flight time. Fourteen are second recordings of flight time already studied. The results are conditional on the clock, calibration bounds and GPS errors assumed in the fits.',
        '','[Fixed plan](PLAN.md) · [All model costs, repeats, failures, comparisons and receipts](result.json)'])
    page(root,fits.FOLDER,lines)


def run(root, *, wait):
    first = root/(standard.FOLDER+'result.json')
    deadline = time.monotonic()+14*86400
    while wait and not first.exists() and time.monotonic()<deadline:
        time.sleep(60)
    if not first.is_file():
        raise ValueError('fixed-globe study has not closed')
    comparison = standard.campaign(root,'report')
    standard_page(root,comparison)
    print(json.dumps(dict(phase='standard',dates=comparison['complete_dates'])),flush=True)
    action = 'run' if wait else 'report'
    audit_result = audit.campaign(root,action,_other_threads(root,1) if wait else 0)
    audit_page(root)
    print(json.dumps(dict(phase='audit',**audit_result)),flush=True)
    result = fits.campaign(root,action,_other_threads(root,2) if wait else 0)
    fit_page(root)
    print(json.dumps(dict(phase='fits',**result)),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('run','report'))
    run(Path.cwd(),wait=parser.parse_args().action=='run')
