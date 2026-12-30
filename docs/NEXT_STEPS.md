# What comes next

**The aircraft curvature studies are closed pending additional data.** The last test asked whether a different search could recover a known flight with GPS errors. It passed all four comparisons with exact positions. With simulated GPS errors, 15 of 20 comparisons were repeatable, yet none recovered the true path within a centimetre on every axis. The plan required all 24 comparisons to pass before expanding the test.

## Does steering require a rotation calculation?

The [rotation studies](flight-diagnostics/ROTATION.md) showed that steering from track errors alone can work in a simple model. Establishing what a particular aircraft did requires its guidance logic, mode or command records. For a force measurement, the next useful evidence would be calibrated reciprocal east–west runs in the same installation and an independent check of orientation. The sideways sign test failed on generated flights, and none of the 53 stretches formed a qualifying reversal. No free rotation rate was fitted.

## Can the instruments independently check each other?

The [independent prediction study](flight-diagnostics/ROTATION_PREDICTION.md) found that the gyro packets alone admit different rates if orientation is unknown. Generated gyro and force data could even agree on a false rate. A physical comparison needs independently calibrated rotation and motion references, preserved raw outputs and a documented check for shared corrections. No observed rate fit is ready.

## What the results change

- **Flight reconstruction.** The search followed almost the full GPS offset and drift. A lower cost can mean a closer fit to inaccurate positions. The [separate error tests](flight-diagnostics/ERRORS.md) show why the aircraft analysis keeps its existing solver and accuracy rules.
- **Stopping checks.** At the two [previously failed solutions](flight-diagnostics/ERRORS.md#why-two-earlier-searches-failed), a final adjustment would still have moved the weighted errors too far, even though the total cost barely changed. Both failures stand.
- **Globe size.** [Slow changes in height](flight-diagnostics/FOLLOWUP.md) account for 69% of the average improvement when globe settings can vary. On every date, [changing the order of adjustments](flight-diagnostics/STEPS.md) reversed the apparent contribution of those settings. The data do not isolate a cause.

## What would justify more fits?

A new method would first have to recover absolute position on known paths with persistent errors, pass the stopping and repeat checks and reject ambiguous answers. Removing an average offset helps describe the error but cannot count as an accurate absolute position. The [joint checks](flight-diagnostics/CONTROLS.md) also fell short of the precision required to measure a common size or a free angular field.

The seven European Space Agency flight groups reserved for confirmation remain unscored. The available recordings cannot establish the independent aircraft error bounds that confirmation requires. [Why those bounds matter](LIMITATIONS.md#what-would-independent-confirmation-require)

[Project report](REPORT.md) · [Verified findings](CURRENT_STATUS.md) · [All studies by question](STUDIES.md) · [Technical decisions](ANALYSIS_ROADMAP.md)
