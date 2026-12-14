# A search can follow GPS drift almost exactly

A steady GPS offset moved the reconstructed flight up or down by almost the entire offset. When the GPS height drifted, the fitted height drifted along with it. Independent errors that changed every second had a smaller effect in these examples.

The search recovered the known path in **all four comparisons with exact positions**. It recovered it in **none of the 20 comparisons with GPS errors**. Fifteen of those 20 still passed the repeat checks. Two starts can agree closely on a path that is wrong.

## How we separated the errors

The [previous simulation](SPATIAL.md) combined several errors in one GPS track. We generated two new four-minute flights, one with gentler motion and one with stronger turns. On each flight we added four kinds of error separately, then added the same four sequences together. Both starts and both ways of treating gyro processing saw identical GPS errors for a given flight and test.

The orange line shows the error we put into GPS height. The dashed line shows how far the reconstructed flight moved from its true height. The two lines nearly coincide for a constant offset and a steady drift.

![On both generated flights, the search follows nearly the entire offset and drift. It smooths out some of the errors that change every second or persist over a minute.](../img/gps-error-components.svg)

Each row has its own vertical scale. Both panels in a row share that scale. The graph shows the first start with no angular rate removed from the gyros. The stronger-turns example with errors lasting about a minute failed its stopping check. Its path is shown for diagnosis.

## How large were the errors?

Each row covers two flights under two processing assumptions. One assumes no standard rate was removed from the gyro signal. The other lets the search estimate a removed fraction. A comparison pairs the two starts on the same target. Both starts must pass their stopping and cost checks and agree in cost and position to count as repeatable. Both must also recover the true path within 1 cm root mean square on **each** axis to pass the whole test.

| GPS error added | Repeatable pairs | Fitted height error | After removing the mean error |
| --- | ---: | ---: | ---: |
| None | 4/4 | Under 0.01 mm | Under 0.01 mm |
| Independent each second | 3/4 | 0.11–0.29 m | 0.10–0.29 m |
| Constant offset | 4/4 | 1.68–2.16 m | Under 0.01 mm |
| Steady drift | 4/4 | 1.88–2.34 m | 0.94–1.17 m |
| Errors correlated over 60 seconds | 0/4 | 0.43–3.39 m | 0.40–1.02 m |
| All four together | 4/4 | 1.08–7.46 m | 0.70–1.07 m |

Each range covers the four comparisons, taking the larger root mean square height error of the two starts in each. The ranges retain failed searches for diagnosis. Removing the mean shows how much the error changed during a flight. The acceptance test always uses the full error.

The separate effects came close to adding up. After accounting for the clean baseline, adding the four separate height changes missed the combined result by **4.65 to 6.05 cm** root mean square across the eight combinations of flight, processing and start. That discrepancy alone exceeds the 1 cm target. These differences include paths from searches that failed to stop reliably.

We used one draw per flight. Motion and the random errors both differed between flights. The difference between the columns in the graph cannot establish an effect of turning. The assumed GPS errors cannot tell us the actual error sizes on the NASA flights.

## Why two earlier searches failed

At the four saved noisy solutions from the [previous flight](SPATIAL.md), we asked what would happen if the search took its last proposed correction. We kept the old settings and decisions intact.

The cost is a sum of squared, weighted differences between reconstructed and supplied positions. Two sets of differences can have almost the same sum of squares even when individual differences move. The stopping check therefore also limits how much the full sequence can change. Its limit is **one part per million** of the size of the weighted differences, with a floor of one on the denominator.

| Processing of the earlier gyro signal | Start | Predicted change in the sequence, parts per million | Actual change, parts per million | Original stop reproduced |
| --- | ---: | ---: | ---: | --- |
| No removal | 1 | 0.771 | 0.774 | Pass |
| No removal | 2 | 0.956 | 0.957 | Pass |
| Estimate removal | 1 | 6.667 | 6.667 | Fail |
| Estimate removal | 2 | 3.655 | 3.656 | Fail |

All four changes in total cost were within the allowed one part in 100 million. The two failed searches predicted tiny decreases, but taking the proposed step increased cost slightly. Both missed the stability limit on the sequence itself. We tested those steps separately without accepting them.

The same six limits blocked movement in the direction of a lower local cost at all four saved solutions. They concerned the vertical accelerometer and gyro offsets, two gyro scale factors, one component of the sensor-to-antenna distance and the gravity adjustment. Their presence alone cannot distinguish a pass from a failure.

## What the new searches establish

Of the 48 new searches, 41 passed individually. All seven failures missed the same stability limit. Six were on tracks with the 60-second component alone and one on a track with independent errors alone. Each predicted a small reduction in cost, yet the full proposed correction increased it slightly. None of these seven failed the gradient check. No technical errors occurred.

The [deliberately ambiguous example](FOLLOWUP.md#can-we-make-the-search-more-reliable) still failed the position check despite equal costs. Only **4 of 24 pairs** passed every requirement. The plan required all 24 before expanding the comparison. The aircraft solver, original fit decisions and absolute accuracy requirement remain unchanged.

## Check the numbers

[Plan](errors-plan.md) · [24 pairs in CSV](errors-pairs.csv) · [Summary and four earlier endpoints](errors-summary.json) · [Full records](errors-results.json) · [Qualification](errors-qualification.json) · [Tests](errors-tests.xml) · [Evidence bundle](errors-evidence.zip) · [Receipt](errors-evidence.json)

The [study](../../analysis/lll/flight_errors.py) used 990 native evaluations across four fixed checks and 48 new searches. The [summary](../../analysis/lll/flight_errors_report.py) checks the shared draws, individual searches and pairs. The [table and graph](../../analysis/lll/flight_error_chart.py) use the same saved paths. These commands verify the evidence without fitting any path.

```sh
env PYTHONPATH=analysis ~/venv/bin/python -B -m lll.flight_evidence --study errors
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py --workers 1 --threads 1 --reserved-threads 0 -- ~/venv/bin/python -B -m lll.flight_errors_report
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py --workers 1 --threads 1 --reserved-threads 0 -- ~/venv/bin/python -B -m lll.flight_error_chart
```

[Flight diagnostics](README.md) · [What limits the findings?](../LIMITATIONS.md) · [Research decisions](../ANALYSIS_ROADMAP.md)
