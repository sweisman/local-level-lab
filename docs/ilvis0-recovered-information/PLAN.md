# Information check and fitting plan for the 16 recovered intervals

Use every interval added when the high-speed selection was repeated without
the navigation alignment flag. The [selection](../ilvis0-highspeed-alignment-ablation/RESULT.md)
and [GPS motion check](../ilvis0-highspeed-alignment-ablation/RECEIVER_MOTION_RESULT.md)
precede this plan. Retain the two intervals outside the published motion range
as a named sensitivity group. Fourteen intervals overlap a published recording
from the same flight. Only two add flight time.

## Information before fitting

For each interval, reproduce the original file hash, instrument type, time
mapping, installation, exact boundaries and receiver fixes. Recover the native
inertial measurement unit (IMU) increments and primary GPS positions. Use the
same conditional type-6 conversion, nominal 200 Hz clock, receiver covariance,
starting state and constant offset allowances as the published ±1°/hour fits.
Group 1 supplies the previously frozen motion screen only.

At the ordinary starting settings, compute the GPS derivatives for all fitted
parameters of the standard globe and the disc, each with the specified field
and with zero field. Do this under both assumptions about onboard removal.
Keep every starting-state, timing, calibration, antenna and gravity column,
and the removal column whenever the fit includes it. For every column, record
the size of a one-unit change in the fit's normalized coordinates after GPS
error weighting, and the part the other columns cannot imitate. Compute the
latter with normalized nuisance columns at relative singular-value cutoffs
of 10⁻¹⁰ and 10⁻¹³. A zero column remains in the calculation. Record numerical
rank at both cutoffs. These describe sensitivity at one starting point under
assumed errors. No measurements of instrument precision follow from them.

Each interval gets one sealed information task, eight charged derivative
evaluations, one worker and one thread. Total limits are 16 starts, 128
evaluations and one hour for the original stage. Technical recovery uses
the existing qualified task recovery, up to two attempts per task and eight
technical interruptions, with each attempt charged. The information study
computes no observed model costs and runs zero model fits.

## Fixed plan for any later fits

Keep all 16 intervals in the denominator. A missing or invalid input,
failed information task or missing parameter column leaves the interval
unjudged. Retain weakly resolved settings and report their sensitivities.
The information check supplies no calibrated cutoff for discarding a stretch.
Never select the intervals using their model costs.

For a separate fitting freeze, use the same eight model and processing
combinations as above. Fit the full interval jointly using the published
error weighting and parameter bounds. Use the ordinary starting settings,
then a repeat from the primary endpoint with the published deterministic
0.01 perturbation in normalized coordinates. Require relative cost agreement
within 10⁻⁶ and per-axis predicted-track RMS agreement within 0.01 metre
as in the [repeat protocol](../ilvis0-paired-precision-trial-20261014/PLAN.md). Each fit gets
the published 200-evaluation round and its final charged diagnostic. At most
256 searches are proposed (16 intervals × eight combinations ×
two starts), each separately sealed. Record stopping, stationarity, all
costs, parameter bounds and failures. A separate executable freeze must bind
the exact repeat procedure, software qualification and technical recovery
before any observed search can start.

Report the globe family against the stationary disc first, for both processing
cases. Require the original numerical controls, repeat agreement and comparison
rules. Missing, failed or inconsistent comparisons are inconclusive. Read
field comparisons only after a complete shape comparison favors the globe.
Keep the disc-with-field results as matched controls. Separate the two added
legs from the 14 overlapping recorder comparisons, group by flight date and
identify the two GPS motion exceptions. No significance or calibrated
uncertainty is assigned.
