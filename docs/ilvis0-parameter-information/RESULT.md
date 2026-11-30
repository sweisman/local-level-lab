# One steady stretch holds more information than expected

A proposed next study would fit the Earth's radius and rotation rate freely
on each stretch of flight. This check asked first whether one steady stretch
holds that information. It ran no fits. The [plan](PLAN.md) was fixed before
the runs.

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the motion measurements. Each fit also
adjusts nuisance settings: the aircraft's starting position, speed and
orientation, small constant offsets and scale errors of each sensor, a timing
offset and the antenna position. A stretch cannot measure a physical quantity
if changing those settings has the same effect on the computed GPS track.

## Summary of findings

- **Two of the three expectations in the plan did not hold as written.** The
  plan expected that the nuisance settings could stand in for the globe's
  size, and for its turning unless the gyro offsets were known. In this
  calculation they cannot do so fully. One stretch pins the size to about 5%
  and the turning to about 13%.
- **The expected exchange rate did hold.** With only the sensor offsets and
  the starting state free, a pitch-gyro offset of 6.4 to 8.0°/hour stands in
  for the globe's turning. On every one of the 27 stretches that is 0.97 to
  1.02 times the aircraft's speed divided by Earth's radius.
- **Gyro offsets decide how well rotation and turning can be measured.**
  Taking the three gyro offsets as known shrinks both uncertainties about
  thirtyfold. It hardly changes the uncertainty of the size.
- **Fitting all three together costs more.** With the three quantities free
  at once the uncertainties are about 19% (rotation), 17% (turning) and 7%
  (size). This reading was added after the planned result was seen.
- These are best-case numbers from a calculation, not measurements of the
  Earth. They leave out errors that change during a stretch.

## Three physical quantities

Each is a multiplier that equals 1 in the globe candidate.

| Quantity | What it changes | 10% of it |
| --- | --- | --- |
| Rotation | The size of the background rotation the gyros are assumed to sense. | 1.5°/hour |
| Turning | How fast "level" tips forward as the aircraft moves over the surface. It is 1 on a globe and 0 on a flat surface. | About 0.75°/hour at these speeds |
| Size | The number of metres in one degree of latitude or longitude: the globe's radius. | 637 km |

## Planned readings

The check used the 27 stretches of the
[wider-gyro-offset check](../ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md),
one per flight date, at the globe's saved fit with the 3°/hour allowance.
Each number is the uncertainty of one quantity with the other two held at
their globe values. It is given as the median across the 27 stretches, with
the smallest and largest.

| Quantity | Every nuisance setting free | Gyro offsets taken as known |
| --- | --- | --- |
| Rotation | 14% (4% to 57%) | 0.4% (0.1% to 3.8%) |
| Turning | 13% (4% to 45%) | 0.4% (0.1% to 4.2%) |
| Size | 5.2% (1.7% to 19%) | 4.9% (1.6% to 14%) |

The share of each quantity's effect that the nuisance settings can imitate
was above 99.99999% on every stretch. As the plan notes, that share alone
decides nothing: a 100% change moves the computed track by kilometres, and
the GPS positions are good to centimetres.

**Exchange rate.** With only the sensor offsets and the starting state free,
the pitch-gyro offset that stands in for the whole of the globe's turning had
a median size of 7.4°/hour (6.4 to 8.0). The offset along the direction of
flight was small: a median of −0.8°/hour (−1.8 to 1.2).

## What was expected

| Expectation in the plan | Outcome |
| --- | --- |
| Turning is almost fully imitated by the pitch-gyro offset, at an exchange rate close to speed divided by Earth's radius. With gyro offsets known it is well determined. | The exchange rate and the second sentence held. The imitation is not complete: with every setting free the uncertainty is 13%, not unlimited. |
| Size is almost fully imitated by the starting speed, the orientation and the accelerometer settings, whether or not gyro offsets are known. | Did not hold. The uncertainty is about 5%. Knowing the gyro offsets hardly changes it, as expected. |
| Rotation is partly imitated by gyro offsets, more so on stretches where the aircraft's heading hardly changes. | The first part held: 14% falls to 0.4% when the offsets are known. The second part was not tested. The report has no measure of heading change. |

The plan said that if the expectations held, a free fit on single stretches
would return whatever the limits on the nuisance settings allow. They did not
all hold, so this check does not rule the proposed study out.

## All three free together

The planned readings vary one quantity at a time. A study that fits the
radius and the rotation together needs the uncertainty with all three free
at once. That reading was computed from the same saved numbers **after the
planned result was seen**, so it is not part of the fixed plan.

| Quantity | Every nuisance setting free | Gyro offsets taken as known |
| --- | --- | --- |
| Rotation | 19% (4% to 60%) | 6% (2% to 24%) |
| Turning | 17% (4% to 54%) | 6% (2% to 24%) |
| Size | 7% (2% to 22%) | 5% (2% to 16%) |

Rotation and turning partly stand in for each other. Both are steady
rotation rates felt by the same gyros, so knowing the gyro offsets helps
much less when both are free.

## What this means for the proposed study

- A free fit of size, turning and rotation on single stretches is worth
  planning. On paper each stretch carries information at the 5% to 20%
  level, and 27 flight dates are available.
- The result for rotation and turning will depend on what is assumed about
  the gyro offsets. A plan should report each quantity at every gyro-offset
  allowance, not at one.
- Rotation and turning should be fitted together and reported together,
  because each can partly stand in for the other.
- The spread across flight dates should be the measure of uncertainty. The
  numbers on this page are not calibrated and cannot serve as error bars.

## Limits

- The calculation is linear and local. It describes small changes around the
  saved fit and ignores the limits placed on each setting. Limits can only
  narrow what a setting can imitate.
- The uncertainties assume the error law the fits use, scaled to the cost of
  the saved fit. They assume constant sensor offsets. An offset that drifts
  during a stretch could imitate more than a constant one, so real
  uncertainties are probably larger.
- Only 9 of the 27 saved fits had met their stopping check. The other 18
  had reached their evaluation limit, so the point examined may not be the
  best fit.
- It covers one saved fit per stretch at one allowance. The 16 recovered
  intervals are not included. They have no saved fit.
- It says what a stretch could measure. It measures nothing about the Earth.

## Run record

All 27 stretches returned a result, with no errors and no interruptions:
135 of 135 charged model runs on one worker. Every run that had to reproduce
a saved cost did so. Turning and size were changed by ±0.1% and ±0.01%. The
curved part of the response to those steps was at most 0.02% of the straight
part, so the steps were small enough.

## Files

- [`result.json`](result.json) and [`stretches.csv`](stretches.csv) hold the
  planned readings for every stretch.
- [`joint-uncertainty.json`](joint-uncertainty.json) holds the reading added
  afterwards.
- [`cases.json`](cases.json), [`qualification.json`](qualification.json) and
  [`tests.xml`](tests.xml) record the stretches, the bound sources and the
  tests run before the study was frozen.

The tables are rebuilt from the 27 sealed sensitivity files by the command
below. The files are attached to the release
`evidence-procedure-checks-20261130`. Restore them before running it.
[Release files](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files)

```sh
env PYTHONPATH=analysis python analysis/tests/run_numerical.py --workers 1 --threads 1 -- python -m lll.ilvis0_parameter_information_report --joint
```

[Plan](PLAN.md) · [Next steps](../NEXT_STEPS.md) · [Study index](../STUDIES.md)
