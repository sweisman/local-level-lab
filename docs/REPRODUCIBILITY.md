# Reproducing the studies

Choose a starting point according to what you want to check.

- **Inspect a result** in the [study index](STUDIES.md). Follow the result to its selection, plan and downloadable tables.
- **Verify the headline** with `~/venv/bin/python docs/build_current_status.py --check` from the repository root. This checks the published evidence and generated text without fitting a flight.
- **Rebuild a report** from saved results using the [commands below](#inspect-verify-and-restore). Some studies need a separate evidence download.
- **Understand a numerical run** through its [definition, evaluator and report](#how-a-new-study-is-organized). Original measurements and the matching frozen environment are required for a full reconstruction.

The public findings, flight tables, CSV downloads and figures remain ordinary
files. Detailed evidence and historical source snapshots are stored in compressed,
hash-checked packs inside this repository. Identical bytes are stored once,
even when many studies used them.

Packing changes storage, not the measurements or results. Original source bytes,
inputs, failures, resource charges and result hashes remain recoverable. The
original instrument recordings retain their separate acquisition and licensing
requirements; an evidence archive does not grant access to restricted data.
The [storage guide](REPOSITORY_STORAGE.md) explains the size of a full
checkout and how the catalog and evidence packs fit together.

Run publication, migration and compaction commands one at a time. Wait for the
test runner to finish before changing its evidence workspace.

## Inspect, verify and restore

For the [flight diagnostics](flight-diagnostics/README.md), verify the packaged source, charges, failures and results together. The [local verification command](flight-diagnostics/README.md#verify-the-saved-results) reads the compressed evidence directly. The follow-ups each have a separate bundle and commands.

- [Height and solver checks](flight-diagnostics/FOLLOWUP_EVIDENCE.md)
- [Nonlinear height controls](flight-diagnostics/NONLINEAR.md)
- [Order of adjustments](flight-diagnostics/STEPS.md#check-the-calculation)
- [Three-dimensional flight](flight-diagnostics/SPATIAL.md#check-the-result)
- [Separate GPS errors and stopping checks](flight-diagnostics/ERRORS.md#check-the-numbers)

Start with the [study index](STUDIES.md). Most result pages include a short
command to reproduce their headline result from saved outputs. For one
archived study, use its evidence path in the scoped verification command
below. Use a full archive audit when you need to check every pack.

For the December NASA follow-ups, use a clean checkout of the release tag.
The release includes checksums for the archive and all 2,681 files inside.
Follow its download, verification and extraction instructions, then run
the command below from the checkout. It rebuilds the three result pages
from the saved globe continuations, the 11-interval audit and the paired
fits on the 16 recovered intervals. It starts zero fits.
[Verified evidence release](https://github.com/sweisman/local-level-lab/releases/tag/evidence-recovered-flight-checks-20261209)

```sh
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py --threads 1 -- ~/venv/bin/python -m lll.ilvis0_recovered_sequence report
```

The [11-stretch NASA evidence release](https://github.com/sweisman/local-level-lab/releases/tag/evidence-receiver-fits-20261210) contains the 15 control receipts and both observed phases. On its tagged checkout, verify and unpack the release as described in its notes, then replay the reports without fitting:

```sh
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py --threads 1 -- ~/venv/bin/python -m lll.ilvis0_receiver_fit_continuation report
```

The [ESA direction table checker](prediction-observed-development/ESA_DIRECTION_ANGLE_PAIRS_RESULT.md#recompute-the-public-tables)
reproduces the direction, antenna-offset and calibration-transfer tables
from three small saved reports. It uses standard Python and requires no original
recordings, archive catalog or numerical fits.

The [24 October recorder result](ilvis0-radius-recorder/RESULT.md#evidence-and-reproduction) includes the minute averages, clock comparisons and task receipt in the repository. Its readback command lists the eight trend choices, including the two identical readings where the earlier data selected zero shift.

The [aircraft pitch sensitivity result](ilvis0-aircraft-pitch/RESULT.md#evidence-and-reproduction) includes all 240 sets of scores and the six date receipts. Its readback command counts the correctly identified unchanged, rising and falling recordings from the saved classifications.

The [ESA forecast index checker](analysis-provenance/ESA_GROUP_EVIDENCE.md)
rebuilds the exact receiver-row table and checks which positions were reused
for fitting or scoring. It uses the saved report files and the group ledger.

The [ground reference checker](prediction-observed-development/ESA_GROUND_REFERENCE_EVIDENCE.md#reproduce-the-evidence-checks)
verifies fourteen studies on one development flight. It uses saved signed
ranges to check the Nuuk and Qaqortoq comparisons, reference-position
tolerances and geometric error bound.

The [ESA saved-table check](prediction-observed-development/ESA_RINEX_CODE_COMPARISON_RESULT.md#reproduce-the-comparison)
recomputes receiver-difference summaries and verifies forecast rankings from
the saved results. A separate replay from positions requires the sealed parent
studies and source products described there.

The public NASA status can be checked from the published ledgers:

```sh
~/venv/bin/python docs/build_current_status.py --check
```

This verifies the result and repeat ledgers and checks the hash of the final
publication builder before loading it. Historical source hashes may refer
to archived bytes. The older findings receipt does not bind every executed
decision dependency and does not establish an external pre-run timestamp.
An [isolated NASA refit](ilvis0-matched-trial-observed-runtime/refit-evidence/README.md)
reproduced the fitted parameters and native builds byte for byte on the
original host under a pinned toolchain. The run hit its wall limit before
forecasting. A [one-call replay](ilvis0-matched-trial-observed-runtime/forecast-evidence/README.md)
then reproduced the forecast exactly from the saved fit. The
[refit instructions](ilvis0-matched-trial-observed-runtime/PORTABLE_REFIT.md)
show how to repeat the check from the evidence package. A second-machine
check remains open.

The completed prediction-calibration phase also has an independent archive at
`repro/prediction-phase-20261026`. It uses the same verified archive format and
preserves its original paths. The main catalog now registers its exact aliases
and points to the existing nested ZIP files. Readers can verify those records
without expanding the archive, and the normal test runner restores any files
needed by older tests. No separate CI restoration step is required.

For an explicitly supplied bundle, `lll.studies.bundles.register(root, prefix)`
validates the bundle and registers its aliases without copying ZIP payloads.
Conflicting aliases or changed expanded bytes are rejected. Register bundles
only when no test runner owns the evidence workspace.

Use the existing Python environment from the repository root:

```sh
env PYTHONPATH=analysis ~/venv/bin/python -m lll.studies check docs/STUDY
env PYTHONPATH=analysis ~/venv/bin/python -m lll.studies inspect docs/STUDY
env PYTHONPATH=analysis ~/venv/bin/python -m lll.studies restore docs/STUDY --destination data/reproduction
```

Replace `docs/STUDY` with the study directory shown in the [study index](STUDIES.md).
Restoration recreates the original relative paths and verifies their contents.
It refuses to overwrite a different file or follow a symlink outside the declared
destination. It performs no fitting or numerical simulation.

Historical commands may expect an expanded directory layout. Restore their
declared dependencies before running saved-result checks or report builders.
Run them using their frozen source and recorded numerical environment. A changed
Python, compiler, numerical library or algorithm is a new reproduction setting,
not an unchanged continuation.

The shared test command first runs peak-memory controls with one numerical
thread, before loading the archive catalog or restoring fixtures. It then
restores the verified fixtures, runs the remaining tests and compacts only those
temporary copies. Each phase retains its own XML report. The order matters:
Linux can carry a parent's earlier peak-memory reading into a child test
process, even when the parent's current memory use has fallen.

Install the [development requirements](DEVELOPMENT.md) first. The suite also
uses the separately pinned website renderer to check links into archived evidence.

```sh
env PYTHONPATH=analysis ~/venv/bin/python -m lll.studies test
```

The GitHub job tests a public checkout. It lists historical replay tests
whose exact local artifacts are unavailable there. Those tests run on a
checkout with their evidence, and any available evidence still has to pass
the original checks. A public CI pass covers software and available public
evidence. It cannot substitute for a complete local replay.

Before the long suite, the GitHub job checks that no page listed in a study
folder's evidence receipt has been edited. That check needs no archive files
and fails within minutes. The job also sets `LLL_TEST_KEEP_RESTORED_FIXTURES=1`. With that setting the
runner still compares every restored file with its recorded SHA-256 after the
tests, so a test that alters a fixture fails the job. It then leaves the files
in place and does not read the archive packs a second time, because the hosted
checkout is discarded. Use the setting only on a checkout that will be thrown
away. A local run without it deletes its temporary copies as before. A newer
push to the same branch cancels the job still running for the older one.

The GitHub job runs the suite as four parts side by side. Each part is a
separate machine with its own checkout and its own restored fixtures, so the
wait is set by the slowest part instead of the whole suite. A test file's part
is fixed by its path. Every file therefore runs in exactly one part, all of its
tests stay together in their usual order, and a new file needs no list to be
updated. The peak-memory tests run first in every part. A test checks that the
job starts every part, because a part left out would skip its files without
any failure. Setting `LLL_TEST_PART=2/4` runs part 2 of 4 on any checkout in the
same way. Without the setting every test runs, and a value that is not a part
stops the run.

The December 8 split uses the time spent running tests in two passing
hosted runs. The fastest machine differed between runs. Allocating the time
of each pytest progress line among its tests using the saved local XML
timings gives an estimated longest part of 7 minutes 41 seconds and
8 minutes 51 seconds, respectively, against 8 minutes 13 seconds and
11 minutes 2 seconds with the earlier split. These estimates exclude checkout,
fixture preparation and the final check. During restoration and checking,
the runner resolves the checkout root once per batch and checks every path
component for symlinks. It verifies each opened pack and each restored file's
contents. On a local sample of 2,400 small files, restoration took 0.36 seconds
and the final check took 0.11 seconds, down from 1.15 and 0.73 seconds.
In the first hosted run with this change, the four jobs took 16:48, 15:07,
23:27 and 24:00. Their pytest phases took 5:39, 7:11, 7:20 and 7:44.
The longest job in the preceding main run took 25:48. Part 2 finished
restoring its fixtures about six minutes before part 4 in the new run.
Host and filesystem variation therefore still account for much of the
difference in finishing times. [Hosted measurement](https://github.com/sweisman/local-level-lab/actions/runs/48024407766)

The first split run found tests whose result depended on which test ran before
them. The linear-program solver keeps one pool of worker threads for a whole
process and sizes it at its first call. A later call that asks for a different
number of threads returns without solving. The library asks for one thread, so
the tests now start the solver with one thread before the first test that could
use it. A program that calls the solver with its default threads first, and then
calls this library, meets the same failure.

For a full local run that must survive the command session ending, use
`test-detached` with the same thread options. Its `run.log`, status and XML
reports remain in `data/study-test-runtime`. Wait for `state: complete` and
check `exit_code`; launching is not a passing result. If the supervisor exits
before verified compaction, first establish that its lock is free, then run
`test-cleanup`. That command checks the saved restoration list and archive
hashes before removing only temporary restored copies. It marks the run
interrupted; it does not claim the tests passed.

Use `test --threads 2 --reserved-threads 2` when another job has a two-thread
allocation. A status record and lock under `data/study-test-runtime` preserve
the running test state. The runner never terminates a process to enforce time.
Test results are retained as an XML report. A test that runs for five minutes
prints diagnostic stacks without stopping the calculation.

Completed campaigns are never resumed. A new numerical reproduction needs a
new identity, finite limits and its own retained results; it cannot overwrite the
historical attempt ledger. Publication and verification commands perform no fits.

## How a new study is organized

A study has three small parts:

1. **Definition:** the question, preselected inputs, dependencies, task identities,
   acceptance checks, numerical environment and finite resource limits.
2. **Evaluator:** the calculation, calling shared components in the `lll` library.
3. **Report:** a brief explanation and tables drawn from sealed results.

The shared `lll.studies` interface handles preparation, execution, status,
accounting, verification, publication and archive restoration. The existing
bounded execution engine supplies worker locks, frozen dependencies, immutable
results and the four-thread total limit. New studies use a transactional indexed
charge journal; old receipt formats remain unchanged.

Long per-packet error propagation can use `TaskContext.prepay_native(...)`.
Reserve both native-call and packet-visit limits before entering the block;
call its `reserve(...)` before every native attempt. The block keeps unused
charges after interruption and checks cooperative stops at least every 128
attempts. Save its attempted-work snapshot after exit, before sealing the task.
Only new SQLite studies support this path. The
[accounting qualification](integrated-noise-covariance/prepaid-native-qualification/README.md)
checks status, merging and historical compatibility.

When compiled libraries are needed by a saved-results auditor, include their
declared source, binary and cache bindings in the publication receipt before
archiving. The [native-asset checks](structured-noisy-training/asset-qualification/README.md)
verify closed-study status and every selected byte without compiling or refitting.
The helper never searches for additional files.

Definitions can declare an explicit `scope`, which is included in the hashed
manifest. Receiver inventories and observed-data studies should describe their
actual purpose there. The historical default, “generated software controls
only,” remains available for generated controls. A scope label does not replace
input restrictions, qualification checks or a finite allowance.

```sh
env PYTHONPATH=analysis ~/venv/bin/python -m lll.studies prepare study-definition.json
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py --workers 1 --threads 4 -- ~/venv/bin/python -m lll.studies run data/STUDY --reserved-threads 0
```

The definition specifies the actual worker/thread allocation; the guard must
match it. Each study retains its own frozen allowance. Failed attempts stay charged.

For new independent native-fit tasks, prefer several workers sharing the four
available numerical threads, with one thread per worker when memory permits.
The native integration loop is serial; giving it four BLAS threads does not
parallelize that loop. The [sharded execution checks](native-sharded-execution/README.md)
already verify one-thread native values and derivatives against the four-thread
reference. Bind and test the chosen environment before launch. Never change a
running or completed study's allocation to adopt this arrangement.

An evaluator exposes `evaluate(task, context)`. The context supplies verified
inputs through `input_path()`, saves evidence through `save()`, and reserves
native work through `charge()` before execution. Its result includes a boolean
`passed` and a separate `scientific_decision`; software controls retain `abstain`.
The study plan and all numerical dependencies belong in the frozen source list.
`save_bytes()` stores explicit binary artifacts with the same atomic writes,
owned-path checks and hashes as JSON evidence; it cannot overwrite an existing
artifact or write after its task is sealed. Generated numerical arrays can use
compressed NumPy archives without converting every value into JSON.

Tasks that mix value and derivative propagations declare `native_kind: mixed`.
Each native reservation then supplies `native_kind='value'` or `'tangent'`;
both consume the same frozen total-call and packet-visit allowance. Missing or
incompatible kinds are rejected before charging. Existing fixed-kind studies
retain their original behavior and cannot be reclassified.

Shared machinery replaces repeated launchers and boilerplate. Scientifically
different mathematical methods retain separate implementations and checks.
Historical studies continue to identify exactly which version they used.

When a numerical variant changes just one dependency, reuse the qualified
protocol instead of copying its worker. The [protocol-binding helper](../analysis/lll/studies/protocols.py)
checks the original source hash and substitutes exactly one declared imported
factory inside one function. All other statements remain unchanged. It compiles
only that function, records both syntax hashes and the provider's provenance,
and leaves the original module untouched. The wider-precision training adapter
uses this to preserve initialization, fit budgets, stopping checks, forecast
ordering and scoring while supplying its separately tested problem factory.
Binding checks alone do not qualify the provider's numerical behavior or the
resulting scientific procedure; those require matched controls and a new freeze.

New software qualifications can use `lll.studies.qualification` to write source
and environment bindings before a local test report exists. Its checker rejects
changed bindings, missing required tests, duplicate cases, failures and skips,
then returns the exact request/report bytes for the study freeze. Sixteen small
metadata controls pass. This checks test provenance; it does not establish
instrument accuracy, physical adequacy or statistical confidence.

A public source checkout may skip an integration test that requires a closed
local historical study absent from that checkout. Such a skip is acceptable for
general CI, but it cannot qualify a study: source-bound qualification requires
every named test to run and pass against the required saved evidence.

The execution manifest also freezes the runner's shared files. Its source list
can therefore be larger than the calculation's preflight qualification list.
A saved-results audit checks that every qualified file is unchanged, that added
files belong to the shared execution machinery, and that every file in the full
manifest matches its frozen hash. The [shared source-binding check](../analysis/lll/studies/source_binding.py)
enforces that distinction; additional scientific code cannot enter through it.

## Storage and performance

Historical receipts bind exact source versions. Their checks use matching
frozen source snapshots rather than a newer checkout library; ordinary data
and result artifacts still require their original hashes. The
[source-version compatibility guide](metadata-compatibility/README.md) describes
the resolver and the preserved status-generator reference.

The full test suite requires local socket IPC for its in-process HTTP clients.
The shared runner checks this before acquiring the fixture lock or restoring
files. If a sandbox blocks event-loop wakeups, use an execution environment
that permits local IPC. This check needs no internet connection and never
terminates an existing process.

Frozen studies and focused numerical tests can run inside the workspace
sandbox. Use the study runner for a prepared study or run focused tests
directly through `analysis/tests/run_numerical.py`. If the full-suite socket
check fails, record that the full suite is pending and keep running eligible
local work. Keep study files and temporary output in the workspace or `/tmp`.

The archive catalog maps original paths to SHA-256 hashes and immutable ZIP
packs. A complete verification checks both pack and individual-object hashes.
Routine packing and named compaction verify the catalog checksum, every affected
pack and object, alias sizes and expanded bytes. All selected targets are checked
before any expanded copy is removed. Unrelated historical objects are not scanned
again for each small update. Use `lll.studies check <study-prefix>` to verify
only the indexed paths under that prefix. Use `lll.studies check` without a
prefix for the complete audit, including packs not used by that study.
New packs are limited to **32 MiB of encoded ZIP data**, including ZIP metadata.
Oversized batches split deterministically. An individual object that cannot fit
is rejected before it enters the catalog. Older, larger packs remain readable
and verified; this limit does not rewrite existing evidence or Git history.
The catalog is stored as deterministic `repro/catalog.json.gz`, with a SHA-256
checksum of the compressed file. The shared reader also accepts the earlier
uncompressed catalog; the next catalog write verifies and replaces that index
with its compressed equivalent. Evidence packs and original measurements stay
unchanged.
For an individual completed study, `lll.studies.portable` can export a
self-contained ZIP from the publication receipt. It copies each verified
artifact once, records fixed ZIP timestamps and verifies all internal SHA-256
hashes. `~/venv/bin/python -m lll.studies.portable verify <bundle.zip>` checks
the portable copy without loading the repository-wide catalog. The two
[ESA 400/120 bundles](prediction-observed-development/ROLLING_ORIGIN_400_RUNTIME.md)
use this format. A bundle retains the frozen calculation evidence; it does
not contain an independently calibrated scientific conclusion.
Larger publications can use `build-parts` and `verify-parts` instead. The
[ESA model-dispatch example](ESA_DISPATCH_PORTABLE.md)
splits even a single large artifact into checked chunks, with every part below
32 MiB. Its index and parts reconstruct every artifact against the original
receipt without the global catalog.
`extract-parts` restores the checked files to an empty directory for offline
inspection; it does not modify an existing study.
Migration restores and compares the original files before removing expanded
duplicates. Current public tables and downloads are kept outside the packs.

Performance changes are checked separately from scientific conclusions. Faster
journaling, dependency reuse or compilation caching must preserve accounting
and numerical results. A smaller repository does not improve the evidence by
itself, and faster calculations do not relax qualification requirements.

The native point-prediction kernels already integrate a history in one forward
pass and emit receiver predictions as their times are reached. They do not
restart the history for every receiver epoch. Each fit evaluation repeats that
pass for its proposed calibration; the derivative calculation also carries all
27 parameter directions through the history. The frozen packet/query work
allowance is a conservative accounting measure, not a count of nested loop
iterations or a wall-time estimate.

Further kernel changes need a separate equivalence and timing check. One
candidate is reusing the identical body-increment rotation calculations within
a midpoint step. Its speed benefit has not been measured. Such a change must
preserve values and every derivative, all three physical candidates, both
processing cases and both gravity treatments before a new observed-data freeze.
No running study adopts an optimization midway through execution.

Local software checks can also run in a declared sequence. Each handoff freezes
the previous request and successor sources, then checks the passing test report
and waits for the previous worker to release its allocation. Failed evidence stops
the handoff. This avoids overlapping suites without weakening a scientific
gate or launching a new fit. The [status command](../analysis/STATUS.md) reports
both waiting queues and their actual numerical allocation.

[Storage and timing results](REPOSITORY_STRUCTURE.md) · [Developer guide](DEVELOPMENT.md) · [Analysis roadmap](ANALYSIS_ROADMAP.md) ·
[Current findings](CURRENT_STATUS.md).
