# Plan: find steady flight below 700 km/hour

## Question

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the measurements. Each gyro can carry a
small constant offset. The
[wider-gyro-offset check](../ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md)
found that a flat disc with the background field can come close to the globe
near the North Pole when that offset may reach 10°/hour or more.

The offset the disc needs is the aircraft's ground speed divided by Earth's
radius. That is about 7.5°/hour at 830 km/hour and about 4.5°/hour at
500 km/hour. A real instrument offset does not change with speed. Every
selected stretch was flown at 700 km/hour or more, so the offsets the disc
asked for all fall in a narrow band.

Does the archive hold steady flight at lower speeds, where the two
explanations would differ more?

## What is scanned

All 232 retained original files, each bound to its saved fingerprint and
timing check. The published selection rule is applied with one change. GPS
ground speed must be at least 180 km/hour and below 700 km/hour at every
sample, instead of 700 km/hour or more.

- The 180 km/hour floor is the one an
  [earlier inventory](../ilvis0-distance-inventory/PLAN.md) used to exclude
  ground movement.
- The 700 km/hour ceiling is the published floor. No interval found here can
  overlap a published stretch.

Everything else stays the same: four minutes or more of data, roll within 5°,
climb or descent within 1.5 m/s, turn rate within 0.05°/second, the ten-second
margins, the navigation-status flag and the checks on the raw IMU records.

No gyro value is examined and no Earth model is evaluated.

The rule was fixed with the published
[file table](../ilvis0-highspeed-segments-20261008/files.csv) in view. It
counts the samples each file lost to each rule and shows several spring 2010
files flown almost entirely below 700 km/hour. No speed, duration or gyro
value of any interval below 700 km/hour had been examined.

## How the result will be read

The report lists every interval with its file, flight date, UTC start and end,
duration, lowest, mean and highest GPS ground speed, latitude and IMU type. It
also gives mean speed divided by Earth's radius for each interval. That number
comes from GPS speed alone and is a prediction, not a fit.

Several instruments recorded the same flight, so their intervals can overlap
in time. Overlapping intervals form one group and count once.

If the scan finds no interval, the archive cannot support a speed test and the
report says so.

An interval is a candidate only. A separate plan must fix the intervals,
candidates and limits before any fit. That plan would take the longest
interval of each group, a choice that uses duration only.

A comparison across flights has a limit. A gyro's offset can differ from one
flight to the next. Slower intervals from other flights can show whether the
offset the disc needs follows speed. They cannot by themselves rule out a
different offset on each flight.

The published 53-stretch study is unchanged.

## Limits and recovery

One worker with one numerical thread and a four-hour cooperative time limit.
Each file is one sealed task. Finished files are reused after a restart. A
file cut off by the time limit or by a restart is sealed as interrupted, and
the shared task-recovery procedure may rerun only those files under its own
finite limits.

[Next steps](../NEXT_STEPS.md)
