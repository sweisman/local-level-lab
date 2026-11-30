# Plan: how much searching does a fit need to get back to a track it made?

## Question

The [known-answer check](../ilvis0-known-answer/RESULT.md) made GPS tracks of
known origin and fitted them with the published procedure. A disc's own fit
usually stopped short of the track that disc had made, after using all 200
of its evaluations. The published disc costs are therefore upper limits.

This check asks what the published fit needs in order to finish:

1. If the fit is repeated from where it stopped, does it get back to the
   known cost, and after how many rounds?
2. Does the starting point matter?
3. Started with the instrument settings at their known values, does the fit
   stay at the known cost?

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the motion measurements. The **cost** is
the sum of squared differences between the GPS positions and the positions
computed from the recorded motion data, after each candidate's adjustable
settings are fitted. Lower is better.

## The tracks

The check uses the 12 made tracks of the known-answer check: four stretches,
each with a track made by the globe with the specified field, by the disc
without the field and by the disc with the field. Each track is remade
exactly as before and must match the fingerprint saved by that check.

Each track is fitted only by the candidate that made it, at gyro-offset
allowances of 3 and 10°/hour. That gives 24 cases. The cost of the known
settings is known exactly for each.

## The four searches

A **round** is one run of the published fit, unchanged, with its limit of
200 evaluations. A later round starts from the settings at which the round
before it stopped. A search ends early if a round meets the stopping check,
or if a round ends exactly where it began.

Each case gets four searches.

| Search | Where it starts | Rounds |
| --- | --- | ---: |
| Published start | The published starting values, worked out from the first ten seconds of the track being fitted. | Up to 5 |
| Shifted start 1 | The published start, with each instrument setting moved to a point drawn at random from the middle half of its allowed range. | Up to 5 |
| Shifted start 2 | The same, with a second draw. | Up to 5 |
| Known instrument settings | Every instrument setting at its known value. This is a control. | 1 |

- The **instrument settings** that are shifted are the 14 the published start
  leaves at zero: the constant offset of each gyro and accelerometer, the
  scale error of each gyro, the timing offset, the antenna position and the
  gravity correction.
- The starting position, speed and orientation always come from the track
  being fitted. So do the accelerometer scale errors in the first three
  searches.
- Each draw is fixed by the stretch and the start number. Every candidate and
  both allowances get the same draw.
- The first three searches are blind. They are given the made track and the
  recorded IMU data and nothing else. The control is not blind and is not
  part of any allowance. It shows whether the known answer is a place where
  the fit stays.

Round one of the published start repeats a fit the known-answer check
already saved. The result will state whether it gives the same cost.

## How the result will be read

**Recovered.** As before, a fit counts as recovered if its cost is no more
than 10% above the known cost. The cost after every round is tabulated for
every case and search.

**Allowance to carry forward.** The rule is fixed now.

1. Take the smallest number of rounds, from one to five, at which the
   published-start search has recovered in all 24 cases. If there is one,
   the allowance is that many rounds from the published start.
2. If not, take the smallest number of rounds at which the best of the
   three blind searches has recovered in all 24 cases. If there is one, the
   allowance is that many rounds from each of the three starts.
3. If neither exists, no allowance qualifies. The cases still short are
   listed with their final costs.

**Control.** The cost of the control is reported against the known cost for
every case.

What is expected, stated before any fit:

- The globe's fit recovers in round one from all three blind starts.
- A disc's cost falls with every round. Most disc cases recover within five
  rounds from the published start. The three cases whose known settings sit
  at 17 of 26 limits, at 3°/hour, may not.
- Where the published start recovers, the shifted starts end at about the
  same cost. Where it does not, the effect of the start is unknown.
- The control recovers in every case.

What each outcome would mean:

- **An allowance qualifies.** The next study would give every candidate that
  allowance on real stretches, under its own fixed plan. That plan would
  first fit the made tracks with the wrong candidates at the same allowance,
  to confirm that the origin still has the lowest cost.
- **No allowance qualifies.** Repeating the published fit is not enough. The
  published disc costs stay upper limits, and the next step is a change of
  solving method, tested on these same tracks before any real stretch is
  refitted.
- **The control fails in some case.** The difficulty there is not in finding
  the instrument settings. It lies in the starting position, speed and
  orientation or in the last steps of the solver.
- **The globe fails from a shifted start.** The globe's recovery depends on
  the published start. That would be reported as plainly as a disc failure.

Any of the last three outcomes would be reported at the top of the result.

## Limits fixed in advance

- The same software makes the tracks and fits them. The check tests the
  search. It does not test the motion equations.
- Only the origin's own fit is searched. The check cannot say whether a
  longer search changes which candidate has the lowest cost.
- Repeating the fit restarts the solver's step size each round. One long run
  could behave differently. The repeated form is used because it leaves the
  published fit unchanged.
- The known settings come from fits of real stretches, and many sit at a
  limit. A track made from settings well inside the limits could be easier
  to recover.
- There are four stretches, one noise draw per stretch and two shifted
  starts.
- The result adds no evidence about the shape of the Earth and carries no
  statistical significance.

## Limits and recovery

There are 96 searches, on two workers with one numerical thread each. A
blind search may use up to 1,006 model evaluations: one to remake its track
and 201 for each of five rounds. The control may use 202. The total is at
most 77,280. The run is expected to take up to three days and has a
seven-day cooperative time limit. Every evaluation is charged before it
runs.

Each search is one sealed task, because each round depends on the one
before it. Every finished round is saved. If the computer restarts, finished
searches are reused. A search cut off by a restart or by the time limit is
sealed as interrupted and stays charged, which costs at most one search per
worker, about two hours. The shared task-recovery procedure may rerun only
those searches under its own finite limits. A fit that ran and failed is
kept as a failure and is not rerun.

[Known-answer result](../ilvis0-known-answer/RESULT.md) · [Next steps](../NEXT_STEPS.md)
