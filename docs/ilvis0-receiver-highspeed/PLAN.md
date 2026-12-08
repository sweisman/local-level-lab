# A wider GPS selection on 84 retained file entries

Can the aircraft GPS and the continuity of the instrument recording identify
four-minute high-speed stretches on files excluded from the original fit?
Use all 83 distinct originals in the [84-entry retention list](../ilvis0-retention-84-20261007/inventory.csv).
Count the one byte-identical copy once. Earlier summaries of typical speeds
do not determine which files enter.

Use the existing receiver-only selection. Require at least 700 km/hour at
every matched receiver speed report and no gap longer than two seconds.
Trim ten seconds from each end of a speed run and allow a 0.2-second guard
inside each uninterrupted run of supported raw instrument samples. Split at
timing, status or configuration changes. Require 240 seconds after trimming
and at least 46⅔ km of path supported by sampled speeds. The distance uses
the lower of adjacent speeds over their measured time separation. A partial
second outside those samples contributes no distance. Keep the full
qualifying span. Fused navigation flags and aircraft attitude play no part
in selection. Preserve empty, unsupported and failed files in the count.

For every candidate, apply the [previous GPS motion profile](../ilvis0-highspeed-alignment-ablation/RECEIVER_MOTION_PLAN.md).
Compare the two climb and two course-change measures with the respective
largest values on the 53 published stretches, and minimum speed with their
smallest value. Publish all candidates, including ones outside that range
or with too few positions for a motion profile. Show which overlap an
earlier recovered interval on the same source. Group by recorded date.
The GPS path cannot establish aircraft bank or instrument alignment.

One worker uses one numerical thread. The original allowance is one scan
per distinct file, up to one hour, with zero Earth-model fits and no gyro
residuals. Only interrupted tasks can use the separately charged technical
recovery allowance of two attempts per task and eight interruptions.

[Earlier ten-minute receiver selection](../ilvis0-receiver-raw-inventory/RESULT.md)
