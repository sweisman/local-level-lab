# Reproducing the height and solver checks

The [height and search results](FOLLOWUP.md) use three linked calculations. The first replays fixed settings from the [earlier diagnostics](README.md). The second fits generated examples only. The third checks the sealed outputs and combines their counts. Every stage keeps its own limits and receipts.

| Calculation | Evidence | Software qualification |
| --- | --- | --- |
| [Vertical errors at each GPS time](height-plan.md) | [Time histories and reduced matrices](height-results.json) | [Source hashes](height-qualification.json) · [Tests](height-tests.xml) |
| [Calibration bounds and solver comparison](solver-plan.md) | [All generated endpoints](solver-results.json) · [Parent hash](solver-parent.json) | [Source hashes](solver-qualification.json) · [Tests](solver-tests.xml) |
| [Cross-check and summary](followup-plan.md) | [All groups and comparisons](followup-results.json) | [Source hashes](followup-qualification.json) · [Tests](followup-tests.xml) |

## Check the saved evidence

The [follow-up evidence bundle](followup-evidence.zip) includes the frozen sources, inputs, charges, task outputs, summaries and completion records. The [receipt](followup-evidence.json) records its checksum. From a checkout containing the bundle, use the [development environment](../DEVELOPMENT.md) to verify the inventory, compare the task records with the public outputs and check the chart. These commands start no fits.

```sh
env PYTHONPATH=analysis ~/venv/bin/python -B -m lll.flight_evidence --followup
env PYTHONPATH=analysis ~/venv/bin/python -B -m lll.flight_chart
```

The first study stores a weighted height error at each of the original one-second epochs for the standard settings and both free searches. The columns for the individual settings describe the slow part of their predicted effects near the standard settings. To check the total reduction, square the weighted errors and sum them over the original epochs. To isolate slow changes, retain the mean and all frequencies with periods of at least 60 seconds before squaring. Divide the signed difference by the standard cost on all three coordinates, then average starts within date.

## How the generated search stays separate

The [height evaluator](../../analysis/lll/flight_height.py) uses the original motion and receiver error assumptions to calculate how the path responds to small parameter changes. On nine dates it saves a small matrix for each candidate and processing assumption. A standard QR decomposition removes rows that cannot change the length of the error vector. Each generated target uses a new noise draw shared by all candidates on that date.

For a normalized displacement from the generating settings, append −1 and multiply by the stored objective matrix. The squared length is the generated cost. Multiply the displacement alone by each of the three physical matrices. The resulting lengths give the north, east and height errors in metres. The [solver evaluator](../../analysis/lll/flight_solver.py) sees those matrices and the generating settings. It receives no recorded path residual as a target. The [readback](../../analysis/lll/flight_followup.py) checks the saved positions and costs before counting successes.

For an existing local run with all three study directories and their staged inputs intact, the [sequence reader](../../analysis/lll/flight_sequence.py) verifies all three phases without launching a worker.

```sh
env LLL_STATUS_ALLOCATIONS_ONLY=1 PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py --workers 1 --threads 1 --reserved-threads 0 -- ~/venv/bin/python -B -m lll.flight_sequence report
```

The last command assumes no other numerical jobs. Checking the compressed evidence does not require those local directories. Reconstructing the original paths from scratch additionally requires the retained NASA recordings, matching frozen environment and [historical evidence](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files).

[Flight diagnostics](README.md) · [Reproduction guide](../REPRODUCIBILITY.md)
