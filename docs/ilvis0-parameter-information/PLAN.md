# Plan: what can one steady stretch measure?

## Question

A proposed next study would fit the Earth's radius and rotation rate freely
on each stretch. Before anyone fits that, this check asks whether one steady
stretch holds the information. It runs no fits.

An **IMU (inertial measurement unit)** is the aircraft instrument whose
gyroscopes and accelerometers supply the motion measurements. Each fit also
adjusts nuisance settings: the starting position, speed and orientation of
the aircraft, small constant offsets and scale errors of each sensor, a
timing offset and the antenna position. If a change in a physical quantity
can be imitated by changing those settings, the stretch cannot measure it.

## Three physical quantities

Each is a multiplier that equals 1 in the globe candidate.

| Quantity | What it changes |
| --- | --- |
| Rotation | The size of the background rotation the gyros are assumed to sense. |
| Turning | How fast "level" tips forward as the aircraft moves over the surface. It is 1 on a globe and 0 on a flat surface. |
| Size | The number of metres in one degree of latitude or longitude: the globe's radius. |

## What is computed

The check uses the 27 stretches of the
[wider-gyro-offset check](../ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md)
and the globe's saved fit of each at the 3°/hour allowance.

At each saved fit, five model runs give the sensitivity of the computed GPS
track to every adjustable setting and to the three quantities. One run
returns the sensitivities to the settings and to rotation, and must
reproduce the saved cost. Four runs change turning by ±0.1% and size by
±0.01% and take the difference.

The fitting software has no setting for turning or size. The runs use a copy
of it made by a fixed list of text substitutions, which multiply the globe's
turning and its metres per degree by a number. With both numbers at 1 the
copy must return the same track as the original.

## How the result will be read

For each quantity on each stretch, in the weighting the fits use:

- **Imitated share.** The share of the quantity's effect on the track that
  the nuisance settings can reproduce. A 100% change in any of the three
  moves the computed track by kilometres, and the GPS positions are good to
  centimetres, so a share can be very close to 100% and still leave
  something to measure. The uncertainty below is the number to read.
- **Uncertainty with and without gyro offsets.** The uncertainty of the
  quantity when every nuisance setting is free, and again when the three
  gyro offsets are taken as known exactly. The noise level is the one left
  by the saved fit.
- **Exchange rate.** The gyro offsets that stand in for a 100% change in
  turning when only the sensor offsets and the aircraft's starting position,
  speed and orientation may change. It is set beside the aircraft's speed
  divided by Earth's radius. Scale errors, antenna position and timing are
  held fixed for this number. A dry run of the software on one stretch
  showed that with every setting free the job can be shared among settings
  in more than one way, so the unrestricted split has no single value.

The result page gives the median and range of each across the 27 stretches.

What was expected, written before any run:

- Turning is almost fully imitated by the pitch-gyro offset, and its
  exchange rate is close to speed divided by Earth's radius, about
  7.5°/hour. With gyro offsets known it is well determined.
- Size is almost fully imitated by the starting speed, the orientation and
  the accelerometer settings, whether or not gyro offsets are known.
- Rotation is partly imitated by gyro offsets, more so on stretches where
  the aircraft's heading hardly changes.

If these hold, a free fit of the radius or of the turning on single
stretches would return whatever the limits on the nuisance settings allow,
and the proposed study would need a different design. Whether they hold is
read from the uncertainties, not from the shares.

One stretch was seen before this plan was fixed. A dry run of the software
on the shortest stretch (9 April 2010) gave uncertainties of 57% for
rotation, 15% for turning and 7% for size with every setting free, and 4%,
4% and 7% with gyro offsets known. Its turning exchange rate was
7.56°/hour on the pitch axis beside a speed over radius of 7.52°/hour, with
a further 13.4°/hour on the vertical axis: at 72°N the globe's turning also
swings the direction of north. The expectations above were left as written.
The dry run changed the exchange-rate definition and the note on imitated
shares, and nothing else.

## Limits fixed in advance

- The analysis is linear and local: it describes small changes around the
  saved fit and ignores the limits placed on each setting. Limits can only
  narrow what a setting can imitate.
- Uncertainties assume the error law the fits use, scaled to the saved
  cost. They are not calibrated error bars.
- It covers one saved fit per stretch at one allowance. Many of those fits
  reached their evaluation limit, so the point examined may not be the best
  fit.
- The 16 recovered intervals are not included. They have no saved fit.
- It says what a stretch could measure. It measures nothing about the Earth.

## Limits and recovery

One worker with one numerical thread: 27 tasks of five model runs each, 135
runs in total, and a four-hour cooperative time limit. Every run is charged
before it starts. Each stretch is one sealed task, and an interrupted task
stays recoverable under the shared procedure.

[Next steps](../NEXT_STEPS.md)
