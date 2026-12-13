<p align="center"><img src="docs/img/logo.png" alt="Local Level Lab logo" width="160"></p>

# Local Level Lab

**Can an aircraft's motion tell us whether the surface beneath it curves?**

Imagine flying straight and level at 900 km/h. On a globe, the direction of down changes as you travel. To stay level the aircraft turns through about eight degrees an hour. Can we see that small turn among all the other movements of a real flight?

NASA's Operation IceBridge survey aircraft carried an **inertial measurement unit (IMU)**. Its gyroscopes recorded turns and its accelerometers recorded forces. We use those measurements to reconstruct the aircraft's path on a globe and on a specified flat disc, then compare each path with GPS. [How the test works](docs/METHODOLOGY.md)

## What the measurements show

<!-- current-status:start -->
**53 of 53 selected stretches favored a globe over the tested flat disc.**
See [all three selections](docs/CURRENT_STATUS.md) and the checks each one had to pass.
<!-- current-status:end -->

Those stretches belong to **27 recording groups**. Most follow similar routes over the Southern Ocean. When we broadened the selection, only one of 16 recovered stretches and none of 11 additional stretches passed every check. The one that did overlapped an original flight and favored the globe.

Most failed comparisons involved a search that did not converge. And when we let the globe’s size vary, most of the improvement came from height. We still need to explain that pattern before claiming a more precise measurement of curvature.

[See the results](docs/CURRENT_STATUS.md) · [Understand the limits](docs/LIMITATIONS.md) · [What's next](docs/NEXT_STEPS.md)

## Explore the evidence

[Flight table](docs/ilvis0-current-findings-20261015/STRETCHES.md) · [Study index](docs/STUDIES.md) · [Reproduce a result](docs/REPRODUCIBILITY.md) · [Technical roadmap](docs/ANALYSIS_ROADMAP.md)

## A separate ground experiment

A crowdsourced experiment is in development. Put a consumer IMU on a solid, level surface, record with a marked axis near north, reverse it 180° with the same face up, and record again. The aim is to estimate the horizontal angular rate at different latitudes without giving the analyzer an expected answer. Consumer-device sensitivity still needs testing. [Ground experiment](docs/STATIONARY.md) · [Participant instructions](docs/PROTOCOL.md)

[Developer setup](docs/DEVELOPMENT.md) · [Contributing](CONTRIBUTING.md) · [Privacy](PRIVACY.md) · [Data licensing](DATA_LICENSE.md)

Code is licensed under AGPL-3.0-or-later. An [Ars Astronomica](https://arsastronomica.com) project.
