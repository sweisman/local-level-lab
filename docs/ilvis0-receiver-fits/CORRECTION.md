# Verify the saved control trajectories before starting the 11-stretch fits

The first control worker wrote each trajectory comparison before returning a completion record that lacked the required scientific decision field. The runner marked that task as failed and included the saved trajectory's SHA-256 in the failure receipt. The [original plan](PLAN.md) blocked the observed fits on those failures. It and its records are preserved.

## Independent readback

Read only the closed control run. Require its verified manifest, complete task inventory, unchanged inputs, software hashes, final completion and 15 task receipts. Require all 15 to show the same completion-record error, each with its single expected trajectory artifact and full declared charge. This totals 42 already charged predictions. Any missing artifact, other failure or different charge ends the readback and holds all observed fits.

Verify each artifact hash, model, interval, first and last round, and all north, east and up RMS values. They must be finite and nonnegative. Independently calculate the endpoint cost ratios and relative cost difference from the frozen endpoints and generating cost. A single-round search must have zero displacement from itself. The original worker wrote the artifact only after checking the noisy track hash and reproducing the generating and endpoint costs. Its scientific comparisons can be read from these sealed bytes. Report the failures and the recovered measurements together. The readback runs zero new predictions and zero searches.

## Observed fits

Proceed only if every readback check passes, both original observed phases were never created, and a new software qualification passes. Exercise the actual completion-record check on a primary and repeat fit to a known trajectory. Test rejection of a changed identity, cost, malformed displacement, incorrect charge, missing artifact and other failure. Retain the previously required tests, including interrupted-worker recovery.

The new primary and repeat phases call the original frozen evaluator. Selection, initialization, stopping, controls, technical recovery, budgets and interpretation follow the [published fitting plan](PLAN.md#primary-and-repeat-fits). The entire sequence allows at most 88 observed primary fits and 88 repeats before technical recovery. Report both the original and the corrected evidence with the final results.
