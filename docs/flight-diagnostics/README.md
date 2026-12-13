# Checking the flight diagnostics

These studies ask why flight paths are hard to reproduce and which quantities different flights could measure together. They use saved NASA data and generated controls. The seven European Space Agency flight groups reserved for confirmation play no part.

- [Which comparisons failed?](SELECTION.md) Follow the 216 repeat pairs through their checks and see whether fitted offsets transfer to another flight.
- [What do the known paths tell us?](CONTROLS.md) Compare the saved size fits with controlled changes in motion and GPS errors. Inspect the limits on joint measurement.

- [How much of the change is both slow and vertical?](FOLLOWUP.md) Examine the height record and compare the accuracy of bounded searches. [Separate follow-up bundle](FOLLOWUP_EVIDENCE.md)
- [Which settings account for that change?](STEPS.md) Follow the settings in eight steps and see why the order matters.
- [Does the advantage survive a nonlinear path?](NONLINEAR.md) Compare search results near the limits of the allowed settings.
- [How close is a repeatable path to the true flight?](SPATIAL.md) Compare exact and noisy GPS positions on the same generated three-dimensional flight.

## Verify the saved results

The [evidence bundle](evidence.zip) contains the original study inventories, software snapshots, staged inputs, charge journals, task results and completion records. The [bundle receipt](evidence.json) lists its digest and the hash of each publication inventory. The archive includes the first technical failure as well as the corrected run.

To check the compressed bytes, every inventoried file and the reported task results, run the following from the repository root with the [development environment](../DEVELOPMENT.md). This reads the bundle in place. It starts no simulations and needs no original flight files.

```sh
env PYTHONPATH=analysis ~/venv/bin/python -B -m lll.flight_evidence
```

To inspect the arithmetic, use the [saved pair inventory](selection-results.json), [corrected termination reasons](stops.json), [date-level outputs](path-controls-results.json) and [combined outputs](joint-results.json). Each published result contains the inputs' hashes and each task's receipt. The [selection code](../../analysis/lll/flight_selection.py), [replay](../../analysis/lll/flight_replay.py), [local projections](../../analysis/lll/flight_local.py) and [group calculations](../../analysis/lll/flight_joint.py) show the transformations. The corrected stop list can be checked separately with `env PYTHONPATH=analysis ~/venv/bin/python -B -m lll.flight_stops`.

## Where the numbers come from

| Stage | Fixed question | Verification |
| --- | --- | --- |
| Selection | [Repeat and offset rules](selection-plan.md) | [Software](selection-qualification.json) · [Tests](selection-tests.xml) |
| Original replay | [Local recovery](replay-plan.md) | [Technical failure](replay-terminal.json) · [Software](replay-qualification.json) · [Tests](replay-tests.xml) |
| Corrected replay | [Frozen correction](path-controls-plan.md) | [Software](path-controls-qualification.json) · [Tests](path-controls-tests.xml) |
| Technical recovery | [Only the two unfinished dates](recovery.md) | [Interruption test](path-controls-tests.xml) · [Policy and stage hashes](evidence.json) |
| Combined analysis | [Summary rules](joint-plan.md) | [Software](joint-qualification.json) · [Tests](joint-tests.xml) |

The [size endpoints](size-endpoints.json) are drawn from the original two-start searches. The [geographic summary](receiver-summary.json) uses GPS positions in the saved primary tracks. Regenerating these inputs from their parents requires the corresponding [historical evidence releases](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files). Reconstructing trajectories requires the retained original instrument files as well. A successful archive check establishes consistency of the stored evidence. It cannot establish aircraft accuracy.

[Reproduction guide](../REPRODUCIBILITY.md) · [Study index](../STUDIES.md)
