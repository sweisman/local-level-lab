# The height change depends on which settings move together

Changing the three globe settings on their own **increased** the slow height error on all 27 dates. Changing them after the other 26 adjustments **reduced** it on all 27. Both starting points gave the same reversal on every date.

This explains why assigning a percentage of the improvement to globe size would be misleading. The settings compensate for one another. The [earlier 69% figure](FOLLOWUP.md) tells us where the improvement appeared in the recorded path. It cannot tell us what caused it.

## Two ways to reach the same answer

We started at each flight’s saved standard solution. We then moved to each of its two saved solutions with size, turning and rotation free. We used all 27 dates, including those with no reportable size. No new search took place.

| Change the settings in this order | After the first change | After the second change |
| --- | --- | --- |
| Globe settings, then instrument and starting settings | Slow height error rose on 54 of 54 paths | It fell on 54 of 54 |
| Instrument and starting settings, then globe settings | Slow height error rose on 54 of 54 paths | It fell on 54 of 54 |

The final settings and total change are identical in both orders for each path. The intermediate combinations can be very poor fits. Whichever group changes second gets credit for repairing the mismatch. This comparison tells us about the calculation. It cannot identify a physical change in the instruments.

## Why the original approximation failed

Imagine moving all the settings together, one eighth of the way at a time. At the first step, the original straight-line estimate already missed the change in slow height by more than 10% on **53 of 54 paths**. The last path crossed that threshold at the second step.

Even with all the settings moving together, intermediate steps fit poorly. Halfway along, the median total cost was **48.4 times** the starting cost. At the end it was **0.93 times** the starting cost. The steps are an experiment with the settings, separate from the route taken by the search software.

![Median weighted cost relative to the standard solution. Cost rises from 1 at the start to 48.4 at the midpoint before falling to 0.93 at the saved endpoint.](../img/height-steps.svg)

We recalculated the sensitivity at each step and combined the results using Simpson’s rule. The slow component includes the mean and variations lasting at least a minute. We measured the error in its time pattern relative to the size of the actual change.

| Estimate | Largest relative error in the slow height change | Paths meeting both error limits and improving |
| --- | ---: | ---: |
| Sensitivity at the start only | 57,970% | 0/54 |
| Two steps | 0.104% | 47/54 |
| Four steps | 0.057% | 47/54 |
| Eight steps | 0.0098% or less | 47/54 |

The eight-step calculation also reproduced the signed change in slow height cost to within 0.0035% on every path. Seven paths had no positive reduction. That leaves **23 of 27 dates** with a reduction from both starts. The [plan](steps-plan.md) required 24. The earlier count of 24 used the average of the two starts. One date improved on average but failed the stricter rule.

All 27 replay tasks passed their technical checks. The scientific criterion was missed. These results leave the reported size estimates and the original flight comparisons unchanged.

## Check the calculation

[All 54 paths](steps-results.json) · [Summary](steps-summary.json) · [Software qualification](steps-qualification.json) · [Tests](steps-tests.xml) · [Evidence bundle](steps-evidence.zip) · [Receipt](steps-evidence.json)

The [replay](../../analysis/lll/flight_steps.py) checked the original costs, weighted height series and starting derivatives. From the repository root, check the stored evidence and [recount the results](../../analysis/lll/flight_steps_report.py) without access to the recordings.

```sh
env PYTHONPATH=analysis ~/venv/bin/python -B -m lll.flight_evidence --study steps
env PYTHONPATH=analysis ~/venv/bin/python -B -m lll.flight_steps_report
```

[Flight diagnostics](README.md) · [Limitations](../LIMITATIONS.md) · [Next questions](../NEXT_STEPS.md)
