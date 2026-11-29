# Below 700 km/hour the archive holds two short steady intervals

The published selection rule was repeated on all 232 retained files with one
change. GPS ground speed had to stay between 180 and 700 km/hour, instead of
at 700 km/hour or more. Every other rule was kept. The scan found two
intervals, 9.2 minutes in total, both flown at about 550 km/hour over the
Arctic in April 2010.
[Fixed plan](PLAN.md) · [The two intervals](intervals.csv) · [All 232 files](files.csv)

No gyro value was examined and no Earth model was evaluated.

## The two intervals

| Date | UTC | Minutes | GPS ground speed | Latitude | Speed ÷ Earth's radius |
| --- | --- | ---: | --- | --- | ---: |
| 5 April 2010 | 12:50:54 to 12:55:34 | 4.7 | 546 to 552 km/hour | 80.4°N to 80.3°N | 4.94°/hour |
| 21 April 2010 | 13:10:57 to 13:15:31 | 4.6 | 550 to 553 km/hour | 82.7°N to 82.4°N | 4.96°/hour |

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the measurements. Both intervals come
from the main recorder, with the same IMU type as 51 of the 53 published
stretches. They are on different flights, so neither repeats the other. The
shortest published stretch lasts 4.0 minutes.

The published stretches were flown at 727 to 916 km/hour. Their speed divided
by Earth's radius runs from 6.5 to 8.2°/hour. The last column is the
[offset a disc with the background field would need](../ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md)
to imitate the globe. It comes from GPS speed alone and is a prediction, not
a fit.

## Why only two

Of the 232 files, 86 hold at least four minutes of GPS speed samples inside
the band.

| Files with four minutes or more inside the band | Files |
| --- | ---: |
| Navigation computer did not report full alignment on most samples | 70 |
| Alignment reported on most samples, but no steady piece lasts four minutes | 14 |
| Alignment reported on most samples, with one interval | 2 |

The 70 resemble the files that the
[check without the navigation-status flag](../ilvis0-highspeed-alignment-ablation/RESULT.md)
found, where the navigation computer never reported alignment. In the 14,
samples that fail a turn-rate, climb, roll or alignment rule break the steady
time into pieces shorter than four minutes.

## What the fitted stretches already show about speed

The question behind this scan is whether a gyro offset follows speed. The
[wider-gyro-offset check](../ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md)
already fitted 27 stretches at 727 to 914 km/hour. Across them the offset a
disc with the field needs runs from 6.5 to 8.2°/hour. The table shows how the
fitted pitch-gyro offset changed across that range. A slope of 0 means no
change with speed. A slope of 1 means it changed in step with speed divided
by Earth's radius.

| Offset limit | Globe: fitted offset | Globe: slope | Disc with the field: fitted offset | Disc with the field: slope |
| ---: | --- | --- | --- | --- |
| 3°/hour | −0.27 to 0.23°/hour | 0.02 ± 0.05 | −3.0 to 1.1°/hour | −0.30 ± 0.49 |
| 10°/hour | −0.37 to 0.23°/hour | 0.02 ± 0.05 | −10.0 to −3.1°/hour | 0.12 ± 0.79 |
| 30°/hour | −0.39 to 0.22°/hour | 0.02 ± 0.05 | −10.8 to −2.9°/hour | 0.15 ± 0.78 |

The globe's fitted offset stayed within 0.4°/hour of zero at every speed and
showed no trend. For a disc with the field to produce these recordings, the
pitch gyro would need an offset within 0.4°/hour of that flight's speed
divided by Earth's radius, on all 27 flight dates.

At 10 and 30°/hour the disc's own fitted offsets scatter by about 1.8°/hour
around their trend. Over this narrow speed range they cannot show whether
they follow speed.

These numbers are descriptive. Each ± is a least-squares standard error that
treats the 27 stretches as separate points. Many of those fits stopped at
their evaluation limit, so their offsets may not have settled. No comparison
across flights can exclude a different instrument offset on every flight.

## What the two intervals could add

At 550 km/hour the offset the disc needs is about 5.0°/hour, against a median
of 7.5°/hour on the fitted stretches. A fit of the two intervals would show
whether the globe's offset stays near zero there too, and whether the disc's
falls to about 5°/hour. Two intervals of under five minutes are a small
sample, and the disc's offsets scatter by nearly as much as the difference.
They could extend the comparison. They could not settle it alone.

Both intervals were candidates only when this scan closed. They were later
fitted under a [plan fixed in advance](FIT_PLAN.md). The globe's offset
stayed near zero and the disc's fell to −4.93°/hour on both.
[Fit result](FIT_RESULT.md)

## What now qualifies for study

Steady level flight at any GPS ground speed from 180 km/hour upward now
qualifies for selection, under two rules that differ only in speed.

| Rule | Speed at every sample | Found | Status |
| --- | --- | --- | --- |
| [Published](../ilvis0-highspeed-segments-20261008/ELIGIBILITY.md) | 700 km/hour or more | 53 stretches | Fitted and published |
| Slower flight | 180 to 700 km/hour | 2 intervals | [Fitted separately](FIT_RESULT.md) at wider gyro-offset allowances |

The two rules cannot select the same flight time. The published 53-stretch
study and its fits are unchanged.

All 232 files were read, with no file rejected. All 26 software tests in the
qualification report passed. [Saved counts and receipt](result.json)

The saved scan is attached to the release `evidence-slower-flight-20261129`.
Restore it before running the command below.
[Release files](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files)

```sh
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py \
  --workers 1 --threads 1 -- ~/venv/bin/python -m lll.ilvis0_slower_legs_report
```

[Next steps](../NEXT_STEPS.md)
