# What comes next

**Why does the reconstructed height improve when we let the globe’s size vary?** The latest [27-date comparison](flight-diagnostics/FOLLOWUP.md) traces 69% of the average cost reduction to slow changes in height. The cause is still open. Several instrument settings changed along with the globe parameters.

## At a glance

Two questions now guide the next experiments on the existing NASA archive. Each needs a new, bounded study plan.

1. **Where does the height approximation break down?** We tried predicting the effect of each adjustment from its sensitivity at the original settings. Even their sum missed the actual change on every date. Follow the path between the two saved solutions in small steps. First show on known paths that the steps reproduce the exact height change. Then test whether the result depends on the order in which settings change.
2. **Can the alternative search handle a complete simulated flight?** It passed eight of eight [nonlinear height comparisons](flight-diagnostics/NONLINEAR.md), including settings near the limits. The original search passed four. The next challenge is a three-dimensional motion record with the same timing, calibration and correlated errors as the airborne analysis. Require both starts to recover the known path and reject ambiguous cases before considering a new observed comparison.

## What the saved NASA recordings leave open

The original fits ask which model describes a particular recording better. Measuring one size or an unknown angular field across flights is harder. The [joint checks](flight-diagnostics/CONTROLS.md) missed their precision targets. Enforcing calibration limits improved typical position accuracy only slightly on generated paths. The unresolved stretches remain unresolved.

[Flight diagnostics](flight-diagnostics/README.md) · [Technical decisions](ANALYSIS_ROADMAP.md) · [Limitations](LIMITATIONS.md)

## Before confirmation on the reserved ESA flights

Seven flight groups remain unscored. An independent test requires aircraft error bounds that the available records cannot establish. The two questions above can proceed without those records. [Why the bounds matter](LIMITATIONS.md#what-would-independent-confirmation-require)

## Finished since the review

[Earlier findings](REVIEW_FINDINGS.md) · [All studies by question](STUDIES.md)
