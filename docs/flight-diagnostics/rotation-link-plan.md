# C07 · Measure two independent three-component rates with known answers

[Archive ambiguity](rotation-gyro-plan.md) · [Prediction plan](rotation-check-plan.md) · [Estimator](../../analysis/lll/rotation_pair.py)

The gyro-only archive lacks an independent orientation history. The force-magnitude method failed to recover signs. Test a different design on generated data. Use two instruments at the same location and assume independent external alignment and motion information. Do not use an attitude or velocity obtained by integrating the other instrument. No observed measurements, production model changes or consumer results.

## Two independent inversions

Estimate a constant local north, east, down vector in degrees/hour separately from each channel. Neither receives a rate, direction, initialization from the other system, or a latitude law for angular velocity. Work in fixed globe geometry with apparent gravity held common. The test asks whether two local vectors agree, without identifying a global field or its cause.

1. A stationary precision gyro is indexed on a surveyed fixture through four known proper rotations. Use the identity and half turns about each principal axis in that order, then reverse order. Repeat twice for 16 dwells. Generate a three-axis rate per dwell. Estimate three local rate components, three constant sensor offsets and three linear changes. This fixture can invert the sensor and is separate from the same-face consumer protocol.
2. A calibrated three-axis accelerometer passes a reference point in an aircraft. Supply independent body orientation, ground velocity and local velocity derivative at the sensor. These are idealized external references. Assume exact timing and coincident sensors. No instrument gyros enter this inversion. Generate flight forces from analytic geodetic rates and second derivatives at 40° N and 1,200 m, including transport and prescribed apparent gravity of 9.8 m/s². Add twice the chosen rotation vector crossed with velocity, rotate to sensor axes, and add local and body errors. In the inverse calculation use the measured local derivative and velocity to remove ordinary acceleration, the transport cross product and gravity. Fit three free angular components through the cross product, three sensor offsets, three linear changes and three constant local offsets including gravity error. No background rate is subtracted. The cross product law is the hypothesis being checked, not derived from these trials.

At equal intervals take north, south, south, north, east, west, west, east passes at 125 m/s and then at 245 m/s. Vary yaw relative to course, pitch, roll and acceleration as fixed in the generator. Use one calibration over the entire sequence. Each sample represents a separate passage, not an abrupt reversal in continuous flight. No flight dynamics between samples are asserted.

Scale all design columns to unit length. Retain all nuisance columns. Require all nine or twelve singular values above 10⁻¹⁰ of the largest. Withhold the entire estimate otherwise. One direct linear least squares calculation per task. Require rejection of a nonindexed gyro and a level, constant-speed aircraft aligned with each course.

## Adversarial examples

Use nine gyro and force combinations. Let V = (9, −3, −11), W = (−6, 4, 8), in degrees/hour. Use zero/zero, V/V, W/W, V/zero, zero/V, V/−V, V/(9, 2, −11), V/(9, −3, −6), and V/2 versus V to simulate half the gyro signal removed. These are arbitrary software inputs. Use the retained rate for recovery. An unknown original rate and unknown removal still cannot be separated.

All cases include fixed and linearly changing sensor offsets. The force measurement also includes a constant local offset. The four families below use the exact constants and order of draws in the frozen generator.

- Exact. One case per pair. Require maximum component error below 0.0000001 degree/hour.
- Small errors. Three fixed repetitions. Add gyro noise of 0.03 degree/hour, correlated variation of 0.04 degree/hour and axis gain errors up to 400 parts per million. Add force noise of 0.04 mm/s², correlated variation of 0.03 mm/s² and gain errors up to 100 parts per million. Perturb reference velocity by 0.015 m/s, derivative by two components of 0.06 mm/s² and attitude by 0.0005° per axis.
- Stress. Same draws at 40 times those error amplitudes. The small and stress cases use seeds 100 and 200 plus the index 0–2 for gyro and training force respectively. Use normal draws, with adjacent correlation 0.8 for the correlated sequences. These are hypothetical errors, not measured instrument specifications.
- Shared contamination. Add the same spurious (−3, 6, 2) degree/hour pattern to both observations before estimation. The observer cannot see the contamination label. Demonstrate the vulnerability of agreement to a common correction.

Outside exact cases require maximum component error below 1 degree/hour, including shared errors. Retain wrong answers and quantify them. These finite examples are not a calibrated uncertainty distribution.

## Execution

One worker and one thread for 120 seconds. 72 pairs with one training task per channel and two deficient controls. Maximum 146 starts, one charged linear solve of 16 three-axis observations per task. Seal before [C08](rotation-check-plan.md). The second phase reads every completed answer and never changes it. No observed fit is authorized by these calculations. Use the source-bound recovery tests. At most two attempts per unfinished task, eight technical interruptions and 120 seconds in recovery. Never repeat sealed failures.
