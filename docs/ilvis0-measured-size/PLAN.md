# Plan: measure the globe's size on real stretches

## Question

Every published fit compared fixed candidates: a globe of the standard size
against a disc. This study asks a different question. If the globe's size is
left free in the fit of a real stretch, what size do the recordings return,
and how much does it vary from one flight date to the next?

A [known-answer check](../ilvis0-measured-globe-known-answer/RESULT.md)
tested such a fit on GPS tracks made from chosen values. Under the rule fixed
before that check, one reading qualified for real stretches: the size, with
gyro offsets of up to 3°/hour allowed. This plan runs that one reading and
nothing wider.

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the motion measurements. The **cost** is
the sum of squared differences between the GPS positions and the positions
computed from the recorded motion data, after the adjustable settings are
fitted. Lower is better. A **round** is one run of the published fit with
its limit of 200 evaluations. The **allowance** is the largest constant gyro
offset the fit may assume, here 3°/hour.

## The fit

The fit is the one the check tested, with nothing changed. It is the
published fit of the globe candidate with three more adjustable settings,
all free together. Each is a multiplier that equals 1 in the standard globe.

| Quantity | What it changes | Reported here |
| --- | --- | --- |
| Size | The number of metres in one degree of latitude or longitude: the globe's radius. A change of 0.01 is about 64 km of radius. | Yes |
| Turning | How fast "level" tips forward as the aircraft moves over the surface. | No |
| Rotation | The size of the background rotation the gyros are assumed to sense. | No |

The turning and the rotation stay free because the check tested the fit
that way. They are not results of this study. The check could not judge the
rotation at any allowance, and its plan reports the turning only together
with the rotation. Their fitted values are saved with every search and
listed in the data file. The result page will not summarise them.

The limits of the three settings are the check's: 0.5 to 2 for the size, and
−1 to 3 for the turning and the rotation. The same copy of the fitting
software is used. Its tests are run again before this study is fixed.

## The stretches

The study uses the 27 stretches of the
[wider-gyro-offset check](../ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md):
the longest selected stretch on each of the 27 flight dates. Twenty-three
are in the south and four in the north. They were chosen before any fit, by
flight date and length alone, and are not reselected here.

Each stretch already has a saved fit of the standard globe at 3°/hour. That
fit is used in two ways and is never the starting point of a search:

- Before a search starts, one run confirms that the saved settings return
  their saved cost on the recording.
- The saved cost is a check on each search, described below.

## The search

Each stretch gets two searches, 54 in all. Both start from the published
starting values for the other settings. They differ in where the three
quantities start:

- **Low start:** size 0.8, turning 0.5, rotation 0.5.
- **High start:** size 1.2, turning 1.5, rotation 1.5.

A search repeats the fit, each round starting where the last stopped, until
a round meets the fit's own stopping check, a round ends exactly where it
began, or 15 rounds have run. It is given the recorded GPS track and the
recorded IMU data.

## How the result will be read

The rule is fixed now.

**Agreement.** As in the check, the two searches of a stretch agree if
their final costs differ by no more than 1% of the lower one and their
values differ by no more than 0.02 for the size and 0.05 for the turning and
the rotation.

**Known to be unfinished.** The fit being searched includes the standard
globe as one of its possible answers. So a finished search cannot end above
the standard globe's saved cost. A search that does end above it is known
to be unfinished. This safeguard is added here because, in the check, every
search reached the known cost, so the check never showed that agreement
alone would catch an unfinished search.

**Reported.** A stretch's size is reported only if both searches returned a
fit, neither is known to be unfinished, and the two agree. The stretch's
size is then the mean of the two.

**The result.** It has three parts.

1. How many of the 27 stretches are reported, and why each of the others is
   not.
2. If at least nine stretches are reported: the median of their sizes, the
   lowest and the highest, and the range that holds the middle half. Each
   stretch's size is listed with its flight date and hemisphere.
3. If fewer than nine are reported, the result gives the count and no
   median. Nine is a third of the stretches. It is a judgment, fixed here.

The spread across flight dates is the only measure of uncertainty. No
confidence interval and no statistical significance will be given.

The result will also give, for every search, how far its final cost is
below the standard globe's saved cost. Three more free settings always
allow a lower cost, so a lower cost alone shows nothing.

## What is expected

Stated before any fit:

- Every search returns a fit, and none is known to be unfinished.
- At least 14 of the 27 stretches agree. In the check 18 of 27 agreed at
  3°/hour, on tracks that followed the fit's own assumptions. Real stretches
  may agree less often.
- The median size is within 0.02 of 1, and the middle half of the sizes
  spans no more than 0.05. In the check's agreeing cases at 3°/hour the
  size was typically 0.8% from the chosen value, and 2.4% at most.

## What each outcome would mean

- **Fewer than nine stretches are reported.** This method does not give a
  measurement of the size on real stretches. The recordings would then
  differ from the made tracks in some way that matters to this fit, and the
  result would not show which.
- **Nine or more are reported.** The median and the spread are the result:
  the size these recordings return under this fit. A median near 1 agrees
  with the standard globe's radius. A median away from 1 does not. Either is
  reported as found.
- **The sizes are widely spread.** Single stretches then do not pin the
  size down, whatever the median is.

The study assumes the globe's equations and asks what radius they need. It
does not fit the disc and is not a comparison of the globe with the disc.

## Limits fixed in advance

- The check that supports this fit used made tracks with constant sensor
  offsets, as the fit assumes, and noise at the size of the globe's saved
  fit. Real offsets may change during a stretch.
- The size qualified at 3°/hour only, with the fewest agreeing cases the
  check's rule accepts. It was not judged at 1 or 10°/hour, and those
  allowances are not run.
- Agreement between two searches does not guarantee a small error. In the
  check, two of the 53 cases that agreed had a turning far from the chosen
  value. The size was within 3% of the chosen value in all 53.
- The comparison with the standard globe's saved cost catches only a search
  that ends above that cost. A search can end below it and still be
  unfinished.
- The size is fitted together with 28 other settings. The check shows how
  they trade off against the size only on made tracks.
- The size multiplies the standard globe. Its flattening is not fitted.
- There is one stretch per flight date, 27 in all, and 23 are in the south.
  All were flown steadily at high speed by the same aircraft programme.
- Nine of the 27 are the stretches whose recorded IMU data the check used to
  make its tracks. Their real GPS tracks were not fitted in the check.
- The result carries no statistical significance.

## Limits and recovery

There are 54 searches, on two workers with one numerical thread each. A
search may use up to 3,016 model evaluations: one to confirm the saved cost
and 201 for each of 15 rounds. The total is at most 162,864. On the made
tracks a search used about 430 evaluations, and 54 such searches would take
about a day. Real tracks may need more rounds, so the run is expected to
take one to three days. It has a 21-day cooperative time limit. Every
evaluation is charged before it runs.

Before this study was fixed, a software test confirmed on all 27 recordings
that the saved settings return their saved cost, and ran the fitting
software once at each start to show that it runs there. Those two starting
costs were not read, and nothing was fitted.

Each search is one sealed task, because each round depends on the one before
it. Every finished round is saved. If the computer restarts, finished
searches are reused. A search cut off by a restart or by the time limit is
sealed as interrupted and stays charged, which costs at most one search per
worker. The shared task-recovery procedure may rerun only those searches
under its own finite limits. A fit that ran and failed is kept as a failure
and is not rerun.

The plan, the fixed stretches and the software will be published before the
run starts.

[Known-answer result](../ilvis0-measured-globe-known-answer/RESULT.md) · [What one stretch can measure](../ilvis0-parameter-information/RESULT.md) · [Wider gyro offsets](../ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md) · [Next steps](../NEXT_STEPS.md)
