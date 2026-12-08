# A changing pitch-gyro offset cleared both thresholds on one of three tracks

The planned nonlinear pilot needed two dates on which a changing offset
moved the projected size by at least 0.8% of the standard radius **and**
lowered the projected cost by at least 4.6%. Only the October 2011 track
met both conditions. The 21 proposed searches were never started.

| Control flight | Size shift, decreasing rate | Cost drop | Size shift, increasing rate | Cost drop |
| --- | ---: | ---: | ---: | ---: |
| 20 October 2009 | −1.70% | 3.11% | +2.28% | 0.36% |
| 29 March 2010 | +1.62% | 0.49% | −1.27% | 0.28% |
| 8 October 2011 | +2.35% | 13.94% | −2.07% | 12.28% |

The pitch rate ran between −0.1 and +0.1°/hour in each direction. We
regenerated the three known-answer GPS tracks, checked their hashes, and
projected the change in the predicted path onto all the adjustable
settings. All six projections moved the size far enough. The cost drop
on the first two tracks was too small. These are local approximations at
the generating settings. They do not measure drift on an aircraft or
explain the extra spread of the real recordings.

The corrected screen completed three tasks and nine predictions, with zero
errors or model fits. The first implementation had three technical failures.
[Fixed plan](CORRECTION_PLAN.md) · [First run](TECHNICAL_RESULT.md) · [All six projections and receipts](result.json)

After restoring the [evidence archive](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files),
rebuild the table from the saved outcomes with zero new predictions.

```sh
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py --threads 1 -- ~/venv/bin/python -m lll.ilvis0_size_drift_correction report
```
