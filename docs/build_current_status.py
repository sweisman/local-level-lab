# SPDX-License-Identifier: AGPL-3.0-or-later
"""Publish one status snapshot from sealed metadata; no originals or numerical work."""
import argparse
import csv
import gzip
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'analysis'))
from lll.studies.readers import read as evidence_read
FINDINGS='docs/ilvis0-current-findings-20261015'
START='<!-- current-status:start -->'
END='<!-- current-status:end -->'
PAGES=('README.md','docs/ILVIS0.md','docs/ANALYSIS_ROADMAP.md')


def sha_bytes(data): return hashlib.sha256(data).hexdigest()


def sha(path):
    path=Path(path)
    if not path.is_file() and path.is_relative_to(ROOT):
        return sha_bytes(evidence_read(ROOT,str(path.relative_to(ROOT))))
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''): digest.update(chunk)
    return digest.hexdigest()


def public_path(root,name):
    path=Path(name)
    if path.is_absolute() or '..' in path.parts: raise ValueError('invalid evidence path')
    # Published copies make checks reproducible in a clean public checkout.
    if path.parts[:1]==('data',): path=Path('docs',*path.parts[1:])
    result=root/path
    if not result.resolve().is_relative_to(root.resolve()): raise ValueError('invalid evidence path')
    return result


def verify_inputs(root,inputs):
    for name,digest in inputs.items():
        path=public_path(root,name)
        try:actual=sha(path)
        except FileNotFoundError as error:
            raise ValueError('missing evidence: '+name) from error
        if actual!=digest:
            if Path(name).suffix in ('.py','.c','.cc','.cpp','.cxx','.hpp','.h') and name.startswith(('analysis/','docs/')):
                from lll.studies.source_versions import read_source
                # A historical receipt binds its historical source bytes,
                # rather than whichever library version is installed today.
                actual=sha_bytes(read_source(root,name,digest))
            if actual!=digest: raise ValueError('evidence hash mismatch: '+name)


def summarize(rows):
    tally=dict(globe=0,flat=0,unresolved=0,ambiguous=0);seen=set();background=0;seconds=0.
    cohorts = {
        label: dict(completed=0, repeat_pass=0, repeat_unknown=0, repeat_other=0)
        for label in ('Original pass', 'Later numerical studies')
    }
    for row in rows:
        sid=row['segment_id'];shape=row['shape_preference'];flag=row['specified_background_preferred']
        if sid in seen or shape not in tally or flag not in ('True','False'):
            raise ValueError('invalid or duplicate stretch disposition')
        if flag=='True' and shape!='globe': raise ValueError('background comparison requires globe')
        seen.add(sid);tally[shape]+=1;background+=flag=='True';seconds+=float(row['duration_s'])
        origin = row.get('result_origin', '')
        if shape in ('flat', 'globe', 'ambiguous') and (
                origin == 'original_first_pass' or
                origin.startswith(('completed_', 'qualified_'))):
            label = 'Original pass' if origin == 'original_first_pass' else 'Later numerical studies'
            cohort = cohorts[label]
            cohort['completed'] += 1
            status = row.get('latest_repeat_status', '')
            if status == 'passed':
                cohort['repeat_pass'] += 1
            elif status in ('', 'not_saved_or_not_scheduled'):
                cohort['repeat_unknown'] += 1
            else:
                cohort['repeat_other'] += 1
    return dict(tally=tally,total=len(seen),background=background,minutes=seconds/60,
                imu_types=sorted({r['imu_type'] for r in rows}),cohorts=cohorts)


def with_repeat_evidence(rows, analytics):
    by_id = {row['segment_id']: row for row in analytics}
    if len(by_id) != len(analytics) or set(by_id) != {row['segment_id'] for row in rows}:
        raise ValueError('repeat evidence does not match the verified stretch set')
    for row in rows:
        audited = by_id[row['segment_id']]
        for field in ('shape_preference', 'result_origin', 'specified_background_preferred'):
            if row[field] != audited[field]:
                raise ValueError('repeat evidence differs from verified disposition')
    return [dict(row, latest_repeat_status=by_id[row['segment_id']]['latest_repeat_status'])
            for row in rows]


def verified_cost_contrasts(analytics):
    """Count matched costs from the hash-verified companion ledger."""
    cases = ('bias1_unsubtracted', 'bias1_profiled_removal')
    models = ('sphere_rotating', 'sphere_still', 'flat_still')
    field_globe = zero_field_disc = 0
    for row in analytics:
        costs = [[float(row[f'{case}__{model}__cost']) for model in models]
                 for case in cases]
        if any(not math.isfinite(value) or value < 0. for case in costs for value in case):
            raise ValueError('finite nonnegative matched costs required')
        field_globe += all(field < min(still, disc) for field, still, disc in costs)
        zero_field_disc += all(disc < still for _, still, disc in costs)
    return dict(field_globe=field_globe, zero_field_disc=zero_field_disc)


def verified_shape_margin(analytics):
    """Smallest disc cost over the better globe cost, across stretches and cases."""
    cases = ('bias1_unsubtracted', 'bias1_profiled_removal')
    models = ('sphere_rotating', 'sphere_still', 'flat_still')
    ratios = []
    for row in analytics:
        for case in cases:
            field, still, disc = (float(row[f'{case}__{model}__cost']) for model in models)
            best = min(field, still)
            if not all(math.isfinite(value) for value in (field, still, disc)) or best <= 0.:
                return None
            ratios.append(disc/best)
    return min(ratios) if ratios else None


def load_snapshot(root,findings=FINDINGS):
    directory=root/findings
    receipt=json.loads((directory/'findings-receipt.json').read_text())
    verify_inputs(root,receipt['inputs']);verify_inputs(root,receipt['sources'])
    verify_inputs(root,{findings+'/'+name:digest for name,digest in receipt['artifacts'].items()})
    if 'publication_builder' in receipt:
        path=public_path(root,receipt['publication_builder'])
        if sha(path) != receipt['sources'][receipt['publication_builder']]:
            raise ValueError('executed publication builder differs from the sealed source')
        spec=importlib.util.spec_from_file_location('current_publication',path)
        publication=importlib.util.module_from_spec(spec);spec.loader.exec_module(publication)
        expected=publication.verified_rows(root)
        with (directory/'current-stretches.csv').open(newline='') as stream: rows=list(csv.DictReader(stream))
        if rows!=expected: raise ValueError('current inventory differs from sealed result ledgers')
        contrasts = margin = None
        if 'stretch-analytics.csv' in receipt['artifacts']:
            with (directory/'stretch-analytics.csv').open(newline='') as stream:
                analytics = list(csv.DictReader(stream))
            rows = with_repeat_evidence(rows, analytics)
            contrasts = verified_cost_contrasts(analytics)
            margin = verified_shape_margin(analytics)
        snapshot=summarize(rows)
        snapshot['cost_contrasts'] = contrasts
        snapshot['shape_margin'] = margin
        if snapshot['tally']!=receipt['tally']: raise ValueError('current tally differs from sealed results')
        snapshot['receipt_sha256']=sha(directory/'findings-receipt.json')
        return snapshot
    path=directory/'build_findings.py'
    spec=importlib.util.spec_from_file_location('sealed_findings',path)
    report=importlib.util.module_from_spec(spec);spec.loader.exec_module(report)
    baseline=json.loads(gzip.decompress((root/'docs/ilvis0-highspeed-segments-20261008/summary.json.gz').read_bytes()))
    records={row['segment_id']:row for row in baseline['results']}
    if len(records)!=len(baseline['results']): raise ValueError('duplicate baseline stretch')
    recovery=root/'docs/ilvis0-position-recovery-20261013'
    updates=report.recovery_updates(baseline,json.loads((recovery/'summary.json').read_text()))
    for name,qualify in (
        ('ilvis0-paired-precision-trial-20261014',report.precision_updates),
        ('ilvis0-cost-precision-recovery-20261014',report.cost_precision_updates),
    ):
        trial=root/'docs'/name
        summary,manifest=report.sealed_precision(trial)
        updates.update(qualify(updates,summary,manifest['plan']['target_segment_ids']))
    records.update(updates)
    with (directory/'current-stretches.csv').open(newline='') as stream: rows=list(csv.DictReader(stream))
    snapshot=summarize(rows)
    if {r['segment_id'] for r in rows}!=set(records) or snapshot['tally']!=receipt['tally']:
        raise ValueError('inventory differs from sealed results')
    for row in rows:
        profile=records[row['segment_id']]['profile'];shape=profile['conditional_shape_preference']
        rotation=profile['rotation_diagnostics']
        field=bool(shape=='globe' and rotation and all(r['conditional_still_minus_rotating_cost']>0 for r in rotation))
        if (row['shape_preference'],row['specified_background_preferred'])!=(shape,str(field)):
            raise ValueError('inventory disposition differs from result ledger')
    snapshot['receipt_sha256']=sha(directory/'findings-receipt.json')
    return snapshot


def headline(snapshot):
    # The headline states the shape comparison only: the better globe fit, with
    # or without the specified field, against the tested disc.
    tally=snapshot['tally']
    unresolved = tally['unresolved'] + tally['ambiguous']
    if tally['globe']==snapshot['total']:
        return f"**{tally['globe']} of {snapshot['total']} selected stretches favored a globe over the tested flat disc.**"
    return (f"**{tally['globe']} of {snapshot['total']} selected stretches favored a globe over the tested flat disc.** "
            f"The flat disc was preferred in {tally['flat']} stretches. "
            f"{unresolved} lacked a consistent preference.")


def status_block(snapshot,prefix):
    return (START+'\n'+headline(snapshot)+'\n'
            f"See [all three selections]({prefix}CURRENT_STATUS.md) and the checks each one had to pass.\n"+END)


def replace_block(text,block):
    if text.count(START)!=1 or text.count(END)!=1 or text.index(START)>text.index(END):
        raise ValueError('expected one pair of current-status markers')
    a=text.index(START);b=text.index(END)+len(END)
    return text[:a]+block+text[b:]


def extensions(root):
    rows=[]
    for study, label, count in [('recovered','Alignment requirement removed',16),
                                ('receiver','Further GPS selection',11)]:
        path=f'ilvis0-{study}-fits'
        raw=(root/'docs'/path/'result.json').read_bytes()
        data=json.loads(raw)
        intervals=data['intervals']
        if len(intervals)!=count or len({r['segment_id'] for r in intervals})!=count:
            raise ValueError('Incomplete selection '+path)
        decisions=[]
        for interval in intervals:
            fits=interval['fits']
            outcome=interval['comparison']['conditional_shape_preference']
            if (len(fits)!=8 or len({(r['case'],r['model']) for r in fits})!=8
                    or outcome not in ('globe','flat','unresolved')
                    or (outcome!='unresolved' and not all(r['agreement']['qualified'] for r in fits))):
                raise ValueError('Inconsistent extended comparison '+path)
            decisions.append(outcome)
        rows.append(f"| [{label}]({path}/RESULT.md) | {count} | {decisions.count('globe')} | "
                    f"{decisions.count('flat')} | {decisions.count('unresolved')} |")
    return rows


def render(snapshot, later=()):
    tally=snapshot['tally'];prefix=FINDINGS.removeprefix('docs/')+'/'
    text='# What the flights show\n\n'
    text+=headline(snapshot)+'\n\n'
    if later:
        text+="## What changed when we broadened the selection?\n\n"
        text+="| Selection | Stretches | Globe | Disc | Unresolved |\n|---|---:|---:|---:|---:|\n"
        text+=f"| [Original high-speed sample]({prefix}STRETCHES.md) | {snapshot['total']} | {tally['globe']} | {tally['flat']} | {tally['unresolved']+tally['ambiguous']} |\n"
        text+="\n".join(later)+"\n\n"
        text+=("The later studies required agreement across eight pairs of searches. Only one stretch cleared "
               "every check, on an overlapping recorder. Different checks and shared flight time make a pooled "
               "win rate misleading. Of 105 failing pairs, 100 had a search that did not converge. "
               "[Repeatability study](flight-diagnostics/SELECTION.md) · [Why outcomes remain unresolved](LIMITATIONS.md)\n\n"
               "## The original comparison\n\n")
    text+=f"The selected stretches total **{snapshot['minutes']:.1f} minutes**. "
    text+='Later reruns that repaired numerical failures kept the same preselected intervals and original measurements.\n\n'
    if not later:
        text+='| Outcome | Stretches |\n|---|---:|\n'
        for name,label in [('globe','Globe preferred'),('flat','Specified flat disc preferred'),
                       ('unresolved','Unresolved'),('ambiguous','Different preferences across assumptions')]:
            text+=f'| {label} | {tally[name]} |\n'
    text+=f"\nOf the globe-preferred stretches, **{snapshot['background']}** also favor the specified background "
    text+='rotation field over zero field under both processing assumptions. The field was supplied to the model. '
    text+='Estimating it freely, explaining its cause and comparing solar and sidereal rates are separate questions.\n\n'
    if snapshot.get('cost_contrasts') is not None:
        contrasts = snapshot['cost_contrasts']
        text+='A fit\'s cost is the weighted sum of squared differences between the flight path a model reconstructs '
        text+='and the recorded GPS positions. Lower means a closer match. '
        text+=f"The specified-field globe has the lowest cost in both cases on **{contrasts['field_globe']}** stretches. "
        text+=f"Among the two zero-field fits, the disc costs less in both cases on **{contrasts['zero_field_disc']}** stretches. "
        text+='Neither zero-field fit describes the recordings well, so the order between those two carries little weight. '
        text+='[Review of the saved fits](red-team-20261125/README.md)\n\n'
    if snapshot.get('shape_margin') is not None:
        text+=f"On every stretch and in both cases, the disc's cost is at least **{math.floor(snapshot['shape_margin'])} times** the better globe cost. "
        text+='These fits held each gyro\'s constant offset within 1°/hour. Later checks gave the disc the same field and '
        text+='allowed wider offsets. With 10°/hour or more allowed, that disc came close to the globe\'s cost on three '
        text+='stretches near the North Pole and stayed far behind on every southern stretch. '
        text+='[Disc with the field](ilvis0-stretch-checks/DISC_FIELD_RESULT.md) · '
        text+='[Wider gyro offsets](ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md)\n\n'
        text+='A later check made GPS tracks of known origin on four stretches and ran the same fitting procedure on them. '
        text+='The candidate that made the track had the lowest cost in 23 of 24 cases, and the globe never had the lowest '
        text+='cost on a track a disc made. A disc\'s own fit often stopped short of the known answer, at up to 33 times '
        text+='its cost. The disc costs on this page are therefore upper limits, and the ratios above may overstate the gap by '
        text+='an unknown amount. Repeating the fit for up to five rounds got back to 23 of 24 cases, one short of the '
        text+='rule fixed in advance, so no longer search has been adopted for the published fits. Repeating it until '
        text+='the fit\'s own stopping check was met got back to 68 of 69 cases, but one search met that check at 1.13 '
        text+='times the known cost. A met stopping check is therefore not taken to show that a fit has finished. '
        text+='[Known-answer check](ilvis0-known-answer/RESULT.md) · '
        text+='[Repeated search](ilvis0-known-answer-search/RESULT.md) · '
        text+='[Search to the stopping check](ilvis0-known-answer-finish/RESULT.md)\n\n'
        text+='## How large is the globe?\n\n'
        text+='A further check asked whether a fit that leaves the globe\'s size, turning and rotation free returns '
        text+='known values, on GPS tracks made from chosen ones. All 162 searches got back to the known cost, but two '
        text+='searches of the same track often returned different values. Under the rule fixed in advance only the '
        text+='size, with gyro offsets of up to 3°/hour allowed, qualified for measurement on real stretches. That '
        text+='measurement was then run on 27 real stretches, one per flight date. The size is reported on the 14 '
        text+='whose two searches agreed: a median of 1.019 times the standard globe\'s size, from 0.971 to 1.035. The '
        text+='standard size lies inside the middle half of those sizes. They scatter about three times wider than '
        text+='the check\'s errors on made tracks, and the result does not separate a globe 1.9% larger from the '
        text+='standard one. '
        text+='[Free size, turning and rotation](ilvis0-measured-globe-known-answer/RESULT.md) · '
        text+='[Size on real stretches](ilvis0-measured-size/RESULT.md)\n\n'
    if later:
        text+=("Replaying all 27 dates showed where the fit improved. Height accounted for about 78% of "
               "the average cost reduction. [Slow changes in height](flight-diagnostics/FOLLOWUP.md) alone accounted for 69%. "
               "On every date, [changing the globe settings first](flight-diagnostics/STEPS.md) made the slow height error worse. Changing them last made it better. "
               "The joint checks did not qualify a more precise size or a free rotation estimate. "
               "[Flight diagnostics](flight-diagnostics/CONTROLS.md)\n\n")
        text+=("## Can a different search recover a known path?\n\n"
               "On a [simulated three-dimensional flight](flight-diagnostics/SPATIAL.md), the alternative search "
               "recovered the path with exact GPS positions. With simulated GPS errors, two searches agreed within "
               "0.003 mm per axis but missed the known height by 5.27 m root mean square. "
               "On [two more simulated flights](flight-diagnostics/ERRORS.md), 15 of 20 noisy comparisons repeated. "
               "None recovered the true path within 1 cm on every axis. The aircraft analysis keeps its original "
               "search and acceptance rules.\n\n")
        text+=("## Do the models predict later positions?\n\n"
               "With the same background field, the globe had lower total forecast error in four NASA groups. "
               "It met every absolute position limit in three. Two complete comparisons on one ESA flight "
               "favored the globe and two settings remained unresolved. All were development tests. "
               "[NASA forecasts](ilvis0-measurement-contribution/MATCHED_FOUR_GROUP_AUDIT_RESULT.md) · "
               "[ESA forecasts](prediction-observed-development/ESA_400_120_MODEL_MATRIX_INTERPRETATION.md)\n\n"
               "## How to read the counts\n\n")
    text+='These are fitted model preferences, and their statistical significance has not been calibrated. '
    text+='The aircraft error model and independent confirmation remain open. Overlapping recordings and shared instruments are accounted for '
    text+='in the [recording groups](analysis-provenance/NASA_GROUP_EVIDENCE.md).\n\n'
    if any(cohort['completed'] for cohort in snapshot['cohorts'].values()):
        text+='| Study stage | Completed comparisons | Saved repeat passes | Repeat unscheduled or not saved | Other repeat status |\n'
        text+='|---|---:|---:|---:|---:|\n'
        for label,cohort in snapshot['cohorts'].items():
            text+=f"| {label} | {cohort['completed']} | {cohort['repeat_pass']} | {cohort['repeat_unknown']} | {cohort['repeat_other']} |\n"
        text+='\nRepeat counts describe the latest saved status for each stretch. The later studies used stage-specific checks.\n\n'
    text+=f'[Findings and source tracks]({prefix}FINDINGS.md) · [All selected stretches]({prefix}STRETCHES.md) '
    text+=f'· [Comprehensive metadata]({prefix}ANALYTICS.md) · [Next steps](NEXT_STEPS.md)\n\n'
    text+='## Evidence and history\n\n'
    text+='This snapshot is generated from published, hash-verified result ledgers and their '
    text+='qualified per-stretch comparisons. It excludes active workers and incomplete publications. '
    text+='The original [first-pass report](ilvis0-highspeed-segments-20261008/FINDINGS.md) '
    text+='and preserved trial reports describe their own historical stages; their earlier totals remain unchanged.\n\n'
    text+='Snapshot receipt SHA-256: `'+snapshot['receipt_sha256']+'`.\n\n'
    text+='Reproduce with `~/venv/bin/python docs/build_current_status.py`; '
    text+='`--check` verifies the evidence and checks this page and the landing-page excerpts without writing. '
    text+='Only published metadata is read; no original IMU files, model refits or numerical predictions are needed.\n'
    return text


def generate(root=ROOT,check=False):
    snapshot=load_snapshot(root)
    later=extensions(root)
    if later:
        source=root/'docs/flight-diagnostics/selection-results.json'
        evidence=json.loads(source.read_bytes())
        for key in ('recovered','receiver'):
            if sha(root/f'docs/ilvis0-{key}-fits/result.json')!=evidence['inputs'][key]:
                raise ValueError('selection report sources changed')
        counts=evidence['results']['selection']['data']['counts']
        failures=sum(sum(c.values())-c['pass'] for c in counts.values())
        if (failures,sum(c['convergence'] for c in counts.values()))!=(105,100):
            raise ValueError('repeat diagnostic narrative needs review')
    outputs={root/'docs/CURRENT_STATUS.md':render(snapshot,later)}
    for name in PAGES:
        path=root/name;prefix='docs/' if name=='README.md' else ''
        outputs[path]=replace_block(path.read_text(),status_block(snapshot,prefix))
    stale=[str(path.relative_to(root)) for path,text in outputs.items() if not path.exists() or path.read_text()!=text]
    if not check:
        for path,text in outputs.items():
            if str(path.relative_to(root)) in stale:
                temporary=path.with_suffix(path.suffix+'.tmp');temporary.write_text(text);temporary.replace(path)
    return stale


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    try: stale=generate(check=args.check)
    except (ValueError,OSError,KeyError) as error: parser.exit(1,str(error)+'\n')
    if args.check and stale: parser.exit(1,'Stale status pages: '+', '.join(stale)+'; run docs/build_current_status.py\n')
    print('Verified current status; '+('all pages match.' if args.check else f'updated {len(stale)} pages.'))


if __name__=='__main__': main()
