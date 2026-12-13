# N10 · Where does the slow height approximation fail?

Reuse all 27 [height comparisons](height-plan.md), both saved endpoints per date, all epochs and the same weighting. No new fit, selection, search or reserved flights. Validate a directional derivative against the full native derivative and central differences on generated flight data. Require a trace error below 0.1% on a generated path and exact integration to rounding on a cubic example with a fast component.

## Follow the settings

Interpolate all 29 normalized parameters in eight equal steps. At the nine nodes evaluate the exact weighted path and the derivative along the segment. Check both endpoint costs to one part per million, the weighted height series and the initial derivative against the stored full calculation. Preserve the slow band including the mean and periods of at least 60 seconds. Compare the initial straight-line estimate at each step with the actual slow change. Record the first sampled step over 10% relative trace error. A missed step is a sampled discrepancy, not a bound on the location of a transition.

Integrate the derivatives with composite Simpson rules using two, four and eight intervals. At each resolution report both relative trace error and relative error in the signed slow reduction. The primary eight-step reconstruction must meet the earlier 10% limits on both measures with positive actual gain for both starts on at least 24 dates. Report nonpositive cases separately. A pass checks reconstruction along that path only.

## Change the order

Evaluate both mixed settings in the original box. Change all three globe multipliers together before the other 26 adjustments and then reverse the order. Compare signed slow reductions divided by each date’s full standard cost. Record the difference between changing the globe last and first, the number of sign reversals and any discrepancy in the sums. An order reversal on both starts of any date rules out a universal ordering-independent interpretation. Intermediate settings need not be good fits. No causal division of the gain follows.

## Limits and recovery

One task per date with 22 precharged native sweeps (594 total) and one diagnostic block each. Use two workers with one thread each and 2,400 seconds. The frozen shared recovery policy permits a second attempt only for unfinished work, eight technical interruptions at most, separately charged under the same time ceiling. Preserve every sealed success and failure. Use the shared study runner on `data/ilvis0-steps-v1` and verify the completion before reporting.
