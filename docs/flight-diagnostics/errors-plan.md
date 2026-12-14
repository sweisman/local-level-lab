# N12 and N13 · Which GPS errors move the path and why can the search stop short?

These are software and measurement checks using simulated flights. [The preceding test](SPATIAL.md) missed its accuracy requirement and had two failed stops. Retain both outcomes. No observed fit, field comparison, new data request or use of reserved flights.

## N12 · Matched errors

Use two new four-minute tracks with different motions and nominal latitudes, the same normalized interior calibration and zero removal. The [frozen generator](../../analysis/lll/flight_errors.py) defines both tracks. Use all 48,000 inertial samples and 240 one-second positions in each. Generate one set of errors per flight using seed 248119 and its index, in north, east and height in metres. Draw four independent components.

| Component | Horizontal scale per axis | Vertical scale | Time pattern |
| --- | ---: | ---: | --- |
| Independent | 0.3 m | 0.7 m | New sample each second |
| Offset | 1 m | 3 m | Constant throughout |
| Drift | 1 m | 3 m | Linear from zero to one draw |
| Correlated | 1 m | 3 m | Stationary Gaussian process with exponential correlation time 60 seconds |

For each flight test clean positions, each component alone and their sum. Reuse the exact draws across targets, search starts and processing cases. Convert to coordinates on the clean trajectory and recompute the same full receiver weights and initialization from the supplied positions in every case. Check that the generating settings remain feasible and reproduce the clean path within 0.00001 m. Keep all calibration and motion settings from [the previous plan](spatial-plan.md), both starts, the alternative search and both processing assumptions.

Require the same verified stop, gradient, cost, replay and pair rules as before. Both paths must recover the true positions within 1 cm root mean square on each axis. Reject the earlier equal-cost ambiguity. Count all pairs, showing repeatability separately from truth recovery. Keep accuracy results from failed searches labeled diagnostic. No failed search earns credit for agreement.

Report the larger of the two height errors per pair, before and after subtracting each path’s mean. Compare each with the corresponding injected error. A component consistently exceeds the accuracy allowance only if it does so in both starts on both flights under both assumptions. Separate this descriptive check from search qualification. Check the difference between the combined height error series and the sum of the four individual series after accounting for the clean baseline. No causal percentages or frequency estimates from two draws.

## N13 · Final corrections

At the four saved noisy endpoints of N11, verify the identities, target, clean path, cost and reconstructed errors without starting a new search. At those fixed points and each new endpoint, find one bounded linear correction using the solver’s own tolerance and all active columns. Evaluate it once in the full model, even if the original stability check would reject it before that step. Do not adopt the correction. Record signed relative cost changes, relative changes of the weighted residual vector, projected stationarity, parameter movements and the outward gradients suppressed at box limits. Distinguish binding limits from simple proximity.

Use the existing maximum relative changes of 0.00000001 in cost and 0.000001 in residual length of the step, and maximum scaled projected gradient 0.0001. Evaluate predicted and fresh checks separately. Require reproduction of each prior stop decision and agreement with the new search’s saved stability probe. Keep both failures and any divergent results. All 24 new pairs and the ambiguity control would need to pass before considering broader generated qualification. No result authorizes changing the published fitter.

## Finite execution and recovery

One study with four fixed checks of four native sweeps each and 48 single-search tasks of at most 204 sweeps each. Two generating checks, up to 200 solver evaluations, one fresh endpoint and one proposed correction. Precharge every sweep and one bounded block per task. Maximum 9,808 sweeps, four single-thread workers, 43,200 seconds. The freeze includes all sources, environment, evidence inputs and interruption tests. The shared task recovery policy permits a second separately charged attempt only for unfinished work, at most eight technical interruptions and the same wall ceiling. Keep every sealed outcome. Start or resume `data/ilvis0-errors-v1` using the [study service](../../analysis/STATUS.md#running-a-long-study-outside-a-session). Verify charges, closures and leases before resuming. Packaging and reporting perform no fits.
