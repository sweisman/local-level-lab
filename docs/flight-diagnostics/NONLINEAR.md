# Both searches worked near the middle of the allowed range. Only one passed near its edge.

In a generated height problem the alternative search passed all eight pairs of starts. The original search passed four. The difference appeared when several calibration settings were close to their allowed limits.

## What changed from the first test?

The [first comparison](FOLLOWUP.md#can-we-make-the-search-more-reliable) used straight-line approximations to the paths. This time we generated a 400-second height record from a changing angle and acceleration. A tilt changes how much of the measured force points vertically. It also changes the height of an antenna displaced from the sensor. The search had to recompute both effects as its settings changed.

We chose the answer before generating each record. We varied the amount of pitching motion, the calibration and the presence of simulated GPS noise. Both methods could adjust the same eight settings. We supplied two starting points for each of eight combinations. Each pair had to agree in cost and path, pass both stopping checks and return the true path within 1 cm root mean square.

| Known calibration | Noise | Original search | Alternative search |
| --- | --- | ---: | ---: |
| Interior | None | 2/2 | 2/2 |
| Interior | 3 cm | 2/2 | 2/2 |
| Near the limits | None | 0/2 | 2/2 |
| Near the limits | 3 cm | 0/2 | 2/2 |

The original method starts with a limited set of adjustments and then uses a trust-region search with all settings free within bounds. The alternative solves a bounded linear approximation at each step, checks the result on the nonlinear path and tests whether another correction could change it materially.

The alternative used a median of **8 evaluations**, compared with **195** for the original method. These counts include the final check. One evaluation does not necessarily take the same amount of time in both methods.

## What the check establishes

The original search met its stopping rule in 9 of 16 attempts. One of those nine missed the cost requirement. The alternative met all search requirements in 16 of 16 attempts. Across the two methods the runner preserved 24 passes and eight numerical failures, with zero technical errors. Its overall record remains nonpassing. The alternative met the separate comparison rule set before the experiment.

A one-dimensional calculation with independent errors is substantially simpler than the aircraft problem. It omits horizontal motion and many ways in which instrument settings can compensate for each other. The result does not establish that changing searches would resolve the later NASA stretches. All original flight results stand.

[Plan](nonlinear-plan.md) · [All 32 searches](nonlinear-results.json) · [Pair checks](nonlinear-pairs.json) · [Software qualification](nonlinear-qualification.json) · [Tests](nonlinear-tests.xml) · [Evidence bundle](nonlinear-evidence.zip) · [Receipt](nonlinear-evidence.json)

From the repository root, verify the package and [recheck the pairs](../../analysis/lll/flight_nonlinear_report.py) without fitting.

```sh
env PYTHONPATH=analysis ~/venv/bin/python -B -m lll.flight_evidence --nonlinear
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py --workers 1 --threads 1 --reserved-threads 0 -- ~/venv/bin/python -B -m lll.flight_nonlinear_report
```
