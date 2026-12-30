# Analysis roadmap

## Where the project stands

<!-- current-status:start -->
**53 of 53 selected stretches favored a globe over the tested flat disc.**
See [all three selections](CURRENT_STATUS.md) and the checks each one had to pass.
<!-- current-status:end -->

The [results](CURRENT_STATUS.md) cover three selections with different repeat rules. The [limitations](LIMITATIONS.md) explain why those results pose a new question. Under what conditions do we recover a reliable path, curvature or angular rate?

## Current milestones and finish line

The curvature programme is complete through N13 and closed pending additional data. The [height replay](flight-diagnostics/STEPS.md) showed why one group of adjustments cannot explain the improvement. The [generated flights](flight-diagnostics/ERRORS.md) showed how GPS errors can move an otherwise repeatable path. The final correction checks explained the failed stops. The absolute accuracy requirement was missed. The [decision](NEXT_STEPS.md) leaves the aircraft solver and the original flight results unchanged.

## Aircraft and Earth rotation

The [separate rotation studies](flight-diagnostics/ROTATION.md) distinguish instrument calculations, steering and measured force. All are development work.

| Study | Evidence and decision |
|---|---|
| C01 · Navigation and guidance | [Documented examples](flight-diagnostics/ROTATION_SOURCES.md) include explicit navigation corrections and a path-following law without a separate rotation command. Aircraft-specific attribution needs control evidence. |
| C02 · Steering | The [1,440 simulations](flight-diagnostics/rotation-plan.md) passed the guidance checks. Feedback alone met both displacement limits throughout the grid. |
| C03 · Sideways force | Only 22/48 generated lateral signs recovered. [All 53 readouts](flight-diagnostics/ROTATION_EVIDENCE.md) completed. Median change in total force was 0.0475 mm/s² against a 2.37 mm/s² discrepancy. Require independent orientation or a method that resolves the sign under nuisance errors. |
| C04 · Vertical force | 48/48 generated checks passed, including expected ties. No qualifying reversal in the 53 stretches. Require matched east and west legs and independent calibration. |
| C05 · Free rate | 32/48 joint controls passed. No observed estimate. Retain the N05 and N12 restrictions. |
| C06 · Gyro independence | [27/27 original representatives](flight-diagnostics/ROTATION_PREDICTION.md) admitted different angular rates with exactly the same gyro turns when attitude was free. An outside reference is essential for this design. |
| C07 · Separate rate estimates | [101/146 training tasks](flight-diagnostics/rotation-link-plan.md) passed, including rejection of two ambiguous designs. Stress and common errors prevent qualification. |
| C08 · Later forces | [36/72 generated pairs](flight-diagnostics/ROTATION_PREDICTION_EVIDENCE.md) passed. Independent processing and calibrated attitude and motion errors are needed before a real pilot. |
| C09 · Velocity response | [20/20 position controls](flight-diagnostics/rotation-frame-plan.md) passed. The full matrix caught an error missed by the scalar multiplier. No observed field conclusion. |

## Dependency-ordered backlog

| Study | Evidence and dependency | Decision |
| --- | --- | --- |
| N01 · Repeatability | [216 saved pairs](flight-diagnostics/SELECTION.md) | Closed. 100 of 105 failures involved convergence. Motion alone did worse than the training mean. |
| N02 · Radius scatter | [27-date replay](flight-diagnostics/CONTROLS.md) | All 81 costs reproduced. Height accounts for 78% of the mean gain. The injected errors failed to reproduce it. |
| N03 · Trajectory recovery | [Known paths](flight-diagnostics/CONTROLS.md#can-a-correct-model-recover-a-known-path) | At full correlated noise all 72 projections repeated, none recovered the path within 1 cm per axis. |
| N04 · Common curvature | N02 and N03, joint local information | Size sensitivity exceeded 23% at unit noise. The removal case also lost one shared direction. No observed size pilot. |
| N05 · Free field | Zero-field derivatives and full nuisance projection | The three coefficients missed the precision target. Unrestricted matching removal leaves only the retained combinations. No observed field pilot. |
| N06 · Competing disc models | [Offset transfer](flight-diagnostics/SELECTION.md#can-a-single-pitch-offset-explain-different-flights) and N03 controls | The stationary disc offset followed the route more closely than a fixed offset. Too few searches stopped successfully to transfer calibration. |
| N07 · Slow height change | [27 time histories](flight-diagnostics/FOLLOWUP.md) | Slow height accounted for 69.3% of the mean gain. Even the combined first-order approximation failed. |
| N08 · Calibration limits | [Generated paths](flight-diagnostics/FOLLOWUP.md#do-calibration-limits-improve-accuracy) | 71 of 72 bounded pairs touched a limit. Median error improved slightly. No centimetre recovery. |
| N09 · Search strategy | [Matched solvers](flight-diagnostics/FOLLOWUP.md#can-we-make-the-search-more-reliable) | Both methods passed 72 pairs and rejected the ambiguous pair. The alternative qualified for software controls and passed [8/8 nonlinear height pairs](flight-diagnostics/NONLINEAR.md). The original passed 4/8. No solver change on real flights. |
| N10 · Changes in small steps | [Two orders of adjustment](flight-diagnostics/STEPS.md) | Reconstructed all 54 changes. Just 23 of 27 dates improved from both starts, short of 24. The order reversed the apparent contribution on every date. No attribution to size. |
| N11 · Full path recovery | [Generated three-dimensional flight](flight-diagnostics/SPATIAL.md) | Both clean pairs passed. Neither noisy pair recovered the path. Six of eight searches passed individually. Ambiguity was rejected. No change to the aircraft solver. |
| N12 · GPS error components | [Two new generated flights](flight-diagnostics/ERRORS.md) | 4/4 clean pairs passed. 15/20 noisy pairs repeated, yet 0/20 recovered the known path. No wider comparison. |
| N13 · Final corrections | [Stability at the saved settings](flight-diagnostics/ERRORS.md#why-two-earlier-searches-failed) | Reproduced all four earlier stops. All seven new failures missed the limit on movement of the weighted errors. Keep the stopping rule. |

## Execution order and completion checks

N12 and N13 shared a [finite study](flight-diagnostics/errors-plan.md). All four endpoint checks and 48 searches finished. The ambiguity control was rejected as required. Four of 24 pairs met all requirements, short of the 24 needed to advance. A wider comparison across candidate models remains closed. A new approach would first have to demonstrate accurate recovery with persistent GPS errors under the existing checks.

The [evidence guide](flight-diagnostics/README.md) links the plans, counts, software and charges, including the first failed replay and the two-date recovery. Keep all failures, test both processing assumptions, and report the stationary disc comparison before interpreting field controls. No completed allowance carries over. Qualification of a new method requires a separate finite plan and working recovery before any long run.

Use the [study index](STUDIES.md) to find the evidence. Keep the decision table here current. Change the [public questions](NEXT_STEPS.md) when the research direction changes, and the homepage only when the public conclusion changes.

## Resume from the saved evidence

Follow the [reproduction guide](REPRODUCIBILITY.md) and [worker instructions](../analysis/STATUS.md). Verify completion, identity, sealed results, charges and ownership before deciding whether there is unfinished work. Archived studies retain their own sources and limits.

## What would advance the next test

Independent aircraft-error bounds remain unavailable. RF04 and ESA flight 187 requests are parked. Keep the seven reserved ESA groups closed. The [earlier programme](ARCHIVE_REVIEW.md#what-would-advance-the-next-test) records what those measurements would need to establish. R01 now separates the completed size work from N04 and N05. R02 remains deferred. The [ground experiment](STATIONARY.md) is separate.

## Development record

[Earlier evidence and backlog](ARCHIVE_REVIEW.md) · [Detailed study record](STUDY_RECORD.md) · [Historical roadmap](RESEARCH_ROADMAP_HISTORY.md) · [Public questions](NEXT_STEPS.md)
