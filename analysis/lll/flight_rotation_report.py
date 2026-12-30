# SPDX-License-Identifier: AGPL-3.0-or-later
"""Render the sealed rotation studies. No worker launch, fitting or raw file access."""
from collections import Counter
import csv
import io
import json
from pathlib import Path
from statistics import mean, median

from . import flight_evidence as evidence
from .flight_review import DOC
from .flight_rotation import gates
from .studies.artifacts import digest, encoded

ROOT = Path(DOC)
INK, BLUE, TEAL, ORANGE, GREY = '#152f4b', '#2054af', '#007463', '#b34916', '#61758c'


def read(name):
    bundle, _ = evidence.inventory(False, False, name)
    receipt = json.loads(bundle.with_suffix('.json').read_bytes())
    evidence.verify(bundle, receipt, study=name)
    data = json.loads((ROOT/(name+'-results.json')).read_bytes())
    if any('error_type' in r['result'] or r['result']['observed_fit_starts'] for r in data['results'].values()):
        raise ValueError('technical error or unexpected fit')
    return data


def summaries(control, survey):
    results = control['results']
    inventory = results['inventory']['data']['rows']
    if (set(survey['results']) != {r['segment'] for r in inventory}
            or survey['inputs']['controls'] != digest((ROOT/'rotation-results.json').read_bytes())
            or not results['guidance']['result']['passed']):
        raise ValueError('coverage or control evidence mismatch')
    out = []
    for r in inventory:
        obs = survey['results'][r['segment']]['data']
        p = obs['provenance']
        if p['source_sha256'] != r['source'] or p['segment_id'] != r['segment'] or p['group1_observations_used']:
            raise ValueError('wrong observation source')
        w = obs['clocks']['nominal']
        h = obs['clocks']['header']
        row = {k:r[k] for k in ('group','date','segment','representative','direction','imu','speed','east','latitude')}
        out.append(dict(row, windows=len(w), packets=p['native_packets'],
            measured=mean(x['measured_mps2'] for x in w),
            header=mean(x['measured_mps2'] for x in h),
            max_clock_delta=max(abs(x['measured_mps2']-y['measured_mps2']) for x,y in zip(w,h,strict=True)),
            conventional=mean(x['candidates']['together'][2] for x in w),
            zero=mean(x['candidates']['together'][1] for x in w),
            right=mean(x['right_mps2'] for x in w), up=mean(x['up_mps2'] for x in w),
            tilt_deg=mean(x['direction_change_deg'] for x in w),
            lateral_signal=mean(abs(x['candidates']['lateral'][2]-x['candidates']['lateral'][1]) for x in w)))
    reps = [r for r in out if r['representative']]
    if len({r['group'] for r in reps}) != len(reps) or len(reps) != 27:
        raise ValueError('one representative per group required')
    stats = gates(results)
    stats.update(packets=sum(r['packets'] for r in out), windows=sum(r['windows'] for r in out),
        representative_windows=sum(r['windows'] for r in reps),
        directions=Counter(r['direction'] for r in out),
        representative_directions=Counter(r['direction'] for r in reps),
        peak_clock_difference=max(r['max_clock_delta'] for r in out),
        median_abs_difference=median(abs(r['measured']-r['conventional']) for r in reps),
        medians={key:median(abs(r[key]) for r in reps) for key in ('right','up','tilt_deg','lateral_signal')})
    stats['controls'] = {}
    for label, noisy in [('clean',False),('perturbed',True)]:
        subset = [r['data'] for k,r in results.items() if k.startswith('truth-') and r['data']['noisy']==noisy]
        stats['controls'][label] = {c:Counter('correct' if s['passed'] else
            'tie' if s['winner'] is None else 'wrong' for s in [r['scores'][c] for r in subset])
            for c in stats['correct']}
    guide = results['guidance']['data']
    stats['guidance'] = {}
    for mode in ('open', 'explicit', 'feedback', 'both'):
        for wind in (False,True):
            rows = [x for x in guide if x['mode']==mode and x['gust']==wind]
            stats['guidance'][mode+('-wind' if wind else '-calm')] = dict(count=len(rows),
                final=max(abs(r['final_m']) for r in rows), peak=max(r['peak_m'] for r in rows))
    return stats, out


def chart(plt, title, subtitle, *, height=4.8):
    fig, ax = plt.subplots(1,2,figsize=(11,height))
    fig.subplots_adjust(top=1-1.43/height, bottom=.68/height, left=.085, right=.975, wspace=.28)
    fig.text(.022, 1-.3/height, title, weight='bold', color=INK, fontsize=16)
    fig.text(.022, 1-.59/height, subtitle, color=GREY, fontsize=11)
    for a in ax:
        a.grid(axis='y',color='#d8e1ee',linewidth=.7)
        a.set_axisbelow(True)
        a.spines[['top','right','left']].set_visible(False)
        a.spines['bottom'].set_color('#a9bad2')
        a.tick_params(length=0,pad=6)
    return fig, ax


def picture(fig, plt):
    out = io.BytesIO()
    fig.savefig(out, format='png', dpi=165, metadata={'Software':'Local Level Lab'})
    plt.close(fig)
    return out.getvalue()


def plots(control, reps):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'text.color':INK,'axes.labelcolor':GREY,'xtick.color':INK,
                         'ytick.color':INK,'font.size':10,'axes.titleweight':'bold'})
    data = control['results']['guidance']['data']
    fig, ax = chart(plt, 'How far does a simulated aircraft drift?',
        'Northbound at 250 m/s, 45° N. Same rotation in all four cases. Both panels use calm air.')
    for mode, name, color, side, ls in [('open','No steering',INK,0,'-'),
            ('explicit','Explicit only',ORANGE,1,'--'),('feedback','Feedback only',TEAL,1,'-'),
            ('both','Both',BLUE,1,'-.')]:
        row, = [x for x in data if (x['latitude'],x['speed'],x['course'],x['field'],x['gust'],x['mode'])
                == (45,250,0,1,False,mode)]
        ax[side].plot(range(0,301,10),[p[0] for p in row['history']],color=color,label=name,lw=2.4,ls=ls)
    for a, title in zip(ax, ('No steering  ·  metres right of track', 'With steering  ·  enlarged scale (m)'),strict=True):
        a.set_title(title,loc='left',pad=12,fontsize=11)
        a.set_xlabel('Seconds',labelpad=8)
        a.set_xlim(0,300)
        a.legend(frameon=False,loc='upper left')
    yield 'rotation-guidance.png', picture(fig, plt)

    fig, ax = chart(plt,'What changes when the aircraft reverses course?',
        'Predicted extra upward support on generated flights. Each point is one 60-second window.')
    for a, lat in zip(ax, (-60,45),strict=True):
        for heading, label, color, marker in [(90,'East',ORANGE,'o'),(270,'West',BLUE,'s'),(0,'North',GREY,'^')]:
            row, = [r['data'] for k,r in control['results'].items() if k.startswith('truth-') and
                    tuple(r['data'][key] for key in ('latitude','course','sign','noisy')) == (lat,heading,1,False)]
            a.plot([x['center_s'] for x in row['windows']],[1000*x['up_mps2'] for x in row['windows']],
                   color=color,marker=marker,lw=2,label=label)
        a.set_title(('60° S' if lat<0 else '45° N')+'  ·  220 m/s',loc='left',pad=12)
        a.set_ylim(-28,28)
        a.set_xticks([30,90,150,210])
        a.set_xlabel('Seconds',labelpad=8)
        a.set_ylabel('mm/s²')
    ax[0].legend(frameon=False,ncol=3,loc='center',bbox_to_anchor=(1.62,1.15))
    yield 'rotation-reversal.png', picture(fig, plt)

    reps = sorted(reps,key=lambda r:r['east'])
    fig, ax = chart(plt,'Total force on the 27 representative stretches',
        'Each point averages one stretch. Ordered by eastward speed. No fitted offset or scale.')
    x = range(1,28)
    for key,label,color,symbol in [('conventional','Prediction',BLUE,'o'),('measured','Recorded',ORANGE,'x')]:
        ax[0].scatter(x,[r[key] for r in reps],color=color,label=label,marker=symbol,s=29)
    ax[0].set_title('Force per unit mass  ·  m/s²',loc='left',pad=12,fontsize=11)
    ax[0].legend(frameon=False,ncol=2,loc='center',bbox_to_anchor=(.73,1.25))
    ax[1].bar(x,[1000*(r['measured']-r['conventional']) for r in reps],color=TEAL,width=.7)
    ax[1].axhline(0,color=INK,lw=.8)
    ax[1].set_title('Recorded minus prediction  ·  mm/s²',loc='left',pad=12,fontsize=11)
    for a in ax:
        a.set_xticks([1,5,10,15,20,25,27])
        a.set_xlabel('Stretch in order of eastward speed', labelpad=8)
    yield 'rotation-archive.png', picture(fig, plt)


def render():
    control, survey = read('rotation'), read('rotation-force')
    stats, rows = summaries(control, survey)
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=rows[0].keys(),lineterminator='\n')
    writer.writeheader()
    writer.writerows(sorted(rows,key=lambda r:r['east']))
    yield 'rotation-stretches.csv', out.getvalue().encode()
    yield 'rotation-summary.json', encoded(stats)
    yield from plots(control, [r for r in rows if r['representative']])


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args = parser.parse_args()
    for name, value in render():
        target = ROOT/name
        if args.write:
            target.write_bytes(value)
        elif target.read_bytes() != value:
            raise ValueError('derived report differs: '+name)
        print(name, digest(value))
