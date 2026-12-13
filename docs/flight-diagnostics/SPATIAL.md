# Two searches agreed closely and missed the true height by five metres

The alternative search recovered a simulated three-dimensional flight when the GPS positions were exact. With realistic kinds of GPS error added, two searches agreed to within **0.003 mm** on every axis in the case with no gyro correction. Their height error against the known path was **5.27 m**.

This example shows why the project checks repeatability and accuracy separately. It uses one simulated flight and one illustrative draw of GPS errors. It gives no estimate of the error on a NASA flight.

## What we tested

We generated four minutes of changing motion on three axes. The inertial measurement unit (IMU) supplied 200 simulated readings per second. We used one simulated GPS position per second. The calculation used the same calibration limits, timing adjustment, antenna displacement and full motion equations as the airborne search.

Both versions had the same true path. One supplied exact positions. The other added independent errors, errors persisting over about a minute, a shared offset and a changing drift. The assumed error sizes come from a [sensitivity calculation](spatial-plan.md), without a claim that the actual receivers behaved that way.

We ran the alternative search from two initial settings per case. In one case we assumed no standard angular rate had been removed from the gyro signals. In the other we let the search estimate a possible removed fraction. The generator had removed none. Each search initialized itself from the supplied positions and motion record.

## Which checks passed?

| GPS positions | Gyro processing | Individual searches passing | Starts agree in path and cost | Both within 1 cm of truth on every axis |
| --- | --- | ---: | --- | --- |
| Exact | No removal | 2/2 | Yes | Yes |
| Exact | Allow removal | 2/2 | Yes | Yes |
| With errors | No removal | 2/2 | Yes | No |
| With errors | Allow removal | 0/2 | Yes | No |

The last pair found nearly identical paths and costs. Both searches stopped because they could find no feasible step that reduced the cost. They failed the separate stability check required for a verified stop. Both failures are retained. There were no technical errors.

Every noisy search reduced the weighted cost from **712.89** at the known settings to about **694.56**. Moving away from the true path made the prediction closer to the noisy observations.

## Where did the error go?

For the noisy pair that passed the search checks, the root mean square errors were **0.56 m north, 0.71 m east and 5.27 m in height**. The reconstructed path was 5.03 m too low on average. Removing that average for diagnosis still left a height error of 1.57 m. A constant offset alone cannot explain the whole difference.

![The first search with no gyro correction produced height errors from about minus 6.5 m to minus 0.9 m. The height error changes across the four minutes.](../img/spatial-height.svg)

The search passed the [simpler height test](NONLINEAR.md). Here just **two of four pairs** passed all requirements. The plan required four. The deliberately ambiguous example from the [earlier controls](FOLLOWUP.md#can-we-make-the-search-more-reliable) was also rejected again. Its two solutions have equal cost and differ by 10 cm in position.

The alternative remains a software experiment. This result gives no reason to change the search used for aircraft comparisons, reopen unresolved cases or score the reserved flights.

## Check the result

[Plan](spatial-plan.md) · [Eight searches](spatial-results.json) · [Paired errors](spatial-pairs.json) · [Software qualification](spatial-qualification.json) · [Tests](spatial-tests.xml) · [Evidence bundle](spatial-evidence.zip) · [Receipt](spatial-evidence.json)

The [generator and search](../../analysis/lll/flight_spatial.py) used 185 native evaluations including checks. The [pair calculation](../../analysis/lll/flight_spatial_report.py) compares the saved error on each axis, separately for the two starts. Run these commands from the repository root to verify the results without running a search.

```sh
env PYTHONPATH=analysis ~/venv/bin/python -B -m lll.flight_evidence --study spatial
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py --workers 1 --threads 1 --reserved-threads 0 -- ~/venv/bin/python -B -m lll.flight_spatial_report
```

[Flight diagnostics](README.md) · [What the results can tell us](../LIMITATIONS.md) · [Next questions](../NEXT_STEPS.md)
