# Plan: can the fitting procedure tell which shape made a GPS track?

## Question

Every published comparison fits a globe and a disc to the same recorded
flight and compares their costs. A procedure like that is only useful if it
can return either answer. The [review](../red-team-20261125/README.md) found
no test of this on whole stretches.

This check makes GPS tracks whose origin is known. Each candidate takes a turn
as the shape that produced the track. The published procedure is then run on
each track without being told the origin. Does the candidate that made the
track get the lowest cost, and does its fit get back to where the track came
from?

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the motion measurements. The **cost** is
the sum of squared differences between the GPS positions and the positions
computed from the recorded motion data, after each candidate's adjustable
settings are fitted. Lower is better.

## The four stretches

They are chosen by a rule from the 27 stretches of the
[wider-gyro-offset check](../ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md),
using the disc's cost divided by the globe's at 10°/hour.

| Stretch | Latitude | Why it is included | Ratio at 10°/hour |
| --- | ---: | --- | ---: |
| 14 April 2010 | 73°N | Northern stretch where the disc came closest | 1.06 |
| 9 April 2010 | 72°N | Northern stretch where it came second closest | 1.23 |
| 29 September 2015 | 59°S | Southern stretch where the disc came closest | 9.2 |
| 29 October 2009 | 64°S | Southern stretch with the median ratio | 335 |

## How a track is made

1. Take one candidate and its saved fit of the real stretch at the 3°/hour
   gyro-offset allowance. Those fitted settings become the known answer.
2. Run that candidate once with those settings on the recorded IMU data. The
   positions it computes replace the GPS track.
3. Add noise drawn from the same error law the fits assume. Its size is set
   so that pure noise costs as much as the lowest cost any candidate reached
   on the real stretch at 3°/hour. The noise draw is fixed by the stretch
   identifier and is the same for every candidate.

The recorded IMU data are not changed. Three candidates take a turn as the
origin: the globe with the specified field, the disc without the field, and
the disc with the field. That gives 12 made tracks.

Before a track is used, the run with the saved settings must reproduce the
saved cost on the real GPS track.

## What is fitted

Each made track gets six fits: the same three candidates at gyro-offset
allowances of 3 and 10°/hour. That is 72 fits, one start each.

Everything else is the published procedure: starting values worked out from
the first ten seconds of the track being fitted, GPS weights, every other
parameter limit, the solver and the limit of 200 evaluations per fit. A fit
is given the made track and the recorded IMU data and nothing else. It does
not see the known settings.

## How the result will be read

**Origin preferred.** For each made track and allowance, the candidate with
the lowest cost is named. The check passes for that case if it is the
candidate that made the track.

**Origin recovered.** The cost of the known settings on the made track is
known exactly, because only the noise is left over. The origin's own fit
counts as recovered if its cost is no more than 10% above that value.

**Size of the preference.** The cost of each wrong candidate is divided by
the cost of the origin's fit and set beside the ratio the real stretch gave.

**Offsets.** The fitted pitch-gyro offsets are compared with what each wrong
candidate would need to imitate the origin, as in the wider-gyro-offset
check.

What is expected, stated before any fit:

- On the two southern stretches the origin has the lowest cost in every case,
  whichever candidate made the track, and the wrong candidates cost many
  times more.
- On the two northern stretches at 3°/hour the origin has the lowest cost.
- On the two northern stretches at 10°/hour the globe and the disc with the
  field cost about the same, whichever of them made the track. The real
  stretches showed this near-match, and it would mean that cost alone cannot
  separate those two near the North Pole at that allowance.

What a failure would mean:

- If a disc's own fit does not recover a track that disc made, the procedure
  is not reaching the disc's best fit. The published disc costs on such
  stretches would then be too high by an unknown amount, and the published
  ratios would not be reliable there.
- If the globe has the lowest cost on a southern track made by a disc, the
  procedure favours the globe regardless of the data. The published
  preference would then not be supported by this procedure.

Either outcome would be reported at the top of the result and in the
project's summary of findings.

## Limits fixed in advance

- The same software makes the tracks and fits them. The check tests the
  fitting procedure: starting values, limits, solver and stopping. It does
  not test the motion equations, which the review checked separately by
  derivation.
- Only the GPS track is replaced. Each made track describes a world in which
  the instrument recorded exactly what it did record.
- The known settings keep every gyro offset within 3°/hour. A disc world
  whose gyros are off by about 7.5°/hour is the case the wider-gyro-offset
  check already covers.
- There are four stretches, one noise draw per stretch and one start per
  fit. Fits that reach the evaluation limit are reported as unfinished.
- The result says whether the procedure can tell the candidates apart. It
  adds no evidence about the shape of the Earth and carries no statistical
  significance.

## Limits and recovery

Two workers with one numerical thread each. Each fit may use up to 201 model
evaluations, plus one to make its track: at most 14,544 in total. The four
stretches hold 366,314 IMU records, so the run is expected to take about
half a day and has a 48-hour cooperative time limit. Every evaluation is
charged before it runs. Each fit is one sealed task.

If the computer restarts, finished fits are reused. A fit cut off by a
restart or by the time limit is sealed as interrupted and stays charged. The
shared task-recovery procedure may rerun only those fits under its own
finite limits. A fit that ran and failed is kept as a failure and is not
rerun.

[Review](../red-team-20261125/README.md) · [Next steps](../NEXT_STEPS.md)
