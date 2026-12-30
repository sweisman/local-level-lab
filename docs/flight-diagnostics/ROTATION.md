# Do aircraft steer to compensate for Earth’s rotation?

**A separate Coriolis steering command was unnecessary in our simulation.** A controller that knew only how far the aircraft had strayed from its track and how fast that error was changing brought it within 4.3 metres of the line after five minutes in every test. It still banked the aircraft.

That leaves two other questions. Some navigation systems explicitly account for Earth’s rotation when computing position. And the archived survey recordings alone cannot identify which corrections the pilot or autopilot commanded.

## C01 · Calculating a position and steering an aircraft

A gyro measures angular motion. An accelerometer measures force per unit mass, such as the support from a wing. An inertial navigation system uses both to work out where a vehicle is. In a ground-based coordinate system the calculation can include a correction for Earth’s rotation even when the steering logic simply follows a line on a map.

The [evidence review](ROTATION_SOURCES.md) traces a flying manual, a pilot procedure, a flight-tested guidance law and the software path from a navigation estimate to an aileron command. Earth rate is an angular velocity. Coriolis acceleration depends on that rotation and on motion over the ground. A parked gyro can sense Earth rate while the Coriolis acceleration is zero.

## C02 · Four ways to fly the same line

In a local model of level flight we started on course with wings level. One controller computed the precise acceleration to counter the sideways Coriolis term. A second simply steered back toward the line. We tried each separately, together and with neither active. We changed speed, course, latitude, wind and the direction of rotation, including zero rotation. Each steering method faced the same 360 conditions.

![In a calm 45° north example the unguided path crosses 1,160 metres. The feedback path settles just over 3 metres off the line.](rotation-guidance.png)

The panels use different vertical scales. The table gives the largest absolute distances from the intended line across each set of 180 conditions. The wind pulse lasted two minutes and ended two minutes before the final reading.

| Steering method | Calm, final | Wind, largest excursion | Wind, final |
|---|---:|---:|---:|
| Neither | 1,542 m | 2,274 m | 2,274 m |
| Explicit cancellation alone | 10.24 m | 730 m | 730 m |
| Track feedback alone | 4.28 m | 36.74 m | 4.28 m |
| Both | <0.001 m | 32.46 m | <0.001 m |

Why did exact cancellation still leave an error? The bank took time to develop. The aircraft acquired a little sideways velocity before cancellation took full effect. With no feedback, there was no command to undo that initial drift or bring the aircraft back after a gust.

Feedback alone also left a small steady error. At 45° N and 250 m/s in calm air, that error of 3.22 m sustained a bank of about 0.15° to the left. The controller never received latitude or the rotation rate. A nearly identical steady bank can result from an explicit calculation. Observing a bank angle does not identify the algorithm that produced it.

The model assumes perfect track information, constant latitude, ideal speed and height control, a prescribed wind pulse and a one-second roll response. It omits turbulence, navigation errors and aircraft-specific dynamics. The [simulation limits](rotation-plan.md) are demonstration criteria, not operational tolerances.

## C03 · Can the accelerometers detect a sideways effect?

The earlier [shape comparison](../CURRENT_STATUS.md) favored the globe over the specified stationary disc on all 53 original stretches. Its separate background-field comparison changed more than one part of the equations. It cannot identify a sideways acceleration by itself.

Here we kept the geometry fixed. We compared acceleration predicted from satellite positions with total force from the accelerometers. An inertial measurement unit combines accelerometers and gyros. Using only the length of the accelerometer vector avoids assuming the aircraft’s orientation or relying on a gyro correction. It also discards direction. A leftward force and an equal rightward force can have exactly the same length when combined with vertical support.

We tested that problem on 48 generated flights with known answers, including reversed and absent rotation. The sideways test recovered the correct sign or zero in **22 of 48**. A tie counted as a failure when a sign or zero had to be identified. This method did not qualify for interpreting a sideways signal on real aircraft.

### What the original recordings show

All 53 stretches from NASA’s Operation IceBridge passed the readout checks. They supplied 401 complete one-minute windows. We used the previously chosen representative of each of the 27 recording groups for the graph, so overlapping recorders do not count as separate flights. Each prediction uses the conventional rotation rate, recorded satellite positions, an assumed gravity model and no adjustment to the recorded accelerometer scale or offset.

![Recorded and predicted accelerometer magnitudes on 27 stretches. Several recordings exceed the prediction by 50 to 107 millimetres per second squared.](rotation-archive.png)

The distinction between a force and its effect on the **length** of the force vector matters here. Think of adding a small horizontal arrow to a long vertical arrow. The combined arrow tilts much more than it lengthens.

| Quantity | Median across 27 representatives |
|---|---:|
| Predicted sideways support, absolute value | 30.49 mm/s² |
| Change in predicted force direction from the horizontal term | 0.179° |
| Change in predicted total force from the horizontal term | 0.0475 mm/s² |
| Absolute gap between recorded and predicted total force | 2.37 mm/s² |

The last two medians differ by a factor of about 50. This is a comparison of scales, not a calibrated error bound. All 27 mean readings were above the conventional prediction. The largest gap was about 107 mm/s². We left those differences intact. Sensor calibration, vibration, the separation of the antenna and sensor, timing, gravity and changing motion can all affect this comparison. The [measurement notes and all 53 rows](ROTATION_EVIDENCE.md) explain the averaging and its limits.

## C04 · What happens going east and west?

For otherwise identical paths, the conventional model predicts that flying east requires a little less upward support and flying west a little more. The part that depends on speed squared stays the same on reversal. On a north–south line, the vertical rotation term vanishes.

![Generated flights show opposite upward support changes for east and west flights and zero for northbound flights.](rotation-reversal.png)

The vertical check passed **48 of 48** generated cases. Half were east or west cases with a known sign or zero, and half were north or south controls where the correct outcome was a tie. The calculation held the other component at its known value. This tests the calculation under specified errors, without establishing aircraft accuracy.

The original selection contained four predominantly eastbound stretches, **no predominantly westbound stretch**, eleven north or south controls and 38 oblique tracks. The cutoff required at least 80% of horizontal speed along the east–west axis. Some oblique flights had a westward component. None provided the [matched reversal](rotation-plan.md) needed for this test.

## C05 · Can we measure a rotation rate?

The combined sign check succeeded in **32 of 48** generated cases. The sideways ambiguity and missing east–west pairs block a free rotation estimate. The [earlier accuracy requirements](../ANALYSIS_ROADMAP.md) also remain in force. We made no observed fits and drew no conclusion about the cause or precise period of a background rotation.

The most useful new measurements would be repeated reciprocal runs with the same calibrated sensors, independently checked orientation and synchronized position and velocity. Identifying deliberate steering would additionally require the applicable guidance logic and records of the selected mode and commands.

The [independent prediction study](ROTATION_PREDICTION.md) asks whether a gyro can supply the rate for an accelerometer test. It replays the actual gyro packets, tests independent measurements on generated flights and derives the factor of two directly from positions.

[Reproduce these studies](ROTATION_EVIDENCE.md) · [Study index](../STUDIES.md) · [Next questions](../NEXT_STEPS.md)
