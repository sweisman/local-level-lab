# Corrected implementation of the pitch-drift screen

The [original screen](TECHNICAL_RESULT.md) reached the clean track and
stopped on all three dates. This new study uses private copies of the gyro
increments for the positive and negative pitch changes. It checks both
copies through the native prediction on a made flight before using the three
archived tracks. The source increments remain read-only.

Use the [original plan](PLAN.md), exact same dates, source recordings,
GPS hashes, error weights, ±0.1°/hour pitch drift, full parameter bounds
and joint thresholds. Charge each of the three predictions per date to a
new allowance. One worker uses one thread, with a ten-minute limit, three
tasks, nine predictions, zero fits and no recovery starts. A software error
leaves this screen unjudged. At least two dates must clear both thresholds
before a nonlinear pilot can start.
