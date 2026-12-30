# Checking the aircraft rotation studies

[Findings and graphs](ROTATION.md) · [Navigation evidence](ROTATION_SOURCES.md) · [Guidance and force controls](rotation-plan.md) · [Readout plan](rotation-force-plan.md)

## What completed?

| Phase | Sealed outcomes | Passed | Did not pass | Technical errors |
|---|---:|---:|---:|---:|
| Generated controls and inventory | 50/50 | 24 | 26 | 0 |
| Descriptive instrument readout | 53/53 | 53 | 0 | 0 |

The first phase includes one inventory, one block of 1,440 simulations and 48 generated sensor cases. Both blocks passed. Twenty-two generated cases passed all three checks together. The other 26 remain failed outcomes. In the second phase a pass means the original source and both clock views produced complete summaries. No phase started an observed fit.

| Generated test | Clean, correct / 24 | Perturbed, correct / 24 | Unexpected ties, total | Wrong answers, total |
|---|---:|---:|---:|---:|
| Horizontal term | 16 | 6 | 14 | 12 |
| Vertical term | 24 | 24 | 0 | 0 |
| Both terms varied together | 16 | 16 | 8 | 8 |

Each partial check holds the other component at its generating value. The vertical test counts 24 expected ties on north–south legs as correct. The other tests require a unique answer. The two position-error draws are shared across several generated cases, so these counts are not estimates of probabilities. The control study closed without qualification.

## Reading the observations

[All stretches in eastward speed order](rotation-stretches.csv) · [Numerical summary](rotation-summary.json) · [Full window data](rotation-force-results.json)

- Each CSV row refers to one original selection. Use the 27 rows marked `representative` for the published medians. These cover 214 of 401 complete windows across the 53 stretches. The 5,095,407 extracted packets include time guards and unused tails. A minute is a diagnostic section, not a new flight.
- Speed and east velocity are in m/s. Latitude is in degrees. Direction follows the [coverage rule](rotation-plan.md). The predicted signed extra support is positive to the right and up. These components depend on the conventional rotation rate. Neither is an observed direction.
- Force columns are in m/s². The nominal measured value uses velocity increments divided by 0.005 s. The header alternative uses the recorded intervals. The largest absolute clock difference in any window was 0.664 mm/s². The original increments and conversion hypotheses are preserved. See the [instrument guide](../ILVIS0.md).
- The conventional and zero columns show the predicted magnitudes with and without the Coriolis term, keeping apparent gravity and the path fixed. The lateral signal is the mean absolute change in predicted magnitude when adding just the horizontal term with the vertical term retained. The tilt column compares force directions with and without the horizontal term at zero vertical rotation contribution. It measures an angle between vectors, not an aircraft bank reading.
- Within each stretch we average complete windows equally. For the recorded discrepancy, take the absolute difference between the two stretch means. For signed support, take the absolute value of the stretch mean. Then take the median across representatives. The measured mean of packet magnitudes and the magnitude of a smoothed acceleration prediction need not agree even with perfect sensors if force direction changes.
- In the full data each candidate array runs from reversed to zero to conventional. Guidance histories in the [control results](rotation-results.json) are sampled every ten seconds from zero through 300 s. Each row gives cross-track error in metres, relative heading, bank command and actual bank in degrees. All maxima and integrated absolute bank command use the finer integration steps.

## Verify without fitting

The bundles contain frozen sources, environment records, inputs, task inventories, charge journals, results and completion seals. The original NASA binary recordings remain separate. The recorded digests and packet checks bind the readout to those files. The public bundle checks can be run without them.

| Phase | Evidence | Tests |
|---|---|---|
| Controls | [Bundle](rotation-evidence.zip) · [Receipt](rotation-evidence.json) | [Source binding](rotation-qualification.json) · [12 tests](rotation-tests.xml) |
| Readout | [Bundle](rotation-force-evidence.zip) · [Receipt](rotation-force-evidence.json) | [Source binding](rotation-force-qualification.json) · [12 tests](rotation-force-tests.xml) |
| Interruption and recovery | [Source binding](rotation-recovery-request.json) | [6 tests](rotation-recovery-tests.xml) |

From the repository root with the [development environment](../DEVELOPMENT.md), verify the two bundles and the generated table, figures and summary. These commands reserve one thread and assume no competing jobs. Rendering used Matplotlib 3.11.2. Fonts and renderer versions can affect exact PNG bytes.

```sh
env PYTHONPATH=analysis ~/venv/bin/python -B analysis/tests/run_numerical.py --workers 1 --threads 1 --reserved-threads 0 -- /home/sweisman/venv/bin/python -B -m lll.flight_evidence --study rotation
env PYTHONPATH=analysis ~/venv/bin/python -B analysis/tests/run_numerical.py --workers 1 --threads 1 --reserved-threads 0 -- /home/sweisman/venv/bin/python -B -m lll.flight_evidence --study rotation-force
env PYTHONPATH=analysis MPLCONFIGDIR=/tmp/lll-rotation-mpl ~/venv/bin/python -B analysis/tests/run_numerical.py --workers 1 --threads 1 --reserved-threads 0 -- /home/sweisman/venv/bin/python -B -m lll.flight_rotation_report
```

[Adapter](../../analysis/lll/flight_rotation.py) · [Steering equations](../../analysis/lll/coriolis_guidance.py) · [Force calculations](../../analysis/lll/coriolis_force.py) · [Report code](../../analysis/lll/flight_rotation_report.py) · [Reproduction rules](../REPRODUCIBILITY.md)
