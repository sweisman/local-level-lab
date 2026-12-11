# Adversarial review of the airborne comparison

**Date:** 25 November 2026. **Scope:** the 53-stretch NASA comparison, the code that produced it, the public wording, and what can be done next without new outside data.

This review set out to break the project's main result. It read the saved results and the code. It ran no new model fits and opened none of the reserved ESA recordings. An **IMU (inertial measurement unit)** is the aircraft instrument whose gyroscopes and accelerometers supply the measurements.

Three independent reviewers each read one part of the code without being told what the others or the saved results suggested. Every finding below was then checked against the code or the published tables. The scripts in this folder regenerate each number from the published files.

## Verdict

**The main result holds.** On all 53 stretches the measurements fit a globe far better than the tested flat disc. The review found no error in the equations or the file decoding that would change that.

Three weaknesses deserve work before the result is called confirmed:

1. Only one gyro-offset allowance was ever fitted. On a single straight leg, a disc plus a large enough gyro offset would look like a globe. The saved fits answer this across legs, but no fit has tested it directly. ([S1](#s1-only-one-gyro-offset-allowance-was-fitted))
2. Every selected stretch comes from a file where the instrument's own navigation computer reported full alignment. That computer uses globe equations. ([S2](#s2-selection-depends-on-the-instruments-own-navigation-status))
3. The disc was fitted with the background field on only 4 of 27 recording groups. ([S3](#s3-the-disc-was-rarely-given-the-background-field))

All three can be addressed with data already in the archive. [What can be done now](#what-can-be-done-without-new-outside-data)

*Added 29 November 2026. All three checks have since been run, and each finding below ends with a "Since run" note. The check for S1 showed that the cost comparison depends on the gyro-offset limit on stretches near the North Pole.*

*Added 30 November 2026. A known-answer check of the fitting procedure has been run. The procedure returned a disc for every track a disc made, so it does not favour the globe regardless of the data. The discs' own fits often stopped short of the known answer, so the disc costs behind the margins quoted on this page are upper limits. [Known-answer result](../ilvis0-known-answer/RESULT.md)*

## What held up

- **The margin is large and does not depend on solver history.** The disc's cost is at least 293 times the best globe cost on every stretch (71 times when an extra processing freedom is allowed), and about 9,000 times at the median. Across all 789 saved fit attempts, including those that stopped early, the disc's lowest cost never comes within 70 times the globe's highest. Choosing a different saved attempt for any stretch could not change the preference. `audit_attempts.py`
- **The equations are right.** An independent derivation of the motion equations for a globe and for a pole-centred disc matched the code in signs, frames, units and rotation order. The Python, C and C++ versions implement the same model.
- **The disc gets a fair start.** Each candidate begins from a velocity and heading computed with its own geometry. The measurement weights are built once and shared by every candidate. Bounds, starting point and evaluation budget were identical per candidate in the first pass.
- **The decoder is strict.** Framing, checksums, truncation, duplicate epochs, time reversals and leap-second transitions are rejected and never repaired. The navigation computer's fused solution never enters the fitted observations.
- **The published checks pass.** Five check-only verifiers and 70 focused tests passed on this checkout. [Commands](#reproducing-this-review)

## Findings on the science

Ranked by how much they matter to the main result.

### S1. Only one gyro-offset allowance was fitted

**Severity: high. Threat: the strongest objection a specialist would raise.**

The 53-stretch comparison allowed each gyro a constant offset of up to 1°/hour (`analysis/tests/ilvis0_segment_worker.py:31`). A tighter 0.1°/hour case was planned and deferred. No looser case was run on those stretches. Looser cases of 3, 10 and 20°/hour were run on short generated test flights. [Generated test flights](../ilvis0-measurement-contribution/MATCHED_GENERATED_RESULT.md)

Why it matters: every selected stretch is a straight, level leg. On one such leg, the turning a globe predicts (about 7.5°/hour of nose-down pitch at these speeds) is the same shape of signal as a constant pitch-gyro offset of that size. With the allowance at 1°/hour the disc cannot absorb it and loses badly. With an allowance of 8°/hour or more, the disc could probably match the globe on that one leg.

What the saved fits already show:

| Quantity, fitted under the globe with the field | Result across 53 stretches |
| --- | --- |
| Offset asked for on the roll axis | mean 0.03°/hour, spread 0.08 |
| Offset asked for on the pitch axis | mean 0.02°/hour, spread 0.10 |
| Largest combined level-axis offset | 0.38°/hour |
| Change in pitch offset as speed changes | slope −0.008 ± 0.034 |

The last row is the useful one. The stretches span ground speeds of 727 to 916 km/hour, so the globe's predicted pitch rate spans 6.5 to 8.2°/hour. If a constant gyro offset were standing in for curvature, the globe fits would need an offset that changes one-for-one with that rate. The fitted offsets do not change with speed. They are also near zero on north, east and south headings, at 42°N, 72 to 75°N and 57 to 64°S, on two IMU types, in four campaign years. `audit_offsets.py`

What is missing: this is a reading of fits that were already done, on stretches that were used for development. It is not a test that was set up in advance. A direct check would refit with wider allowances and show the size and pattern of the offset the disc then needs.

**Since run.** The longest stretch on each of the 27 flight dates was refitted with allowances of 3, 10 and 30°/hour. At 3°/hour the globe's cost stayed lower on all 27, by at least 26 times. At 10 and 30°/hour the disc with the field came within 6% to 27% of the globe's cost on three stretches at 72 to 75°N, and 1% below it on one. On all 23 southern stretches the globe stayed at least 9 times lower. The disc without the field asked for forward and right offsets that followed the globe's predicted turning from stretch to stretch (correlation 0.92 to 0.96). The globe's own offsets on those axes stayed under 1°/hour. Many fits reached the evaluation limit, so the ratios are not final. A later scan for steady flight below 700 km/hour found two short intervals at about 550 km/hour. Fitted the same way, the globe's pitch offset stayed within 0.05°/hour of zero there, and the disc with the field asked for −4.93°/hour, matching the lower speed. The closer disc came within 4% of the globe's cost at 10°/hour and above. [Wider gyro offsets](../ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md) · [Slower-flight scan](../ilvis0-slower-legs/RESULT.md) · [Fits at 550 km/hour](../ilvis0-slower-legs/FIT_RESULT.md)

### S2. Selection depends on the instrument's own navigation status

**Severity: high. Threat: "you only kept flights where a globe-based computer was already happy."**

A stretch qualifies only if the instrument's fused navigation solution reports full alignment at every sample (`analysis/lll/ilvis0_segments.py:85`). All 53 selected stretches come from files with no unaligned samples at all. 153 of the 179 other files contain unaligned samples. Roll, climb and turn-rate limits come from the same fused solution.

That status flag is believed to reflect the computer's own uncertainty estimate, not a comparison with any Earth model, so this probably did not shape the outcome. It has not been shown.

An earlier study removed the alignment requirement on the 29 files with the longest continuous GPS and IMU support. It kept every other rule and asked for ten minutes and 50 km. It recovered five stretches, and all five were already among the 53. Under that ten-minute rule the flag excluded nothing extra. At the time of the review, the four-minute, 700 km/hour rule still needed testing across all 232 files. [Alignment ablation](../ilvis0-alignment-ablation/RESULT.md) · [Comparison with the strict screen](../ilvis0-alignment-ablation/COMPARISON.md) A receiver-only screen also found possible stretches in 84 of the blocked files. [Archive guide](../ILVIS0.md)

**Since run.** The published rule was repeated on all 232 files without the alignment requirement. It reproduced all 53 stretches and found 16 more intervals, 114.9 minutes in total. All 16 come from a second recorder on the 2011 and 2015 flights whose navigation computer never reported alignment. Fourteen overlap a published stretch from the main recorder on the same flight. The other two add 14.2 minutes of flight time. Profiled with GPS alone, 14 of the 16 fall inside the range of the published stretches. [Selection repeat](../ilvis0-highspeed-alignment-ablation/RESULT.md) · [GPS-only motion](../ilvis0-highspeed-alignment-ablation/RECEIVER_MOTION_RESULT.md)

All 16 intervals were subsequently fitted. Of 128 primary–repeat pairs, 77 met the convergence, cost and predicted-track checks. Only the overlapping recording on 24 September 2015 passed all eight model and processing combinations and favored the globe. Both additional flight legs remain unresolved, so this check supplies no independent confirmation on new flight time. [Primary and repeat results](../ilvis0-recovered-fits/RESULT.md)

*Corrected 25 November 2026. The first version of this page said the earlier study had found five additional stretches that were never fitted. They are five of the 53 and were fitted with the rest.*

### S3. The disc was rarely given the background field

**Severity: medium to high. Threat: "the globe got two tries and the disc got one."**

The globe is fitted with and without the background rotation field, and the better one is compared with the disc. The disc is fitted without the field only (`analysis/lll/ilvis0_exploratory.py:19`). The code for a disc with the field exists (`analysis/lll/ilvis0_native.c:40`), and it was used in the matched forecasts on 4 of 27 groups.

The public headline compares globe with flat, and that framing is sound. A reader can still ask whether the disc loses because of its shape or because it was denied the field. Running the disc with the field on all 53 stretches would answer that.

**Since run.** The disc was fitted with the field on all 53 stretches under both processing assumptions, at the published 1°/hour limit. On the 52 stretches with a result the globe's cost stayed lower by at least 42 times, and by at least 318 times on the 18 stretches where both disc fits met the stopping check. One stretch has no result. At that limit, the missing field does not explain the disc's poor fit. [Disc with the field](../ilvis0-stretch-checks/DISC_FIELD_RESULT.md)

### S4. The losing fits are not meaningful numbers

**Severity: medium. Threat: to any sentence that ranks the two losing candidates.**

The zero-field globe and the disc do not fit. Their best attempts typically rest against 15 or 16 of the 26 permitted limits, and as many as 18 (the winning globe typically rests against 3). In 33 of 53 stretches the disc's best fit points the aircraft's nose more than 20° further from its direction of travel than the globe fit does, often by 60° to 120°. A real aircraft does not fly sideways. `audit_costs.py`, `audit_offsets.py`

So the statement "comparing just the two zero-field fits, the disc had lower cost on 18 stretches" compares two failed fits. Which one fails less depends on the size of the permitted limits and on flight direction. It says nothing about shape.

### S5. The second "processing assumption" is not neutral

**Severity: medium.**

The second processing case lets a fraction of the standard Earth rate be treated as already removed by the instrument. For the globe with the field this is a reasonable hypothesis: the fits used a fraction of 0 on 30 stretches and between 0.01 and 0.17 on the other 23, never more.

For candidates with no field, the same setting adds a rotation of the *opposite* sign (`analysis/lll/ilvis0_tangent.cpp:73`). The disc uses it: a fraction of 0.6 or more on 24 stretches, lowering its cost by up to 12.6 times. It does this by combining the extra rotation with an impossible heading. The disc still loses every stretch. `audit_parameters.py`

This error favours the disc, so it does not weaken the main result. It does mean "under both processing assumptions" should not be described as the same physics under two instrument settings.

### S6. Coverage is narrower than the counts suggest

**Severity: medium.**

The 27 recording groups are 27 flight dates. `audit_costs.py`

| Property | Count of 53 stretches |
| --- | ---: |
| From September and October 2015 | 38 |
| From 2009, 2010, 2011 | 8, 4, 3 |
| Southern Hemisphere, 56°S to 64°S | 49 |
| Northern Hemisphere, 42°N to 75°N | 4 |
| Southern stretches on courses from 106° to 213° | 49 |
| IMU type 21 | 51 |

In 2015 three recorders flew on the same aircraft, and ten pairs of selected stretches overlap in time. In practice the evidence is one flight geometry, southbound legs over the Southern Ocean, repeated on many days, plus four Arctic legs that carry most of the variety in heading and latitude.

### S7. The winning fit also presses on three limits

**Severity: medium to low.**

Under the globe with the field, the vertical gyro offset sits on its limit in 42 stretches, the vertical gyro scale in 48 and the gravity adjustment in 42. The signs are mixed, even between consecutive legs on one flight, so this is not a steady instrument error. Something in the heading and vertical channels is not modelled.

One candidate: gravity is a single constant, 9.81 m/s², for every candidate (`analysis/tests/ilvis0_segment_worker.py:341`). It does not change with latitude or height along the leg, and local gravity variations are ignored. This affects every candidate equally.

### S8. The unit conversion for the main IMU type is weakly supported

**Severity: medium to low. Unsupported, not shown to be biased.**

The factors that turn raw counts into angles and velocities were found by matching the instrument's own fused solution. No manufacturer table was located. Of the 51 stretches on IMU type 21, 20 pass both decoder checks; 14 fail the per-file check, each on the accelerometer side. [Archive guide](../ILVIS0.md)

The fit lets accelerometer scale vary by 15% and gyro scale by 2%, so errors of that size are absorbed. A gyro scale error large enough to matter would hurt the globe fits, which are the ones that work.

### S9 to S12. Smaller points

- **S9. The decision rule has no margin.** Any lower cost counts as a preference, and a fit resting on its limits counts the same as one that is not (`analysis/lll/ilvis0_shape.py:198`). In practice the smallest margin is 71 times, so no result turns on this.
- **S10. The thresholds were set after earlier trial fits.** Four minutes and 700 km/hour were chosen after exploratory fits on other files. The methodology page already says so. The selection code reads no fit output.
- **S11. Timing.** The time-base check tolerates 2 seconds, and only 12 of 53 stretches carry the tighter 1-millisecond cross-check. Fits use a fixed 5 ms per sample. A whole-second error would show as a large misfit in every candidate.
- **S12. Costs are not calibrated.** The weights assume about 1 m horizontal and 3 m vertical GPS error with 60-second correlation, and were never refitted under the looser alternative. The costs rank candidates. They are not probabilities, and fit quality should also be stated in metres.

### Not established

- Whether the whole-stretch comparison returns "disc" when given measurements generated on a disc. A known-answer test of that kind exists for the forecast method. It fitted all four candidates to 24-second flights generated under each one, and every fit of the true candidate passed. No such test was found for the whole-stretch comparison. [Generated test flights](../ilvis0-measurement-contribution/MATCHED_GENERATED_RESULT.md)

  **Since run.** GPS tracks of known origin were made on four stretches and fitted by the globe and both discs at 3 and 10°/hour: 72 fits. The comparison did return a disc on all 16 tracks a disc made, and the globe on all 8 the globe made. In one case the wrong disc of the two came first. A failure named in the plan also occurred: the discs' own fits got back to the known answer in only 4 of 16 cases, against 8 of 8 for the globe, and stopped at up to 33 times the known cost. The disc costs in the published comparison are therefore upper limits. A follow-up repeated each origin's own fit for up to five rounds from three starts. Five rounds recovered 23 of 24 cases, one short of the rule fixed in advance, so no longer search has been adopted and the disc costs remain upper limits. A second follow-up repeated the fit until its own stopping check was met, on those 24 cases and 45 new ones. It recovered 68 of 69 cases, but one search met the stopping check at 1.13 times the known cost, so that rule was not adopted either. [Known-answer result](../ilvis0-known-answer/RESULT.md) · [Repeated search](../ilvis0-known-answer-search/RESULT.md) · [Search to the stopping check](../ilvis0-known-answer-finish/RESULT.md)
- Whether the retained files hold stationary minutes on the ground before take-off. Those would allow a direct check of the rotation rate at different latitudes.
- Whether raw increments were corrected inside the instrument before logging. Any removal of Earth rate would count against the reported result.

## Findings on the public wording

- **Headline.** Changed to state the shape comparison directly: 53 of 53 stretches favored a globe over the tested flat disc.
- **The "18 stretches" sentence.** Removed from the homepage and qualified on the status page, for the reason in S4.
- **Coverage.** One sentence added to the homepage describing where and when the stretches were flown (S6).
- **Gyro offsets.** The fitted offsets and their independence from speed are now stated, since they answer the most natural objection (S1).
- **Accurate as written:** the eight degrees per hour figure, the three gyro plots and their captions, the statement that the 53 stretches are not independent flights, and the limits on what seven ESA groups can establish.

## Work this review did not do

- It ran no new fits, so S1, S3 and S7 are diagnosed, not resolved.
- It did not run the full test suite or the verifiers that read the reserved ESA recordings.
- The [security review](SECURITY.md) covers 13 findings. Eleven now have source fixes and two are reduced. The Android location change still needs distribution to existing users.

## What can be done without new outside data

The earlier plan waited on documents from other groups to bound aircraft errors at the millimetre level. That requirement comes from a fine satellite-range score on one two-minute ESA development comparison, where aircraft range error would need to stay near 2 mm. The position comparison between the three candidates is far coarser. In the two complete settings on the ESA development flight, the withheld horizontal errors were 5.18 m for the globe with the field, 2,590 m for the zero-field globe and 3,997 m for the disc. In the other two settings the disc fits did not converge. [ESA matched forecasts](../prediction-observed-development/ESA_400_120_MODEL_MATRIX_INTERPRETATION.md)

The proposed checks and their subsequent results are listed below.

| Check | What it settles | Needs |
| --- | --- | --- |
| **1. Repeat the selection across all 232 files without the alignment requirement**, with every other published rule unchanged. | S2. The flag excluded 16 otherwise eligible intervals, including two on additional flight legs. Both additional legs remained unresolved after fitting. [Selection](../ilvis0-highspeed-alignment-ablation/RESULT.md) · [Fits](../ilvis0-recovered-fits/RESULT.md) | Completed the selection scan, GPS motion check and separate 256-fit comparison. |
| **2. Wider gyro-offset allowances** (3, 10 and 30°/hour) on one stretch per flight date, for the globe and the disc. | S1. Shows the offset a disc needs and whether it follows speed and heading as a globe predicts. **Done:** at 10°/hour and above the disc matches the globe near the North Pole, using offsets that follow the globe's turning, and not in the south. [Result](../ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md) | About 160 fits. |
| **3. Disc with the field on all 53 stretches.** | S3. **Done:** the globe's cost stayed at least 42 times lower on the 52 stretches with a result. [Result](../ilvis0-stretch-checks/DISC_FIELD_RESULT.md) | About 106 fits. |
| **4. Aircraft records for the other 2011 and 2015 flights.** The separate one-second attitude record used for one stretch (flight RF04) is published for every flight in both campaigns. | Extends the independent motion check from 1 stretch to 32. The 2015 records stop on 22 October, so nine more stretches are not covered. **Done:** [result](../ncar-aircraft-records/MOTION_MATCH_RESULT.md). | A data order from NCAR; no fits. |
| **5. Measure instead of compare.** Fit the rotation rate and the curvature freely and report an Earth radius and a rotation rate with their spread across flight dates. | Turns a tally into a measurement. Brings forward roadmap item R01. **Tested first on tracks made from known values:** every search got back to the known cost, but only the size, at 3°/hour, qualified for measurement under the rule fixed in advance. The rotation rate could not be judged. [Result](../ilvis0-measured-globe-known-answer/RESULT.md) **The size was then measured on 27 real stretches:** it is reported on 14, with a median of 1.019 times the standard size and a range of 0.971 to 1.035. The sizes scatter about three times wider than on the made tracks. [Size result](../ilvis0-measured-size/RESULT.md) | New fitting code; larger. |
| **6. ESA confirmation on position error.** The proposed complete-case rule abstains on the development flight. Even where the rankings were wide apart, the preferred globe had only 4.82 m of horizontal RMS headroom. [Position-rule assessment](ESA_POSITION_RULE.md) | Independent aircraft and instrument. | Independently supported aircraft error limits and calibrated group tests. All seven reserved groups remain sealed. |
| **7. A wider NASA selection** using receiver data only. Of the 49 candidates found across 83 distinct recordings, 11 additional stretches fell inside the published GPS motion range. [Selection](../ilvis0-receiver-highspeed/RESULT.md) | All 11 passed the installation and timing checks. The 88 parameter checks found 8 to 19 weak settings per check. [Audit results](../ilvis0-receiver-information/RESULT.md) | Selection, audit and fits complete. 34 of 88 model and processing pairs passed the repeat checks. Of the 11 stretches, 11 remained unresolved. [Fit results](../ilvis0-receiver-fits/RESULT.md) |

Fit times were not measured in this review. Timing one fit first would turn the counts above into hours.

## Reproducing this review

From the repository root. Each script reads published tables only.

```sh
~/venv/bin/python docs/red-team-20261125/audit_costs.py docs/ilvis0-current-findings-20261015/stretch-analytics.csv
~/venv/bin/python docs/red-team-20261125/audit_parameters.py docs/ilvis0-current-findings-20261015/stretch-analytics.csv docs/ilvis0-current-findings-20261015/fit-analytics.csv
~/venv/bin/python docs/red-team-20261125/audit_offsets.py docs/ilvis0-current-findings-20261015/stretch-analytics.csv docs/ilvis0-current-findings-20261015/fit-analytics.csv
~/venv/bin/python docs/red-team-20261125/audit_attempts.py docs/ilvis0-current-findings-20261015/fit-analytics.csv
~/venv/bin/python docs/red-team-20261125/audit_selection.py docs/ilvis0-highspeed-segments-20261008/files.csv
```

Checks that passed:

```sh
~/venv/bin/python docs/build_current_status.py --check
~/venv/bin/python docs/paper-development-dataset-v2/build_dataset.py --check-public
env PYTHONPATH=analysis ~/venv/bin/python -m lll.ilvis0_group_zero_field check
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py --threads 1 -- ~/venv/bin/python -m lll.ilvis0_group_evidence_current check
env PYTHONPATH=analysis ~/venv/bin/python -m lll.esa_group_evidence check
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py --threads 1 -- ~/venv/bin/python -m pytest -q analysis/tests/test_applanix.py analysis/tests/test_ilvis0_forward.py analysis/tests/test_ilvis0_exploratory.py analysis/tests/test_ilvis0_shape.py analysis/tests/test_ilvis0_segments.py analysis/tests/test_ilvis0_segment_worker.py
```

[Current findings](../CURRENT_STATUS.md) · [Method](../METHODOLOGY.md) · [Next steps](../NEXT_STEPS.md) · [Study index](../STUDIES.md)
