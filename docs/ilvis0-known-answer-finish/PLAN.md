# Plan: does repeating the fit until its stopping check is met finish it?

## Question

The [repeated search](../ilvis0-known-answer-search/RESULT.md) repeated the
published fit for up to five rounds on GPS tracks made from known settings.
Five rounds recovered 23 of 24 cases, one short of the rule fixed in
advance, so no fixed number of rounds was adopted.

Two readings made after that result suggested a different rule. Every search
that met its stopping check had recovered, and every blind search that had
not recovered was still lowering its cost when its rounds ran out. This check
tests the rule those readings suggest:

> Repeat the published fit from the published start, each round starting
> where the last stopped, until a round meets the stopping check. Stop
> after 15 rounds at the latest.

The rule was found on 24 cases. A rule can fit the cases it was found on and
fail elsewhere, so this check also runs it on tracks it was not chosen on,
including tracks at the published gyro-offset allowance of 1°/hour.

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the motion measurements. The **cost** is
the sum of squared differences between the GPS positions and the positions
computed from the recorded motion data, after each candidate's adjustable
settings are fitted. Lower is better. A **round** is one run of the published
fit, unchanged, with its limit of 200 evaluations. The **stopping check** is
the published fit's own test that no small change of the settings lowers the
cost further.

## The tracks

Every track is made as in the known-answer check. A candidate's saved fit of
a real stretch supplies known settings. That candidate is run once with
those settings on the recorded IMU data, and the positions it computes
replace the GPS track. Noise is added at the size of the best fit of the
real stretch. The cost of the known settings on the made track is then known
exactly. Each track is fitted only by the candidate that made it.

**Earlier cases, 24.** The 12 made tracks of the known-answer check, on four
stretches, fitted at 3 and 10°/hour. The rule was chosen on these. Each
track is remade exactly and must match its saved fingerprint.

**New cases, 45.** Five stretches not used before, chosen from the 27
stretches of the wider-gyro-offset check, one per flight date. The choice
uses no fit result:

- the two northern stretches not used before: 22 March 2010 (42°N) and
  29 March 2010 (75°N);
- the first flight date not used before in each southern campaign:
  20 October 2009, 8 October 2011 and 24 September 2015.

On each of the five, each candidate makes two tracks:

| Track made from | Fitted at | Cases |
| --- | --- | ---: |
| The candidate's saved fit at 1°/hour, the published allowance | 1°/hour | 15 |
| The candidate's saved fit at 3°/hour | 3°/hour and 10°/hour | 30 |

The three candidates are the globe with the specified field, the disc
without the field and the disc with the field. The 1°/hour settings of the
globe and the disc are the published ones. Those of the disc with the field
come from the check that fitted it on all 53 stretches. The 3°/hour settings
come from the wider-gyro-offset check. A track is made only after its saved
settings reproduce their saved cost on the real GPS track. The new tracks
use new noise draws.

## The search

Each of the 69 cases gets one search. It starts from the published starting
values, worked out from the first ten seconds of the track being fitted. It
is given the made track and the recorded IMU data and nothing else. It ends
in one of three ways:

- **Stopping check met.** A round meets the stopping check.
- **No progress.** A round ends exactly where it began without meeting it.
- **Round limit.** Fifteen rounds have run.

The first five rounds of each earlier case repeat rounds already saved by
the repeated search. The result will state whether they give the same costs.

## How the result will be read

**Recovered.** As before, a search has recovered if its final cost is no
more than 10% above the known cost.

The rule is fixed now and has two parts.

1. **Can the stopping check be trusted?** The rule passes this part only if
   every search that ends with the stopping check met has recovered, in all
   69 cases.
2. **Does every search finish?** Counted on the 45 new cases: how many end
   with the stopping check met.

What each outcome would mean:

- **Part 1 fails in any case.** A fit can meet its stopping check without
  being finished. The rule is not adopted, and the published disc costs stay
  upper limits.
- **Part 1 passes and all 45 new searches meet the stopping check.** The
  rule is adopted as it stands.
- **Part 1 passes and some new searches end another way.** The rule is
  adopted with a label. A fit that meets its stopping check is reported as
  finished. A fit that ends another way is reported as unfinished, and its
  cost stays an upper limit. The result will say how many searches ended
  that way and which.

If the rule is adopted, the next study would give every candidate this
search on the real stretches, under its own fixed plan. That plan would
first fit the made tracks with the wrong candidates under the same search,
to confirm that the candidate that made a track still has the lowest cost.

What is expected, stated before any fit:

- Part 1 passes in every case.
- At 1 and 3°/hour every search meets its stopping check within five rounds.
- At 10°/hour most searches meet it. Disc cases whose known settings sit at
  many limits take longest, and some may reach the round limit. The earlier
  case that five rounds did not recover is the most likely to.
- The first five rounds of the earlier cases give the saved costs exactly.

A failure of part 1, any search that reaches the round limit, and any
earlier case whose first five rounds do not repeat will each be reported at
the top of the result.

## Limits fixed in advance

- The same software makes the tracks and fits them. The check tests the
  search. It does not test the motion equations.
- Only the origin's own fit is searched. The check cannot say whether a
  longer search changes which candidate has the lowest cost.
- Passing part 1 shows that the stopping check went with recovery on these
  69 cases. It cannot show that for a real stretch, where no cost is known
  to be the best.
- The 24 earlier cases are not independent evidence for the rule, because
  it was chosen on them. The 45 new cases are the test.
- The known settings come from fits of real stretches, and many sit at a
  limit. Some of those fits were themselves unfinished. That does not
  matter here: any settings can serve as a known answer.
- There are nine stretches and one noise draw per track.
- The result adds no evidence about the shape of the Earth and carries no
  statistical significance.

## Limits and recovery

There are 69 searches, on two workers with one numerical thread each. A
search may use up to 3,016 model evaluations: one to remake its track and
201 for each of 15 rounds. The total is at most 208,104. If the searches
behave as before, the run will use about a quarter of that and take two to
four days. It has a 14-day cooperative time limit. Every evaluation is
charged before it runs.

Each search is one sealed task, because each round depends on the one before
it. Every finished round is saved. If the computer restarts, finished
searches are reused. A search cut off by a restart or by the time limit is
sealed as interrupted and stays charged, which costs at most one search per
worker, up to about ten hours for the slowest. The shared task-recovery
procedure may rerun only those searches under its own finite limits. A fit
that ran and failed is kept as a failure and is not rerun.

[Repeated-search result](../ilvis0-known-answer-search/RESULT.md) · [Known-answer result](../ilvis0-known-answer/RESULT.md) · [Next steps](../NEXT_STEPS.md)
