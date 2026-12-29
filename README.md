<p align="center"><img src="docs/img/logo.png" alt="Local Level Lab logo" width="160"></p>

# Local Level Lab

**Testing Earth’s curvature with airborne lidar survey measurements.**

An aircraft flying level over a globe gradually turns as the direction of local down changes along its route. At 900 km/h, following that curve means about eight degrees of turning per hour. That is a measurable prediction.

An **IMU (inertial measurement unit)** contains gyroscopes and accelerometers. The central measurement is the gyroscope record, which shows how the aircraft turns. Accelerometers help reconstruct its motion. GPS supplies route, speed and timing. Local Level Lab tests those recorded movements against globe and flat-disc predictions. The measurements, code and results are open. [How the measurement works](docs/METHODOLOGY.md)

## What the measurements show

<!-- current-status:start -->
**53 of 53 selected stretches favored a globe over the tested flat disc.**
See [all three selections](docs/CURRENT_STATUS.md) and the checks each one had to pass.
<!-- current-status:end -->

Those stretches belong to **27 recording groups**. Most follow similar routes over the Southern Ocean. Of 27 additional stretches tested under stricter rules, only one passed every check. It overlapped an original flight and favored the globe. The other 26 remain unresolved.

## Three views of the recorded gyro motion

Each thin line follows one stretch of flight. The thick line shows the median. Downward motion on the graph means accumulated turning in the nose-down direction. An aircraft can turn this way while staying level with the local horizon.

### 1. What the gyroscopes recorded

![Recorded pitch motion across 53 stretches. All 53 traces finish on the nose-down side of zero.](docs/ilvis0-gyro-overview/raw-pitch.png)

**All 53 traces finish nose-down.** This graph simply adds up the turns recorded around the aircraft’s pitch axis. Aircraft maneuvers and background rotation both contribute. [Inspect the recordings and plotted values](docs/ilvis0-gyro-overview/README.md)

### 2. After subtracting the expected background rotation

![All 53 traces still finish nose-down after the expected background rotation is subtracted.](docs/ilvis0-background-subtracted/background-subtracted.png)

**All 53 still finish nose-down.** GPS latitude and direction of travel tell us how much of the assumed background rotation would register on the pitch axis. We subtract that contribution. [Check the calculation](docs/ilvis0-background-subtracted/README.md)

### 3. After also subtracting estimated aircraft maneuvers

![All 52 stretches with complete maneuver estimates finish nose-down after both corrections.](docs/ilvis0-motion-subtracted/motion-subtracted.png)

**All 52 stretches with complete estimates finish nose-down.** Here we measure tilt across the flight path. The aircraft’s navigation system supplies the maneuver estimates and already uses a globe model. This graph illustrates the pattern. The shape comparison uses the recorded IMU and separate GPS measurements. [See the method and why one trace is missing](docs/ilvis0-motion-subtracted/README.md)

## How close were the estimates?

When we let the globe’s radius vary, two searches agreed on 14 of 27 flight dates. The median estimate was about 2% above the standard radius. The standard value fell within the middle half of the estimates. [Radius study](docs/ilvis0-measured-size/RESULT.md)

On all 53 original stretches, the globe with the expected background rotation fit better than a globe with zero background rotation. When we left the rate free, the estimates varied too widely to give a reliable measurement. [Rotation study](docs/ROTATION_FIELD.md)

[Read the full report](docs/REPORT.md) · [See the results](docs/CURRENT_STATUS.md) · [Understand the limits](docs/LIMITATIONS.md) · [What's next](docs/NEXT_STEPS.md)

## Explore the evidence

The original measurements come from NASA’s Operation IceBridge lidar surveys. [Archive and instrument guide](docs/ILVIS0.md)

[Flight table](docs/ilvis0-current-findings-20261015/STRETCHES.md) · [Study index](docs/STUDIES.md) · [Reproduce a result](docs/REPRODUCIBILITY.md) · [Technical roadmap](docs/ANALYSIS_ROADMAP.md)

## A separate ground experiment

A crowdsourced experiment is in development. Put a consumer IMU on a solid, level surface, record with a marked axis near north, reverse it 180° with the same face up, and record again. The aim is to estimate the horizontal angular rate at different latitudes without giving the analyzer an expected answer. Consumer-device sensitivity still needs testing. [Ground experiment](docs/STATIONARY.md) · [Participant instructions](docs/PROTOCOL.md)

[Developer setup](docs/DEVELOPMENT.md) · [Contributing](CONTRIBUTING.md) · [Privacy](PRIVACY.md) · [Data licensing](DATA_LICENSE.md)

Code is licensed under AGPL-3.0-or-later. An [Ars Astronomica](https://arsastronomica.com) project.
