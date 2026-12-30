# Checking the gyro and acceleration experiment

[Findings and interpretation](ROTATION_PREDICTION.md) · [Previous force readout](ROTATION_EVIDENCE.md)

| Phase | Results sealed | Passed | Failed checks | Technical errors |
|---|---:|---:|---:|---:|
| C06 · Original gyro replay | 27/27 | 27 | 0 | 0 |
| C07 · Generated training | 146/146 | 101 | 45 | 0 |
| C08 · Generated later predictions | 72/72 | 36 | 36 | 0 |
| C09 · Nonrotating position calculation | 20/20 | 20 | 0 | 0 |

These counts have different meanings and cannot be combined into a pass rate. All phases used the shared study runner. C07 and C08 closed without qualification. No observed rate fit, field subtraction from observed gyros or reserved flight was used.

## What to check

- [C06 replay table](rotation-gyro-replay.csv) has one line per original representative on each clock. Count packets once, using nominal rows. The force columns are mean extra support for the hypothetical +12°/hour rate. The −12°/hour values have opposite signs. The matrix discrepancy is dimensionless. The orientation separation from zero is in degrees. To verify the underlying inputs, see the [original selection and extraction](rotation-force-plan.md).
- [C07 and C08 pairs](rotation-predictions.csv) give all 72 cases. The gyro and force components use degrees/hour. The last four columns give three-dimensional root mean square prediction errors on the same eight later passes, in mm/s². An expected match can be a matching zero. A passed mismatch must first recover both generating vectors. The [training source](../../analysis/lll/rotation_pair.py) and [two-phase adapter](../../analysis/lll/flight_rotation_link.py) separate what is known to each estimator from what is used for scoring.
- The 146 training tasks include two successful rejections of deficient designs. In the ordinary cases 63/72 gyro estimates and 36/72 force estimates met their component limits. The shared-error demonstration deliberately fails both estimates in all nine cases. In the stress group all 27 force estimates fail. Retaining the same cases in C08 tests what those errors would do to later predictions.
- C09 estimates an unrestricted response matrix from six positive and negative velocities. Check the sign, diagonal and off-diagonal entries, then the prediction on the four oblique velocities. For zero rotation the scalar multiplier is undefined. The ten clean controls and ten intentionally altered controls test opposite expected outcomes.
- The [combined summary](rotation-prediction-summary.json) reports absolute errors and counts. The [report script](../../analysis/lll/rotation_prediction_report.py) verifies the inventories, the links between phases and the binding of the later prediction rule before training. It generates the tables and figure without evaluating a new fit.

## Frozen evidence

| Phase | Inputs and outputs | Evidence | Software |
|---|---|---|---|
| C06 | [Plan](rotation-gyro-plan.md) · [Results](rotation-gyro-results.json) | [Bundle](rotation-gyro-evidence.zip) · [Receipt](rotation-gyro-evidence.json) | [Qualification](rotation-gyro-qualification.json) · [Tests](rotation-gyro-tests.xml) |
| C07 | [Plan](rotation-link-plan.md) · [Results](rotation-link-results.json) | [Bundle](rotation-link-evidence.zip) · [Receipt](rotation-link-evidence.json) | [Qualification](rotation-link-qualification.json) · [Tests](rotation-link-tests.xml) |
| C08 | [Plan](rotation-check-plan.md) · [Results](rotation-check-results.json) | [Bundle](rotation-check-evidence.zip) · [Receipt](rotation-check-evidence.json) | [Qualification](rotation-check-qualification.json) · [Tests](rotation-check-tests.xml) |
| C09 | [Plan](rotation-frame-plan.md) · [Results](rotation-frame-results.json) | [Bundle](rotation-frame-evidence.zip) · [Receipt](rotation-frame-evidence.json) | [Qualification](rotation-frame-qualification.json) · [Tests](rotation-frame-tests.xml) |

[Gyro replay code](../../analysis/lll/flight_rotation_gyro.py) · [Position experiment](../../analysis/lll/flight_rotation_frame.py) · [Interruption policy binding](rotation-recovery-request.json) · [Recovery checks](rotation-recovery-tests.xml)

Each bundle includes frozen source, test evidence, runtime identity, input records, task receipts, charge journals and completion hashes. The retained NASA originals remain separate. To verify all four bundles and reproduce the derived summaries and plot from saved results, use the [development environment](../DEVELOPMENT.md) at the repository root with a free numerical thread. The command assumes no other numerical jobs. Matplotlib 3.11.2 and matching fonts are required for byte-identical plot rendering.

```sh
env PYTHONPATH=analysis MPLCONFIGDIR=/tmp/lll-rotation-mpl ~/venv/bin/python -B analysis/tests/run_numerical.py --workers 1 --threads 1 --reserved-threads 0 -- /home/sweisman/venv/bin/python -B -m lll.rotation_prediction_report
```

The sealed manifests record each phase's actual environment. Reuse saved results when verifying. Do not restart closed studies. The [reproduction guide](../REPRODUCIBILITY.md) covers the distinction between checking a result and reproducing a calculation.
