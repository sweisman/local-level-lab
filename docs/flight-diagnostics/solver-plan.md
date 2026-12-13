# N08 and N09 · Calibration bounds and search strategy on generated paths

Use all 72 sealed designs in the [height study](height-plan.md). They cover the same nine dates, four models and two processing assumptions as the original local controls, with a fresh seeded correlated noise draw per date. The difference between generated and reconstructed paths is known exactly within this local approximation. No observed path is fitted or ranked.

## Matched comparisons

For each case compute one free least-squares projection using the earlier normalized singular-value cutoff. Also run the published staged trust-region search and the existing bounded Gauss–Newton search with a fresh stability check. Enforce every setting in the original normalized box, including the removal column in the corresponding case. Each method starts at zero and at alternating +0.01 and −0.01. The generating settings enter the definition of the synthetic path, never either start. Use the reduced objective and separate physical error factors.

For every bounded endpoint require its original solver stopping checks, a fresh cost replay to one part per million, projected stationarity at most 10⁻⁴, and feasible settings. A pair must also agree in cost to one part per million of the maximum of one and the two costs, and agree on the predicted path within one centimetre RMS per axis. Preserve failed stops and charge every attempt. Count active bounds at absolute normalized setting ≥0.999. Compare the two starts separately to known truth at one centimetre per axis. Count the number of pairs with both starts within that limit and report the median worst-axis error of the less accurate start. Keep all finite endpoints in the descriptive table, then report qualified pairs separately. Use both methods on the same inputs and compare their solutions where both pass.

## Equal-cost control

Add a deliberately ambiguous synthetic path. Its weighted measurements are the square of a horizontal setting and one vertical setting. Either sign of the horizontal setting yields the same measurement at ±0.5 and the same minimum cost of one. Physical paths 0.10 m apart correspond to the two signs. Start on opposite sides at ±0.8. Both algorithms must reject this pair on position even when their costs agree. An apparent repeat pass fails software qualification.

Only consider the alternative for further nonlinear software testing if it rejects the ambiguous pair, qualifies all 72 linear pairs, costs no more than the published search within the cost tolerance on comparable pairs, and reduces the median number of evaluations. This gives no permission to refit aircraft observations. No claim of centimetre accuracy without every control recovering its true path.

## Work limits

360 generated linear tasks plus four ambiguity tasks. One sealed task per search. Each reserves a single block before execution, one projection or a maximum of 200 objective evaluations plus one fresh endpoint check. Two single-thread workers, 240 seconds. No native calls. Technical recovery only under the common two-task programme cap. A separate 60-second summary uses saved numbers and no new searches.
