# All 16 recovered intervals carry some information, but many settings are weak

For each interval, we checked how much the predicted GPS path moves after
changing one fitted setting, allowing the others to imitate its effect.
We kept all 16 intervals, all four geometry and field models, both
assumptions about onboard processing, and every adjustable setting.
All 128 checks completed at the ordinary starting point.

| Processing assumption | Checks | Settings retained | Numerical rank at both cutoffs |
| --- | ---: | ---: | ---: |
| Fixed zero onboard removal | 64 | 26 | 26 |
| Fitted onboard removal | 64 | 27 | 27 |

Every derivative matrix had full numerical rank at both relative cutoffs,
10⁻¹⁰ and 10⁻¹³. Some directions were nevertheless hard to distinguish.
After the other settings had been allowed to compensate, **11 to 18
settings per check** had a remaining displacement smaller than one unit
in the weighted GPS residual vector for a one-unit change in the normalized
setting. At the finer cutoff the weakest direction was gravity in 78
checks, vertical gyro gain in 37 and vertical gyro offset in 13.

The weighting assumes GPS errors and independence properties that have
yet to be calibrated for these recordings. Numerical rank at one point
cannot establish the precision of a measurement or which model will fit
better. The two legs that add flight time, the 14 overlapping recordings
and both GPS motion exceptions remain in the fitting plan. Any observed
comparison still needs its separate executable freeze and qualification.

The study sealed 16 of 16 tasks, used all 128 derivative evaluations and
started zero observed fits. [Fixed selection and fitting plan](PLAN.md) ·
[Per-case table](profiles.csv) · [All parameter sensitivities and receipts](result.json)

After restoring the [evidence archive](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files),
reproduce the table without evaluating a derivative.

```sh
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py --threads 1 -- ~/venv/bin/python -m lll.ilvis0_recovered_information_report
```
