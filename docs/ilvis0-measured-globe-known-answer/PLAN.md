# Plan: can a fit return a known size, turning and rotation of the globe?

## Question

Every fit so far compared fixed candidates: a globe of the standard size,
turning and rotation against a disc. A proposed study would instead measure
those three quantities, by leaving them free in the fit of each stretch and
reporting their spread across flight dates.

Before any real stretch is fitted that way, this check asks whether such a
fit works when the answer is known. GPS tracks are made by globes whose
size, turning and rotation are set to chosen values, some of them not the
standard ones. The fit is then given each track with the three quantities
free.

Two earlier checks looked for a rule that shows a fit has finished, and
neither rule was adopted. The
[second](../ilvis0-known-answer-finish/RESULT.md) found a fit that met its
own stopping check 13% above the known cost. So this check does not rely on
the stopping check. Each case is searched from two different starting
values, and the check asks whether agreement between the two can be trusted.

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the motion measurements. The **cost** is
the sum of squared differences between the GPS positions and the positions
computed from the recorded motion data, after the adjustable settings are
fitted. Lower is better. A **round** is one run of the published fit with
its limit of 200 evaluations.

## The three quantities

Each is a multiplier that equals 1 in the globe candidate.

| Quantity | What it changes |
| --- | --- |
| Size | The number of metres in one degree of latitude or longitude: the globe's radius. |
| Turning | How fast "level" tips forward as the aircraft moves over the surface. It is 1 on a globe and 0 on a flat surface. |
| Rotation | The size of the background rotation the gyros are assumed to sense. Its direction keeps the standard pattern. |

A [calculation without fits](../ilvis0-parameter-information/RESULT.md)
estimated that one stretch holds this information at about 7% for the size,
17% for the turning and 19% for the rotation when all three are free. Those
are best-case numbers. This check measures what the fit actually returns.

## The fit being tested

The fit is the published one with three more adjustable settings: the size,
the turning and the rotation, all free together. The other settings and
their limits are unchanged. The three new settings need a copy of the
fitting software in which they can be changed. Before any search runs, the
copy must give exactly the published software's positions when all three
are 1, and its sensitivity to each new setting must match a direct
difference of two runs.

The limits of the new settings are wide: 0.5 to 2 for the size, and −1 to 3
for the turning and the rotation.

One starting value depends on the size. The fit reads the aircraft's
starting speed from the GPS track in degrees per second and converts it to
metres per second. In this fit that conversion uses the fitted size, so a
larger globe starts with a proportionally higher speed. The fit may still
adjust the starting speed by up to 20 metres per second, as before.

## The tracks

The check uses the nine stretches of the stopping-check study: four in the
north and five in the south, on nine flight dates. On each, the globe's
saved fit supplies the other settings. A track is made by running the globe
once with those settings and a chosen size, turning and rotation on the
recorded IMU data. The positions it computes replace the GPS track, with
noise added at the size of the globe's saved fit. The cost of the known
settings on the made track is then known exactly.

There are nine sets of chosen values. Each quantity takes three levels, and
every pair of levels occurs once. The table gives the size for each
combination of rotation and turning.

| Rotation | Turning 0.7 | Turning 1.0 | Turning 1.3 |
| ---: | ---: | ---: | ---: |
| 0.7 | 1.15 | 0.85 | 1.00 |
| 1.0 | 0.85 | 1.00 | 1.15 |
| 1.3 | 1.00 | 1.15 | 0.85 |

The middle cell is the standard globe. Each stretch gets three of the nine
sets, chosen by its place in date order so that it sees every level of
every quantity once. Each set is used on three stretches.

Each of those 27 tracks is made twice, as in the stopping-check study:

| Track made from | Fitted at | Cases |
| --- | --- | ---: |
| The globe's published fit at 1°/hour | 1°/hour | 27 |
| The globe's saved fit at 3°/hour | 3°/hour and 10°/hour | 54 |

That gives 81 cases. A track is made only after its saved settings
reproduce their saved cost on the real GPS track. No real GPS track is
fitted with the three quantities free in this check.

## The search

Each case gets two searches, 162 in all. Both start from the published
starting values for the other settings. They differ in where the three
quantities start:

- **Low start:** size 0.8, turning 0.5, rotation 0.5.
- **High start:** size 1.2, turning 1.5, rotation 1.5.

Neither start equals any chosen value. A search repeats the fit, each round
starting where the last stopped, until a round meets the stopping check,
a round ends exactly where it began, or 15 rounds have run. It is given the
made track and the recorded IMU data, and nothing else.

## How the result will be read

**Recovered.** As before, a search has recovered if its final cost is no
more than 10% above the known cost.

**Agreement.** The two searches of a case agree if their final costs differ
by no more than 1% and their values differ by no more than 0.02 for the
size and 0.05 for the turning and the rotation. The case's value is then
the mean of the two.

The rule is fixed now and has two parts.

1. **Can agreement be trusted?** The rule passes this part only if, in every
   case where the two searches agree, both have recovered.
2. **Does the fit follow the known values?** This is read separately for
   each quantity at each of the three allowances, on the cases that agree.
   A quantity is followed if the median of its fitted values rises with its
   three chosen levels: lowest where the chosen value was lowest, highest
   where it was highest. Each level has nine cases. A quantity is not judged
   at an allowance where fewer than six of the nine cases agree at any
   level.

What each outcome would mean:

- **Part 1 fails in any case.** Two searches can agree on a wrong answer. No
  measurement of real stretches is planned with this method.
- **Part 1 passes and a quantity is followed at an allowance.** That
  quantity may be measured on real stretches at that allowance, under a
  separate fixed plan, and reported only where two searches agree. The
  turning and the rotation each partly stand in for the other, so they are
  measured only where both are followed.
- **Part 1 passes and a quantity is not followed or not judged.** That
  quantity is not measured at that allowance.

The result will also give, for each quantity and allowance, the median
error and the median size of the error, and compare them with the numbers
from the calculation without fits.

What is expected, stated before any fit:

- Part 1 passes.
- The two searches agree in at least 20 of the 27 cases at 1°/hour and at
  3°/hour. Fewer agree at 10°/hour.
- The size is followed at all three allowances, with a median error size
  under 8%.
- The turning and the rotation are followed at 1 and 3°/hour, with a median
  error size under 20%. At 10°/hour this is least certain, because a gyro
  offset can stand in for more of each.
- The standard globe's tracks return values near 1, within the same error
  sizes.

A failure of part 1, any search that does not recover, and any quantity
that is not followed or not judged will each be reported at the top of the
result.

## Limits fixed in advance

- The same software makes the tracks and fits them. The check tests the
  fit. It does not test the motion equations.
- The made tracks have constant sensor offsets, as the fit assumes. Real
  offsets may change during a stretch. Passing here shows the fit works when
  its own assumptions hold, which is necessary for a measurement and not
  sufficient.
- The rotation keeps the standard direction pattern and only its size is
  free. A rotation with a free direction is a later question.
- The chosen values are far apart so that following them can be judged on
  nine cases. The check does not show how small a difference the fit can
  detect.
- There are nine stretches and one noise draw per track.
- The result adds no evidence about the shape or size of the Earth and
  carries no statistical significance.

## Limits and recovery

There are 162 searches, on two workers with one numerical thread each. A
search may use up to 3,017 model evaluations: two to remake its track and
201 for each of 15 rounds. Remaking a track takes one run at the standard
values, to confirm the saved cost, and one at the chosen values. The total
is at most 488,754. If the searches
behave like the globe's earlier ones, the run will use about a fifth of
that and take five to eight days. It has a 28-day cooperative time limit.
Every evaluation is charged before it runs.

Each search is one sealed task, because each round depends on the one before
it. Every finished round is saved. If the computer restarts, finished
searches are reused. A search cut off by a restart or by the time limit is
sealed as interrupted and stays charged, which costs at most one search per
worker, up to about nine hours for the slowest. The shared task-recovery
procedure may rerun only those searches under its own finite limits. A fit
that ran and failed is kept as a failure and is not rerun.

The plan, the fixed cases and the software will be published before the run
starts.

[Stopping-check result](../ilvis0-known-answer-finish/RESULT.md) · [What one stretch can measure](../ilvis0-parameter-information/RESULT.md) · [Next steps](../NEXT_STEPS.md)
