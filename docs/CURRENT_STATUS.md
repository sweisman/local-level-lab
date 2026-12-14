# What the flights show

**53 of 53 selected stretches favored a globe over the tested flat disc.**

## What changed when we broadened the selection?

| Selection | Stretches | Globe | Disc | Unresolved |
|---|---:|---:|---:|---:|
| [Original high-speed sample](ilvis0-current-findings-20261015/STRETCHES.md) | 53 | 53 | 0 | 0 |
| [Alignment requirement removed](ilvis0-recovered-fits/RESULT.md) | 16 | 1 | 0 | 15 |
| [Further GPS selection](ilvis0-receiver-fits/RESULT.md) | 11 | 0 | 0 | 11 |

The later studies required agreement across eight pairs of searches. Only one stretch cleared every check, on an overlapping recorder. Different checks and shared flight time make a pooled win rate misleading. Of 105 failing pairs, 100 had a search that did not converge. [Repeatability study](flight-diagnostics/SELECTION.md) · [Why outcomes remain unresolved](LIMITATIONS.md)

## The original comparison

The selected stretches total **424.3 minutes**. Later reruns that repaired numerical failures kept the same preselected intervals and original measurements.


Of the globe-preferred stretches, **53** also favor the specified background rotation field over zero field under both processing assumptions. The field was supplied to the model. Estimating it freely, explaining its cause and comparing solar and sidereal rates are separate questions.

A fit's cost is the weighted sum of squared differences between the flight path a model reconstructs and the recorded GPS positions. Lower means a closer match. The specified-field globe has the lowest cost in both cases on **53** stretches. Among the two zero-field fits, the disc costs less in both cases on **18** stretches. Neither zero-field fit describes the recordings well, so the order between those two carries little weight. [Review of the saved fits](red-team-20261125/README.md)

On every stretch and in both cases, the disc's cost is at least **70 times** the better globe cost. These fits held each gyro's constant offset within 1°/hour. Later checks gave the disc the same field and allowed wider offsets. With 10°/hour or more allowed, that disc came close to the globe's cost on three stretches near the North Pole and stayed far behind on every southern stretch. [Disc with the field](ilvis0-stretch-checks/DISC_FIELD_RESULT.md) · [Wider gyro offsets](ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md)

A later check made GPS tracks of known origin on four stretches and ran the same fitting procedure on them. The candidate that made the track had the lowest cost in 23 of 24 cases, and the globe never had the lowest cost on a track a disc made. A disc's own fit often stopped short of the known answer, at up to 33 times its cost. The disc costs on this page are therefore upper limits, and the ratios above may overstate the gap by an unknown amount. Repeating the fit for up to five rounds got back to 23 of 24 cases, one short of the rule fixed in advance, so no longer search has been adopted for the published fits. Repeating it until the fit's own stopping check was met got back to 68 of 69 cases, but one search met that check at 1.13 times the known cost. A met stopping check is therefore not taken to show that a fit has finished. [Known-answer check](ilvis0-known-answer/RESULT.md) · [Repeated search](ilvis0-known-answer-search/RESULT.md) · [Search to the stopping check](ilvis0-known-answer-finish/RESULT.md)

## How large is the globe?

A further check asked whether a fit that leaves the globe's size, turning and rotation free returns known values, on GPS tracks made from chosen ones. All 162 searches got back to the known cost, but two searches of the same track often returned different values. Under the rule fixed in advance only the size, with gyro offsets of up to 3°/hour allowed, qualified for measurement on real stretches. That measurement was then run on 27 real stretches, one per flight date. The size is reported on the 14 whose two searches agreed: a median of 1.019 times the standard globe's size, from 0.971 to 1.035. The standard size lies inside the middle half of those sizes. They scatter about three times wider than the check's errors on made tracks, and the result does not separate a globe 1.9% larger from the standard one. [Free size, turning and rotation](ilvis0-measured-globe-known-answer/RESULT.md) · [Size on real stretches](ilvis0-measured-size/RESULT.md)

Replaying all 27 dates showed where the fit improved. Height accounted for about 78% of the average cost reduction. [Slow changes in height](flight-diagnostics/FOLLOWUP.md) alone accounted for 69%. On every date, [changing the globe settings first](flight-diagnostics/STEPS.md) made the slow height error worse. Changing them last made it better. The joint checks did not qualify a more precise size or a free rotation estimate. [Flight diagnostics](flight-diagnostics/CONTROLS.md)

## Can a different search recover a known path?

On a [simulated three-dimensional flight](flight-diagnostics/SPATIAL.md), the alternative search recovered the path with exact GPS positions. With simulated GPS errors, two searches agreed within 0.003 mm per axis but missed the known height by 5.27 m root mean square. On [two more simulated flights](flight-diagnostics/ERRORS.md), 15 of 20 noisy comparisons repeated. None recovered the true path within 1 cm on every axis. The aircraft analysis keeps its original search and acceptance rules.

## Do the models predict later positions?

With the same background field, the globe had lower total forecast error in four NASA groups. It met every absolute position limit in three. Two complete comparisons on one ESA flight favored the globe and two settings remained unresolved. All were development tests. [NASA forecasts](ilvis0-measurement-contribution/MATCHED_FOUR_GROUP_AUDIT_RESULT.md) · [ESA forecasts](prediction-observed-development/ESA_400_120_MODEL_MATRIX_INTERPRETATION.md)

## How to read the counts

These are fitted model preferences, and their statistical significance has not been calibrated. The aircraft error model and independent confirmation remain open. Overlapping recordings and shared instruments are accounted for in the [recording groups](analysis-provenance/NASA_GROUP_EVIDENCE.md).

| Study stage | Completed comparisons | Saved repeat passes | Repeat unscheduled or not saved | Other repeat status |
|---|---:|---:|---:|---:|
| Original pass | 12 | 0 | 12 | 0 |
| Later numerical studies | 41 | 41 | 0 | 0 |

Repeat counts describe the latest saved status for each stretch. The later studies used stage-specific checks.

[Findings and source tracks](ilvis0-current-findings-20261015/FINDINGS.md) · [All selected stretches](ilvis0-current-findings-20261015/STRETCHES.md) · [Comprehensive metadata](ilvis0-current-findings-20261015/ANALYTICS.md) · [Next steps](NEXT_STEPS.md)

## Evidence and history

This snapshot is generated from published, hash-verified result ledgers and their qualified per-stretch comparisons. It excludes active workers and incomplete publications. The original [first-pass report](ilvis0-highspeed-segments-20261008/FINDINGS.md) and preserved trial reports describe their own historical stages; their earlier totals remain unchanged.

Snapshot receipt SHA-256: `8a2165c80a4a524b66dc75e86a171dfe5be9a525c41331381282e5a4edadade3`.

Reproduce with `~/venv/bin/python docs/build_current_status.py`; `--check` verifies the evidence and checks this page and the landing-page excerpts without writing. Only published metadata is read; no original IMU files, model refits or numerical predictions are needed.
