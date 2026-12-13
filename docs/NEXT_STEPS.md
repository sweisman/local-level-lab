# What comes next

**How much of the height error could come from persistent GPS errors?** On a [simulated flight](flight-diagnostics/SPATIAL.md), two searches agreed within 0.003 mm per axis but missed the true height by 5.27 m. With exact GPS positions both recovered the path. That gives us a way to investigate the discrepancy without fitting any more aircraft records.

## Two questions for generated flights

1. **Which errors move the recovered path?** The simulated GPS errors included independent noise, a shared offset, drift and errors lasting about a minute. Removing the average height error still left 1.57 m of variation. Test the components separately on new known paths with shared random draws. Keep the absolute position test unchanged. A smaller error after subtracting the mean is diagnostic only.
2. **Why did two searches fail to stop reliably?** When the search could estimate how much angular motion had been removed, both noisy runs exhausted their attempts to find a better step. On a separate generated example, record the predicted and actual change at the last correction, including which calibration limits prevent movement. Require the original stopping checks and rejection of ambiguous paths.

Both questions need a new finite plan. A successful software check would still leave comparisons across different motions and all candidate models open. No change to the aircraft search is qualified.

## What we learned about height

[Slow changes in height](flight-diagnostics/FOLLOWUP.md) account for 69% of the average improvement when the globe settings can vary. The apparent contribution of those settings reversed on every date when we [changed the order of adjustments](flight-diagnostics/STEPS.md). Moving in eight steps reproduced the slow change accurately. Only 23 dates improved from both starts. The plan required 24.

This closes the proposed explanation from a single group of settings. The original comparisons stand. The [joint checks](flight-diagnostics/CONTROLS.md) still fall short of the precision needed to measure a common size or an unknown angular field.

[Flight diagnostics](flight-diagnostics/README.md) · [Technical decisions](ANALYSIS_ROADMAP.md) · [Limitations](LIMITATIONS.md)

## Before confirmation on the reserved ESA flights

Seven flight groups remain unscored. An independent test requires aircraft error bounds that the available records cannot establish. [Why the bounds matter](LIMITATIONS.md#what-would-independent-confirmation-require)

[Earlier findings](REVIEW_FINDINGS.md) · [All studies by question](STUDIES.md)
