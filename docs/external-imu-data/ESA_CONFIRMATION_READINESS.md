# Position error limits for the reserved ESA flights

The seven flight groups have a reproducible selection of GPS and inertial timestamps. The metadata preflight verified the same seven groups and 120 withheld GPS reports after either 400 or 800 training reports. Its cohort SHA-256 is `2bd143a0b3d3c25cc727bc2c623eaf3cf196f83d1e2c0fcb697a55d5f29c2851`. The checks below used forecasts already published for development flight 187 and reserved-group metadata. They read zero reserved outcomes. [Metadata preflight](ESA_CONFIRMATION_PREFLIGHT.md)

## What the absolute position limits allow

The two complete processing settings had the same preferred globe forecasts to the precision shown. The table gives the fixed accuracy limit minus the measured error in metres, using the primary selected on training cost in each setting.

| Error measure | Limit | Room on 400 training reports | Room on 120 withheld reports |
| --- | ---: | ---: | ---: |
| Horizontal RMS | 10 | 8.12 | 4.82 |
| Vertical RMS | 30 | 29.49 | 29.29 |
| Maximum horizontal | 50 | 46.47 | 43.06 |
| Maximum absolute height | 150 | 149.15 | 149.15 |

For a fixed forecast and a uniform bound on the receiver's horizontal error at every epoch, the tightest margin over these checks is **4.82 m**. For height it is **29.29 m**. These are margins on this development flight. An error in the training observations can also change the fitted forecast itself. The two settings that assumed zero onboard removal each lacked a converged disc primary, so the full four-setting decision abstains on flight 187 even with zero added receiver error. [Development results](../prediction-observed-development/ESA_400_120_MODEL_MATRIX_RESULT.json) · [Accuracy limits](../prediction-observed-development/ESA_400_120_MODEL_MATRIX_PLAN.md) · [Decision rule assessment](../red-team-20261125/ESA_POSITION_RULE.md)

To reproduce the margins, take the two complete settings and each preferred model's training-selected primary in the published development results. Verify the saved forecast against its listed SHA-256. Use the development report's `receiver_errors` and `sections(errors, 400)` on the same first 520 positions. Subtract each section's RMS and maximum errors from the four limits above. [Report implementation](../../analysis/lll/esa_rolling_origin_400_model_matrix_report.py)

## What still prevents confirmation

### Which records could establish an aircraft error bound?

On 6 July 2023, the 120 withheld reports in the development comparison ran from 11:56:37 to 11:58:36 UTC. Their horizontal speed was 73.36 m/s RMS. At that speed a constant 66 ms time offset alone would produce about 4.82 m RMS of along-track displacement to first order. This gives the scale for matching an independent reference to the aircraft clock. It estimates neither the actual clock error nor a tolerance for the seven reserved flights. To reproduce it, take rows 401–520 (counting from one) of the opened development parent's 800-report training file, average the squared north and east speeds added together, and take the square root. The parent manifest and training data are hash-bound by the [development report](../prediction-observed-development/ESA_400_120_MODEL_MATRIX_RESULT.json).

| Candidate reference | What it establishes on this campaign |
| --- | --- |
| A GPS-only precise point positioning solution | It omits the inertial measurements and is useful for checking their processing. All three aircraft receivers used the same roof antenna, so agreement alone leaves antenna-local error unbounded. The integrated navigation solution also uses the iMAR measurements. [Campaign instruments and processing](https://essd.copernicus.org/articles/17/1667/2025/#section3.2) |
| A ground receiver or measurements on the apron | The Nuuk comparison covers 120 seconds on the ground. It measures aircraft-minus-station range disagreement during that stop. It supplies no upper bound on the position error of a climbing aircraft. [Nuuk result](../prediction-observed-development/ESA_APRON_IMU_OVERLAP_RESULT.md) |
| An independent in-flight trajectory with documented accuracy | Compare positions at the same time, physical point and coordinate datum. Add the reference's own uncertainty and the effects of clock and antenna-offset uncertainty to the measured disagreement. This can bound horizontal and vertical position errors if the reference and its bounds cover the scored interval. |
| Time-tagged GIRAFE platform orientation or surveyed installation offsets | These could bound how instrument motion or the separation of the sensor and antenna changes the comparison. They address particular error terms. Absolute aircraft position still needs independent support. [Platform record](ESA_GIRAFE_187.md) · [Installation evidence](ESA_INSTRUMENT_PROVENANCE.md) |

For an independent trajectory, use the same RMS or maximum norm on both disagreement and reference uncertainty. Their sum bounds the aircraft receiver error by the triangle inequality, even for persistent errors. Count each timing and installation contribution once. Compare the resulting bounds against the training and withheld margins separately. Errors in training can also move the fitted forecast and need propagation through the prediction rule. The published flight-group rule still requires independent calibration across the reserved conditions. [Position rule](../red-team-20261125/ESA_POSITION_RULE.md) · [Reserved training conditions](ESA_CONFIRMATION_TRAINING_PROFILE_RESULT.md)

### Search for a reference on flight 187

Appendix A of the ESA final report lists three processed aircraft trajectories for 6 July 2023. Table 11 identifies the Javad, Septentrio and NovAtel solutions at 2, 5 and 1 Hz. All three used the same roof antenna and precise orbit and clock products. Table 9 lists no portable airport base-station file for 187a or 187b. The permanent Nuuk stations used in earlier work remain available. The iMAR and GIRAFE Level 1 files in Table 13 give positions at different instrument locations from the combined navigation solution. These products provide comparisons between receivers and checks on coordinate transformations. They leave aircraft-local error shared by the solutions unresolved. [ESA final report, §§7.1–7.2](https://earth.esa.int/eogateway/documents/d/earth-online/airquantumgrav-final-report) · [Campaign methods](https://essd.copernicus.org/articles/17/1667/2025/#section3.2)

An external flight track would need its position source, timing and uncertainty for 11:56:37–11:58:36 UTC. Public ADS-B positions normally rebroadcast the aircraft's own navigation readings. A ground-derived position could provide a separate measurement if its coverage and errors were documented. The public sources checked supplied no such track for this interval. The requested platform and installation records remain relevant. [OpenSky data description](https://opensky-network.org/about/faq) · [Flight 187 platform evidence](ESA_GIRAFE_187.md)

### Transfer to the seven reserved flights

All seven reserved groups have worse median satellite geometry than the development recording over both training lengths. Five have higher 95th-percentile course-change rates over 400 reports, and six over 800. The range of conditions matters when transferring bounds on position and motion. All groups used the same mounted inertial instrument, and the two aircraft GPS receivers shared a roof antenna. Agreement between them cannot bound an error they share. [Instrument and profile checks](ESA_INSTRUMENT_PROVENANCE.md) · [Development aircraft measurements](ESA_GIRAFE_187.md)

The remaining work is to justify aircraft horizontal and vertical errors, including shared error and its effect on training, verify a forecast across those conditions, and calibrate the complete rule for deciding from seven flight groups. Then fix the training length, absolute accuracy tests, required group count and treatment of missing or inconclusive groups before scoring. The existing aggregation tests check how group results combine once valid per-group tests are available. [Forecast requirements](../PREDICTION_VALIDATION.md) · [Flight-group decision](../FLIGHT_GROUP_DECISION.md)
