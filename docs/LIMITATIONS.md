# What can the flights tell us?

A lower fitting cost means that one model reconstructed a path closer to GPS under the stated assumptions. How far we can take that result depends on which flights were included, how the instruments behaved and how well we can recover a known answer.

## Which flights count?

The [original selection](ilvis0-highspeed-segments-20261008/FINDINGS.md) required sustained fast, steady flight and an aligned navigation system. Two recorders on the same aircraft see much of the same motion. The 53 stretches fall into [27 recording groups](analysis-provenance/NASA_GROUP_EVIDENCE.md). Only four stretches are in the Arctic. A long series of similar southbound legs provides limited evidence about other directions.

![Selection diagram. Fourteen recovered stretches overlap original flight time and two cover other legs. The GPS screen found eleven further stretches, including five on dates already represented.](img/selections.svg)

Removing the alignment requirement admitted a second recorder on 16 flights. A separate GPS screen found another 11 intervals. The later comparisons required **eight pairs** of searches per stretch. Each pair had to stop successfully and agree on both cost and path. Earlier stages used different checks. An unresolved result means the comparison could not be judged. It gives neither candidate a win. [Compare the selections](CURRENT_STATUS.md) · [Which checks failed?](flight-diagnostics/SELECTION.md)

## Could instrument errors imitate curvature?

A gyro can have a constant offset, random noise or an offset that changes with time. Their effects accumulate differently. The main comparison allowed each constant offset to reach 1° per hour. That is a modeling assumption. Raw counts preserve the recorded increments but cannot tell us everything the electronics did before recording them.

With a wider allowance and the same background field, the disc came close on three Arctic stretches. A pitch offset can imitate curvature during steady flight. The amount needed depends on speed. A physical explanation would have to account for that pattern across flights. [Offset checks](ilvis0-stretch-checks/GYRO_ALLOWANCE_RESULT.md) · [Slower flights](ilvis0-slower-legs/FIT_RESULT.md)

## Can two searches agree and still be wrong?

Yes. Suppose we know the aircraft's path, add noise to its GPS positions and ask a computer to reconstruct it. A search can reproduce the cost of the original settings while following some of the added noise.

![Illustration of two nearly coincident reconstructed paths displaced from the known path, with scattered GPS measurements.](img/recovery.svg)

In [15 checks with known paths](ilvis0-receiver-fits/CONTROL_RESULT.md), 14 searches recovered the cost under the study rule. All 15 missed the true path by more than one centimetre root mean square on at least one axis. A centimetre of agreement between two solutions measures repeatability. The true path on a real flight is unknown.

Changing the search method left this issue open. With noisy GPS positions on [one simulated flight](flight-diagnostics/SPATIAL.md), two searches passed their stopping checks and agreed within 0.003 mm per axis. Both missed the known height by 5.27 m root mean square. This example uses an assumed error model. It cannot measure the accuracy of the actual aircraft receivers.

[Adding each kind of GPS error separately](flight-diagnostics/ERRORS.md) shows why this matters. The fitted height followed nearly the entire constant offset and steady drift. Removing the mean error made the offset almost disappear, but left roughly a metre of error with drift. A check on changes alone would miss some large absolute errors.

There is another limitation. A search can stop while a better solution still exists. The [disc search checks](ilvis0-known-answer-finish/RESULT.md) show why the reported cost ratios can overstate the gap. A ratio of costs is not a probability.

## Can we measure size or rotation directly?

When size, turning and rotation varied together, only 14 of 27 dates qualified for a size estimate. The accepted estimates scattered more widely than in simulations. Several calibration settings changed too. We cannot yet assign the improvement to curvature alone. [Radius diagnosis](ilvis0-measured-size-diagnosis/RESULT.md)

The [joint calculation](flight-diagnostics/CONTROLS.md) found most of the improvement in height. A [direct replay](flight-diagnostics/FOLLOWUP.md) placed 69% of the mean improvement in the average height error and variations lasting at least a minute. On all 27 dates, changing the globe settings first made this error worse. Changing them last made it better. The [order check](flight-diagnostics/STEPS.md) shows how strongly the settings depend on one another.

The main comparison supplies a background angular rate. Choosing a model with that rate cannot measure its exact value or identify its physical cause. If the instrument removed an unknown field before recording, the retained signal alone cannot separate the two. [Rotation study](ROTATION_FIELD.md)

## What would independent confirmation require?

Forecasting later GPS positions checks whether a fitted model can predict something it did not use. Development flights still influence the design of the test. A confirmation flight must be held apart while the scoring rule and its error limits are developed.

Receivers connected to the same antenna can agree while sharing an error. We lack an independent bound on those aircraft errors. The seven reserved ESA groups remain unscored. [Prediction method](PREDICTION_VALIDATION.md) · [Evidence requirements](external-imu-data/ESA_CONFIRMATION_READINESS.md)

[How the test works](METHODOLOGY.md) · [Results](CURRENT_STATUS.md) · [Research questions](NEXT_STEPS.md)
