# Plan: fit the two steady intervals below 700 km/hour

## Question

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the measurements. Each gyro can carry a
small constant offset.

The [wider-gyro-offset check](../ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md)
fitted 27 stretches flown at 727 to 914 km/hour. A disc with the background
field needed a pitch-gyro offset equal to ground speed divided by Earth's
radius, about 7.5°/hour, to come close to the globe. A real instrument offset
does not depend on speed.

The [selection scan](RESULT.md) found two steady intervals at about
550 km/hour. At that speed the disc would need about 5.0°/hour. Do the fitted
offsets on these two intervals follow speed?

## What is fitted

Both intervals from the scan: 5 April 2010 and 21 April 2010. They are on
different flights, so each is its own group.

Each interval gets the same nine fits as the wider-gyro-offset check: three
candidates at gyro-offset allowances of 3, 10 and 30°/hour per axis.

| Candidate | Why it is included |
| --- | --- |
| Globe with the specified field | The comparison at the same allowance. |
| Disc without the field | The published disc candidate. |
| Disc with the specified field | Differs from the globe only in shape. |

Everything else matches that check: recorded IMU and GPS data, GPS weights,
starting values, every other parameter limit, solver, the limit of 200
evaluations per fit, and no assumed earlier field subtraction. That is 18
fits, one start each. Unfinished fits keep their results and are reported as
unfinished.

## How the result will be read

**Costs.** For each interval and allowance, the lower of the two disc costs
is compared with the globe cost, with the number of fits that met the
stopping check. Both intervals lie at 80 to 83°N. That is nearer the disc's
centre than the three northern stretches where the disc came close to the
globe at 10°/hour and above. A near-match in cost here would repeat that
result and would not be new.

**Offsets.** The main reading is the fitted pitch-gyro offset of the globe
and of the disc with the field, next to speed divided by Earth's radius
(4.94 and 4.96°/hour).

- On the 27 fitted stretches the globe's fitted pitch offset lay between
  −0.39 and 0.23°/hour. If speed makes no difference to it, it stays near
  zero on these intervals too.
- If the recordings came from a disc whose gyros carry the one fixed offset
  that the faster stretches imply, about −7.5°/hour, the globe's fitted pitch
  offset here would be near −2.5°/hour.
- The disc with the field would ask for about −5.0°/hour if its offset
  follows speed and about −7.5°/hour if it does not. Its fitted offsets
  scatter by about 1.8°/hour on the 27 stretches, so two values cannot decide
  this.

The report also adds the two intervals to the 27 stretches and gives the
slope of each candidate's offset against speed again.

**Limits fixed in advance.** There are two intervals, each under five
minutes, on flights with no fitted stretch. No comparison across flights can
exclude a different instrument offset on every flight. These are fitted
preferences on development recordings and carry no statistical significance.
These fits use up the only steady flight below 700 km/hour that the scan
found.

## Limits and recovery

Two workers with one numerical thread each, up to 201 model evaluations per
fit, and a 24-hour cooperative time limit. Every evaluation is charged before
it runs. Each fit is one sealed task.

If the computer restarts, finished fits are reused. A fit cut off by a
restart or by the time limit is sealed as interrupted and stays charged. The
shared task-recovery procedure may rerun only those fits under its own finite
limits. A fit that ran and failed is kept as a failure and is not rerun.

Before launch, each interval is rebuilt from its original file and must equal
the interval the scan sealed. One model evaluation at a published solution
must also reproduce the published cost.

[Selection scan](RESULT.md) · [Next steps](../NEXT_STEPS.md)
