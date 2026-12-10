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

All seven reserved groups have worse median satellite geometry than the development recording over both training lengths. Five have higher 95th-percentile course-change rates over 400 reports, and six over 800. The range of conditions matters when transferring bounds on position and motion. All groups used the same mounted inertial instrument, and the two aircraft GPS receivers shared a roof antenna. Agreement between them cannot bound an error they share. [Instrument and profile checks](ESA_INSTRUMENT_PROVENANCE.md) · [Development aircraft measurements](ESA_GIRAFE_187.md)

The remaining work is to justify aircraft horizontal and vertical errors, including shared error and its effect on training, verify a forecast across those conditions, and calibrate the complete rule for deciding from seven flight groups. Then fix the training length, absolute accuracy tests, required group count and treatment of missing or inconclusive groups before scoring. The existing aggregation tests check how group results combine once valid per-group tests are available. [Forecast requirements](../PREDICTION_VALIDATION.md) · [Flight-group decision](../FLIGHT_GROUP_DECISION.md)
