# Can a gyro predict what an accelerometer will measure?

**The original flights cannot give us this independent test.** We replayed 2,684,806 gyro packets from 27 recordings. The same measured turns allowed different answers for the background rotation because we lacked an independent history of the aircraft’s orientation.

We also tested a way to do the experiment with separate instruments. It worked on generated measurements with small errors. One particularly revealing test gave both instruments the same hidden error. They agreed almost perfectly on a rotation that did not exist.

## What changes when the aircraft moves?

Imagine a rotating platform with a track running straight out from its centre. A cart at rest on the track already shares the platform’s rotation. Now let the cart roll outward. To stay over the same painted line, it must move sideways faster as it gets farther from the axis. The track must push sideways on the cart. A free cart could drift off the line.

The distinction is measurable. A gyro on the platform can measure its turning even while the cart is parked. The **additional** sideways push depends on the cart’s speed along the track. Stop the cart and that contribution disappears. Reverse the motion and it changes sign. Other forces, including the one required to keep a parked cart circling the axis, can remain.

For a vehicle moving at ground velocity **v** in axes turning at angular velocity **Ω**, the predicted **extra support per unit mass** needed for a specified path is

\[
\Delta\mathbf f = 2\boldsymbol\Omega \times \mathbf v.
\]

The cross product points perpendicular to both vectors. The apparent Coriolis acceleration in the ground-frame equation has the opposite sign. This distinction matters when reading an accelerometer. It measures specific force, including aerodynamic support. It has no separate display labelled Coriolis. To isolate the extra support, we need the vehicle’s motion, gravity and the orientation of the instrument.

## C06 · What can the original gyros establish?

A gyro on an aircraft records both aircraft turns and rotation of the frame in which we describe those turns. Satellite positions give the path of an antenna. A path alone cannot say exactly how the aircraft banked, pitched or pointed into the wind.

We used one previously selected stretch from each of the 27 recording groups in NASA’s Operation IceBridge archive. The [original globe versus stationary disc comparison](../CURRENT_STATUS.md) stands. We held the geometry fixed and asked a narrower question about angular motion.

We gave every calculation the same starting orientation. We then tried three arbitrary rates of rotation about the polar axis, −12, 0 and +12 degrees per hour. For each choice, we calculated the changing aircraft orientation required to reproduce the recorded gyro turns. We then worked backward from each proposed orientation history to reconstruct every measured turn.

| Test on real records | Result |
|---|---:|
| Stretches reproducing the gyro packets at all three rates on both clocks | 27 of 27 |
| Largest absolute error in a reconstructed rotation matrix entry | 1.72 × 10⁻¹² |
| Final orientation difference between the zero and +12 cases, nominal clock | 0.815° to 2.231° |
| Median absolute extra sideways support predicted in the +12 case | 24.33 mm/s² |
| Same prediction in the zero case | 0 mm/s² |

The −12 case reverses the predicted extra support. That is a sizeable difference in what we would ask the accelerometer to confirm, despite identical gyro inputs. **None of the three numbers is an estimated Earth rate.** The starting orientation was arbitrary and the alternative histories were unrestricted. We did not show that every history satisfies the aircraft dynamics or agrees with the accelerometers. Adding those measurements to choose the gyro answer would compromise the independent test.

The [aircraft’s own orientation records](../ncar-aircraft-records/MOTION_LAG_RESULT.md) help diagnose timing. They include the output of a navigation system that uses globe equations. The [earlier force-only check](ROTATION.md#c03-can-the-accelerometers-detect-a-sideways-effect) also lost information about direction. These limitations leave the real cross-check open.

## C07 · How to measure two rates independently

We built a controlled experiment with **generated measurements**. Both instruments worked in the same local north, east and down axes. Neither estimator received the expected rotation rate, the direction of Earth’s axis or the other instrument’s answer.

1. A stationary precision gyro on a surveyed fixture recorded 16 readings. Turning the instrument through four known orientations let us separate three components of rotation from constant and steadily changing instrument offsets.
2. A separate aircraft accelerometer passed the same point 16 times on north, south, east and west tracks at two speeds. We supplied orientation and motion independently of the gyro. After accounting for the path and apparent gravity, we estimated the three rotation components that would explain the force changes under the proposed law. We allowed for sensor offsets, linear drift and a local reference error.
3. We sealed both answers. We used the gyro vector and eight **later** ground velocities to predict the extra support on diagonal tracks at new speeds. The accelerometer corrections stayed fixed. No later reading could change either answer.

The two-speed requirement mattered. With a level aircraft facing along its course at just one speed, part of the sideways response can look like a fixed sensor offset. The single-speed control could distinguish only 10 of 12 parameter directions. The gyro held at one orientation could distinguish only 6 of 9. The software withheld both estimates.

## C08 · Did the predictions work?

![Generated measurements on later passes. Gyro predictions match a genuine signal in the first panel and an artificial common error in the third. Opposite signals disagree in the middle panel.](rotation-prediction.png)

The graph shows one component. We tested all three. The first two panels use the first small-error repetition for the matching and reversed examples. The last panel has zero underlying rotation. These are software demonstrations.

| Generated conditions | Both rates recovered | Agreement or disagreement classified correctly | Passed both checks |
|---|---:|---:|---:|
| Exact references with instrument offsets and drift | 9/9 | 9/9 | 9/9 |
| Small errors | 27/27 | 27/27 | 27/27 |
| Errors enlarged fortyfold | 0/27 | 18/27 | 0/27 |
| A shared artificial signal | 0/9 | 9/9 | 0/9 |

Each set included matching signals, matching zeros, one instrument alone, a reversed signal, changes to individual components and partial removal from the gyro. A pass could mean **correctly identifying disagreement**. The examples reuse error patterns and do not estimate real-world success probabilities.

In the first panel the generated vector was (9, −3, −11) degrees/hour. The gyro estimated (9.004, −3.009, −10.996). The accelerometer separately estimated (9.014, −3.003, −10.850). Across the eight later passes, the gyro prediction missed by **0.455 mm/s²** root mean square in three dimensions. Predicting zero missed by **23.44 mm/s²**. Those are conditional force predictions given the motion of the aircraft.

In the stress cases the gyro stayed within its chosen tolerance, but the force estimate missed on every trial. All nine truly matching pairs appeared inconsistent. Several sources of error were increased together, so this test cannot assign the failures to any one source.

### How two instruments can agree and both be wrong

In the last panel we gave both instruments a spurious pattern corresponding to (−3, 6, 2) degrees/hour. Their true rates were zero. **Both recovered the same false vector.** The gyro then predicted the later contaminated force readings almost exactly. A shared error of this particular form survives a change of speed, a reversal and a later test.

That was a deliberate construction. It does not show that any named instrument applies such a correction. It shows why the experiment needs independent processing and evidence about what has already been applied to the recorded data. Public [navigation software examples](ROTATION_SOURCES.md) illustrate the issue.

## C09 · Why is there a two in the formula?

The earlier generated flights used the proposed acceleration law. Recovering their inputs tests the software. We wanted a second check that did not put the answer into the force generator.

We described two paths using positions in nonrotating space. At the instant they crossed, both objects occupied the same point on a rotating grid. One was stationary relative to the grid at that instant and the other was moving. We computed each acceleration from three successive positions and subtracted them. We tried both directions along each of three axes and measured all nine ways a component of velocity could change a component of acceleration. Only then did we compare the result with the measured rotation of the grid.

**The multiplier came out within 0.00000000042 of two** in every nonzero clean case. At zero rotation the extra acceleration vanished and there was no multiplier to estimate. Adding an artificial acceleration parallel to one velocity axis left the scalar multiplier essentially unchanged. Checking all nine entries caught it in all ten altered cases.

There is a short way to see why. On the rotating platform, moving outward increases the sideways speed needed to keep up with the platform. At the same time, the outward velocity itself is turning with the painted line. Each contributes the same sideways acceleration. For a general direction, write a position in nonrotating axes as a rotation matrix R times a moving position r. Taking two time derivatives gives

\[
\frac{d^2}{dt^2}(R\mathbf r)=
\ddot R\mathbf r + 2\dot R\dot{\mathbf r} + R\ddot{\mathbf r}.
\]

The first and last terms cancel between paths with the same position and relative acceleration at the crossing. The middle term is the velocity-dependent difference. This is a result about rotating coordinates. Whether independently measured terrestrial rotation and aircraft forces agree is still an experimental question.

## What would make the physical experiment convincing?

- **Separate instruments and references.** Use a precision gyro with independent orientation indexing, plus raw acceleration increments and independently tracked position and attitude at the moving sensor. Document timing, axis calibration, lever arms, filtering and any prior rotation correction. An aircraft’s ground course cannot replace its body heading.
- **Reverse direction and change speed.** Cross the same location at matched heights in several directions and at more than one speed. Calibrate before and after. Reserve later passes with different headings for the prediction.
- **Measure the error budget.** At 200 m/s a perpendicular rotation difference of 1 degree/hour changes required support by about 1.94 mm/s². A tilt near 0.011° can project that much gravity into a horizontal measurement. These are scale calculations. Passing a simulation does not certify that precision.
- **Check for shared assumptions.** Retain the original channels and processing records, compare independently implemented reductions and test the full directional prediction. Repeat at other locations before inferring any geographic pattern.

The [stationary consumer experiment](../STATIONARY.md) remains a separate horizontal measurement. It cannot supply the three-axis precision reference assumed here. There is no new measured aircraft rate, detection claim or conclusion about the cause of rotation.

[Plans, data and verification](ROTATION_PREDICTION_EVIDENCE.md) · [Earlier steering studies](ROTATION.md) · [Free-field methodology](../ROTATION_FIELD.md)
