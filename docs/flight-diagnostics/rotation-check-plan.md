# C08 · Can the measured angular vector predict unseen accelerations?

[Training plan](rotation-link-plan.md) · [Calculation](../../analysis/lll/rotation_pair.py)

Freeze this rule with the two separate inversions, before generating any later measurements. Verify the training report, sealed results, inputs, charges and full rank of both ordinary designs. Require rejection of both deliberately deficient designs. Use every generated condition including failed recovery. This is a test with known answers, no observed pilot.

## Prediction

At eight later crossings of the same point, change both headings and speeds. Use northeast, southwest, southeast, northwest, southwest, northeast, northwest, southeast, at 145, 225, 185, 145, 225, 185, 145 and 225 m/s. Time increases through the split. Generate independent later perturbations from seed 300 plus the repetition index. No later observation enters either inversion or initialization.

Use the gyro estimate to predict additional support per unit mass as twice its cross product with each independently supplied ground velocity. Compare with the later accelerometer vector after subtracting only the zero-field kinematics and the acceleration training estimates of offsets and linear drift. Express both in north, east, down coordinates. Also report errors for reversed and zero angular predictions and the separate acceleration estimate. Use identical training corrections for every prediction. No refitting. Report per-axis and three-dimensional root mean square error. This is a conditional force prediction given the trajectory. It is not a forecast of unknown GPS positions.

Label the two measurements consistent only if their largest component difference is below 1 degree/hour and the gyro-based vector error is below 0.0015 m/s². The latter roughly corresponds to the effect of 1 degree/hour perpendicular to motion at 155 m/s. Both thresholds are software targets, not confidence limits. Compare the label with equality of the generating gyro and acceleration vectors, using the retained gyro rate for the removal case. Matching zeros count as agreement but supply no evidence of a nonzero effect. Count a successful pair only if the label is right and both training recoveries passed. Keep coincident but wrong estimates visible. Do not pool repetitions as independent measurements.

Require all exact pairs to pass, both rank-deficient controls to abstain and all shared-contamination controls to expose a rate error against truth. Report every failure at each perturbation level. In particular a false shared rate passing the agreement check blocks using that check alone as a detector. No generated success supersedes existing precision, calibration or prediction gates.

One worker, one thread, 120 seconds. 72 charged score tasks with eight held-out crossings each. Zero new fits. Use the frozen technical recovery policy of the training phase with no new recovery of completed work.
