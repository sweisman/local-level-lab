# Repository evidence and storage

## What uses the space

At the ESA confirmation-preparation release, the tracked tree contains
**10.08 GiB**. The reproduction archive takes **8.42 GiB** and the reports
and their evidence under `docs/` take **1.63 GiB**. The analysis directory
takes about **20 MiB**. A local checkout can also contain Git's stored objects,
downloaded observations, study journals and temporary work files.

Reproducing a single study needs its verified sources, inputs and evidence.
The [reproduction guide](REPRODUCIBILITY.md) shows how to verify and restore
that study by path. The current catalog refers to the archive packs by hash.
Moving the packs to other storage requires a retrieval and restoration check
before relying on the new location. Git retains older blobs in history even
after their paths leave the current checkout.

The [flight diagnostics bundle](flight-diagnostics/README.md) is self-contained for checking the new task outputs. It preserves the unsuccessful replay separately. Historical parent runs still use the releases below.

## Large evidence kept as release files

Some saved results are too large to keep as loose files or to add to the
archive packs. They are compressed and attached to a tagged GitHub release.
Release files sit outside the Git history, so they do not add to the size of
a checkout.

| Release tag | Contents | Unpacked | Compressed |
|---|---|---:|---:|
| [`evidence-receiver-fits-20261210`](https://github.com/sweisman/local-level-lab/releases/tag/evidence-receiver-fits-20261210) | [Known trajectories and all observed fits on 11 GPS-selected stretches](ilvis0-receiver-fits/RESULT.md). 1,962 files. | 47.0 MiB | 8.8 MiB |
| [`evidence-recovered-flight-checks-20261209`](https://github.com/sweisman/local-level-lab/releases/tag/evidence-recovered-flight-checks-20261209) | The [three continued standard-globe fits](ilvis0-standard-continuation/RESULT.md), the [11-interval audit](ilvis0-receiver-information/RESULT.md), and the [16-interval fitting campaign](ilvis0-recovered-fits/RESULT.md). 2,681 files. | 60.4 MiB | 10.9 MiB |
| `evidence-prediction-validation-20261109` | The 4,346 `fit.json` files of the [prediction validation](VALIDATION_CONTINUATION.md) study and its continuation | 6.5 GiB | 0.8 GiB |
| `evidence-slower-flight-20261129` | The complete saved folders of the [scan for steady flight below 700 km/hour](ilvis0-slower-legs/RESULT.md) and of the [18 fits of its two intervals](ilvis0-slower-legs/FIT_RESULT.md): 1,322 files | 9.5 MiB | 0.8 MiB |
| `evidence-stretch-checks-20261128` | The complete saved folders of the [disc-with-field check](ilvis0-stretch-checks/DISC_FIELD_RESULT.md) and the [wider-gyro-offset check](ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md), with their recovery runs: 1,721 files | 58.6 MiB | 8.5 MiB |
| `evidence-procedure-checks-20261130` | The complete saved folders of the [known-answer check](ilvis0-known-answer/RESULT.md) (72 fits) and of the [check of what one stretch can measure](ilvis0-parameter-information/RESULT.md) (27 sensitivity files): 973 files | 20.1 MiB | 4.2 MiB |
| `evidence-known-answer-search-20261202` | The complete saved folders of the [repeated search of the known-answer tracks](ilvis0-known-answer-search/RESULT.md) (96 searches, every round saved): 919 files | 33.6 MiB | 3.9 MiB |
| `evidence-known-answer-finish-20261204` | The complete saved folders of the [search repeated until its stopping check is met](ilvis0-known-answer-finish/RESULT.md) (69 searches, every round saved): 820 files | 28.2 MiB | 3.7 MiB |
| `evidence-measured-globe-known-answer-20261207` | The complete saved folders of the [check of a fit with the globe's size, turning and rotation free](ilvis0-measured-globe-known-answer/RESULT.md) (162 searches, every round saved): 1,439 files | 47.0 MiB | 5.4 MiB |
| `evidence-measured-size-20261208` | The complete saved folders of the [measurement of the globe's size on real stretches](ilvis0-measured-size/RESULT.md) (54 searches, every round saved): 706 files | 20.3 MiB | 3.2 MiB |
| [`evidence-review-checks-20261208`](https://github.com/sweisman/local-level-lab/releases/tag/evidence-review-checks-20261208) | Both [pitch-drift screens](ilvis0-size-drift-screen/RESULT.md), the [16-interval information check](ilvis0-recovered-information/RESULT.md) and the [83-file GPS selection](ilvis0-receiver-highspeed/RESULT.md), including the first screen's three failures. 1,546 files. | 21.3 MiB | 7.2 MiB |

Each archived file was read back and matched against its recorded SHA-256.
For the prediction validation release, the loose fits were then removed from
`data/`. The studies' manifests, journals, summaries and smaller artifacts
stay in place, and the status command still works without the fits. Restore
the fits before re-checking that study's saved-data report or hashing its
artifacts. The slower-flight, stretch-check, procedure-check, two repeated-search, free-size and measured-size releases are small and hold whole
study folders, so a reader can rebuild those pages' tables from them. Each release's notes
give the download, unpack and verification commands.

## Duplicate study files removed on 29 December 2026

Many files in the local `data/` folder were exact copies of files already in
the archive packs. The catalog now lists 90,846 more original paths, and the
loose copies were removed. This freed about 3.3 GiB, including 34,595 compiled
Python files (`.pyc`) that Python can rebuild from the source.

Each duplicate was matched by SHA-256 before removal. Downloaded originals,
the main record files of each study and studies without a completion record
were kept. Nine record files removed by mistake were restored from the packs.
The study status was the same before and after, apart from elapsed times.

To bring back one study's archived files, run this from the repository root:

```sh
env PYTHONPATH=analysis ~/venv/bin/python -m lll.studies restore data/STUDY
```

It checks each file and refuses to overwrite one that has changed. The lists of
removed and restored files, with their hashes, are kept locally in
`data/archive-duplicate-cleanup-20261229/`.

The compressed catalog is now 51.2 MiB. GitHub warns above 50 MiB and rejects
files above 100 MiB, so the catalog will need splitting before it reaches that limit.

## Earlier pending evidence inventory

This snapshot records why the earlier local pending-file backlog existed.
It describes the state before the evidence batches were committed.

| Documented path | Pending files | Size of untracked files | Disposition |
|---|---:|---:|---|
| `repro/packs/` | 517 untracked | 6,915 MiB | Retain with the matching local archive catalog. |
| `docs/` | 565 untracked, 18 modified | 82.8 MiB | Review and publish coherent result groups. |
| `analysis/` | 266 untracked, 15 modified | 1.4 MiB | Review source and tests with the studies that use them. |
| `repro/` outside the packs | 2 modified | — | Review catalog changes together with their packs. |
| Root `README.md` | 1 modified | — | Review with the public status update. |

The scoped total is **1,384 pending files: 1,348 untracked and 36 modified**.
These counts come from a read-only Git status limited to the documented
`analysis`, `docs`, `data`, `repro`, `website` and named root project files;
they do not inventory unrelated workspace paths.

The local `repro/catalog.json.gz` at that checkpoint names **all 517 pending packs**.
Its path index points **351,735 archived paths** into those packs; none of
the 517 lacks a catalog path. Deleting a pack while retaining that catalog
would break hash-checked restoration. Committing the catalog without its
referenced packs would similarly break the public archive. The earlier
published catalog and packs remain a separate, internally consistent set.
The pending pack payload alone is about **6.8 GiB**, so it needs a deliberate
publication plan rather than one indiscriminate commit.

Most of the smaller pending files are source, tests, qualification records,
reports and portable study evidence. In particular, 433 untracked files
under `docs/prediction-observed-development/` occupy about 23.4 MiB, while
20 under `docs/esa-observed-model-dispatch-runtime/` occupy about 57.1 MiB.
These should be reviewed by logical study with their links and portable
dependencies before committing. An earlier byte comparison found 84 loose
runtime files duplicated exactly inside ten portable bundles, totaling only
about 0.88 MiB. They are possible cleanup candidates **after** each bundle
and all restoration dependencies are verified; removing them would barely
change disk use.
The ten single-file portable bundles together occupy about 36.5 MiB, so
they are not a replacement for the 6.8 GiB of cataloged pending packs.

No pending evidence was deleted, staged or committed in this inventory.
For study execution state, use the [canonical status command](../analysis/STATUS.md).
For archive verification and restoration, follow [Reproducing the studies](REPRODUCIBILITY.md).

## Reuse this inventory

The pending paths have already been classified. Use this map before repeating
an investigation of what the files are:

| Path pattern | Role | Next handling step |
|---|---|---|
| `analysis/lll/`, `analysis/tests/` | Shared study code, reports and focused controls | Review with the result documents that call them; keep historical source bindings intact. |
| `docs/<study>/` | Plans, qualification, receipts, public results and portable evidence | Check the study's completion record and receipt; publish a coherent study together. |
| `data/<study>/` | Local worker journals, charges and sealed results | Use `analysis/status.py` and the study verifier; never infer completion from a directory name. |
| `repro/catalog.json.gz`, `repro/catalog.json.sha256`, `repro/packs/` | One indexed, hash-checked archive | Treat catalog and newly referenced packs as one publication unit. Verify before any cleanup. |

An untracked pack is **not** an abandoned failed run: the local catalog
references every pack counted above. A failed numerical result is evidence and
must remain recoverable. A loose file may be removed only when its exact bytes
are verified in a retained archive and no active worker needs it. The 84 known
loose duplicates are small; they are not the source of the storage backlog.

The counts above describe the earlier audit, not live worker progress. New
studies can change them. For the next publication, start with the current
study index and completion records, then verify the catalog and packs as one
set. This avoids reclassifying hundreds of immutable pack names by hand.
