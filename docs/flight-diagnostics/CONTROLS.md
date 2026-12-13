# Where the improved fit came from

**Most of the improvement was in height and in slow changes.** That gives us a place to look for the cause of the unexpectedly wide range of apparent globe sizes. The cause is still open.

We replayed NASA measurements from **27 recording groups**, one stretch per group. We reconstructed each path at the saved standard-globe settings and at both endpoints from the [free-size study](../ilvis0-measured-size/RESULT.md). All 81 costs matched the saved values within one part per million. We kept the 13 dates on which the searches had disagreed too much to report a size.

## Which parts of the path improved?

Cost measures the weighted disagreement between a calculated path and GPS. For each date we divided the reduction by that date’s standard cost and averaged both starts. The **mean reduction was 9.47%** and the median was 7.43%. The chart divides the same 9.47% in three ways.

![Mean cost reduction in percentage points. The vertical coordinate contributes 7.38 points. Changes with periods of at least a minute contribute 8.62. The first quarter contributes 3.61.](../img/cost-reduction.svg)

| Split of the original cost | Mean reduction, percentage points | Dates improving |
| --- | ---: | ---: |
| North | 0.40 | 19/27 |
| East | 1.68 | 20/27 |
| Height | 7.38 | 24/27 |
| Periods of 60 seconds or longer, including the mean | 8.62 | 27/27 |
| Shorter periods | 0.85 | 25/27 |
| First quarter | 3.61 | 23/27 |
| Second quarter | 1.28 | 20/27 |
| Third quarter | 2.65 | 25/27 |
| Last quarter | 1.94 | 25/27 |

Height accounts for about **78%** of the mean reduction. Slow changes account for about **91%**. A slow change in height can count in both descriptions. These are components of the weighted errors after accounting for their assumed correlations. They do not measure a physical height drift. The four quarters share one set of settings per path.

On the 14 dates with a reportable size, the median drop was 12.0%. On the other 13 it was 6.34%. Across all dates, the largest rank correlation with the drop among the 26 common settings was for movement in the second component of the antenna offset (0.70). Several settings moved together. Size, turning and rotation all varied in the original search, so the comparison cannot assign the gain to size alone.

## Can simulated errors explain the change?

We tested small changes around the saved settings on the nine dates previously selected for [known-answer controls](../ilvis0-measured-globe-known-answer/RESULT.md). The calculation used the effect of small parameter changes on the predicted path. It allowed the best mathematical adjustment even when it fell outside the permitted instrument ranges.

| Change added to a generated path | Median cost reduction | Median absolute size shift |
| --- | ---: | ---: |
| Correlated receiver noise alone | 0.30% | 5.05% |
| Also change pitch offset between −0.1 and +0.1°/h | 0.88–1.34% | 7.08–10.58% |
| Also change timing between −5 and +5 milliseconds, without pitch drift | 0.30% | 5.02–5.08% |
| Both changes with the same sign | 0.88–1.35% | 7.05–10.64% |
| Real recordings, all 27 dates | 7.43% | 2.01% |

Ranges cover the two directions of change. Even the largest simulated gain fell well short. Every free projection required at least one setting outside its permitted range. None qualified for nonlinear follow-up. These assumed errors cannot establish what the instruments actually did.

## Can a correct model recover a known path?

We generated paths from each of four models on the same nine dates and checked both assumptions about onboard processing. This gives **72 combinations**, sharing just nine motion records. We used a straight-line approximation to how a path changes near each set of starting values. Two starting points test the arithmetic of that approximation. They do not test convergence of a new nonlinear search.

| Generated GPS error | Starts agree | True path within 1 cm on all axes | All adjustments within bounds |
| --- | ---: | ---: | ---: |
| None | 72/72 | 72/72 | 72/72 |
| Half the correlated noise amplitude | 72/72 | 0/72 | 10/72 |
| Full correlated noise | 72/72 | 0/72 | 3/72 |
| Independent noise with the same marginal variance | 72/72 | 1/72 | 3/72 |

With full correlated noise the pooled height error was 13.6–13.8 cm across the eight model and processing settings. The corresponding expected root mean square was 13.8–14.1 cm. Horizontal errors were about 5 cm. Holding the gyro offsets fixed still gave zero centimetre-accurate recoveries with full correlated noise. The errors broadly match what this particular approximation predicts. The many out-of-bounds settings limit its relevance to a constrained search.

**Could we recognize a path made by a disc?** Yes in this local calculation. The stationary disc had the lowest cost on all 18 of its own generated cases. Each of the three other candidates also ranked first on all 18 of its own cases. The generating point is on its own local model by construction. This checks separation near those particular settings. It cannot show that a competing nonlinear fit has no better solution elsewhere. The [offset transfer test](SELECTION.md#can-a-single-pitch-offset-explain-different-flights) also failed to establish repeatable calibration across flights.

## Can multiple flights measure a common size or rotation?

We let each flight adjust its own starting motion, calibration, timing and antenna position. We then combined the information left about a shared size, turning and rotation. A second calculation started from zero field and varied three angular-rate coefficients independently. The north and east coefficients multiply the cosine of latitude. The down component uses the negative sine. No target rate was supplied as a measurement.

The table shows local sensitivity expressed as standard errors **under the assumed noise law at unit scale**. Smaller values indicate better separation. These are design calculations. They give no fitted size, measured rotation rate or calibrated aircraft uncertainty.

| Quantity | No onboard removal | Allow a fraction removed | Pilot target |
| --- | ---: | ---: | ---: |
| Size relative to standard | 23.26% | 23.67% | Below 1% |
| North coefficient | 1.03°/h | 1.28°/h | Below 1°/h |
| East coefficient | 3.62°/h | 4.05°/h | Below 1°/h |
| Down coefficient | 2.94°/h | 3.49°/h | Below 1°/h |

The [earlier single-stretch study](../ilvis0-parameter-information/RESULT.md#limits) scaled its noise to each saved cost. The joint calculation uses the same unit scale for all dates. The two sets of percentages cannot be compared directly. The recovery tests above separately scale their generated noise to each saved cost.

When we let the instrument remove a fraction of the angular signal, the size design could separate only two of its three shared settings. Scaling the gyro contribution and removing that same pattern have opposite effects. The separate three-component field calculation also changes the acceleration equations. Its three coefficients were locally distinguishable, but missed the precision targets. Allowing an arbitrary matching subtraction leaves just three distinguishable combinations of six coefficients.

Omitting one group at a time left the size sensitivity between 23.3% and 25.2% across both cases. The four northern groups alone were much weaker than the 23 southern groups. Only one representative used instrument type 8. These data do not support a closer size estimate, a free measured field or a comparison of solar and sidereal rates.

## Evidence and run history

The first replay attempted to change a read-only instrument array. Seven tasks failed and two were interrupted during cooperative shutdown, with 22 predictions charged. The correction used an isolated copy. The corrected phase finished 25 of 27 dates, interrupted one and left one unstarted, with 130 predictions charged. A separate recovery completed only the two outstanding dates with eight more predictions. All five summary tasks completed without error. No new observed fits were run.

[Plans, checks and reproducible evidence](README.md) · [Per-date results](path-controls-results.json) · [Combined results](joint-results.json) · [Open questions](../NEXT_STEPS.md)
