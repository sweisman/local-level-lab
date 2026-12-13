# Analysis roadmap

## Where the project stands

<!-- current-status:start -->
**53 of 53 selected stretches favored a globe over the tested flat disc.**
See [all three selections](CURRENT_STATUS.md) and the checks each one had to pass.
<!-- current-status:end -->

The [results](CURRENT_STATUS.md) cover three selections with different repeat rules. The [limitations](LIMITATIONS.md) explain why those results pose a new question. Under what conditions do we recover a reliable path, curvature or angular rate?

## Current milestones and finish line

All six investigations and the three follow-up checks have results. The precision and calibration checks closed the proposed observed follow-ups. The remaining questions concern nonlinear height changes and three-dimensional software controls. See the [proposed sequence](NEXT_STEPS.md). The only authority for a live run is its frozen definition, charge journal, locks and completion record.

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

## Execution order and completion checks

The [combined evidence](flight-diagnostics/README.md) includes the initial failure, corrected replay and two-date recovery. No unfinished date remains. The [follow-up evidence](flight-diagnostics/FOLLOWUP_EVIDENCE.md) covers all 27 dates and 364 generated searches. The nonlinear example adds 32 searches, retaining all eight failures. Next test the sensitivity approximation in smaller steps and check a full three-dimensional synthetic path. Keep all failures, test both processing assumptions, and report the stationary disc comparison before interpreting the field controls. No completed allowance carries over. Qualification of a new method requires a separate finite plan and working recovery before any long run.

Use the [study index](STUDIES.md) to find the evidence. Keep the decision table here current. Change the [public questions](NEXT_STEPS.md) when the research direction changes, and the homepage only when the public conclusion changes.

## Resume from the saved evidence

Follow the [reproduction guide](REPRODUCIBILITY.md) and [worker instructions](../analysis/STATUS.md). Verify completion, identity, sealed results, charges and ownership before deciding whether there is unfinished work. Archived studies retain their own sources and limits.

## What would advance the next test

Independent aircraft-error bounds remain unavailable. RF04 and ESA flight 187 requests are parked. Keep the seven reserved ESA groups closed. The [earlier programme](ARCHIVE_REVIEW.md#what-would-advance-the-next-test) records what those measurements would need to establish. R01 now separates the completed size work from N04 and N05. R02 remains deferred. The [ground experiment](STATIONARY.md) is separate.

## Development record

[Earlier evidence and backlog](ARCHIVE_REVIEW.md) · [Detailed study record](STUDY_RECORD.md) · [Historical roadmap](RESEARCH_ROADMAP_HISTORY.md) · [Public questions](NEXT_STEPS.md)
