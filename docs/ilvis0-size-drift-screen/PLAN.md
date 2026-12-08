# Can three existing control tracks distinguish a changing pitch-gyro offset?

The earlier known-answer study made exactly three tracks with the standard
radius, turning and rotation at the 3°/hour allowance. Its low and high
searches agreed on all three. The largest difference in radius between starts
was 0.0074. These three dates permit a paired comparison with the same
aircraft motion, same GPS positions and same noise in both arms.

This screen checks whether a particular drift is large enough to warrant a
nonlinear search. It uses each of those three stretches, including the one in
the north. It remakes each simulated GPS track and checks its hash against the
two saved searches. The simulated instrument gets an additional pitch-axis
rate that runs linearly from −0.1 to +0.1°/hour, or the reverse, with zero
average over the stretch. We use the middle of each nominal 0.005-second
interval to convert rate to an angular increment. The endpoints are a test
assumption. The original increments and the simulated GPS track are preserved.

At the known generating settings, one prediction gives the unchanged track
and the derivatives of all 29 adjustable settings. Two more predictions use
the two signs of drift. For each sign, approximate the displacement by the
local derivative columns, allowing each setting to move only within its
original range. Compare a standard globe with all 26 instrument and starting
settings free against a globe that also has free size, turning and rotation.
Both use identical GPS error weights. Keep the known noise cost in both
denominators. This estimates how much drift alone could shift the radius and
lower the cost, before the nonlinear fit, the actual noise realization and
its stopping rule enter the comparison.

The screen passes if at least two of three dates have a sign of drift for
which the projected radius moves by at least 0.008 and the cost falls by at
least 4.6% on freeing the three globe settings. These are the typical radius
error and largest cost improvement from the earlier control study. They are
design thresholds for this pilot. They carry no significance level. A
technical error leaves the screen unevaluated. A completed screen below the
threshold closes this pilot at the stated amplitude.

The budget is three tasks, one per date, three charged predictions per task,
one worker, one numerical thread, ten minutes in total and zero model fits.
Each completed task is sealed. This short screen has no extra recovery starts.

[Earlier controls](../ilvis0-measured-globe-known-answer/RESULT.md) ·
[Real-track diagnosis](../ilvis0-measured-size-diagnosis/RESULT.md)
