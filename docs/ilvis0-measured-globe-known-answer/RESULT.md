# With the globe's size, turning and rotation free, only the size at 3°/hour qualifies

A proposed study would measure the globe's size, its turning and the
background rotation by leaving them free in the fit of each stretch. This
check tested such a fit where the answer is known: on GPS tracks made by
globes whose size, turning and rotation were set to chosen values. The
[plan](PLAN.md), including the rule for reading the result, was published
before any search ran.

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the motion measurements. The **cost** is
the sum of squared differences between the GPS positions and the positions
computed from the recorded motion data, after the adjustable settings are
fitted. Lower is better. A **round** is one run of the published fit with
its limit of 200 evaluations. The **allowance** is the largest constant gyro
offset the fit may assume. The published fits use 1°/hour, and earlier
checks also used 3 and 10°/hour.

Each of the three quantities is a multiplier that equals 1 in the globe
candidate. The **size** is the globe's radius. The **turning** is how fast
"level" tips forward as the aircraft moves over the surface. The
**rotation** is the size of the background rotation the gyros are assumed to
sense.

A search has **recovered** a track if its final cost is no more than 10%
above the cost of the settings that made the track, which is known exactly.
The two searches of a case **agree** if their final costs differ by no more
than 1% and their values differ by no more than 0.02 for the size and 0.05
for the turning and the rotation.

## Summary of findings

- **Under the rule fixed in advance, only the size at 3°/hour may be
  measured on real stretches.** The turning and the rotation may not be
  measured at any allowance.
- **Six of the nine readings could not be judged.** The rule judges a
  quantity at an allowance only if at least six of the nine cases agree at
  each of its three chosen levels. That failed for the size at 1 and
  10°/hour, the turning at 10°/hour, and the rotation at 1, 3 and 10°/hour.
- **Three readings were judged, and all three were followed.** They are the
  size at 3°/hour and the turning at 1 and 3°/hour. The plan measures the
  turning only where the rotation is followed too, and the rotation was not
  judged anywhere.
- **The size qualified by the smallest margin the rule allows.** Exactly six
  of nine cases agreed at each of its three levels at 3°/hour.
- **Part 1 of the rule passed.** The two searches agreed in 53 of the 81
  cases, and in all 53 both had recovered.
- **Every search recovered, so part 1 was not put to a real test.** All 162
  searches ended between 0.95 and 1.01 times the known cost. No search
  failed, and none was left without a result.
- **Two searches that both reach the known cost often return different
  values.** In the other 28 cases both searches had recovered, yet their
  values differed by more than the fixed limits. Fewer cases agreed than the
  plan expected: 19 of 27 at 1°/hour and 18 of 27 at 3°/hour, against an
  expected 20 or more.
- **Agreement did not guarantee a small error.** In two cases the searches
  agreed on a turning 0.26 and 0.37 away from the chosen value. This reading
  was added after the planned result was seen.
- The check tests the fitting procedure. It adds no evidence about the shape
  or size of the Earth and carries no statistical significance.

## How the check worked

The check used the nine stretches of the
[stopping-check study](../ilvis0-known-answer-finish/RESULT.md): four in the
north and five in the south, on nine flight dates. On each, the globe's
saved fit supplied the other settings. A track was made by running the globe
once with those settings and a chosen size, turning and rotation on the
recorded IMU data. The positions it computed replaced the GPS track, with
noise added at the size of the globe's saved fit.

There were nine sets of chosen values. The table gives the size for each
combination of rotation and turning. The middle cell is the standard globe.

| Rotation | Turning 0.7 | Turning 1.0 | Turning 1.3 |
| ---: | ---: | ---: | ---: |
| 0.7 | 1.15 | 0.85 | 1.00 |
| 1.0 | 0.85 | 1.00 | 1.15 |
| 1.3 | 1.00 | 1.15 | 0.85 |

Each stretch got three of the nine sets, so that it saw every level of every
quantity once. Each of those 27 tracks was made twice:

| Track made from | Fitted at | Cases |
| --- | --- | ---: |
| The globe's published fit at 1°/hour | 1°/hour | 27 |
| The globe's saved fit at 3°/hour | 3°/hour and 10°/hour | 54 |

Each of the 81 cases was searched twice, 162 searches in all. Both searches
started from the published starting values for the other settings. The
**low start** put the size at 0.8 and the turning and the rotation at 0.5.
The **high start** put them at 1.2, 1.5 and 1.5. A search repeated the
published fit, with the three quantities free, until a round met the fit's
own stopping check, a round ended exactly where it began, or 15 rounds had
run. It was given the made track and the recorded IMU data, and nothing
else.

No real GPS track was fitted with the three quantities free.

## Part 1: can agreement be trusted?

The rule passes this part only if, in every case where the two searches
agree, both have recovered.

| Fitted at | Cases | The two searches agree | Both recovered in those | Do not agree | Both recovered in those |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1°/hour | 27 | 19 | 19 | 8 | 8 |
| 3°/hour | 27 | 18 | 18 | 9 | 9 |
| 10°/hour | 27 | 16 | 16 | 11 | 11 |
| All | 81 | 53 | 53 | 28 | 28 |

Part 1 passes. It could not have failed in this run, because all 162
searches recovered. So the check found no case of two searches agreeing at a
cost above the known one, but it did not test whether agreement would catch
such a case.

Of the 162 searches, 151 met the stopping check and 11 ended with no
progress. None reached the round limit. The longest ran 13 rounds.

## Part 2: does the fit follow the known values?

This is read for each quantity at each allowance, on the cases that agree. A
quantity is followed if the median of its fitted values rises with its three
chosen levels. It is not judged where fewer than six of the nine cases agree
at any level. Each cell gives the median fitted value and the number of
cases that agree. The chosen levels are 0.85, 1 and 1.15 for the size, and
0.7, 1 and 1.3 for the turning and the rotation.

| Fitted at | Quantity | Lowest level | Middle level | Highest level | Outcome |
| --- | --- | --- | --- | --- | --- |
| 1°/hour | Size | 0.852 (7 of 9) | 0.995 (7 of 9) | 1.163 (5 of 9) | Not judged |
| 1°/hour | Turning | 0.714 (6 of 9) | 1.013 (6 of 9) | 1.287 (7 of 9) | Followed |
| 1°/hour | Rotation | 0.707 (8 of 9) | 1.012 (6 of 9) | 1.340 (5 of 9) | Not judged |
| 3°/hour | Size | 0.855 (6 of 9) | 1.000 (6 of 9) | 1.150 (6 of 9) | Followed |
| 3°/hour | Turning | 0.696 (6 of 9) | 1.001 (6 of 9) | 1.298 (6 of 9) | Followed |
| 3°/hour | Rotation | 0.706 (4 of 9) | 1.010 (7 of 9) | 1.332 (7 of 9) | Not judged |
| 10°/hour | Size | 0.855 (7 of 9) | 1.006 (5 of 9) | 1.149 (4 of 9) | Not judged |
| 10°/hour | Turning | 0.696 (6 of 9) | 1.004 (4 of 9) | 1.298 (6 of 9) | Not judged |
| 10°/hour | Rotation | 0.661 (5 of 9) | 1.040 (6 of 9) | 1.324 (5 of 9) | Not judged |

No quantity was judged and found not to follow. Six readings were not
judged, each because only four or five of the nine cases agreed at one or
two of its levels.

**What may be measured.** The plan allows a quantity to be measured on real
stretches at an allowance where part 1 passes and the quantity is followed.
It measures the turning and the rotation only where both are followed,
because each partly stands in for the other.

| Fitted at | Size | Turning | Rotation |
| --- | --- | --- | --- |
| 1°/hour | No: not judged | No: the rotation was not judged | No: not judged |
| 3°/hour | **Yes** | No: the rotation was not judged | No: not judged |
| 10°/hour | No: not judged | No: not judged | No: not judged |

## How far the fitted values were from the chosen ones

The error of a case is its fitted value minus the chosen value, on the cases
that agree. It is given as a percentage of the standard globe's value. The
last column is the uncertainty that a
[calculation without fits](../ilvis0-parameter-information/RESULT.md)
estimated for one stretch with all three quantities free.

| Quantity | Fitted at | Cases that agree | Median error | Median error size | Calculation without fits |
| --- | --- | ---: | ---: | ---: | ---: |
| Size | 1°/hour | 19 | 0.0% | 0.9% | 7% |
| Size | 3°/hour | 18 | +0.3% | 0.8% | 7% |
| Size | 10°/hour | 16 | +0.4% | 0.6% | 7% |
| Turning | 1°/hour | 19 | +0.5% | 2.8% | 17% |
| Turning | 3°/hour | 18 | −0.2% | 2.5% | 17% |
| Turning | 10°/hour | 16 | −0.2% | 1.8% | 17% |
| Rotation | 1°/hour | 19 | +1.6% | 5.7% | 19% |
| Rotation | 3°/hour | 18 | +2.8% | 4.2% | 19% |
| Rotation | 10°/hour | 16 | +1.1% | 4.2% | 19% |

The median error sizes are well below the calculation's figures. The two are
not the same measure, and this check does not explain the difference. The
made tracks carry noise at the size of the globe's saved fit and constant
sensor offsets, as the fit assumes.

## The cases that do not agree

In all 28 both searches had recovered. Each cell gives the low-start value
and then the high-start value.

| Date | Chosen size, turning, rotation | Fitted at | Differ in | Size | Turning | Rotation | Cost over known |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 20 Oct 2009 | 1.15, 0.7, 0.7 | 3°/hour | Size | 1.157, 1.129 | 0.699, 0.705 | 0.666, 0.690 | 0.994, 0.992 |
| 20 Oct 2009 | 1.15, 0.7, 0.7 | 10°/hour | Size | 1.131, 1.159 | 0.705, 0.700 | 0.689, 0.667 | 0.992, 0.994 |
| 20 Oct 2009 | 1, 1, 1 | 10°/hour | Size | 1.006, 0.984 | 0.915, 0.902 | 0.997, 0.987 | 0.988, 0.988 |
| 29 Oct 2009 | 0.85, 1, 0.7 | 1°/hour | Rotation | 0.864, 0.846 | 1.022, 1.016 | 0.677, 0.749 | 1.002, 0.996 |
| 29 Oct 2009 | 0.85, 1, 0.7 | 3°/hour | Size, rotation | 0.868, 0.846 | 1.015, 1.063 | 0.696, 0.801 | 0.988, 0.990 |
| 29 Oct 2009 | 1.15, 1.3, 1 | 1°/hour | Size | 1.174, 1.148 | 1.301, 1.330 | 0.981, 1.002 | 0.997, 0.990 |
| 29 Oct 2009 | 1, 0.7, 1.3 | 1°/hour | Cost, size | 1.026, 0.993 | 0.700, 0.671 | 1.270, 1.301 | 1.006, 0.992 |
| 22 Mar 2010 | 1, 1.3, 0.7 | 3°/hour | Turning, rotation | 0.995, 1.009 | 1.290, 1.383 | 0.699, 0.805 | 0.987, 0.984 |
| 22 Mar 2010 | 1, 1.3, 0.7 | 10°/hour | Size, turning, rotation | 0.998, 1.020 | 1.347, 1.484 | 0.781, 0.938 | 0.985, 0.983 |
| 22 Mar 2010 | 1.15, 1, 1.3 | 1°/hour | Rotation | 1.152, 1.166 | 1.001, 0.961 | 1.254, 1.325 | 0.989, 0.984 |
| 22 Mar 2010 | 1.15, 1, 1.3 | 3°/hour | Size, turning, rotation | 1.142, 1.165 | 1.063, 0.926 | 1.223, 1.447 | 0.985, 0.989 |
| 22 Mar 2010 | 1.15, 1, 1.3 | 10°/hour | Turning, rotation | 1.143, 1.159 | 1.073, 0.873 | 1.213, 1.540 | 0.985, 0.989 |
| 9 Apr 2010 | 0.85, 1, 0.7 | 3°/hour | Rotation | 0.834, 0.851 | 0.891, 0.924 | 0.776, 0.856 | 0.975, 0.976 |
| 9 Apr 2010 | 0.85, 1, 0.7 | 10°/hour | Rotation | 0.836, 0.848 | 0.885, 0.909 | 0.709, 0.824 | 0.975, 0.976 |
| 9 Apr 2010 | 1.15, 1.3, 1 | 1°/hour | Size, rotation | 1.127, 1.170 | 1.329, 1.333 | 0.936, 1.045 | 0.976, 0.983 |
| 9 Apr 2010 | 1.15, 1.3, 1 | 3°/hour | Cost, size, rotation | 1.138, 1.174 | 1.364, 1.404 | 0.795, 1.043 | 0.978, 0.964 |
| 9 Apr 2010 | 1.15, 1.3, 1 | 10°/hour | Size, rotation | 1.137, 1.176 | 1.394, 1.427 | 0.655, 1.175 | 0.964, 0.967 |
| 9 Apr 2010 | 1, 0.7, 1.3 | 1°/hour | Cost, size, rotation | 0.987, 1.023 | 0.862, 0.832 | 1.066, 1.251 | 0.984, 0.971 |
| 9 Apr 2010 | 1, 0.7, 1.3 | 3°/hour | Cost, size, turning, rotation | 0.981, 1.021 | 0.612, 0.839 | 1.358, 1.286 | 0.954, 0.965 |
| 9 Apr 2010 | 1, 0.7, 1.3 | 10°/hour | Size, turning, rotation | 0.980, 1.016 | 0.724, 0.871 | 1.089, 1.396 | 0.962, 0.962 |
| 14 Apr 2010 | 1.15, 1, 1.3 | 1°/hour | Turning, rotation | 1.178, 1.160 | 0.917, 1.039 | 1.256, 1.336 | 0.993, 0.994 |
| 14 Apr 2010 | 1.15, 1, 1.3 | 10°/hour | Turning, rotation | 1.175, 1.173 | 1.019, 1.634 | 1.248, 2.073 | 0.977, 0.969 |
| 29 Sep 2015 | 1, 1.3, 0.7 | 3°/hour | Size, rotation | 0.987, 1.010 | 1.258, 1.304 | 0.730, 0.871 | 0.995, 0.990 |
| 29 Sep 2015 | 1, 1.3, 0.7 | 10°/hour | Rotation | 0.987, 1.003 | 1.304, 1.282 | 0.707, 0.820 | 0.995, 0.986 |
| 29 Sep 2015 | 0.85, 0.7, 1 | 1°/hour | Size | 0.839, 0.862 | 0.709, 0.713 | 0.974, 0.985 | 0.988, 0.988 |
| 29 Sep 2015 | 0.85, 0.7, 1 | 3°/hour | Size | 0.837, 0.864 | 0.660, 0.676 | 0.984, 1.010 | 0.985, 0.983 |
| 29 Sep 2015 | 0.85, 0.7, 1 | 10°/hour | Size | 0.838, 0.867 | 0.640, 0.663 | 0.933, 0.977 | 0.986, 0.983 |
| 29 Sep 2015 | 1.15, 1, 1.3 | 10°/hour | Rotation | 1.137, 1.145 | 1.004, 0.966 | 1.269, 1.363 | 0.980, 0.980 |

## What was expected

The plan stated five expectations before any fit.

| Expectation | Outcome |
| --- | --- |
| Part 1 passes. | Right. |
| The two searches agree in at least 20 of the 27 cases at 1°/hour and at 3°/hour. Fewer agree at 10°/hour. | Wrong at 1 and 3°/hour: 19 and 18 agreed. Right at 10°/hour: 16 agreed. |
| The size is followed at all three allowances, with a median error size under 8%. | Partly right. It was followed at 3°/hour and not judged at 1 and 10°/hour. The median error size was 0.6% to 0.9%. |
| The turning and the rotation are followed at 1 and 3°/hour, with a median error size under 20%. | Partly right. The turning was followed at both. The rotation was not judged at either. The median error sizes were 2.5% to 2.8% for the turning and 4.2% to 5.7% for the rotation. |
| The standard globe's tracks return values near 1, within the same error sizes. | Right in the eight of nine cases that agree. The size was within 1.6% of 1, the turning within 9.8% and the rotation within 10.0%. |

The standard globe's tracks, with the fitted values of each case. Where the
two searches do not agree, both values are given.

| Date | Fitted at | Agree | Size | Turning | Rotation |
| --- | --- | --- | ---: | ---: | ---: |
| 20 Oct 2009 | 1°/hour | Yes | 1.016 | 0.985 | 0.994 |
| 20 Oct 2009 | 3°/hour | Yes | 0.984 | 0.902 | 0.987 |
| 20 Oct 2009 | 10°/hour | No | 1.006, 0.984 | 0.915, 0.902 | 0.997, 0.987 |
| 29 Mar 2010 | 1°/hour | Yes | 0.991 | 0.965 | 1.073 |
| 29 Mar 2010 | 3°/hour | Yes | 0.993 | 1.027 | 1.097 |
| 29 Mar 2010 | 10°/hour | Yes | 0.994 | 1.037 | 1.100 |
| 8 Oct 2011 | 1°/hour | Yes | 0.990 | 1.042 | 0.969 |
| 8 Oct 2011 | 3°/hour | Yes | 1.014 | 0.974 | 1.068 |
| 8 Oct 2011 | 10°/hour | Yes | 1.014 | 0.974 | 1.068 |

## Added after the result was seen

The readings in this section were not in the plan. They were made after the
result was known, so they are descriptions and carry less weight. None of
them changes the rule's outcome.

- **Agreement did not guarantee a small error.** In two of the 53 cases that
  agree, a fitted value was further from the chosen one than the
  calculation's figure for that quantity. On 9 April 2010 at 1°/hour the
  searches agreed on a turning of 1.26 and a rotation of 0.54, where 1 and
  0.7 were chosen. On 14 April 2010 at 3°/hour they agreed on a turning of
  1.37 and a rotation of 1.70, where 1 and 1.3 were chosen. Both cases ended
  at 0.97 times the known cost. So the noise on one track can move the
  lowest cost that far from the chosen values.
- **The size was never far off.** In the cases that agree, the largest error
  of the size was 2.8%. Over all 162 searches it was 3.7%. The largest error
  of the turning over all searches was 63% and of the rotation 77%, both at
  10°/hour.
- **Where two searches did not agree, the size and the rotation usually
  differed.** Of the 28 cases, the rotation differed in 20, the size in 18,
  the turning in 8 and the cost in 4. Where the size differed, the two
  values were 0.021 to 0.043 apart, against a limit of 0.02.
- **Agreement depended on the stretch.** Three stretches agreed in all nine
  of their cases, and one agreed in one.

  | Flight date | Hemisphere | 1°/hour | 3°/hour | 10°/hour | All |
  | --- | --- | ---: | ---: | ---: | ---: |
  | 20 Oct 2009 | South | 3 of 3 | 2 of 3 | 1 of 3 | 6 of 9 |
  | 29 Oct 2009 | South | 0 of 3 | 2 of 3 | 3 of 3 | 5 of 9 |
  | 22 Mar 2010 | North | 2 of 3 | 1 of 3 | 1 of 3 | 4 of 9 |
  | 29 Mar 2010 | North | 3 of 3 | 3 of 3 | 3 of 3 | 9 of 9 |
  | 9 Apr 2010 | North | 1 of 3 | 0 of 3 | 0 of 3 | 1 of 9 |
  | 14 Apr 2010 | North | 2 of 3 | 3 of 3 | 2 of 3 | 7 of 9 |
  | 8 Oct 2011 | South | 3 of 3 | 3 of 3 | 3 of 3 | 9 of 9 |
  | 24 Sep 2015 | South | 3 of 3 | 3 of 3 | 3 of 3 | 9 of 9 |
  | 29 Sep 2015 | South | 2 of 3 | 1 of 3 | 0 of 3 | 3 of 9 |

- **The medians rose in all nine readings.** That includes the six that were
  not judged. The plan does not allow a reading there, because too few cases
  agreed, and this does not change that.
- **Nearly every search ended below the known cost.** The fit has 29 free
  settings and can follow some of the noise. Of the 162 searches, 160 ended
  below the known cost and 144 had recovered after round one.

## What this means for the proposed study

The proposed study was to measure the radius and the rotation rate on real
stretches.

- **The rotation rate is not measured with this method.** The rotation was
  not judged at any allowance, so the check gives no support for reporting
  it. The turning is not measured either, because the plan reports it only
  together with the rotation.
- **The size may be measured at 3°/hour**, under a separate plan fixed in
  advance, and reported only on stretches where two searches agree. That
  support is narrow: the size passed with the fewest agreeing cases the rule
  accepts, and it was not judged at 1 or 10°/hour.
- **Agreement between two searches is a weaker safeguard than the plan
  hoped.** It was not tested against a search that fails to recover, and it
  let two far-off values of the turning and the rotation through.

The published comparison of the globe with the disc is not changed by this
check.

## Limits

- The same software makes the tracks and fits them. The check tests the
  fit. It does not test the motion equations.
- The made tracks have constant sensor offsets, as the fit assumes. Real
  offsets may change during a stretch. Passing here shows the fit works when
  its own assumptions hold, which is necessary for a measurement and not
  sufficient.
- Every search recovered, so part 1 of the rule could not fail. The check
  does not show that agreement would catch an unfinished search.
- The limits for agreement were fixed in advance. Many of the cases that do
  not agree miss them by little, and a different limit would give different
  counts. The outcome is reported under the limits as fixed.
- The rotation kept the standard direction pattern and only its size was
  free.
- The chosen values are far apart so that following them could be judged on
  nine cases. The check does not show how small a difference the fit can
  detect.
- There are nine stretches and one noise draw per track.
- The result adds no evidence about the shape or size of the Earth and
  carries no statistical significance.

## Run record

- All 162 searches returned a result. None failed, and none was interrupted,
  so no recovery stage ran.
- The run used 69,056 of its 488,754 allowed model evaluations: 68,732 in
  486 rounds of fitting and 324 to make the tracks.
- It ran on two workers with one numerical thread each, from 4 to 7 December
  2026, for about 66 hours. The plan expected five to eight days.
- The plan, the fixed cases and the software were published before the run
  started.

## Files

- [Plan](PLAN.md)
- [Every search, with the cost after each round](searches.csv)
- [Every case, with whether its two searches agree](agreement.csv)
- [Counts and the rule's outcome](result.json)
- [The fixed cases and known settings](cases.json)
- [`qualification.json`](qualification.json) and [`tests.xml`](tests.xml)
  record the bound sources and the tests run before the study was frozen.
- Report code: `analysis/lll/ilvis0_measured_globe_report.py`

The tables are rebuilt from the 162 sealed searches by the report code. The
searches are attached to the release
`evidence-measured-globe-known-answer-20261207`. Restore them before running
it.
[Release files](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files)

[Stopping-check result](../ilvis0-known-answer-finish/RESULT.md) · [What one stretch can measure](../ilvis0-parameter-information/RESULT.md) · [Next steps](../NEXT_STEPS.md)
