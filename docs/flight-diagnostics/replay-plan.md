# N02–N06 · Local recovery and information on 27 flight dates

This is a diagnostic using every date and the exact representative from the closed size study, including all 13 unreported dates. The original comparisons and acceptance rules stand. No fitted model choices, reserved flights, observed searches or physical confidence claims. The local calculation uses linear projections, which allow settings to move beyond their permitted ranges. Always report that limitation.

## Replay and discrepancy

Bind both sealed endpoints by receipt and the original case and source hashes. Require reproduction of each standard and two free costs to one part per million. Use the original clock, noise law and conversion. Report signed reductions in weighted squared residual by time quarter and coordinate, plus the split at 60 seconds by discrete Fourier power, retaining the mean in the slow band. These are ordered whitened residuals. Separately report physical north, east and height RMS. Average starts within a date, never treating sections as trials.

Compare shifts from the recorded reference in the existing 26 shared settings. Project generated receiver noise drawn under the working law, a pitch drift from −0.1 to +0.1°/h, a latency ramp from −5 to +5 ms and the combined changes onto the standard and free designs. Use the standard cost divided by coordinate count to set the noise variance. Use both drift signs. Require a median absolute size shift and median cost gain at least as large as the real 27-date values, and admissible settings on all dates, before considering a nonlinear diagnostic. This does not reopen the earlier drift pilot.

## Recovery and competing models

At the published initialization for the three alternatives and the saved standard setting for the specified-field globe, take all four native tangent matrices with the removal column. Drop only that column for the unsubtracted case. Use both processing cases for every candidate. From each own-model path use one fixed Gaussian draw per date, shared across candidates. Measure projection recovery for zero noise, half and full noise under the working law, and full independent noise of the same per-coordinate marginal variance. Compare two local starts (zero and alternating ±0.01), all nuisance columns versus fixed gyro offsets, position RMS against generating truth and expected projection RMS under the working law. Retain parameter displacement, residual cost and path agreement. A centimetre of absolute recovery on each axis, convergence to a common point within 10⁻⁶ normalized units and admissible parameters on every control are required for centimetre claims.

Compare each generated full-noise track with the nearest point on each candidate's local model using the same freedoms. Record wrong and tied choices, including the stationary disc controls. This optimistic calculation does not validate the nonlinear solver. No transfer of a fitted calibration to observations unless the separate offset study shows repeatable settings and the known-path tests qualify.

## Joint designs

Remove independent date-specific nuisance columns by scaled singular value projection at 10⁻¹⁰ relative tolerance. For size keep shared turning and rotation free. For the field, linearize at zero on the globe. Inject north cosine-latitude, east cosine-latitude and negative down sine-latitude components separately in degrees per hour, in both angular motion and acceleration. Check the zero path against the unmodified zero-field kernel. Test both processing cases and explicitly test exact confounding with unrestricted removal. No target angular rate is fitted to the observations.

Save reduced information and noise scores to sum across dates. Check the full set and leave-one-date-out stability, instrument and geographic subsets. Require full rank, noiseless recovery, plausible nuisance settings and a worst local standard error below 1% for radius or 1°/h for every field coefficient under both assumptions before a nonlinear pilot. These are feasibility targets only. Independent aircraft error calibration and a qualified explanation of the radius scatter are still required for a closer measured size.

## Budget

27 short tasks, two workers with one numerical thread each. Eight charged native sweeps per task (three replays, four model designs and one injected ramp), one bounded local diagnostic per task, at most 216 sweeps in 900 seconds. No spare native allowance, no automatic retries. The runner seals each date. Keep interrupted charges and stop dependent work on missing replays. The summary combines saved matrices only.
