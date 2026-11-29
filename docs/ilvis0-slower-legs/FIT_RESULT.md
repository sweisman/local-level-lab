# At 550 km/hour the disc needed a smaller gyro offset and the globe still needed none

The two steady intervals found below 700 km/hour were each given the same
nine fits as the wider-gyro-offset check. The globe's fitted pitch-gyro
offset stayed near zero on both, between −0.03 and 0.05°/hour. The disc with
the background field asked for −4.93°/hour on both. That is the aircraft's
speed divided by Earth's radius at 550 km/hour. On the faster stretches the
same disc asked for about −7.5°/hour. In cost, the closer disc came within 4%
of the globe on both intervals once 10°/hour was allowed, as the plan
expected this close to the disc's centre.
[Fixed plan](FIT_PLAN.md) · [Per-fit table](fits.csv) · [Selection scan](RESULT.md)

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the measurements. Its gyro axes point
forward, to the right and down in the aircraft, and the right-axis gyro
measures pitch. Each gyro can carry a small constant offset. The **cost** is
the sum of squared differences between the GPS positions and the positions
computed from the recorded motion data, after each candidate's adjustable
settings are fitted. Lower is better.

All 18 fits finished with a result. Eight met the solver's own stopping
check and ten reached the limit of 200 evaluations. None failed and none was
interrupted.

## The pitch-gyro offsets

All values are in °/hour.

| | 5 April 2010 | 21 April 2010 |
| --- | ---: | ---: |
| Mean GPS ground speed | 549 km/hour | 552 km/hour |
| Disc with the field: needed if the offset follows speed | −4.92 | −4.94 |
| Disc with the field: expected if the offset is fixed | about −7.5 | about −7.5 |
| **Disc with the field: fitted** at 10 and 30°/hour | −4.93, −4.92 | −4.93, −4.93 |
| Globe: expected if a disc carried one fixed offset of −7.5 | −2.56 | −2.54 |
| **Globe: fitted** at 3, 10 and 30°/hour | −0.03, 0.01, 0.00 | 0.05, 0.04, 0.05 |

The needed values come from the same prediction as the
[wider-gyro-offset check](../ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md),
which uses each interval's mean GPS course, latitude and speed.

- **Globe.** Its fitted offset stayed within 0.05°/hour of zero. On the 27
  faster stretches it lay between −0.39 and 0.23°/hour.
- **Disc with the field.** At 10 and 30°/hour its fitted offset was within
  0.01°/hour of the value that follows speed. Its forward offset, predicted
  to be zero, was −0.12 and −0.06°/hour. At 3°/hour it was held at the −3.00
  limit on both intervals, and its cost was 179 and 1,196 times the globe's.
- **Disc without the field.** The offsets it needs also change with heading
  and latitude. At 10°/hour its fitted forward and right offsets were −1.26
  and −2.66°/hour on 5 April, against a prediction of −1.18 and −2.68. On
  21 April they were −1.68 and −3.84, against −1.63 and −3.88.
- **Down axis.** It is weakly determined for every candidate. The globe's own
  fitted down offset was −0.9 to −1.2°/hour on 5 April and 3.0°/hour on
  21 April.

### With the 27 faster stretches

The slope below is the change in fitted pitch offset for each 1°/hour change
in speed divided by Earth's radius. A slope of 1 means the offset follows
speed. A slope of 0 means it does not depend on speed.

| Candidate and allowance | 27 stretches | 27 stretches and these two |
| --- | ---: | ---: |
| Globe, 10°/hour | 0.02 ± 0.05 | 0.01 ± 0.03 |
| Disc with the field, 10°/hour | 0.12 ± 0.79 | 0.71 ± 0.44 |
| Disc with the field, 30°/hour | 0.15 ± 0.78 | 0.68 ± 0.43 |

The globe's slope stayed at zero. The disc's slope moved from near 0 to
about 0.7, and its uncertainty is still too large to tell 0 from 1. The
disc's offsets on the faster stretches scatter by about 1.8°/hour around the
trend, and the plan stated in advance that two added values could not decide
the disc's trend. At 3°/hour both new disc values sit at the limit, so that
slope says nothing about speed. Each ± is a least-squares standard error that
treats the stretches as separate points.

## The costs

The last three columns give the lower of the two disc costs divided by the
globe's cost at the same allowance.

| Interval | Latitude | Disc east-west distance, relative to the globe | 3°/hour | 10°/hour | 30°/hour |
| --- | ---: | ---: | ---: | ---: | ---: |
| 5 April 2010 | 80.3°N | 1.005 | 1.03 | 1.00 | 1.00 |
| 21 April 2010 | 82.6°N | 1.003 | 335 | 1.04 | 1.04 |

- **At 10 and 30°/hour** the closer disc was within 4% of the globe on both
  intervals. It was the disc without the field on 5 April and the disc with
  the field on 21 April. The wider-gyro-offset check found the same near
  match on three stretches at 72 to 75°N, so this repeats that result.
- **At 3°/hour on 5 April** the disc without the field came within 3% of the
  globe. On the 27 faster stretches the smallest ratio at 3°/hour was 26. The
  saved fits show why. On this interval's course of 242° the offsets that
  disc needs on the forward and right axes are −1.2 and −2.7°/hour, both
  inside the allowance. It needed −15.2°/hour on the down axis and was held
  at −3.0, yet its cost barely rose, because the down axis is weakly
  determined in a short steady interval. On 21 April the same disc needed
  −3.9°/hour on the right axis, outside the allowance, and its cost was 335
  times the globe's.
- **Unfinished fits.** On 5 April only the globe fit at 3°/hour met the
  stopping check. The globe's cost at 10 and 30°/hour (0.660) was above its
  cost at 3°/hour (0.652). A wider allowance cannot make the best fit worse,
  so those two fits had not reached their best point. At 30°/hour the disc
  without the field had a cost 0.04% below the globe's. Neither fit was
  finished, so that order is not resolved. On 21 April all three candidates
  met the stopping check at 10 and 30°/hour.

## What this does and does not show

The offset that lets a disc with the field match the globe changed with
speed in the way the globe's turning predicts: about −7.5°/hour at 727 to
914 km/hour and −4.93°/hour at 550 km/hour. If the recordings came from a
disc whose gyros carry one fixed offset, shared by these flights, the globe
would have needed about −2.5°/hour here. It needed none.

Near the disc's centre, the cost of a short steady interval does not
separate the candidates once gyro offsets of a few °/hour are allowed. On
one of these two intervals 3°/hour was already enough. As in the
wider-gyro-offset check, the evidence about shape on these northern
intervals rests on the pattern of offsets and not on the cost.

Neither interval was fitted at 1°/hour, the limit used in the published
comparison. The published 53-stretch comparison is unchanged. This check
does not establish how large an offset these instruments can have.

Other limits were fixed in advance. There are two intervals, each under five
minutes, both from April 2010 at 80 to 83°N and on flights with no fitted
stretch. No comparison across flights can exclude a different instrument
offset on every flight. Each fit had one start, and ten of the 18 reached
the evaluation limit. These are fitted preferences on development recordings
and carry no statistical significance. These fits used the only steady
flight below 700 km/hour that the scan found, so a wider range of speeds
would need recordings from another source.

The run charged 2,416 of its 3,618 allowed model evaluations and sealed 18
fits. Nothing was refitted. All 14 software tests in the qualification
report passed. [Saved metrics](fit-result.json)

The saved fits are attached to the release `evidence-slower-flight-20261129`.
Restore them before running the command below.
[Release files](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files)

```sh
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py \
  --workers 1 --threads 1 -- ~/venv/bin/python -m lll.ilvis0_slower_leg_fits_report
```
