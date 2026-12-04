# A met stopping check does not show a fit has finished: one failure in 60

The [repeated search](../ilvis0-known-answer-search/RESULT.md) suggested a
rule for finishing a fit: repeat the published fit from the published start
until a round meets the stopping check, for at most 15 rounds. This check
tested that rule on GPS tracks made from known settings. The
[plan](PLAN.md), including the rule for reading the result, was fixed
before any search ran.

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the motion measurements. The **cost** is
the sum of squared differences between the GPS positions and the positions
computed from the recorded motion data, after each candidate's adjustable
settings are fitted. Lower is better. A **round** is one run of the published
fit, unchanged, with its limit of 200 evaluations. The **stopping check** is
the published fit's own test that no small change of the settings lowers the
cost further. A search has **recovered** a track if its final cost is no
more than 10% above the cost of the settings that made the track, which is
known exactly.

## Summary of findings

- **The rule failed the first part of its test, so it is not adopted.** The
  plan required every search that met its stopping check to have recovered.
  Sixty of the 69 searches met it, and 59 of those had recovered. One had
  not.
- **The failure.** It is one of the 45 new cases: the track made by the disc
  without the field on 8 October 2011, made and fitted at the published
  allowance of 1°/hour. The search met its stopping check in round nine at
  1.13 times the known cost. Its cost had fallen in every round.
- **What that means, as the plan stated it.** A fit can meet its stopping
  check without being finished. The published disc costs stay upper limits.
- **One search reached the round limit.** It is the track made by the disc
  with the field on 20 October 2009, made and fitted at 3°/hour. After 15
  rounds its cost was 0.99 times the known cost, so it had recovered, but
  it had not met the stopping check and its cost was still falling.
- **The first rounds of the 24 earlier cases repeated exactly.** Each gave
  the costs saved by the repeated search, with no difference at all.
- **Sixty-eight of the 69 searches recovered.** That is all 24 earlier cases
  and 44 of the 45 new ones. The earlier case that five rounds had not
  recovered met its stopping check in round eight at 1.02 times the known
  cost.
- **Six of the 45 new searches ended without meeting the stopping check.**
  Five ended with no progress and one at the round limit. All six had
  recovered.
- Two of the 24 earlier-case searches had finished before the plan was
  published. See the [run record](#run-record).
- The check tests the fitting procedure. It adds no evidence about the shape
  of the Earth and carries no statistical significance.

## How the check worked

Every track was made as in the
[known-answer check](../ilvis0-known-answer/RESULT.md). A candidate's saved
fit of a real stretch supplies known settings. That candidate is run once
with those settings on the recorded IMU data, and the positions it computes
replace the GPS track, with noise added. Each track was fitted only by the
candidate that made it. The three candidates are the globe with the
specified field, the disc without the field and the disc with the field.

| Group | Stretches | Tracks made from | Fitted at | Cases |
| --- | ---: | --- | --- | ---: |
| Earlier cases, on which the rule was chosen | 4 | The saved fit at 3°/hour | 3 and 10°/hour | 24 |
| New cases | 5 | The saved fit at 1°/hour, the published allowance | 1°/hour | 15 |
| New cases | 5 | The saved fit at 3°/hour | 3 and 10°/hour | 30 |

The five new stretches were chosen by flight date and hemisphere alone,
before any of their tracks was made: 22 and 29 March 2010 in the north, and
20 October 2009, 8 October 2011 and 24 September 2015 in the south. Each
saved setting had to reproduce its saved cost on the real GPS track before
a track was made from it, and all 30 did.

Each case got one search. It started from the published starting values and
was given the made track and the recorded IMU data, and nothing else. It
could end in three ways:

- **Stopping check met.** A round met the stopping check.
- **No progress.** A round ended exactly where it began without meeting it.
- **Round limit.** Fifteen rounds had run.

## The two parts of the rule

**Part 1: can the stopping check be trusted?** The rule passes only if every
search that met its stopping check has recovered, in all 69 cases.

| How the search ended | Searches | Recovered |
| --- | ---: | ---: |
| Stopping check met | 60 | 59 |
| No progress | 8 | 8 |
| Round limit | 1 | 1 |
| All | 69 | 68 |

Part 1 fails, because one search met its stopping check without recovering.
Under the plan the rule is then not adopted, whatever part 2 shows.

**Part 2: does every search finish?** This was counted on the 45 new cases.

| Fitted at | New searches | Stopping check met | No progress | Round limit |
| --- | ---: | ---: | ---: | ---: |
| 1°/hour | 15 | 12 | 3 | 0 |
| 3°/hour | 15 | 13 | 1 | 1 |
| 10°/hour | 15 | 14 | 1 | 0 |
| All | 45 | 39 | 5 | 1 |

Thirty-nine of the 45 met the stopping check. Had part 1 passed, the rule
would have been adopted with a label, with the other six reported as
unfinished.

## The search that met its stopping check without recovering

The track was made by the disc without the field on 8 October 2011 from its
published fit at 1°/hour, and fitted at 1°/hour. Sixteen of its 26 known
settings sit at a limit. The table gives its cost after each round, divided
by the known cost.

| Round | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cost ÷ known cost | 4.82 | 2.12 | 1.64 | 1.50 | 1.43 | 1.37 | 1.24 | 1.19 | 1.13 |

The cost fell by about 4% to 10% in each of the last three rounds. Round
nine then met the stopping check, and the search ended at 1.13 times the
known cost. The known settings show that a lower cost exists, so the fit
had not finished.

The same disc on the same stretch recovered in the other two cases, which
use a different track, made from its fit at 3°/hour. Fitted at 3°/hour the
search met its stopping check at 0.99 times the known cost. Fitted at
10°/hour it ended with no progress, also at 0.99.

## Every search

A ratio below 1 means the search found a cost lower than that of the known
settings. That is expected: the added noise lets a fit do slightly better
than the settings that made the track.

### New cases

| Date | Candidate | Track made at | Fitted at | Rounds | How it ended | Cost ÷ known after round one | Cost ÷ known at the end | Recovered |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- |
| 22 Mar 2010 | Globe | 1°/hour | 1°/hour | 1 | Stopping check met | 0.98 | 0.98 | Yes |
| 22 Mar 2010 | Disc | 1°/hour | 1°/hour | 3 | Stopping check met | 1.05 | 0.99 | Yes |
| 22 Mar 2010 | Disc with field | 1°/hour | 1°/hour | 2 | Stopping check met | 1.64 | 1.00 | Yes |
| 22 Mar 2010 | Globe | 3°/hour | 3°/hour | 1 | Stopping check met | 0.98 | 0.98 | Yes |
| 22 Mar 2010 | Disc | 3°/hour | 3°/hour | 2 | Stopping check met | 2.06 | 0.99 | Yes |
| 22 Mar 2010 | Disc with field | 3°/hour | 3°/hour | 2 | Stopping check met | 2.99 | 0.98 | Yes |
| 22 Mar 2010 | Globe | 3°/hour | 10°/hour | 1 | Stopping check met | 0.98 | 0.98 | Yes |
| 22 Mar 2010 | Disc | 3°/hour | 10°/hour | 7 | Stopping check met | 2.34 | 1.00 | Yes |
| 22 Mar 2010 | Disc with field | 3°/hour | 10°/hour | 2 | Stopping check met | 2.09 | 0.98 | Yes |
| 29 Mar 2010 | Globe | 1°/hour | 1°/hour | 1 | Stopping check met | 0.98 | 0.98 | Yes |
| 29 Mar 2010 | Disc | 1°/hour | 1°/hour | 3 | No progress | 1.08 | 1.00 | Yes |
| 29 Mar 2010 | Disc with field | 1°/hour | 1°/hour | 3 | Stopping check met | 56.31 | 0.98 | Yes |
| 29 Mar 2010 | Globe | 3°/hour | 3°/hour | 1 | Stopping check met | 0.99 | 0.99 | Yes |
| 29 Mar 2010 | Disc | 3°/hour | 3°/hour | 2 | Stopping check met | 30.14 | 0.99 | Yes |
| 29 Mar 2010 | Disc with field | 3°/hour | 3°/hour | 3 | Stopping check met | 4.80 | 0.99 | Yes |
| 29 Mar 2010 | Globe | 3°/hour | 10°/hour | 2 | Stopping check met | 0.99 | 0.99 | Yes |
| 29 Mar 2010 | Disc | 3°/hour | 10°/hour | 4 | Stopping check met | 5.13 | 0.99 | Yes |
| 29 Mar 2010 | Disc with field | 3°/hour | 10°/hour | 5 | Stopping check met | 13.46 | 0.99 | Yes |
| 20 Oct 2009 | Globe | 1°/hour | 1°/hour | 2 | Stopping check met | 0.98 | 0.98 | Yes |
| 20 Oct 2009 | Disc | 1°/hour | 1°/hour | 6 | No progress | 1.23 | 0.99 | Yes |
| 20 Oct 2009 | Disc with field | 1°/hour | 1°/hour | 3 | Stopping check met | 3.02 | 1.00 | Yes |
| 20 Oct 2009 | Globe | 3°/hour | 3°/hour | 2 | Stopping check met | 0.99 | 0.99 | Yes |
| 20 Oct 2009 | Disc | 3°/hour | 3°/hour | 3 | No progress | 3.94 | 0.99 | Yes |
| 20 Oct 2009 | Disc with field | 3°/hour | 3°/hour | 15 | Round limit | 4.46 | 0.99 | Yes |
| 20 Oct 2009 | Globe | 3°/hour | 10°/hour | 2 | Stopping check met | 0.99 | 0.99 | Yes |
| 20 Oct 2009 | Disc | 3°/hour | 10°/hour | 6 | Stopping check met | 2.13 | 0.99 | Yes |
| 20 Oct 2009 | Disc with field | 3°/hour | 10°/hour | 5 | Stopping check met | 1.75 | 1.00 | Yes |
| 8 Oct 2011 | Globe | 1°/hour | 1°/hour | 1 | Stopping check met | 0.98 | 0.98 | Yes |
| **8 Oct 2011** | **Disc** | **1°/hour** | **1°/hour** | **9** | **Stopping check met** | **4.82** | **1.13** | **No** |
| 8 Oct 2011 | Disc with field | 1°/hour | 1°/hour | 7 | Stopping check met | 5.55 | 1.02 | Yes |
| 8 Oct 2011 | Globe | 3°/hour | 3°/hour | 2 | Stopping check met | 0.97 | 0.97 | Yes |
| 8 Oct 2011 | Disc | 3°/hour | 3°/hour | 5 | Stopping check met | 3.04 | 0.99 | Yes |
| 8 Oct 2011 | Disc with field | 3°/hour | 3°/hour | 5 | Stopping check met | 1.03 | 0.97 | Yes |
| 8 Oct 2011 | Globe | 3°/hour | 10°/hour | 2 | Stopping check met | 0.97 | 0.97 | Yes |
| 8 Oct 2011 | Disc | 3°/hour | 10°/hour | 9 | No progress | 2.41 | 0.99 | Yes |
| 8 Oct 2011 | Disc with field | 3°/hour | 10°/hour | 3 | Stopping check met | 1.77 | 0.97 | Yes |
| 24 Sep 2015 | Globe | 1°/hour | 1°/hour | 3 | No progress | 0.98 | 0.98 | Yes |
| 24 Sep 2015 | Disc | 1°/hour | 1°/hour | 2 | Stopping check met | 1.25 | 1.01 | Yes |
| 24 Sep 2015 | Disc with field | 1°/hour | 1°/hour | 5 | Stopping check met | 2.61 | 0.99 | Yes |
| 24 Sep 2015 | Globe | 3°/hour | 3°/hour | 2 | Stopping check met | 0.98 | 0.98 | Yes |
| 24 Sep 2015 | Disc | 3°/hour | 3°/hour | 3 | Stopping check met | 2.03 | 1.01 | Yes |
| 24 Sep 2015 | Disc with field | 3°/hour | 3°/hour | 2 | Stopping check met | 2.94 | 0.99 | Yes |
| 24 Sep 2015 | Globe | 3°/hour | 10°/hour | 1 | Stopping check met | 0.98 | 0.98 | Yes |
| 24 Sep 2015 | Disc | 3°/hour | 10°/hour | 4 | Stopping check met | 1.86 | 1.08 | Yes |
| 24 Sep 2015 | Disc with field | 3°/hour | 10°/hour | 6 | Stopping check met | 1.52 | 0.99 | Yes |

### Earlier cases

The saved rounds are those of the repeated search, which ran for at most
five rounds. Every earlier case gave the same costs in those rounds.

| Date | Candidate | Fitted at | Rounds | How it ended | Cost ÷ known after the saved rounds | Cost ÷ known at the end | Recovered |
| --- | --- | ---: | ---: | --- | ---: | ---: | --- |
| 14 Apr 2010 | Globe | 3°/hour | 2 | Stopping check met | 0.98 | 0.98 | Yes |
| 14 Apr 2010 | Disc | 3°/hour | 2 | Stopping check met | 0.98 | 0.98 | Yes |
| 14 Apr 2010 | Disc with field | 3°/hour | 2 | Stopping check met | 0.98 | 0.98 | Yes |
| 14 Apr 2010 | Globe | 10°/hour | 2 | Stopping check met | 0.98 | 0.98 | Yes |
| 14 Apr 2010 | Disc | 10°/hour | 6 | No progress | 0.99 | 0.99 | Yes |
| 14 Apr 2010 | Disc with field | 10°/hour | 3 | Stopping check met | 0.98 | 0.98 | Yes |
| 9 Apr 2010 | Globe | 3°/hour | 1 | Stopping check met | 0.96 | 0.96 | Yes |
| 9 Apr 2010 | Disc | 3°/hour | 2 | Stopping check met | 0.98 | 0.98 | Yes |
| 9 Apr 2010 | Disc with field | 3°/hour | 1 | Stopping check met | 0.97 | 0.97 | Yes |
| 9 Apr 2010 | Globe | 10°/hour | 1 | Stopping check met | 0.96 | 0.96 | Yes |
| 9 Apr 2010 | Disc | 10°/hour | 3 | Stopping check met | 0.98 | 0.98 | Yes |
| 9 Apr 2010 | Disc with field | 10°/hour | 2 | Stopping check met | 0.97 | 0.97 | Yes |
| 29 Sep 2015 | Globe | 3°/hour | 2 | Stopping check met | 0.99 | 0.99 | Yes |
| 29 Sep 2015 | Disc | 3°/hour | 3 | Stopping check met | 1.00 | 1.00 | Yes |
| 29 Sep 2015 | Disc with field | 3°/hour | 8 | No progress | 0.99 | 0.99 | Yes |
| 29 Sep 2015 | Globe | 10°/hour | 2 | Stopping check met | 0.98 | 0.98 | Yes |
| 29 Sep 2015 | Disc | 10°/hour | 10 | No progress | 1.07 | 1.03 | Yes |
| 29 Sep 2015 | Disc with field | 10°/hour | 4 | Stopping check met | 0.99 | 0.99 | Yes |
| 29 Oct 2009 | Globe | 3°/hour | 3 | Stopping check met | 0.99 | 0.99 | Yes |
| 29 Oct 2009 | Disc | 3°/hour | 3 | Stopping check met | 0.99 | 0.99 | Yes |
| 29 Oct 2009 | Disc with field | 3°/hour | 3 | Stopping check met | 1.00 | 1.00 | Yes |
| 29 Oct 2009 | Globe | 10°/hour | 2 | Stopping check met | 0.99 | 0.99 | Yes |
| 29 Oct 2009 | Disc | 10°/hour | 7 | Stopping check met | 1.01 | 1.01 | Yes |
| 29 Oct 2009 | Disc with field | 10°/hour | 8 | Stopping check met | 1.50 | 1.02 | Yes |

## What was expected

The plan stated four expectations before any fit.

| Expectation | Outcome |
| --- | --- |
| Part 1 passes in every case. | Wrong. It failed in one case of 69. |
| At 1 and 3°/hour every search meets its stopping check within five rounds. | Wrong. At 1°/hour 10 of 15 did, and at 3°/hour 24 of 27. |
| At 10°/hour most searches meet it, and some may reach the round limit. The earlier case that five rounds did not recover is the most likely to. | Partly right. Twenty-four of 27 met it, 19 of them within five rounds. None reached the round limit. That earlier case met its stopping check in round eight. |
| The first five rounds of the earlier cases give the saved costs exactly. | Right, in all 24. |

At 1°/hour two searches met the stopping check only in rounds seven and
nine, and three ended with no progress. At 3°/hour two ended with no
progress and one reached the round limit.

## Added after the result was seen

The readings in this section were not in the plan. They were made after the
result was known, so they are descriptions and carry less weight.

- **A stricter stopping check would not have separated the failure.** The
  stopping check passes when a measure of how much a small change could
  still lower the cost is below 1 part in 10,000. In the search that failed
  it was 6.5 parts in 100,000. Nine of the 59 searches that met the check
  and had recovered ended with a larger value than that.
- **Every search that ended with no progress had recovered.** There were
  eight. They ended between 0.98 and 1.03 times the known cost.
- **No search ended far from the known cost.** The 69 final costs lie
  between 0.96 and 1.13 times the known cost. Among the searches that had
  recovered, the highest is 1.08.
- **The globe's searches finished quickly.** All 23 had recovered after
  round one, and none ran more than three rounds. Of the 46 searches by the
  two disc candidates, 7 had recovered after round one and 45 at the end.
- **Repeating nearly always lowered the cost.** Of the 173 rounds after a
  first round, 164 lowered the cost.

## What this means for the published comparison

The published comparison is not changed by this check. The rule that would
have let a disc's fit be reported as finished was not adopted. So the
published disc costs remain upper limits: a longer search could lower them.

This check does not measure how far a published disc fit is from finished.
On these made tracks the searches ended at most 13% above the known cost.
That cannot be carried over to a real stretch, where no cost is known to be
the best.

The repeated search is still useful as a way to lower a cost. What it
cannot do is certify that the cost it reaches is the lowest.

## Limits

- The same software makes the tracks and fits them. The check tests the
  search. It does not test the motion equations.
- Only the origin's own fit was searched. The check cannot say whether a
  longer search changes which candidate has the lowest cost.
- The 24 earlier cases are not independent evidence, because the rule was
  chosen on them. The failure came from the 45 new cases.
- One failure in 60 is a count on these tracks. It is not a failure rate
  for other stretches.
- The known settings come from fits of real stretches, and many sit at a
  limit. Some of those fits were themselves unfinished. That does not
  matter here: any settings can serve as a known answer.
- There are nine stretches and one noise draw per track.
- The result adds no evidence about the shape of the Earth and carries no
  statistical significance.

## Run record

- All 69 searches returned a result. None failed, and none was interrupted,
  so no recovery stage ran.
- The run used 35,215 of its 208,104 allowed model evaluations: 35,146 in
  242 rounds of fitting and 69 to remake the tracks.
- It ran on two workers with one numerical thread each, from 2 to 3
  December 2026, for about 34 hours.
- The plan, the fixed cases and the software were fixed before the run
  started, and the run's own record holds their fingerprints. They were
  published about 30 minutes after it started. By then two searches had
  finished. Both are earlier cases: the tracks made by the
  globe and by the disc without the field on 14 April 2010, fitted at
  3°/hour. The other 67 searches, including all 45 new cases, finished
  after the plan was public.

## Files

- [Plan](PLAN.md)
- [Every search, with the cost after each round](searches.csv)
- [Counts and the rule's outcome](result.json)
- [The fixed cases and known settings](cases.json)
- [`qualification.json`](qualification.json) and [`tests.xml`](tests.xml)
  record the bound sources and the tests run before the study was frozen.
- Report code: `analysis/lll/ilvis0_known_answer_finish_report.py`

The tables are rebuilt from the 69 sealed searches by the report code. The
searches are attached to the release `evidence-known-answer-finish-20261204`.
Restore them before running it.
[Release files](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files)

[Repeated-search result](../ilvis0-known-answer-search/RESULT.md) · [Known-answer result](../ilvis0-known-answer/RESULT.md) · [Next steps](../NEXT_STEPS.md)
