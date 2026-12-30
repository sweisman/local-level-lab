# SPDX-License-Identifier: AGPL-3.0-or-later
"""Audit C06–C09 receipts and export the paired results without refitting."""
import argparse
import csv
import io
from statistics import mean, median

from .flight_rotation_report import ROOT, read, picture, BLUE, INK, GREY, ORANGE
from .studies.artifacts import digest, encoded


def verified():
    phases = {k:read('rotation-'+k) for k in ('gyro','link','check','frame')}
    def check(phase,key,name):
        if phases[phase]['inputs'][key] != digest((ROOT/name).read_bytes()):
            raise ValueError('source differs: '+name)
    check('check','training','rotation-link-results.json')
    check('gyro','inventory','rotation-results.json')
    check('gyro','readout','rotation-force-results.json')
    for name in phases:
        check(name,'recovery','rotation-recovery-request.json')
        check(name,'recovery_tests','rotation-recovery-tests.xml')
    if phases['link']['sources'][str(ROOT/'rotation-check-plan.md')] != phases['check']['inputs']['plan']:
        raise ValueError('held test policy changed')
    return {k:{key:r['data'] for key,r in v['results'].items()} for k,v in phases.items()}


def audit(phases):
    gyro, train, test, frame = [phases[k] for k in ('gyro','link','check','frame')]
    if [len(x) for x in (gyro,train,test,frame)] != [27,146,72,20]:
        raise ValueError('incomplete study inventory')
    if len({r['group'] for r in gyro.values()}) != 27:
        raise ValueError('repeated recording group')
    records = []
    for key,r in gyro.items():
        for clock, rows in r['clocks'].items():
            neg, zero, pos = rows
            if ([a['rate_dph'] for a in rows] != [-12.,0.,12.]
                    or any(a['max_matrix_error'] >= 1e-9 or
                           abs(a['expected_deg']-a['separation_deg']) >= 1e-8 for a in rows)):
                raise ValueError('unsuccessful angular replay')
            records.append(dict(segment=key,group=r['group'],clock=clock,packets=r['provenance']['native_packets'],
                separation_deg=pos['separation_deg'], max_error=max(a['max_matrix_error'] for a in rows),
                right_mps2=mean(p[0] for p in pos['right_up_mps2']),
                up_mps2=mean(p[1] for p in pos['right_up_mps2'])))
    nominal = [r for r in records if r['clock']=='nominal']
    stats = dict(packets=sum(a['packets'] for a in nominal),
            separation_deg=[min(a['separation_deg'] for a in nominal),max(a['separation_deg'] for a in nominal)],
            max_error=max(a['max_error'] for a in records),
            median_abs_right_mps2=median(abs(a['right_mps2']) for a in nominal),
            median_abs_up_mps2=median(abs(a['up_mps2']) for a in nominal))
    scores = []
    for case,r in test.items():
        g, f = [train[case+'-'+k] for k in ('gyro','force')]
        if (g['coefficients'][:3]!=r['gyro_dph'] or f['coefficients'][:3]!=r['force_dph']
                or (g['passed'] and f['passed'])!=r['recovered']
                or (r['recovered'] and r['correct'])!=r['passed']):
            raise ValueError('training and prediction evidence differ')
        row = dict(case=case, error=r['error'], expected=r['expected'], consistent=r['consistent'],
                   recovered=r['recovered'], passed=r['passed'])
        for label, values in [('gyro',g),('force',f)]:
            row[label+'_pass'] = values['passed']
            row[label+'_error_dph'] = values['max_error_dph']
            for k,v in zip(('north','east','down'), values['coefficients'][:3],strict=True):
                row[label+'_'+k+'_dph'] = v
        row['difference_dph'] = r['difference_dph']
        for k in ('gyro','force','zero','reverse'):
            row[k+'_rms_mm_s2'] = 1000*r['rms'][k]['vector']
        scores.append(row)
    stats['controls'] = {}
    for error in ('exact','small','stress','shared'):
        group = [r for r in scores if r['error']==error]
        stats['controls'][error] = dict(count=len(group),recovered=sum(r['recovered'] for r in group),
            passed=sum(r['passed'] for r in group),positive=sum(r['expected'] for r in group),
            false_positive=sum(r['consistent'] and not r['expected'] for r in group),
            false_negative=sum(not r['consistent'] and r['expected'] for r in group),
            max_matched_error_mm_s2=max(r['gyro_rms_mm_s2'] for r in group if r['expected']))
    stats['frame'] = dict(passed=sum(r['passed'] for r in frame.values()),
        max_factor_error=max(abs(r['multiplier']-2) for r in frame.values() if r['multiplier'] is not None),
        max_clean_prediction_error=max(r['max_held_mps2'] for r in frame.values() if not r['contaminated']))
    return stats,records,scores


def plot(test):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1,3,figsize=(12,4.85),sharex=True,sharey=True)
    fig.subplots_adjust(left=.065, right=.975, top=.67, bottom=.19, wspace=.13)
    fig.text(.02,.925,'Can a gyro predict a later accelerometer reading?',fontsize=17,weight='bold',color=INK)
    fig.text(.02,.861,'Generated data  /  8 later passes per panel  /  Downward component of extra support',
             fontsize=11,color=GREY)
    for ax,key,title in zip(axes,('equal-small-0','reverse-small-0','null-shared-0'),
            ('Matching signals','Reversed force signal','True zero, shared error'),strict=True):
        r = test[key]
        x = range(1,9)
        for offset,label,name,color in [(-.12,'predicted_ned','Gyro prediction',BLUE),
                                        (.12,'measured_ned','Accelerometer',ORANGE)]:
            ax.bar([i+offset for i in x], [v[2]*1000 for v in r[label]],width=.23,color=color,label=name)
        ax.grid(axis='y', color='#dce6ed',linewidth=.7)
        ax.set_axisbelow(True)
        ax.axhline(0,color=INK,linewidth=.8)
        ax.set_xticks(range(1,9))
        ax.set_ylim(-21,21)
        ax.set_yticks([-20,-10,0,10,20])
        ax.tick_params(colors=INK,length=0,pad=6)
        ax.spines[:].set_visible(False)
        ax.set_title(title,fontsize=12,color=INK,weight='bold',pad=12)
        ax.set_xlabel('Later pass',color=GREY,labelpad=9)
    axes[0].set_ylabel('mm/s²',color=GREY)
    fig.legend(*axes[0].get_legend_handles_labels(),ncol=2,loc='center left',
               bbox_to_anchor=(.01,.795),frameon=False,labelcolor=INK)
    return picture(fig,plt)


def render():
    data = verified()
    stats,gyro,scores = audit(data)
    for name,rows in [('rotation-gyro-replay.csv',gyro),('rotation-predictions.csv',scores)]:
        stream = io.StringIO()
        writer = csv.DictWriter(stream, fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        yield name, stream.getvalue().encode()
    yield 'rotation-prediction-summary.json',encoded(stats)
    yield 'rotation-prediction.png',plot(data['check'])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args = parser.parse_args()
    for name, value in render():
        path = ROOT/name
        if args.write:
            path.write_bytes(value)
        elif path.read_bytes()!=value:
            raise ValueError('derived output differs: '+name)
        print(name,digest(value))
