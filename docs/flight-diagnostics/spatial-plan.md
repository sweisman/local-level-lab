# N11 · Can the alternative search recover a generated three-dimensional flight?

The [nonlinear height check](NONLINEAR.md) passed for the alternative. Test a necessary next condition on one favorable, correctly specified flight. Use the existing bounded search, native globe equations and their exact derivatives. There is no observed fit, comparison of Earth models, or access to confirmation data. This screen tests the search and the information in the simulated measurements together.

## Known path

Generate 48,000 packets at 200 Hz with changing rates and specific forces on all axes. Use 240 one-second GPS epochs starting 0.252 seconds after the first interval begins. Start from a nominal straight track at 60° south and 9,000 m. Generate a curved path with the native forward model, nonzero biases, gains, lever arm, gravity correction, timing shift and zero removal. The [frozen generator](../../analysis/lll/flight_spatial.py) specifies the waves and normalized settings. These are illustrative settings inside the published development box.

Take the clean positions and a second version with one fixed draw (seed 914078) from the complete receiver covariance at the nominal track. This includes independent noise, 60-second correlation, shared offsets and linear drift under the existing h1_v3_tau60 assumption. Use the airborne initializer and weights recomputed from the actual simulated observations for each search. Transform the known initial state into that frame solely for verification. Require the true settings to be feasible and reproduce the intended coordinates within 0.00001 m per axis. Supply neither those settings nor the true path to the optimizer.

## Decisions

For each target test both the unchanged gyro signal and allowing an unknown fraction of the standard rate to have been removed. Free all 26 settings and the extra removal setting in the second case. Use the same 3° per hour offset allowance as before. Start at the published initialization and at the same initialization plus alternating ±0.01 in normalized coordinates, clipped into the box.

Require a verified stop, relative projected gradient at most 0.0001, fresh cost agreement within one part per million relative to the larger of one and the replayed cost, and cost at most the generating cost plus the greater of 0.0000001 and one part per million of that cost. For each pair require relative cost agreement within one part per million using a floor of one, and root mean square path differences no greater than 1 cm separately north, east and vertically. Require both answers to be within 1 cm of the generating path on every axis. Keep signed mean errors and errors after removing the mean for diagnosis only. Recheck rejection of the sealed equal-cost ambiguity control with both starts.

All four pairs and ambiguity rejection are necessary to advance to broader generated qualification. Even a pass here would leave motion diversity, matched model controls and independent validation open. One noise draw cannot measure a success rate. Retain every unresolved search and leave all flight decisions unchanged.

## Limits

One sealed task per search. Each has two precharged generating checks, at most 200 native search evaluations and one fresh endpoint check. Eight tasks, 1,624 native sweeps at most, four workers with one numerical thread apiece, 14,400 seconds. Use the qualified recovery runner on `data/ilvis0-spatial-v1`. Only unfinished work can receive a second, separately charged attempt. The frozen policy allows at most eight technical interruptions with the same recovery time ceiling. Reuse all sealed outcomes.
