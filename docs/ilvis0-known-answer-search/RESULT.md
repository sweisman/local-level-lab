# Repeating the fit recovers 23 of 24 known-answer cases, one short of the rule

The [known-answer check](../ilvis0-known-answer/RESULT.md) found that a
disc's own fit often stopped before it got back to a track that disc had
made. This check asked what the published fit needs in order to finish. It
repeated the fit from where it stopped, for up to five rounds, from three
different starting points. The [plan](PLAN.md), including the rule for
reading the result, was fixed before any search ran.

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the motion measurements. The **cost** is
the sum of squared differences between the GPS positions and the positions
computed from the recorded motion data, after each candidate's adjustable
settings are fitted. Lower is better. A **round** is one run of the published
fit, unchanged, with its limit of 200 evaluations. A fit has **recovered** a
track if its cost is no more than 10% above the cost of the settings that
made the track, which is known exactly.

## Summary of findings

- **No allowance qualifies under the rule fixed in the plan.** The rule
  needed all 24 cases recovered within some number of rounds from one to
  five. From the published start, 12, 19, 21, 21 and 23 of the 24 cases had
  recovered after rounds one to five. Taking the best of the three starts
  gave 13, 20, 21, 21 and 23.
- **One case was never recovered.** It is the track made by the disc with
  the field on 29 October 2009, fitted at 10°/hour. After five rounds its
  cost was 1.50 times the known cost from the published start and 1.82 and
  1.96 times from the other two starts. The cost was still falling in every
  round.
- **What that means, as the plan stated it.** Repeating the published fit is
  not enough. The published disc costs stay upper limits. The next step is
  a change of solving method, tested on these same tracks before any real
  stretch is refitted.
- **The control failed in one case of 24.** The control starts with every
  instrument setting at its known value and gets one round. On the track
  made by the disc without the field on 29 September 2015, at 3°/hour, it
  ended at 1.42 times the known cost. The plan's reading is that the
  difficulty in that case is not in finding the instrument settings.
- **One globe search from a shifted start did not recover in round one.** It
  stood at 1.19 times the known cost after round one and recovered in round
  two. All 24 globe searches had recovered by round two.
- **Repeating helps a disc's fit a great deal.** From the published start,
  4 of the 16 disc cases had recovered after one round and 15 of 16 after
  five.
- Round one of the published start gave exactly the cost saved by the
  known-answer check in all 24 cases.
- The check tests the fitting procedure. It adds no evidence about the shape
  of the Earth and carries no statistical significance.

## How the check worked

The check used the 12 made tracks of the known-answer check: four stretches,
each with a track made by the globe with the specified field, by the disc
without the field and by the disc with the field. Each track was remade
exactly and had to match the fingerprint saved by that check.

Each track was fitted only by the candidate that made it, at gyro-offset
allowances of 3 and 10°/hour. That gives 24 cases. Each case got four
searches, 96 in all.

| Search | Where it starts | Rounds |
| --- | --- | ---: |
| Published start | The published starting values, worked out from the first ten seconds of the track being fitted. | Up to 5 |
| Shifted start 1 | The published start, with each of 14 instrument settings moved to a point drawn at random from the middle half of its allowed range. | Up to 5 |
| Shifted start 2 | The same, with a second draw. | Up to 5 |
| Control | Every instrument setting at its known value. | 1 |

A later round starts from the settings at which the round before it stopped.
A search ends early if a round meets the stopping check, or if a round ends
exactly where it began. The first three searches are blind: they are given
the made track and the recorded IMU data and nothing else.

## Cost after every round, from the published start

Each number is the cost divided by the known cost. A dash means the search
had already ended. A fit can end slightly below 1, because it also fits part
of the added noise.

| Stretch | Made and fitted by | Allowance | Round 1 | Round 2 | Round 3 | Round 4 | Round 5 | How it ended |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 14 April 2010, 73°N | Globe | 3°/h | 0.98 | 0.98 | – | – | – | Stopping check met |
|  | Globe | 10°/h | 0.98 | 0.98 | – | – | – | Stopping check met |
|  | Disc | 3°/h | 0.99 | 0.98 | – | – | – | Stopping check met |
|  | Disc | 10°/h | 2.89 | 1.06 | 1.00 | 0.99 | 0.99 | Round limit |
|  | Disc with field | 3°/h | 1.16 | 0.98 | – | – | – | Stopping check met |
|  | Disc with field | 10°/h | 1.13 | 0.98 | 0.98 | – | – | Stopping check met |
| 9 April 2010, 72°N | Globe | 3°/h | 0.96 | – | – | – | – | Stopping check met |
|  | Globe | 10°/h | 0.96 | – | – | – | – | Stopping check met |
|  | Disc | 3°/h | 1.35 | 0.98 | – | – | – | Stopping check met |
|  | Disc | 10°/h | 2.81 | 1.01 | 0.98 | – | – | Stopping check met |
|  | Disc with field | 3°/h | 0.97 | – | – | – | – | Stopping check met |
|  | Disc with field | 10°/h | 1.08 | 0.97 | – | – | – | Stopping check met |
| 29 September 2015, 59°S | Globe | 3°/h | 0.99 | 0.99 | – | – | – | Stopping check met |
|  | Globe | 10°/h | 0.98 | 0.98 | – | – | – | Stopping check met |
|  | Disc | 3°/h | 11.8 | 1.94 | 1.00 | – | – | Stopping check met |
|  | Disc | 10°/h | 1.44 | 1.32 | 1.27 | 1.15 | 1.07 | Round limit |
|  | Disc with field | 3°/h | 1.13 | 1.00 | 0.99 | 0.99 | 0.99 | Round limit |
|  | Disc with field | 10°/h | 1.04 | 1.01 | 0.99 | 0.99 | – | Stopping check met |
| 29 October 2009, 64°S | Globe | 3°/h | 0.99 | 0.99 | 0.99 | – | – | Stopping check met |
|  | Globe | 10°/h | 0.99 | 0.99 | – | – | – | Stopping check met |
|  | Disc | 3°/h | 13.8 | 1.05 | 0.99 | – | – | Stopping check met |
|  | Disc | 10°/h | 1.77 | 1.70 | 1.51 | 1.14 | 1.01 | Round limit |
|  | Disc with field | 3°/h | 32.6 | 1.65 | 1.00 | – | – | Stopping check met |
|  | Disc with field | 10°/h | 1.87 | 1.79 | 1.71 | 1.63 | **1.50** | Round limit |

Number of the 24 cases recovered by the end of each round:

| Search | Round 1 | Round 2 | Round 3 | Round 4 | Round 5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Published start | 12 | 19 | 21 | 21 | 23 |
| Shifted start 1 | 10 | 17 | 21 | 21 | 21 |
| Shifted start 2 | 10 | 15 | 20 | 21 | 22 |
| Best of the three | 13 | 20 | 21 | 21 | 23 |

From the published start, the globe had recovered in all 8 of its cases
after round one. The disc without the field had recovered in 1, 5, 6, 6 and
8 of its 8 cases after rounds one to five, and the disc with the field in 3,
6, 7, 7 and 7.

## Does the starting point matter?

Each number is the cost at the end of the search divided by the known cost,
with the number of rounds run in brackets. Bold marks a search that had not
recovered. The control ran one round.

| Stretch | Made and fitted by | Allowance | Published start | Shifted start 1 | Shifted start 2 | Control |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 14 April 2010, 73°N | Globe | 3°/h | 0.98 (2) | 0.98 (3) | 0.98 (2) | 0.98 |
|  | Globe | 10°/h | 0.98 (2) | 0.98 (3) | 0.98 (2) | 0.98 |
|  | Disc | 3°/h | 0.98 (2) | 0.99 (1) | 0.99 (2) | 0.98 |
|  | Disc | 10°/h | 0.99 (5) | 0.99 (4) | 1.00 (3) | 0.99 |
|  | Disc with field | 3°/h | 0.98 (2) | 0.98 (3) | 0.98 (3) | 0.98 |
|  | Disc with field | 10°/h | 0.98 (3) | 0.97 (3) | 0.98 (3) | 0.97 |
| 9 April 2010, 72°N | Globe | 3°/h | 0.96 (1) | 0.96 (2) | 0.96 (2) | 0.96 |
|  | Globe | 10°/h | 0.96 (1) | 0.96 (2) | 0.96 (1) | 0.96 |
|  | Disc | 3°/h | 0.98 (2) | 0.98 (3) | 0.98 (3) | 0.98 |
|  | Disc | 10°/h | 0.98 (3) | 0.97 (3) | 0.97 (4) | 0.98 |
|  | Disc with field | 3°/h | 0.97 (1) | 0.97 (2) | 0.97 (2) | 0.97 |
|  | Disc with field | 10°/h | 0.97 (2) | 0.96 (3) | 0.97 (3) | 0.97 |
| 29 September 2015, 59°S | Globe | 3°/h | 0.99 (2) | 0.99 (3) | 0.99 (3) | 0.99 |
|  | Globe | 10°/h | 0.98 (2) | 0.99 (3) | 0.98 (2) | 0.98 |
|  | Disc | 3°/h | 1.00 (3) | 1.00 (5) | 1.00 (5) | **1.42** |
|  | Disc | 10°/h | 1.07 (5) | **1.14** (5) | 1.07 (5) | 1.07 |
|  | Disc with field | 3°/h | 0.99 (5) | 0.99 (4) | 0.99 (5) | 0.99 |
|  | Disc with field | 10°/h | 0.99 (4) | 0.99 (5) | 0.99 (5) | 0.99 |
| 29 October 2009, 64°S | Globe | 3°/h | 0.99 (3) | 0.99 (2) | 0.99 (3) | 0.99 |
|  | Globe | 10°/h | 0.99 (2) | 0.99 (2) | 0.99 (3) | 0.99 |
|  | Disc | 3°/h | 0.99 (3) | 0.99 (5) | 0.99 (3) | 0.99 |
|  | Disc | 10°/h | 1.01 (5) | **1.57** (5) | **1.46** (5) | 0.99 |
|  | Disc with field | 3°/h | 1.00 (3) | 1.00 (3) | 0.99 (5) | 0.99 |
|  | Disc with field | 10°/h | **1.50** (5) | **1.82** (5) | **1.96** (5) | 0.99 |

- **A search that finished ended in the same place whatever its start.** In
  the 23 cases the published start recovered, 43 of the 46 shifted searches
  ended within 1.2% of the published start's final cost.
- **The start changed how long the hard cases took.** The other three
  shifted searches were still short after five rounds, at 1.06, 1.44 and
  1.55 times the published start's final cost. The shifted starts recovered
  21 and 22 cases in five rounds against 23 for the published start.
- **No start was best throughout.** The published start ended lowest in 9
  cases, shifted start 1 in 6 and shifted start 2 in 9. Where all three
  recovered, the differences are about 1% or less.
- **Shifted starts often began much further away.** On the 29 October 2009
  tracks at 10°/hour their round-one costs were 440 to 1,250 times the known
  cost, against 1.8 to 1.9 from the published start.

## The control

| Made and fitted by | Recovered in its one round | Cost ÷ known, lowest to highest |
| --- | ---: | --- |
| Globe | 8 of 8 | 0.96 to 0.99 |
| Disc without the field | 7 of 8 | 0.98 to 0.99 in six cases, then 1.07 and 1.42 |
| Disc with the field | 8 of 8 | 0.97 to 0.99 |

The control held the known cost in 23 of 24 cases. That includes the case no
blind search recovered, where it ended at 0.99. So the known answer of that
case is a place where the fit stays; the blind searches had not reached it
in five rounds.

In the one failure, the control ran to the evaluation limit of its single
round and ended at 1.42 times the known cost. The three blind searches of
that same case all recovered, by rounds three, two and four. Twelve of the 24
controls ended their round without meeting the stopping check.

## What was expected

| Expectation in the plan | Outcome |
| --- | --- |
| The globe's fit recovers in round one from all three starts. | Held in 23 of the 24 globe searches. One search from shifted start 1 stood at 1.19 after round one and recovered in round two. Another was at 1.099, just inside the 10% line. |
| A disc's cost falls with every round. | Held. Of 125 later rounds in the disc searches, 124 lowered the cost. The other ended exactly where it began. |
| Most disc cases recover within five rounds from the published start. | Held: 15 of 16. |
| The three cases whose known settings sit at 17 of 26 limits, at 3°/hour, may not recover. | They recovered, by round three from the published start. The expectation pointed at the wrong cases: the slow ones were the same three tracks at 10°/hour. |
| Where the published start recovers, the shifted starts end at about the same cost. | Held in 43 of 46 shifted searches. The other three were still short after five rounds. |
| The control recovers in every case. | Did not hold: 23 of 24. |

## Added after the result was seen

The two readings below were made **after the planned result was seen**. They
are not part of the fixed plan and were found on the same 24 cases they
describe. Neither changes the result above.

**The allowance mattered more than the candidate.** Cases recovered from the
published start, by the end of each round:

| Allowance | Round 1 | Round 2 | Round 3 | Round 4 | Round 5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 3°/hour, 12 cases | 6 | 10 | 12 | 12 | 12 |
| 10°/hour, 12 cases | 6 | 9 | 9 | 9 | 11 |

At 3°/hour every case had recovered by round three. The three cases that
took five rounds or were never recovered are all at 10°/hour. They are the
three tracks whose known settings sit at 17 of 26 limits when the allowance
is 3°/hour. At 10°/hour those settings lie inside a wider range, and the
search took longer to find them.

**Meeting the stopping check went with recovery.** Of the 96 searches, 70
met the stopping check, and all 70 had recovered. The 7 searches that had
not recovered all ended at their round limit. The 6 blind ones among them
were still lowering the cost in their last round. The remaining 19 searches
had recovered without meeting the stopping check.

## What this means for the published comparison

- **The published disc costs remain upper limits.** No allowance from this
  check may be applied to the real stretches, because the rule fixed in
  advance was not met.
- **The shortfall looks like unfinished searching.** The known answer held
  when the fit was started there in 23 of 24 cases, and blind searches
  reached it in 23 of 24 cases given enough rounds. The exception in each
  count is a different case.
- **The published allowance was not tested.** The published fits used
  1°/hour. This check used 3 and 10°/hour.
- **The one miss of the known-answer check is not settled.** There, a track
  made by the disc without the field was fitted better by the disc with the
  field (19.0) than by its own origin (56.8). The origin's own fit now ends
  at the known cost of 4.82. The wrong candidates were not searched further
  here, so this check cannot say which candidate would end lowest.
- **Next.** A change of solving method, tested on these tracks before any
  real stretch is refitted. It needs its own fixed plan. That check has
  since run: the fit was repeated until its stopping check was met, on
  these cases and on 45 new ones. One search met the stopping check without
  recovering, so that rule was not adopted either.
  [Result of that check](../ilvis0-known-answer-finish/RESULT.md)

## Limits

- The same software makes the tracks and fits them. The check tests the
  search. It does not test the motion equations.
- Only the origin's own fit is searched. The check cannot say whether a
  longer search changes which candidate has the lowest cost.
- Repeating the fit restarts the solver's step size each round. One long run
  could behave differently.
- The known settings come from fits of real stretches, and many sit at a
  limit. A track made from settings well inside the limits could be easier
  to recover.
- There are four stretches, one noise draw per stretch and two shifted
  starts.
- Recovered does not mean finished. Two cases crossed the 10% line only in
  round five, at 1.07 and 1.01, and were still at their round limit.
- Any method chosen next by looking at these 24 cases has been chosen on
  them. Confirming it would need tracks it was not chosen on.
- The result adds no evidence about the shape of the Earth and carries no
  statistical significance.

## Run record

All 96 searches returned a result, with no errors and no interruptions. The
run charged 41,448 of its 77,280 allowed model evaluations: 41,352 in fits
and 96 to remake the tracks. It ran on two workers for about 41 hours. No
recovery stage was needed. Every remade track matched the fingerprint saved
by the known-answer check; a search whose track did not match would have
stopped with an error.

## Files

- [`result.json`](result.json) and [`searches.csv`](searches.csv) hold the
  cost after every round of every search.
- [`cases.json`](cases.json), [`qualification.json`](qualification.json) and
  [`tests.xml`](tests.xml) record the cases, the bound sources and the tests
  run before the study was frozen.

The tables are rebuilt from the 96 sealed searches by the command below. The
searches are attached to the release `evidence-known-answer-search-20261202`.
Restore them before running it.
[Release files](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files)

```sh
env PYTHONPATH=analysis python analysis/tests/run_numerical.py --workers 1 --threads 1 -- python -m lll.ilvis0_known_answer_search_report
```

[Plan](PLAN.md) · [Known-answer result](../ilvis0-known-answer/RESULT.md) · [Next steps](../NEXT_STEPS.md) · [Study index](../STUDIES.md)
