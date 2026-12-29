# Project report: testing Earth's curvature with aircraft survey recordings

*Local Level Lab. Report of the completed analysis programme, 29 December 2026. It will be revised if further aircraft records become available.*

## Summary

An aircraft flying level over a globe must turn slowly, because the direction of local down changes along its route. At 900 km/h the turn is about eight degrees per hour. This project tested that prediction on recordings from NASA's Operation IceBridge survey flights.

An **IMU (inertial measurement unit)** contains gyroscopes, which record turning, and accelerometers, which record acceleration. For each selected stretch of flight we reconstructed the aircraft's path from the recorded IMU measurements, once under a globe model and once under a flat-disc model. We then compared each reconstructed path with the separate GPS record.

- **Shape.** On all 53 selected stretches, the globe reconstruction matched GPS more closely than the tested flat disc. The stretches total 424.3 minutes and fall into 27 groups of related recordings.
- **Wider selections.** Of 27 further stretches tested under stricter repeat rules, one passed every check and favored the globe. The other 26 are unresolved.
- **Size and rotation.** The recordings did not give a precise measurement of the globe's size, or a free measurement of its background rotation.
- **Confirmation.** No independent flight has confirmed the result. Seven European Space Agency (ESA) flight groups stay reserved and unscored.

These are fitted model preferences. Their statistical significance has not been calibrated.

## The prediction

Hold a pencil tangent to a ball and slide it along the surface. To keep it tangent, you have to turn it. A level flight over a globe does the same. The aircraft keeps the same angle to the local horizon while its orientation in space changes.

![Two level aircraft tangent to a curved surface. Their local down directions point toward the same centre. On a flat surface those directions are parallel.](img/local-down.svg)

The turn in radians is distance divided by radius. At 900 km/h over a sphere of radius 6,371 km, that gives about 8.1° per hour, or 0.54° in four minutes. Over a flat surface the directions of local down stay parallel, and this turn is absent.

A gyro that always reads a little high or low can imitate the effect on one short, steady leg. The predicted turn changes with speed. A constant instrument offset does not. Real aircraft also bank, climb and change course, so a pitch record alone cannot settle the comparison. The models have to account for the whole motion. [How the measurement works](METHODOLOGY.md)

## The recordings

NASA's [ILVIS0 archive](https://nsidc.org/data/ilvis0/versions/1) holds instrument recordings from aircraft that mapped ice with lidar. Each file contains three kinds of record.

| Recorded stream | Use in this project |
| --- | --- |
| IMU increments: small changes in angle and velocity | The measurements under test. |
| Primary GPS receiver positions and times | The route, and the reference each reconstructed path is compared with. |
| The instrument's own combined navigation solution | Checking the file decoding and screening for steady flight. It already uses globe equations, so it never counts as evidence. |

We checked all 232 files. The selection rule kept every interval of at least four minutes with a GPS ground speed of 700 km/h or more throughout, in a file where the navigation computer reported full alignment. Earlier exploratory fits preceded this rule. The published comparison used the same 53 stretches throughout. [Selection rule](ilvis0-highspeed-segments-20261008/ELIGIBILITY.md) · [All 53 stretches](ilvis0-current-findings-20261015/STRETCHES.md) · [Archive and instrument guide](ILVIS0.md)

Forty-nine stretches are in the Southern Hemisphere and four in the Northern. Most follow similar routes over the Southern Ocean. Two recorders on one aircraft see much of the same motion, so related stretches are counted together in 27 groups. These are not 27 verified independent flights. [Recording groups](analysis-provenance/NASA_GROUP_EVIDENCE.md)

A separate ESA survey program, flown with a different aircraft and IMU, supplied one development flight. Seven other ESA flight groups are held back for confirmation. [Additional data sources](external-imu-data/README.md)

## The models compared

| Candidate | What the calculation includes |
| --- | --- |
| Globe with the specified background field | Motion over a curved surface, and a prescribed pattern of angular rate that depends on latitude and direction. |
| Globe with zero background field | Motion over the same curved surface, with the field set to zero. |
| Stationary flat disc | A disc centred on the North Pole with a 6,371 km scale, gravity at right angles to the disc, and zero background field. |

The labels “rotating globe” and “still globe” used elsewhere on this site refer to the first two rows. They name the tested equations. The size and direction of the background field are supplied to the calculation. The comparison does not measure them or identify their cause.

Each candidate reconstructs the flight from the same recorded increments. The fit adjusts the permitted calibration and starting-motion settings, with the same limits for every candidate. Each gyro was allowed a constant offset of up to 1° per hour in either direction. Every candidate was fitted twice. One case assumes the instrument removed none of the background field before recording. The other allows it to have removed a common fraction.

A fit's **cost** is the weighted sum of squared differences between the reconstructed path and the recorded GPS positions. Lower means a closer match.

## Findings

### 1. The gyro record on its own

These graphs add up the recorded turning around the aircraft's pitch axis. Each thin line is one stretch and the thick line is the median. Downward means accumulated nose-down turning, which an aircraft can do while staying level with the local horizon.

![Recorded pitch motion across 53 stretches. All 53 traces finish on the nose-down side of zero.](ilvis0-gyro-overview/raw-pitch.png)

All 53 traces finish nose-down. Aircraft maneuvers and background rotation both contribute. [Recordings and plotted values](ilvis0-gyro-overview/README.md)

![All 53 traces still finish nose-down after the expected background rotation is subtracted.](ilvis0-background-subtracted/background-subtracted.png)

All 53 still finish nose-down after the specified background field is subtracted, using GPS latitude and direction of travel. [The calculation](ilvis0-background-subtracted/README.md)

![All 52 stretches with complete maneuver estimates finish nose-down after both corrections.](ilvis0-motion-subtracted/motion-subtracted.png)

All 52 stretches with complete estimates finish nose-down after estimated maneuvers are also subtracted. Those estimates come from the instrument's navigation solution, which already uses a globe model. This graph illustrates the pattern and is not part of the shape comparison. [Method and the missing trace](ilvis0-motion-subtracted/README.md)

### 2. Globe or disc

The globe with the specified field had the lowest cost on all 53 stretches, under both processing cases. On every stretch the disc's cost was at least 70 times the better globe cost. [Verified findings](CURRENT_STATUS.md)

With the field set to zero for both shapes, the globe cost less on 35 stretches and the disc on 18. Neither zero-field fit describes the recordings well, so that order carries little weight.

An adversarial review on 25 November 2026 set out to break the result. It found no error in the equations or the file decoding that would change it, and it named three weaknesses. All three were then tested, and they appear in findings 4 and 5. [Review of the saved fits](red-team-20261125/README.md)

### 3. Does the procedure favor the globe whatever the data?

We made GPS tracks of known origin on four stretches and ran the same fitting procedure on them. The candidate that made the track had the lowest cost in 23 of 24 cases. The globe never had the lowest cost on a track a disc made.

The check also exposed a weakness. A disc's own fit often stopped short of the known answer, at up to 33 times its cost. The disc costs in finding 2 are therefore upper limits, and the ratios may overstate the gap by an unknown amount. [Known-answer check](ilvis0-known-answer/RESULT.md)

### 4. Could a gyro offset imitate curvature?

Later checks gave the disc the same background field and allowed wider gyro offsets. With 10° per hour or more allowed, that disc came close to the globe's cost on three stretches near the North Pole. It stayed far behind on every southern stretch. [Disc with the field](ilvis0-stretch-checks/DISC_FIELD_RESULT.md) · [Wider gyro offsets](ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md)

### 5. Wider selections

Removing the alignment requirement added 16 stretches from a second recorder. Fourteen overlap flight time already studied. A separate GPS screen found 11 more. These later comparisons required eight pairs of searches per stretch. Each pair had to stop successfully and agree on both cost and path.

| Selection | Stretches | Globe | Disc | Unresolved |
|---|---:|---:|---:|---:|
| Original high-speed sample | 53 | 53 | 0 | 0 |
| Alignment requirement removed | 16 | 1 | 0 | 15 |
| Further GPS selection | 11 | 0 | 0 | 11 |

Unresolved means the comparison could not be judged. It gives neither candidate a win. Of 105 failing pairs, 100 had a search that did not converge. The selections used different checks and share flight time, so a pooled win rate would mislead. [Repeatability study](flight-diagnostics/SELECTION.md)

### 6. How large is the globe?

With the globe's size left free, two searches agreed on 14 of 27 flight dates. Those estimates had a median of 1.019 times the standard size and ran from 0.971 to 1.035. The standard size lies inside the middle half. The estimates scatter about three times wider than the method's errors on made tracks. They do not separate a globe 1.9% larger from the standard one. [Size on real stretches](ilvis0-measured-size/RESULT.md)

Replaying all 27 dates showed where the fit improved. Slow changes in height accounted for 69% of the average improvement. On every date, changing the globe settings first made the slow height error worse, and changing them last made it better. The improvement cannot be assigned to size alone. [Slow changes in height](flight-diagnostics/FOLLOWUP.md) · [Order of adjustments](flight-diagnostics/STEPS.md)

### 7. The background rotation

On all 53 stretches, the globe with the specified field fit better than the globe with zero field, under both processing cases. That field was supplied to the model. In a check on tracks made from known values, a fit with the field's size left free could not be judged at any gyro-offset allowance, so it reports no rotation rate. A joint check on 27 dates also missed its precision target. The project has no qualified method for measuring the field freely, and it makes no comparison of solar and sidereal rates. [Rotation study](ROTATION_FIELD.md)

### 8. Forecasting positions left out of the fit

A fit to earlier GPS positions can be asked to predict later ones. With the same background field for both shapes, the globe had lower forecast error in all four NASA groups tested. It met every fixed position limit in three. On the ESA development flight, two complete comparisons favored the globe and two settings stayed unresolved. All of these were development tests. [NASA forecasts](ilvis0-measurement-contribution/MATCHED_FOUR_GROUP_AUDIT_RESULT.md) · [ESA forecasts](prediction-observed-development/ESA_400_120_MODEL_MATRIX_INTERPRETATION.md)

### 9. Can a search recover a known path?

The last studies asked whether a different search method could recover simulated flights whose true path was known. With exact GPS positions, it recovered the path. With simulated GPS errors, 15 of 20 comparisons repeated, yet none recovered the true path within one centimetre on every axis. On an earlier simulated flight, two searches agreed within 0.003 mm per axis and both missed the known height by 5.27 m (root mean square, the typical size of the error).

Two searches that agree show repeatability. They do not show accuracy. The fitted height followed almost the whole of a constant GPS offset or a steady drift. The plan required all 24 comparisons to pass before widening the test. Four did, so the aircraft analysis keeps its original search and rules. [Simulated flight](flight-diagnostics/SPATIAL.md) · [GPS error components](flight-diagnostics/ERRORS.md)

## What limits the result

- **One disc model.** The result applies to the tested disc. It does not cover every possible flat model.
- **Narrow sampling.** The 53 stretches are fast, steady legs, mostly southbound over the Southern Ocean. Only four are in the Arctic.
- **Assumed instrument limits.** The 1° per hour gyro offset is a modeling assumption. Raw increments cannot show everything the electronics did before recording. With wide offsets the disc comes close on three Arctic stretches.
- **Timing.** On one flight with two recorders, shifting the clock by 5 to 10 milliseconds reversed the apparent pitch trend between them in three of four comparisons. [Paired-recorder check](ilvis0-radius-recorder/RESULT.md)
- **Unfinished searches.** A search can stop while a better solution exists. Cost ratios are upper limits on the gap, and a ratio of costs is not a probability.
- **Unknown absolute accuracy.** On simulated flights the method repeats without recovering the true path. The true path of a real flight is unknown.
- **No calibrated confidence.** No decision rule here has a verified error rate under realistic aircraft errors.
- **No independent confirmation.** The NASA forecasts reuse the original archive. The reserved ESA flights share one IMU with the development flight, and independent limits on the aircraft's own errors are not available.

[Limits in more detail](LIMITATIONS.md)

## What would take the result further

Two things would justify more fits. The first is a method that recovers absolute position on known paths with persistent GPS errors, passes the stopping and repeat checks, and rejects ambiguous answers. The second is an independent bound on aircraft errors, such as higher-rate motion records or antenna installation measurements. Such a bound is what would open the seven reserved ESA groups. [What comes next](NEXT_STEPS.md)

A separate ground experiment with consumer IMUs is in development. It asks a different question and its results are not part of this report. [Ground experiment](STATIONARY.md)

## Check the evidence

The measurements, code and results are open. Failed and unresolved comparisons are kept alongside the passing ones.

[Study index](STUDIES.md) · [Evidence dataset](PAPER_DATASET.md) · [Reproduce a result](REPRODUCIBILITY.md) · [Flight diagnostics](flight-diagnostics/README.md) · [Technical decisions](ANALYSIS_ROADMAP.md)

The airborne measurements come from NASA's Operation IceBridge and from ESA's [AirQuantumGrav and Green Quantum](https://doi.org/10.57780/esa-58c58c5) survey data.
