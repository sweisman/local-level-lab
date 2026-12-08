# Current airborne analysis status

**53 of 53 selected stretches favored a globe over the tested flat disc.** The flat disc was preferred in 0 stretches. 0 lacked a consistent preference.

The selected stretches total **424.3 minutes**. Later reruns that repaired numerical failures kept the same preselected intervals and original measurements.

| Outcome | Stretches |
|---|---:|
| Globe preferred | 53 |
| Specified flat disc preferred | 0 |
| Unresolved | 0 |
| Different preferences across assumptions | 0 |

Of the globe-preferred stretches, **53** also favor the specified background rotation field over zero field under both processing assumptions. The field was supplied to the model. Estimating it freely, explaining its cause and comparing solar and sidereal rates are separate questions.

A fit's cost is the weighted sum of squared differences between the flight path a model reconstructs and the recorded GPS positions. Lower means a closer match. The specified-field globe has the lowest cost in both cases on **53** stretches. Among the two zero-field fits, the disc costs less in both cases on **18** stretches. Neither zero-field fit describes the recordings well, so the order between those two carries little weight. [Review of the saved fits](red-team-20261125/README.md)

On every stretch and in both cases, the disc's cost is at least **70 times** the better globe cost. These fits held each gyro's constant offset within 1°/hour. Later checks gave the disc the same field and allowed wider offsets. With 10°/hour or more allowed, that disc came close to the globe's cost on three stretches near the North Pole and stayed far behind on every southern stretch. [Disc with the field](ilvis0-stretch-checks/DISC_FIELD_RESULT.md) · [Wider gyro offsets](ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md)

A later check made GPS tracks of known origin on four stretches and ran the same fitting procedure on them. The candidate that made the track had the lowest cost in 23 of 24 cases, and the globe never had the lowest cost on a track a disc made. A disc's own fit often stopped short of the known answer, at up to 33 times its cost. The disc costs on this page are therefore upper limits, and the ratios above overstate the gap by an unknown amount. Repeating the fit for up to five rounds got back to 23 of 24 cases, one short of the rule fixed in advance, so no longer search has been adopted for the published fits. Repeating it until the fit's own stopping check was met got back to 68 of 69 cases, but one search met that check at 1.13 times the known cost. A met stopping check is therefore not taken to show that a fit has finished. [Known-answer check](ilvis0-known-answer/RESULT.md) · [Repeated search](ilvis0-known-answer-search/RESULT.md) · [Search to the stopping check](ilvis0-known-answer-finish/RESULT.md)

A further check asked whether a fit that leaves the globe's size, turning and rotation free returns known values, on GPS tracks made from chosen ones. All 162 searches got back to the known cost, but two searches of the same track often returned different values. Under the rule fixed in advance only the size, with gyro offsets of up to 3°/hour allowed, qualified for measurement on real stretches. That measurement was then run on 27 real stretches, one per flight date. The size is reported on the 14 whose two searches agreed: a median of 1.019 times the standard globe's size, from 0.971 to 1.035. The standard size lies inside the middle half of those sizes. They scatter about three times wider than the check's errors on made tracks, and the result does not separate a globe 1.9% larger from the standard one. [Free size, turning and rotation](ilvis0-measured-globe-known-answer/RESULT.md) · [Size on real stretches](ilvis0-measured-size/RESULT.md)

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
