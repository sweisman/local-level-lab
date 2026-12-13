# Slow height changes explain most of the improvement in the fitted path

**About 69% of the average reduction in cost came from slow changes in height.** The result holds across many flights. We still cannot tell which physical effect produced those changes.

The [earlier study](CONTROLS.md) found that 78% of the improvement involved height and 91% involved slow changes in any direction. Those are overlapping totals. The new replay measured their intersection directly on the same 27 dates.

## Where the paths changed

For each date we replayed the original settings and both searches that allowed size, turning and rotation to vary together. We separated changes with periods of at least a minute, including the mean, from faster changes. Each date carries equal weight.

| Component | Reduction as a percentage of the original cost | Dates with a reduction |
| --- | ---: | ---: |
| Slow changes in height | 6.56% | 24/27 |
| Faster changes in height | 0.83% | 22/27 |
| Slow horizontal changes | 2.06% | 21/27 |
| Faster horizontal changes | 0.02% | 14/27 |
| **Total** | **9.47%** | **27/27** |

The slow height contribution divided by the total is 69.3%. Leaving out one date at a time gave **64.7% to 79.6%**. This range describes sensitivity to individual flights. The calculation uses weighted position errors, so it cannot establish a physical sensor drift or a confidence interval.

![Slow height contribution and total cost reduction for each of the 27 dates. Both quantities are measured relative to each flight's standard cost.](../img/height-by-date.svg)

A green point to the right of the orange square means other parts of the path got worse and offset some of the height improvement.

## Could one setting explain it?

We used each setting's sensitivity at the standard solution to predict what its recorded change would do to the slow height error. We checked starting height and vertical speed, gravity, gyroscope and accelerometer offsets and gains, antenna location, timing, the other starting settings and the three globe settings.

No family met both the time-pattern and magnitude tests from both starts on even one date. More importantly, **adding all the predicted changes together also failed on every date**. The combined first-order approximation breaks down over the distance between the saved settings. It cannot tell us which settings caused the improvement. A useful next diagnostic would follow the curved response in smaller steps and check the result against the exact saved endpoints.

## Do calibration limits improve accuracy?

A separate check used generated GPS errors on nine preselected motion records. Each date supplied four candidate models under two processing assumptions. The 72 combinations share those nine records. We used a new noise draw, so this exercise has a different set of errors from the [first simulation](CONTROLS.md#can-a-correct-model-recover-a-known-path).

| Approach | Median error on the least accurate axis | Cases within 1 cm on all axes |
| --- | ---: | ---: |
| Allow every adjustment | 9.13 cm | 0/72 |
| Enforce limits with the original search | 8.92 cm | 0/72 |
| Enforce limits with the alternative search | 8.92 cm | 0/72 |

For a bounded search the table uses the less accurate of two starts. Only one free solution stayed inside the assumed limits. With limits enforced, 71 of 72 pairs touched a limit. The third gyro gain reached its limit in 62 pairs and the gravity adjustment in 56. Several settings can touch limits in the same search. These are assumed ranges. They tell us which constraints affect the calculation, without measuring the limits of the instrument.

## Can we make the search more reliable?

Both methods passed the repeat checks on all 72 local examples. The alternative used a median **5 evaluations** per search versus **27.5** for the original method, including the final check. Neither was more accurate to the precision shown. Both methods also found equal-cost paths separated by 10 cm in a deliberately ambiguous example. The position check correctly rejected both pairs.

These particular examples approximate the response to each setting by a straight line. The alternative solves a bounded linear problem at each step, so the comparison favors its strengths. It qualified for a [nonlinear height test](NONLINEAR.md), where it passed eight pairs compared with four for the original method. No change to the aircraft solver follows from these results.

All 27 replays, 364 generated searches and two readbacks finished without technical error. The 364 searches include 72 free projections, 288 bounded searches and four ambiguity checks. [Evidence and reproduction](FOLLOWUP_EVIDENCE.md) · [Research questions](../NEXT_STEPS.md)
