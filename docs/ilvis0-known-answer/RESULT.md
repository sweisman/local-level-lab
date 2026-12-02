# The fitting procedure picks the right shape but leaves disc fits unfinished

Every published comparison fits a globe and a disc to the same recorded
flight and compares their costs. This check asked whether that procedure can
return either answer. It made GPS tracks whose origin is known, let each
candidate take a turn as the shape that produced the track, and ran the
published procedure on each track. The [plan](PLAN.md) was fixed before any
fit.

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the motion measurements. The **cost** is
the sum of squared differences between the GPS positions and the positions
computed from the recorded motion data, after each candidate's adjustable
settings are fitted. Lower is better.

## Summary of findings

- **A failure the plan named in advance occurred. A disc's own fit usually
  did not get back to a track that disc had made.** The cost of the known
  settings is known exactly for each made track. The globe's fit reached it
  on 8 of 8 tracks the globe made. The disc's fit reached it on 1 of 8, and
  the disc with the field on 3 of 8. The 12 fits that missed stopped at 1.13
  to 33 times the known cost. All 12 ran to the limit of 200 evaluations
  without meeting the stopping check.
- **What that means, as the plan stated it.** The procedure is not reaching
  the disc's best fit. The published disc costs are upper limits, too high
  by an unknown amount, and the published cost ratios are not reliable as
  measures of how much better the globe fits.
- **The second named failure did not occur.** The globe never had the lowest
  cost on a track made by a disc. A disc had the lowest cost in all 16 such
  cases. On the southern tracks made by a disc, the globe's cost was 7 to
  378 times the lowest disc cost.
- **The candidate that made the track had the lowest cost in 23 of 24
  cases.** The one miss was between the two discs. The globe had the lowest
  cost on all 8 tracks it made.
- **Near the North Pole at 10°/hour, cost cannot separate the globe from the
  disc with the field when the globe made the track.** That disc came within
  3% to 4% of the globe's cost on both northern stretches.
- **Most fits were unfinished.** Only 10 of the 72 met their stopping check
  within 200 evaluations.
- The check tests the fitting procedure. It adds no evidence about the shape
  of the Earth and carries no statistical significance.

## How the check worked

Four stretches were chosen by a rule from the 27 of the
[wider-gyro-offset check](../ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md):
the two northern stretches where a disc came closest to the globe, the
southern stretch where it came closest, and the southern stretch with the
median ratio.

For each stretch, each of three candidates took a turn as the origin: the
globe with the specified field, the disc without the field, and the disc
with the field. The origin's saved fit of the real stretch supplied the
known settings. The origin was run once with those settings on the recorded
IMU data, and the positions it computed replaced the GPS track. Noise was
added at the size of the best fit of the real stretch. That gave 12 made
tracks.

Each made track was then fitted by all three candidates at gyro-offset
allowances of 3 and 10°/hour: 72 fits. A fit was given the made track and
the recorded IMU data. It was not given the known settings.

## Was the origin preferred?

Each row is one made track at one allowance. The three cost columns are the
fits of that track. "Known" is the cost of the known settings, which the
origin's own fit should reach.

| Stretch | Made by | Allowance | Globe | Disc | Disc with field | Known | Lowest cost |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 14 April 2010, 73°N | Globe | 3°/h | 0.593 | 4,078 | 429 | 0.607 | Globe |
| | Globe | 10°/h | 0.593 | 0.700 | 0.613 | 0.607 | Globe |
| | Disc | 3°/h | 4.40 | 0.602 | 199 | 0.607 | Disc |
| | Disc | 10°/h | 2.33 | 1.76 | 2.54 | 0.607 | Disc |
| | Disc with field | 3°/h | 28.9 | 3,783 | 0.704 | 0.607 | Disc with field |
| | Disc with field | 10°/h | 0.924 | 0.767 | 0.685 | 0.607 | Disc with field |
| 9 April 2010, 72°N | Globe | 3°/h | 0.141 | 2,986 | 1,359 | 0.148 | Globe |
| | Globe | 10°/h | 0.141 | 138 | 0.146 | 0.148 | Globe |
| | Disc | 3°/h | 884 | 0.199 | 1,217 | 0.148 | Disc |
| | Disc | 10°/h | 72.7 | 0.415 | 0.621 | 0.148 | Disc |
| | Disc with field | 3°/h | 3.47 | 1,792 | 0.143 | 0.148 | Disc with field |
| | Disc with field | 10°/h | 0.600 | 0.174 | 0.159 | 0.148 | Disc with field |
| 29 September 2015, 59°S | Globe | 3°/h | 4.75 | 13,629 | 122 | 4.82 | Globe |
| | Globe | 10°/h | 4.74 | 46.2 | 44.9 | 4.82 | Globe |
| | Disc | 3°/h | 138 | 56.8 | 19.0 | 4.82 | **Disc with field** |
| | Disc | 10°/h | 124 | 6.94 | 10.5 | 4.82 | Disc |
| | Disc with field | 3°/h | 85.6 | 13,221 | 5.44 | 4.82 | Disc with field |
| | Disc with field | 10°/h | 83.9 | 5.83 | 5.02 | 4.82 | Disc with field |
| 29 October 2009, 64°S | Globe | 3°/h | 4.38 | 19,651 | 108,369 | 4.42 | Globe |
| | Globe | 10°/h | 4.38 | 1,462 | 5,412 | 4.42 | Globe |
| | Disc | 3°/h | 4,084 | 60.9 | 41,374 | 4.42 | Disc |
| | Disc | 10°/h | 2,957 | 7.83 | 33.2 | 4.42 | Disc |
| | Disc with field | 3°/h | 3,275 | 283 | 144 | 4.42 | Disc with field |
| | Disc with field | 10°/h | 1,814 | 222 | 8.26 | 4.42 | Disc with field |

The origin had the lowest cost in 23 of 24 cases. In the one miss, shown in
bold, a track made by the disc without the field was fitted better by the
disc with the field (19.0) than by its own origin (56.8). Both were far
above the known cost of 4.82, and the globe's cost was 138.

## Was the origin recovered?

The plan counts the origin as recovered if its own fit costs no more than
10% above the known cost. A fit can end slightly below the known cost,
because it also fits part of the added noise.

| Origin | Recovered | Own fit ÷ known cost, lowest to highest | Own fits that met the stopping check |
| --- | ---: | --- | ---: |
| Globe | 8 of 8 | 0.96 to 0.99 | 2 of 8 |
| Disc without the field | 1 of 8 | 0.99, 1.35, 1.44, 1.77, 2.81, 2.89, 11.8, 13.8 | 0 of 8 |
| Disc with the field | 3 of 8 | 0.97, 1.04, 1.08, 1.13, 1.13, 1.16, 1.87, 32.6 | 1 of 8 |

The three largest shortfalls were at 3°/hour on the two southern stretches.
At 10°/hour no origin's fit ended more than 2.9 times above the known cost.

## Size of the preference

The plan sets the made tracks beside the real stretches. The second column
is the ratio the real stretch gave in the wider-gyro-offset check. The third
is the same ratio on the track the globe made. The last two are the globe's
cost divided by the origin's on the tracks a disc made.

| Stretch | Allowance | Real stretch: lower disc ÷ globe | Globe-made: lower disc ÷ globe | Disc-made: globe ÷ disc | Made by disc with field: globe ÷ that disc |
| --- | ---: | ---: | ---: | ---: | ---: |
| 14 April 2010 | 3°/h | 710 | 724 | 7.3 | 41 |
| | 10°/h | 1.06 | 1.03 | 1.33 | 1.35 |
| 9 April 2010 | 3°/h | 8,500 | 9,600 | 4,400 | 24 |
| | 10°/h | 1.23 | 1.04 | 175 | 3.8 |
| 29 September 2015 | 3°/h | 26 | 26 | 2.4 | 16 |
| | 10°/h | 9.2 | 9.5 | 18 | 17 |
| 29 October 2009 | 3°/h | 4,400 | 4,500 | 67 | 23 |
| | 10°/h | 335 | 334 | 378 | 220 |

- The tracks the globe made give nearly the same ratios as the real
  stretches. That was to be expected and adds little. A globe-made track is
  the globe's fit of the real stretch plus noise of the size the real fit
  left over, so it lies close to the real GPS track.
- The tracks a disc made give the opposite order. This is the informative
  half: handed a track from a disc, the procedure put a disc first every
  time, by 1.3 to 4,400 times.
- In the one miss, the globe's cost was 2.4 times the origin's and 7.3 times
  that of the disc with the field, which had the lowest cost.

## Gyro offsets

A candidate that lacks part of the origin's steady turning can make up for
it with a constant offset on the pitch gyro. The needed offset was worked
out for each wrong candidate as in the wider-gyro-offset check, from each
stretch's mean GPS course, latitude and speed. Values are in °/hour at the
10°/hour allowance.

| Stretch | Disc on the globe's track: needed, fitted | Disc with field on the globe's track: needed, fitted | Globe on the disc's track: needed, fitted | Globe on the track of the disc with field: needed, fitted |
| --- | ---: | ---: | ---: | ---: |
| 14 April 2010 | −5.9, −5.8 | −7.1, −7.1 | 3.0, 1.2 | 4.1, 1.7 |
| 9 April 2010 | −12.1, −10.0 | −7.5, −7.6 | 9.2, −10.0 | 4.5, 3.5 |
| 29 September 2015 | −8.8, −8.0 | −7.9, −6.6 | 5.9, 2.1 | 5.0, 1.3 |
| 29 October 2009 | −6.2, −5.9 | −7.6, −10.0 | 3.2, −6.4 | 4.5, −8.6 |

- **Discs fitted to a globe's track** asked for the needed offset. Six of
  the eight fitted values are within 1.3°/hour of it, and the other two sit
  at the 10°/hour limit. At 3°/hour, where every needed value was out of
  reach, all eight sat at the limit on the needed side. The real stretches
  showed the same pattern.
- **The globe fitted to a disc's track** followed the needed value only
  loosely. Five of eight fitted values have the right sign and fall short by
  1.0 to 3.8°/hour. Three have the opposite sign. A pitch offset alone does
  not let the globe imitate these discs. Most of them have many other known
  settings at a limit as well, as the count further down shows.

## What was expected

| Expectation in the plan | Outcome |
| --- | --- |
| On the two southern stretches the origin has the lowest cost in every case, and the wrong candidates cost many times more. | Held between the globe and the discs: 7 to 4,500 times in every case. Did not hold between the two discs: one miss, and in three other cases the wrong disc cost less than twice the origin. |
| On the two northern stretches at 3°/hour the origin has the lowest cost. | Held in 6 of 6 cases, by at least 7 times. |
| On the two northern stretches at 10°/hour the globe and the disc with the field cost about the same, whichever of them made the track. | Held when the globe made the track: 3% to 4% apart. Did not hold when the disc with the field made it: the globe cost 1.35 and 3.8 times more. |

## Added after the result was seen

The known settings of each origin come from its saved fit of the real
stretch, and some of those settings sit at the edge of their allowed range.
This count was made **after the planned result was seen** and is not part of
the fixed plan.

| Stretch | Origin | Known settings at a limit, of 26 | Own fit ÷ known at 3°/h | At 10°/h |
| --- | --- | ---: | ---: | ---: |
| 14 April 2010 | Globe | 3 | 0.98 | 0.98 |
| | Disc | 14 | 0.99 | 2.89 |
| | Disc with field | 9 | 1.16 | 1.13 |
| 9 April 2010 | Globe | 3 | 0.96 | 0.96 |
| | Disc | 12 | 1.35 | 2.81 |
| | Disc with field | 8 | 0.97 | 1.08 |
| 29 September 2015 | Globe | 2 | 0.99 | 0.98 |
| | Disc | 17 | 11.8 | 1.44 |
| | Disc with field | 3 | 1.13 | 1.04 |
| 29 October 2009 | Globe | 2 | 0.99 | 0.99 |
| | Disc | 17 | 13.8 | 1.77 |
| | Disc with field | 17 | 32.6 | 1.87 |

The three worst recoveries are the three tracks whose known settings sit at
17 of 26 limits. The tracks with two or three settings at a limit were
recovered or nearly so, whichever candidate made them. So this check cannot
say whether the procedure has trouble with the disc as a shape or with any
answer that lies against many limits. For the published fits the difference
matters little: the discs' fits of the real stretches did end against many
limits, which is the kind of answer the procedure did not finish here.

## What this means for the published comparison

- **The order.** The procedure returned the globe for every track the globe
  made and a disc for every track a disc made. It does not favour the globe
  regardless of the data. On the real stretches it returned the globe.
- **The sizes.** Published statements that the disc's cost is at least so
  many times the globe's rest on disc fits of the kind that stopped short
  here. Those disc costs are upper limits. On these made tracks the
  shortfall reached 33 times at 3°/hour and 2.9 times at 10°/hour. The
  published fits used a 1°/hour allowance, which this check did not include.
- **What it cannot say.** The shortfall was measured on tracks a disc made.
  Whether a disc's fit of the real track falls short by a similar factor is
  unknown. The check gives no corrected ratio.
- **A next check.** Find how many evaluations and starts a disc's fit needs
  to get back to a track it made. Then give every candidate that same
  allowance on the real stretches. This needs its own fixed plan. That check
  has since run: five rounds recovered 23 of 24 cases, one short of its
  rule, so no allowance was adopted.
  [Repeated search](../ilvis0-known-answer-search/RESULT.md)

## Limits

- The same software makes the tracks and fits them. The check tests starting
  values, limits, solver and stopping. It does not test the motion
  equations, which the review checked separately by derivation.
- Only the GPS track is replaced. Each made track describes a world in which
  the instrument recorded exactly what it did record.
- The known settings keep every gyro offset within 3°/hour.
- There are four stretches, one noise draw per stretch and one start per
  fit. A different draw or start could change individual cases.
- 61 of the 72 fits ran to the evaluation limit, and one more stopped
  earlier without meeting the stopping check. An unfinished fit of a wrong
  candidate could also come down with more evaluations, so the ratios on
  this page could move either way.
- The result says whether the procedure can tell the candidates apart. It
  adds no evidence about the shape of the Earth and carries no statistical
  significance.

## Run record

All 72 fits returned a result, with no errors and no interruptions. The run
charged 13,851 of its 14,544 allowed model evaluations on two workers and
took under 13 hours. No recovery stage was needed. Each track was made only
after the saved settings reproduced the saved cost on the real GPS track.
The three fits of each made track were checked to have been given the same
track.

## Files

- [`result.json`](result.json) and [`fits.csv`](fits.csv) hold every cost,
  fitted offset and needed offset.
- [`cases.json`](cases.json), [`qualification.json`](qualification.json) and
  [`tests.xml`](tests.xml) record the stretches, the known settings, the
  bound sources and the tests run before the study was frozen.

The tables are rebuilt from the 72 sealed fits by the command below. The
fits are attached to the release `evidence-procedure-checks-20261130`.
Restore them before running it.
[Release files](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files)

```sh
env PYTHONPATH=analysis python analysis/tests/run_numerical.py --workers 1 --threads 1 -- python -m lll.ilvis0_known_answer_report
```

[Plan](PLAN.md) · [Next steps](../NEXT_STEPS.md) · [Study index](../STUDIES.md)
