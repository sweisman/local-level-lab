# With wide gyro offsets the disc matches the globe near the North Pole, but not in the south

The published fits let each gyro be off by a constant amount of up to
1°/hour. This check refitted one stretch from each of the 27 flight dates
with allowances of 3, 10 and 30°/hour. At 3°/hour the globe's cost stayed
lower on all 27 stretches. At 10 and 30°/hour the disc came within 6% to 27%
of the globe's cost on three stretches near the North Pole, and 1% below it
on one of them. On all 23 Southern Hemisphere stretches the globe's cost
stayed at least 9 times lower.
[Fixed plan](GYRO_ALLOWANCE_PLAN.md) · [Per-stretch table](gyro-allowance.csv)

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the measurements. The **cost** is the
sum of squared differences between the GPS positions and the positions
computed from the recorded motion data, after each candidate's adjustable
settings are fitted. Lower is better.

| | 3°/hour | 10°/hour | 30°/hour |
| --- | ---: | ---: | ---: |
| Stretches fitted | 27 | 27 | 27 |
| Stretches with the globe's cost lower | 27 | 27 | 26 |
| Disc cost divided by globe cost, smallest | 26 | 1.06 | 0.99 |
| Disc cost divided by globe cost, median | 4,011 | 250 | 239 |
| Disc cost divided by globe cost, largest | 76,261 | 3,896 | 3,896 |
| Stretches with the disc's cost under twice the globe's | 0 | 3 | 3 |
| Globe fits that met the stopping check | 9 | 10 | 10 |
| Disc fits without the field that met it | 16 | 3 | 1 |
| Disc fits with the field that met it | 4 | 3 | 2 |

The disc cost is the lower of two disc fits: one without the background
rotation field, and one with the same field the globe has. The globe cost is
the fit at the same allowance. The stopping check is the solver's own test
that it has reached a best point.

## Where the disc catches up

The tested disc is centred on the North Pole. Near its centre its east-west
distances are close to the globe's. Far from the centre they are several
times too long. The result follows that difference.

| Stretch | Latitude | Disc east-west distance, relative to the globe | 3°/hour | 10°/hour | 30°/hour |
| --- | ---: | ---: | ---: | ---: | ---: |
| 29 March 2010 | 75°N | 1.01 | 17,774 | 1.27 | 1.27 |
| 14 April 2010 | 73°N | 1.02 | 710 | 1.06 | 0.99 |
| 9 April 2010 | 72°N | 1.02 | 8,505 | 1.23 | 1.24 |
| 22 March 2010 | 42°N | 1.13 | 216 | 12 | 12 |
| 23 southern stretches, smallest | | 4.7 to 6.2 | 26 | 9.2 | 9.1 |
| 23 southern stretches, median | | | 4,011 | 335 | 333 |

The last three columns give the disc's cost divided by the globe's.

- On the four northern stretches the closer disc was always the one with the
  field. That disc differs from the globe only in shape.
- Raising the allowance from 10 to 30°/hour changed little. The gain came
  between 3 and 10°/hour.
- In the south the closest stretch was 29 September 2015 at every allowance.

## The offsets each candidate asked for

The gyro axes point forward, to the right and down in the aircraft. A real
instrument offset stays fixed in the sensor. An offset standing in for the
globe's turning has to change with speed, heading and latitude. For each
stretch, the offsets a disc would need in order to imitate the globe's
turning were worked out from its mean GPS course, latitude and speed. This
prediction assumes level flight with the nose along the course.

| At 30°/hour, across the 27 stretches | Globe | Disc without the field | Disc with the field |
| --- | ---: | ---: | ---: |
| Forward offset fitted, °/hour | within 0.9 | −15.2 to 12.2 | −10.1 to 1.4 |
| Forward offset predicted, °/hour | 0 | −8.3 to 11.0 | 0 |
| Right offset fitted, °/hour | within 0.4 | −14.2 to −1.3 | −10.8 to −2.9 |
| Right offset predicted, °/hour | 0 | −13.7 to −3.7 | −8.2 to −6.5 |

- **Globe.** It asked for almost no offset on the forward and right axes: at
  most 0.9 and 0.4°/hour at any allowance, with a typical value near
  0.05°/hour.
- **Disc without the field.** Its offsets changed from stretch to stretch
  and followed the prediction closely. Fitted and predicted values had a
  correlation of 0.96 on the forward axis and 0.93 on the right axis at
  10°/hour, and 0.92 and 0.94 at 30°/hour. They rose nearly one for one
  (slopes of 0.91 to 1.16), and typically differed by 0.9 to 1.6°/hour.
- **Disc with the field.** It was predicted to need about −7.5°/hour on the
  right axis on every stretch. That is the aircraft's speed divided by the
  Earth's radius: the rate at which "level" tips forward when flying over a
  globe. Its fitted right-axis offsets had a median of −7.5°/hour at both
  wide allowances and typically differed from the prediction by 1.0 to
  1.2°/hour. Its forward offsets were predicted to be zero. They were not:
  the median was −1.5°/hour at 30°/hour, with values down to −10.1.
- **At 3°/hour.** The disc without the field pressed against the limit on
  the forward axis in 23 of 27 stretches and on the right axis in 20.
- **Down axis.** It is weakly determined for every candidate and says
  little. The globe's own down offset was typically 2.8°/hour and reached
  11.4°/hour. The discs' down offsets showed no relation to the prediction.

## Fits that did not finish

Each fit was limited to 200 model evaluations. A fit that reached the limit
before meeting the stopping check gives an upper limit on that candidate's
cost. Here both the disc and the globe fits are often unfinished, so a ratio
between them could move either way with more evaluations.

- All three fits of a stretch met the stopping check on no stretch at
  3°/hour, on one at 10°/hour (22 March 2010, ratio 12) and on one at
  30°/hour (9 April 2010, ratio 1.24).
- On 14 April 2010 at 30°/hour, where the disc's cost was 1% below the
  globe's, none of the three fits had met the stopping check. That order is
  not resolved.

## The two recovered stretches

The stretches of 20 and 24 October 2009 were being fitted when the original
run was interrupted on 25 November 2026. The fixed rules allow a second
attempt, and the recovery run of 28 November fitted both. Their ratios were
6,273, 583 and 582 for 20 October, and 484, 52 and 50 for 24 October.

A recovery run looks for the recordings in a different folder from the
original run, and the fixed software pointed at the wrong one. The same
fault cost the [disc-with-field check](DISC_FIELD_RESULT.md) one stretch. For
this recovery the two recordings were made available at that folder as hard
links, which are second names for the same stored files. The software
checked their size and SHA-256 before use. No code, limit or fit setting was
changed.

## What this does and does not show

The globe's lower cost in the published comparison depends on the limit
placed on gyro offsets, at least near the North Pole. With offsets held to
3°/hour the globe fitted better on every stretch, by at least 26 times. With
10°/hour or more allowed, the cost of a single stretch near the North Pole
no longer separates the globe from a disc that has the same field.

Far from the disc's centre no tested allowance closed the gap. On all 23
southern stretches the globe's cost stayed at least 9 times lower.

Where the disc caught up, it did so by asking for gyro offsets of the size
and direction that the globe's turning predicts. The globe asked for almost
none on the same axes. Under the plan, the evidence about shape on those
northern stretches rests on this pattern, not on the cost.

This check does not establish how large an offset these instruments can
have. The 1°/hour limit in the published fits is an assumed bound, not a
measured property of the devices.

Other limits apply. Only four stretches are in the Northern Hemisphere, all
from March and April 2010, so the near-match rests on three stretches from
one season. Each fit had one start. The disc is the specified pole-centred
disc; other flat layouts were not fitted. These are fitted preferences on
recordings already used in development. They carry no statistical
significance and do not replace confirmation on independent flights.

A [later scan for steady flight below 700 km/hour](../ilvis0-slower-legs/RESULT.md)
looked at how these fitted offsets change with speed. It also found two short
intervals at about 550 km/hour. Fitted the same way, the globe's pitch offset
stayed near zero there and the disc with the field asked for −4.93°/hour,
matching the lower speed.
[Fits at 550 km/hour](../ilvis0-slower-legs/FIT_RESULT.md)

The original run charged 44,525 of its 48,843 allowed model evaluations and
the recovery 3,461 of 3,618. Together they sealed 243 new fits. Nothing was
refitted. [Saved metrics and receipt](gyro-allowance-result.json) ·
[Review finding S1](../red-team-20261125/README.md#s1-only-one-gyro-offset-allowance-was-fitted)

The saved fits are attached to the release `evidence-stretch-checks-20261128`.
Restore them before running the command below.
[Release files](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files)

```sh
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py \
  --workers 1 --threads 1 -- ~/venv/bin/python -m lll.ilvis0_stretch_checks_report gyro-allowance
```
