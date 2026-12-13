# Nonlinear search control with generated vertical motion

The [two solvers](solver-plan.md) passed all 72 linear pairs. Does the evaluation advantage survive a changing relationship between the parameters and the path? Use a separate vertical-motion example with known ground truth. No recorded observation, aircraft model choice, navigation initialization or reserved data enters this exercise.

## Synthetic experiment

Generate 400 one-second steps. Prescribe a varying vertical specific force and a measured pitch signal with either light or more pronounced motion. Compute vertical acceleration from a projected accelerometer reading after subtracting bias and dividing by scale. Pitch includes initial tilt and a linearly accumulating gyro offset. Subtract gravity and integrate exactly for piecewise constant acceleration. Add the changing vertical component of a body-fixed antenna offset. The position is a height relative to a local origin. This toy motion has one force axis. It is not a replacement for the three-dimensional flight equations.

Free all eight settings together. The simulation uses normalized ranges of ±100 m starting height, ±20 m/s starting speed, ±0.05 m/s² gravity adjustment, ±0.25 m/s² accelerometer offset, ±15% accelerometer gain, ±10° initial tilt, ±3°/h gyro offset and ±10 m antenna offset. Test one interior and one near-boundary calibration. Generate noise-free heights and a second version with a fixed, shared 3 cm independent Gaussian error per epoch. Use both solvers and two starting points, zero and a fixed alternating perturbation. This gives eight cases and 32 searches. The equations and seeds are fixed in the [evaluator](../../analysis/lll/flight_nonlinear.py).

## Decision

A search must meet its solver's stopping rule, fresh cost replay to one part per million, the existing projected-gradient threshold and the generating cost plus 10⁻⁷ or one part per million of generating cost, whichever allowance is larger. A pair must also agree in cost to one part per million of the maximum of one and the two costs, agree on the path to 1 cm RMS, and both recover the generated height path to 1 cm RMS. Report near-boundary and noisy cases even if they fail.

A performance advantage requires the alternative to qualify every pair and use fewer median evaluations than the original method. No promotion to observed fitting. One charged block per short task, 200 evaluations and one endpoint check, one worker, one thread, 120 seconds, no technical retries or native predictions. Verify the derivative columns independently before launch.
