# How much does more searching help the standard globe?

Compare the standard globe with its earlier fit on three real GPS tracks, using the same recorded inertial measurement unit (IMU) increments, weighting, gyro allowance of 3°/hour and 26 adjustable settings. The dates are the three whose geometry was fixed to standard values when making the earlier control tracks. Both free-geometry starting points already have saved results for each date.

| Flight date | Earlier fixed-globe cost | Advantage of the two free fits, rounded |
| --- | ---: | ---: |
| 20 October 2009 | 3.39281 | 13.1% and 12.9% |
| 29 March 2010 | 0.22161 | 3.0% and 3.3% |
| 8 October 2011 | 0.44381 | 2.0% and 2.0% |

Count the original fixed fit as round one. Independently reproduce its cost to relative tolerance 10⁻⁶ before each date's first continuation. Start from that exact saved endpoint. Use the published solver, up to 200 evaluations and one final diagnostic per new round. Stop at convergence, an exactly unchanged normalized endpoint, a numerical failure or round 15. The March fit met its stopping check in round one. Give it exactly one continuation as a check of that stop and label it separately. Preserve the signed results, including an increase in cost, and all failures.

For each date and each archived free fit, report the old and new fixed costs minus the saved free cost. Divide the change in fixed cost by the original gap to report the fraction closed. Leave this fraction undefined for an exactly zero original gap. A small remaining gap would show that the time spent searching mattered on that track. A remaining gap leaves its cause open. The free model varied turning and rotation alongside size. Three preselected dates cannot establish a population effect.

Use up to two one-thread workers. Seal every new round as its own task, with a hash binding the next start to that task. Across the three dates at most 29 new rounds and three independent replays can use 5,832 native evaluations. Each round stage has a one-day wall limit. Recover only technical interruptions under the qualified two-attempt rule with at most eight interruptions per stage. Read sealed results again when resuming. A completed numerical failure ends that date's search. The same command resumes or packages the completed campaign without repeating fits.

```sh
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py --workers 2 --threads 1 -- ~/venv/bin/python -m lll.ilvis0_standard_continuation run
```

[Earlier fixed and free searches](../ilvis0-measured-size/RESULT.md) · [Saved-search diagnosis](../ilvis0-measured-size-diagnosis/RESULT.md)
