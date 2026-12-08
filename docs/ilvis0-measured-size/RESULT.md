# The globe's size on real stretches: reported on 14 of 27, with a median of 1.019

Every published fit compared fixed candidates: a globe of the standard size
against a disc. This study left the globe's size free in the fit of real
stretches and asked what size the recordings return, and how much it varies
from one flight date to the next. The [plan](PLAN.md), including the rule
for reading the result, was published before any search ran.

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the motion measurements. The **cost** is
the sum of squared differences between the GPS positions and the positions
computed from the recorded motion data, after the adjustable settings are
fitted. Lower is better. A **round** is one run of the published fit with
its limit of 200 evaluations. The **allowance** is the largest constant gyro
offset the fit may assume, here 3°/hour.

The **size** is a multiplier of the globe's radius. It equals 1 in the
standard globe, whose radius is about 6,371 km, and a change of 0.01 is about
64 km. Two more multipliers were free in the same fit, because the fit was
tested that way: the **turning**, which is how fast "level" tips forward as
the aircraft moves over the surface, and the **rotation**, which is the size
of the background rotation the gyros are assumed to sense. They are not
results of this study.

Each stretch was searched twice, from a low and a high start. The two
searches **agree** if their final costs differ by no more than 1% and their
values differ by no more than 0.02 for the size and 0.05 for the turning and
the rotation. A search is **known to be unfinished** if it ends above the
cost of the standard globe's saved fit, because the fit being searched
includes the standard globe. A stretch's size is **reported** only if both
searches returned a fit, neither is known to be unfinished, and the two
agree. It is then the mean of the two.

## Summary of findings

- **The size is reported on 14 of the 27 stretches.** On the other 13 the
  two searches did not agree under the fixed limits. Every search returned a
  fit, and none was known to be unfinished.
- **The median size is 1.019.** That is about 124 km more than the standard
  globe's radius. The reported sizes run from 0.971 to 1.035, and the middle
  half lies between 0.985 and 1.024.
- **The standard size lies inside the middle half, and no single stretch
  returned it.** Nine reported sizes are above 1 and five are below. The
  closest is 0.8% from 1 and the farthest 3.5%.
- **All five expectations were met, two of them by the smallest margin.**
  Exactly 14 stretches agreed, the fewest the plan expected. The median is
  0.0195 from 1, against an expected 0.02 at most.
- **The sizes scatter about three times wider than the known-answer check
  showed.** In the check's agreeing cases the size was typically 0.8% from
  the chosen value and 2.4% at most. Here the reported sizes are typically
  2.3% from 1, and four of the 14 are further than 2.4%. This reading was
  not in the plan.
- **The three free quantities lowered the cost far more on real tracks than
  on made ones.** In the check no search ended more than 4.6% below the
  known cost. Here 32 of the 54 searches ended further than that below the
  standard globe's saved cost, by up to 32%. The free quantities are taking
  up something in the real recordings that the standard globe's fit leaves.
  The study does not show what it is, or how much of a stretch's fitted size
  comes from it. This reading was not in the plan.
- The spread across flight dates is the only measure of uncertainty. The
  result carries no statistical significance and is not a comparison of the
  globe with the disc.

## How the study worked

The study used the 27 stretches of the
[wider-gyro-offset check](../ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md):
the longest selected stretch on each of the 27 flight dates, 23 in the south
and four in the north. They were chosen before any fit, by flight date and
length alone.

The fit is the one the
[known-answer check](../ilvis0-measured-globe-known-answer/RESULT.md)
tested, with nothing changed: the published fit of the globe candidate at
3°/hour, with the size, the turning and the rotation as three more
adjustable settings. That check allowed one reading on real stretches, the
size at 3°/hour.

Each stretch was searched twice, 54 searches in all. Both searches started
from the published starting values for the other settings. The **low start**
put the size at 0.8 and the turning and the rotation at 0.5. The **high
start** put them at 1.2, 1.5 and 1.5. A search repeated the fit until a
round met the fit's own stopping check, a round ended exactly where it
began, or 15 rounds had run. It was given the recorded GPS track and the
recorded IMU data.

Each stretch already had a saved fit of the standard globe at 3°/hour. Before
each search, one run confirmed that the saved settings return their saved
cost on the recording. The saved fit was never the starting point of a
search.

## The reported sizes

| Reading | Value |
| --- | --- |
| Stretches reported | 14 of 27 |
| Median size | 1.019 |
| Lowest | 0.971 |
| Highest | 1.035 |
| Middle half | 0.985 to 1.024 |

The plan did not say how the middle half is cut. The table uses the usual
rule, which gives a span of 0.039. The other common rule gives 0.981 to
1.025, a span of 0.043.

The last column is each search's final cost as a fraction of the standard
globe's saved cost, for the low start and then the high start.

| Flight date | Hemisphere | Size | Low start | High start | Cost against the standard globe |
| --- | --- | ---: | ---: | ---: | --- |
| 20 Oct 2009 | South | 1.022 | 1.023 | 1.021 | 0.869, 0.871 |
| 24 Oct 2009 | South | 1.035 | 1.036 | 1.033 | 0.681, 0.681 |
| 29 Oct 2009 | South | 1.019 | 1.021 | 1.017 | 0.776, 0.776 |
| 22 Mar 2010 | North | 1.017 | 1.013 | 1.021 | 0.833, 0.826 |
| 8 Oct 2011 | South | 0.977 | 0.977 | 0.977 | 0.980, 0.980 |
| 12 Oct 2011 | South | 1.020 | 1.022 | 1.019 | 0.992, 0.993 |
| 24 Sep 2015 | South | 0.977 | 0.978 | 0.977 | 0.928, 0.928 |
| 26 Sep 2015 | South | 0.971 | 0.970 | 0.971 | 0.890, 0.890 |
| 29 Sep 2015 | South | 0.983 | 0.982 | 0.983 | 0.967, 0.967 |
| 3 Oct 2015 | South | 1.035 | 1.036 | 1.035 | 0.777, 0.777 |
| 5 Oct 2015 | South | 1.026 | 1.027 | 1.026 | 0.840, 0.840 |
| 10 Oct 2015 | South | 1.024 | 1.024 | 1.025 | 0.738, 0.737 |
| 17 Oct 2015 | South | 0.992 | 0.992 | 0.992 | 0.995, 0.995 |
| 22 Oct 2015 | South | 1.024 | 1.025 | 1.023 | 0.970, 0.971 |

No reported size lies between 0.992 and 1.017.

## The stretches that are not reported

All 13 are left out for the same reason: the two searches differ by more
than a fixed limit. The limits are 0.02 for the size, 0.05 for the turning
and the rotation, and 1% for the cost. The columns give the difference
between the two searches. The sizes are the low-start value and then the
high-start value.

| Flight date | Hemisphere | Differ in | Size | Size difference | Turning difference | Rotation difference | Cost difference | Cost against the standard globe |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 25 Oct 2009 | South | Cost | 0.980, 0.980 | 0.000 | 0.002 | 0.006 | 1.58% | 0.797, 0.785 |
| 27 Oct 2009 | South | Turning, rotation | 1.019, 1.021 | 0.002 | 0.054 | 0.141 | 0.25% | 0.971, 0.969 |
| 5 Nov 2009 | South | Turning, rotation | 0.985, 1.001 | 0.015 | 0.119 | 0.096 | 0.13% | 0.997, 0.998 |
| 29 Mar 2010 | North | Turning | 1.023, 1.028 | 0.005 | 0.055 | 0.035 | 0.30% | 0.970, 0.967 |
| 9 Apr 2010 | North | Size | 0.994, 1.015 | 0.021 | 0.029 | 0.012 | 0.29% | 0.889, 0.887 |
| 14 Apr 2010 | North | Turning, rotation | 0.998, 0.997 | 0.000 | 0.217 | 0.093 | 0.17% | 0.994, 0.996 |
| 10 Oct 2011 | South | Cost, size, turning, rotation | 0.986, 1.026 | 0.040 | 0.223 | 0.197 | 1.24% | 0.905, 0.917 |
| 7 Oct 2015 | South | Turning | 1.003, 1.009 | 0.005 | 0.061 | 0.044 | 0.20% | 0.938, 0.936 |
| 12 Oct 2015 | South | Size | 1.020, 0.985 | 0.035 | 0.049 | 0.042 | 0.33% | 0.924, 0.927 |
| 20 Oct 2015 | South | Size, rotation | 0.987, 1.010 | 0.024 | 0.032 | 0.113 | 0.75% | 0.922, 0.929 |
| 25 Oct 2015 | South | Turning | 0.991, 0.990 | 0.002 | 0.325 | 0.002 | 0.40% | 0.986, 0.990 |
| 27 Oct 2015 | South | Cost, turning | 1.005, 1.020 | 0.015 | 0.261 | 0.021 | 1.49% | 0.997, 0.982 |
| 29 Oct 2015 | South | Turning | 0.988, 0.992 | 0.004 | 0.078 | 0.031 | 0.12% | 0.923, 0.922 |

The turning differed in nine of the 13, the rotation in five, the size in
four and the cost in three.

## Cost against the standard globe

The plan asked how far each search's final cost is below the standard
globe's saved cost. Three more free settings always allow a lower cost, so a
lower cost alone shows nothing about the size.

All 54 searches ended below it, by 0.2% to 31.9%. The median was 7.2%.

| Final cost below the standard globe's | Searches |
| --- | ---: |
| Less than 1% | 9 |
| 1% to 5% | 13 |
| 5% to 10% | 12 |
| More than 10% | 20 |

## What was expected

The plan stated five expectations before any fit.

| Expectation | Outcome |
| --- | --- |
| Every search returns a fit. | Right. All 54 did. |
| No search is known to be unfinished. | Right. All 54 ended below the standard globe's saved cost. |
| At least 14 of the 27 stretches agree. | Right, with nothing to spare: 14 agreed. |
| The median size is within 0.02 of 1. | Right, with little to spare: the median is 1.0195. |
| The middle half of the sizes spans no more than 0.05. | Right: it spans 0.039, or 0.043 by the other common rule. |

An expectation that is met is not a test that is passed. Two of the five
were met at their limit, and one more stretch that failed to agree, or a
median 0.001 higher, would have made them wrong.

## Readings that were not in the plan

The readings in this section were not in the plan. They are descriptions and
carry less weight. None of them changes the planned result.

- **The reported sizes are further from 1 than the check's errors.** In the
  known-answer check at 3°/hour, the fitted size in the agreeing cases was
  typically 0.8% from the chosen value and 2.4% at most. The 14 reported
  sizes are typically 2.3% from 1. None is within 0.8%, and four are further
  than 2.4%. The check's tracks were made with constant sensor offsets and
  with noise at the size of the globe's saved fit.
- **The two searches of a stretch are much closer to each other than the
  stretches are to one another.** Over all 27 stretches the two sizes
  typically differ by 0.002. The reported sizes span 0.065. So the
  differences between flight dates are not differences between searches.
- **The cost fell much further than it did on made tracks.** In the check,
  the lowest final cost of any search was 0.954 times the known cost. Here
  32 of the 54 searches ended lower than 0.954 times the standard globe's
  saved cost. In nine of the 14 reported stretches both searches did.
- **The size was usually close in the stretches that are not reported.** In
  nine of the 13 the two sizes were within the 0.02 limit, and the stretch
  is left out because the turning, the rotation or the cost differed. Over
  all 54 searches the fitted size ran from 0.970 to 1.036, with a median of
  1.009. The median was 1.003 from the low start and 1.015 from the high
  start.
- **By hemisphere.** One of the four northern stretches is reported, at
  1.017. Thirteen of the 23 southern stretches are reported.
- **By use in the check.** Nine of the 27 stretches are those whose recorded
  IMU data the check used to make its tracks. Six of them are reported:
  three below 1 and three above, from 0.977 to 1.022. Eight of the other 18
  are reported, from 0.971 to 1.035.
- **How the searches ended.** Fifty met the stopping check and four ended
  with no progress. None reached the round limit. The longest ran nine
  rounds. No fitted quantity ended at a limit of its range.

## What this means

- **Under this fit, the recordings return a globe close to the standard
  size.** Every reported stretch gives a radius within 3.5% of the standard
  one, and the median is 1.9% above it.
- **The method does not pin the radius down more closely than a few
  percent.** The standard size lies inside the middle half of the reported
  sizes. The result does not separate a globe 1.9% larger from the standard
  globe.
- **The real recordings differ from the made tracks in a way that matters to
  this fit.** The sizes scatter more widely, and the cost falls much
  further, than the known-answer check showed. The check therefore supports
  this reading less well than the plan assumed. The plan named one way real
  recordings could differ, sensor offsets that change during a stretch. This
  study does not test that or any other cause.
- **The turning and the rotation are not measured.** They were free in the
  fit and are listed in the data files, with no reading attached.

The published comparison of the globe with the disc is not changed by this
study. The study assumes the globe's equations and asks what radius they
need. It does not fit the disc.

## Limits

- Fourteen stretches are reported, 13 of them in the south. There is one
  stretch per flight date, and all were flown steadily at high speed by the
  same aircraft programme.
- The limits for agreement were fixed in advance. Several stretches miss
  them by little, such as 9 April 2010, whose sizes differ by 0.021 against
  a limit of 0.02. A different limit would give different counts. The
  outcome is reported under the limits as fixed.
- The comparison with the standard globe's saved cost catches only a search
  that ends above that cost. A search can end below it and still be
  unfinished.
- Agreement between two searches does not guarantee a small error. In the
  check, two agreeing cases had a turning far from the chosen value.
- The size is fitted together with 28 other settings. The check shows how
  they trade off against the size only on made tracks with constant sensor
  offsets.
- The size qualified in the check at 3°/hour only, with the fewest agreeing
  cases that check's rule accepts. Other allowances were not run.
- The size multiplies the standard globe. Its flattening is not fitted.
- The spread across flight dates is the only measure of uncertainty. No
  confidence interval is given, and the result carries no statistical
  significance.

## Run record

- All 54 searches returned a fit. None failed, and none was interrupted, so
  no recovery stage ran.
- The run used 24,870 of its 162,864 allowed model evaluations: 24,816 in
  182 rounds of fitting and 54 to confirm the saved costs.
- It ran on two workers with one numerical thread each, on 7 and 8 December
  2026, for about 26 hours. The plan expected one to three days.
- The plan, the fixed stretches and the software were published before the
  run started.

## Files

- [Plan](PLAN.md)
- [Every search, with the cost after each round](searches.csv)
- [Every stretch, with whether it is reported and the values of both searches](stretches.csv)
- [Counts, the reported sizes and the readings](result.json)
- [The fixed stretches and the standard globe's saved fits](cases.json)
- [`qualification.json`](qualification.json) and [`tests.xml`](tests.xml)
  record the bound sources and the tests run before the study was frozen.
- Report code: `analysis/lll/ilvis0_measured_size_report.py`

The tables are rebuilt from the 54 sealed searches by the report code. The
searches are attached to the release `evidence-measured-size-20261208`.
Restore them before running it.
[Release files](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files)

[Known-answer result](../ilvis0-measured-globe-known-answer/RESULT.md) · [What one stretch can measure](../ilvis0-parameter-information/RESULT.md) · [Wider gyro offsets](../ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md) · [Next steps](../NEXT_STEPS.md)
