# Repository instructions

Keep this file limited to standing rules. Put methodology, plans and findings in
`docs/`, and execution state in worker metadata. Do not append study inventories,
progress counts, session histories, personal commentary or process IDs.

## Working practices

- Keep responses concise and verification proportionate. Prefer durable local jobs
  to repeated probing. Do not reread successful edits.
- Local tests, including intensive suites, need no approval. Ask before manually
  triggering GitHub Actions or delegating work.
- Preflight and run local scripts, study commands and status checks with default
  sandbox permissions. Keep outputs, caches and temporary files in the workspace
  or `/tmp`. For unattended work, use verified local inputs and defer optional
  host or network checks that would interrupt the study queue.
- If the full-suite preflight rejects local socket access, use focused tests
  that run in the workspace and record the deferred full-suite check. A blocked
  optional check must not pause unrelated ready work.
- Keep network acquisition outside local study workers when running unattended.
  Use the approved standalone `curl` command for verified bounded transfers,
  then seal the downloaded inputs for local Python. If a transfer needs an
  interactive approval, defer it and continue with ready local work.
- Routine Git operations for approved repository work have standing authorization,
  including staging, committing and pushing verified changes. Bundle related work
  into one logical commit. Get explicit consent for history rewriting, force
  pushes, branch deletion and other destructive operations.
- Leave unfamiliar paths outside the documented project corpus alone. Do not scan,
  document, ignore or stage them, or inspect unrelated credentials.
- Run shell steps separately, without command chains or output-trimming pipelines.
- New studies use `lll.studies` for lifecycle and evidence storage, with small
  definitions/evaluators calling shared library components. Do not copy a whole
  worker or library tree to create a new study. Preserve historical code through
  verified archives; restore its frozen dependencies rather than substituting
  current source. See `docs/REPRODUCIBILITY.md`.
- Use `~/venv/bin/python` and its pip. For Java, use `~/.local/jdk21` and set
  `JAVA_HOME` accordingly.

## Continuous roadmap execution

- Approval of the analysis roadmap is standing authorization to implement its
  next ready tasks, run local tests, prepare finite study freezes, launch qualified
  studies and package results. Do not request another "go" for each step.
- Continue across ordinary milestones and study completions. Verify saved results,
  update the backlog, then start the next ready task. Give concise progress updates;
  do not end the work merely to report a completed test or propose the next task.
- After each verified milestone, update the public roadmap, study index and
  relevant overview with the result and next gate. Keep the homepage brief and
  change it only when its public summary needs updating. Preserve frozen reports
  and publish verified work in batches that include the evidence and dependencies
  readers need. Keep active and unrelated changes out of the batch.
- A failed scientific gate blocks dependent fits, not all work. Preserve failures
  and continue permitted diagnosis, software qualification or independent backlog
  tasks. Never relax scientific gates, expand completed allowances or consume
  protected confirmation data to maintain momentum.
- Treat status questions as requests for a brief update, then continue. Honor an
  explicit pause/stop or an incompatible replacement task. Stop when the approved
  work is complete, the runtime ends, or no meaningful authorized work can proceed.
- Keep the next task, blockers, source freezes and charged work recoverable through
  the canonical backlog and runtime metadata. Compaction is not a reset or a reason
  to stop. After a real interruption, verify locks, hashes and charges before resume.
- Use native Goal mode when explicitly requested for continuation across turns.
  Repository instructions do not activate it, bypass sandbox/approval controls or
  guarantee execution after the app, session or host stops. Preserve the separate
  consent requirements for manually triggered GitHub Actions and delegation.

## Compute and execution safety

- Never kill, terminate or signal a running process without explicit permission
  for that job. On a requested pause, start nothing new and let the current
  process finish before pausing. Use cooperative
  budget checks in new workers; do not enforce deadlines with process signals.
- Raise an alert for a suspected hung process rather than silently reserving its
  resources indefinitely. After five minutes without observable progress, check
  CPU time, logs, child activity and thread waits. If two checks at least a minute
  apart show no useful activity and no known live dependency, report the suspected
  hang, its locks and reserved threads, and request permission to stop that specific
  job. Long calculations with continuing CPU activity are not hangs. Termination
  still requires explicit authorization; protect fixtures shared by other jobs.
- Use at most **four total numerical threads** across all active jobs. Count
  workers × threads per worker and reserve capacity for other running jobs.
- Launch numerical commands through `analysis/tests/run_numerical.py`, or the
  same `lll.compute_budget` guard, before numerical imports. Declare the actual
  worker count and reserved threads. Preserve a frozen study's original allocation.
- Before each new study, freeze its question, inputs, source/environment hashes,
  selection policy, thread allocation and finite start/evaluation limits.
  Never expand an active allowance or spend unused allowance from completed work.
- Check completion records, journals and exclusive locks before launching or
  resuming. A sandboxed PID lookup alone cannot establish that a worker is dead.
  Completion records take precedence over stale progress snapshots.
  Recorded worker PIDs may be namespace-local; verify process identity before
  using them for host-level inspection or any separately authorized signal.
- Never restart completed tasks or studies, duplicate workers, edit active frozen
  dependencies or mix source/input/environment versions. Resume unfinished,
  unchanged work only after verifying its hashes, charges and saved results.
- Charge starts and evaluations before execution. Interrupted starts remain charged;
  never reset allowances or rerun completed numerical failures to improve outcomes.
  Preserve failures.
- Every new long-running study must qualify and freeze task-level technical
  recovery before launch. Reuse sealed completed results, including numerical
  failures; recover only unfinished work under separately charged finite limits
  with unchanged scientific inputs, method and environment. Prove reboot/worker
  interruption recovery in a finite test. Assume the notebook can reboot
  unpredictably: provide an idempotent resume command that verifies evidence,
  charges and leases before scheduling work. If recovery is unavailable, do not
  launch the long-running study. Preserve existing frozen runs and report their
  actual outcomes; do not retroactively rewrite their rules.
- Keep recovery files until verified closure, then remove only inventoried scratch
  or verified duplicate copies. Preserve final evidence, originals and failures.
- Detached workers must survive short-lived command sandboxes. Preserve durable
  journals, atomic hashed outputs and exclusive locks. Packaging must never refit.
- Launch long-running studies as user services, as described in
  `analysis/STATUS.md`, never as background jobs of a terminal or agent session.
  In new studies, seal each fit as its own recoverable task, so an interruption
  costs at most one fit per worker. Wrap each new adapter's `evaluate` with
  `lll.studies.recoverable.guarded` and find the repository root with
  `recoverable.project_root`, as described in `analysis/STATUS.md`.
- Serialize archive catalog mutations. Wait for publication packing and compaction
  to finish before starting preparation compaction or another archive writer.
- A failed qualification blocks dependent observed fits. Saved-data diagnosis and
  separately frozen software qualification may continue within the approved roadmap.
  Routine continuation does not authorize unrelated campaigns, deletion or promotion
  of research results into production decisions.
- Use `~/venv/bin/python analysis/status.py` for status, with `--json` or
  `--study data/<study>` as needed. Maintain its registry rather than creating
  one-off status scripts. Keep live state in worker metadata.
- Routine status checks need no approval. Use local progress journals and the
  canonical status command. Reserve host-service queries that require sandbox
  escalation for ambiguous lifecycle problems; do not request them on a timer.
- User-facing run updates include completed/total fits, passing fits and errors.
  State which phase is running and keep provisional progress separate from
  whole-campaign qualification.

## Scientific integrity

- Select intervals using completeness, receiver trajectory and documented motion
  criteria before examining model residuals. Reuse versioned saved selections;
  changed criteria require a separate policy and inventory.
- Preserve retained originals, integer increments, timestamps, provenance and
  frozen evidence. Reject invalid framing, checksums and truncation. Do not silently
  repair or interpolate scientific measurements.
- Keep IMU conversion hypotheses and dataset-specific assumptions separate.
  Distinguish measured properties, system specifications, hardware-family inferences
  and assumed calibration bounds. Exact hardware documentation is supporting work,
  not a prerequisite for modeling with explicitly stated assumptions.
- Use Applanix Group 1 fused navigation only for decoder validation and motion
  context, never independent Earth-model evidence. Fits use recorded inertial
  increments and receiver observations. Raw increments alone do not establish
  absence of onboard calibration, filtering or compensation.
- Compare the globe family with the specified stationary disc first; interpret
  background-field comparisons only after complete shape comparisons favor globe.
  Preserve required model/case, control and repeat checks. Do not relax acceptance
  limits or relabel failed fits from diagnostic probes.
- Fit complete preselected stretches jointly when the error model supports it.
  Fixed sections at the same parameters are diagnostics, not independent trials.
  Split at gaps or configuration changes. Joining files requires verified sample,
  timing and installation continuity; overlapping recorders are not independent flights.
- New exploratory prediction work follows `docs/PREDICTION_VALIDATION.md`.
  Qualify the training-only pipeline before observed pilots. Keep global interval
  certification separate; sensitivity ranges do not establish calibrated coverage.
- Distinguish constant offsets, noise and changing drift. Assumed offset bounds
  are not measured device limits; residual checks do not prove stationarity.
  Apply changing-error models equally to all candidates.
- Removing an observation requires explicit replacement constraints and
  initialization. Do not reintroduce omitted gyro/acceleration information through
  fused attitude or hidden assumptions. Keep all nuisance columns in rank checks.
  Numerical completion, physical adequacy and calibrated uncertainty are separate.
- Infer a freely measured rotation field without fixing or subtracting the target
  rate to create it. An original field and unconstrained onboard removal cannot
  be identified separately from their retained combination.

## Public documentation and participant experiment

- Preserve the homepage opening about level flight and the three gyro graphs
  in order. Credit NASA's Operation IceBridge below the graphs, keeping the
  opening and link previews focused on the measurements.
- Write plain language for nonspecialists. Define IMU before using it; explain
  purpose, method, findings and specific limitations. Keep the homepage brief and
  avoid JSON links there. Public pages describe the project, not private collaboration.
- Separate geometry, measured angular motion and causal interpretation.
  “Rotating/still globe” name specified-field/zero-field models, not cosmologies.
  Do not claim significance, equivalent support for untested mechanisms, or a
  sidereal/solar distinction from a comparison that fixes the background rate.
- Archive analysis is primary; stationary consumer crowdsourcing is secondary.
  Follow the stationary protocol: solid level support, same-face reversals, and
  signed-rate estimation without latitude or an expected Earth rate. Do not restore
  aircraft identity/flight UX or transfer archival thresholds to consumer devices.
  Keep permanent aircraft mounts, historical passenger studies and stationary
  controls distinct. Pooling and detection claims require separate validation.

## Project references

- [Methodology](docs/METHODOLOGY.md) and [archive guide](docs/ILVIS0.md).
- [Next analyses](docs/NEXT_STEPS.md), [technical roadmap](docs/ANALYSIS_ROADMAP.md)
  and [study index](docs/STUDIES.md); individual plans and receipts define frozen scope.
- [Verified findings](docs/CURRENT_STATUS.md) and [status-command guide](analysis/STATUS.md).
- [Pending evidence inventory](docs/REPOSITORY_STORAGE.md) for the classified local
  file backlog and archive-pack dependencies.
- [Additional data sources](docs/external-imu-data/README.md),
  [stationary experiment](docs/STATIONARY.md) and [participant protocol](docs/PROTOCOL.md).
