# Where the earlier fits failed and where two recorders overlap

## Which searches struggled?

On the 16 recovered stretches, 77 of 128 primary–repeat pairs met every requirement. Of the 51 that failed, 47 included a fit that did not converge. All 42 nonconverged primaries reached their evaluation limit. Four other pairs converged twice but differed by more than a centimetre on at least one axis. Three of those four agreed on cost within one part per million. [Saved model and repeat results](../ilvis0-recovered-fits/result.json)

| Model | Converged primaries / 32 | Converged repeats / 32 | Passing pairs / 32 | Known tracks within 10% of generating cost after one round / 5 |
| --- | ---: | ---: | ---: | ---: |
| Globe with specified field | 14 | 27 | 12 | 5 |
| Globe with zero field | 29 | 31 | 25 | No corresponding control |
| Stationary disc | 27 | 28 | 25 | 2 |
| Disc with specified field | 16 | 29 | 15 | 0 |

The last column uses all five own-model tracks made and fitted at 1°/hour for each available model. On these controls the disc with the field often needed additional rounds, and the globe with the field recovered the generating cost on every first round. On real recordings the globe with the field had the fewest passing pairs. Lengthening every fit would leave unexplained the pairs that converged twice to different predicted positions. The [endpoint replay](PLAN.md#check-against-tracks-with-a-known-origin) compares the saved predictions to the known trajectory as well as to each other. [Published round-by-round searches](../ilvis0-known-answer-finish/searches.csv)

## Do second recorders cover the size measurements?

Sixteen of the 27 size-study stretches have a second recording over some of the same minutes. Eleven of the 14 stretches with a reported size have coverage, including both ends of the radius range. The table includes the five overlaps whose size searches did not qualify. A dash marks those five.

| Flight date | Second recording from | Common seconds, rounded | Reported radius / standard |
| --- | --- | ---: | ---: |
| 2009-10-20 | Original pair inventory | 552 | 1.022 |
| 2009-10-24 | Original pair inventory | 661 | 1.035 |
| 2011-10-08 | Recovered recorder | 263 | 0.977 |
| 2011-10-12 | Recovered recorder | 312 | 1.020 |
| 2015-09-26 | Original pair inventory | 506 | 0.971 |
| 2015-09-29 | Original pair inventory | 455 | 0.983 |
| 2015-10-03 | Original pair inventory | 505 | 1.035 |
| 2015-10-05 | Recovered recorder | 434 | 1.026 |
| 2015-10-07 | Original pair inventory | 520 | — |
| 2015-10-10 | Original pair inventory | 405 | 1.024 |
| 2015-10-17 | Original pair inventory | 492 | 0.992 |
| 2015-10-20 | Original pair inventory | 408 | — |
| 2015-10-22 | Recovered recorder | 421 | 1.024 |
| 2015-10-25 | Original pair inventory | 232 | — |
| 2015-10-27 | Original pair inventory | 427 | — |
| 2015-10-29 | Original pair inventory | 188 | — |

Match each size-study segment to either member of the published same-track pairs. For the recovered recorders, intersect the UTC week-second intervals of different source files on the same flight date. The wider GPS selection repeats the same four overlaps. Count them once. The overlap times are approximate because recorder clocks can differ by several seconds. The table establishes coverage. Comparing sensor errors would also require common epochs, mounting and clock checks, and a treatment of errors shared by both recorders. The cost drop on 24 October 2009 was 31.9%, and 661 seconds of that stretch have paired coverage. The second recorder has no separately qualified radius measurement in this comparison.

[Size measurements and costs](../ilvis0-measured-size/stretches.csv) · [Original stretch times](../ilvis0-highspeed-segments-20261008/selection.json.gz) · [Paired recorders](../ilvis0-current-findings-20261015/shared-leg-pairs.csv) · [Recovered intervals](../ilvis0-recovered-information/cases.json) · [Wider GPS selection](../ilvis0-receiver-highspeed/result.json)
