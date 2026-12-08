# What moved when the globe's size was left free?

On 27 flight dates, allowing the globe's size, turning and rotation to vary
reduced the cost of matching the recorded GPS positions. The larger reductions
tended to go with larger departures from the standard radius. Several sensor
settings also moved substantially. These saved searches cannot assign a share
of the improvement to radius, a changing sensor offset or any other one cause.

Each date contributes one pair of searches. For each start we calculated the
fractional drop from the standard globe's saved cost and the absolute distance
of the fitted radius multiplier from 1. We averaged each quantity over the two
starts, then compared their ranks across dates. This is an exploratory reading
made after seeing the [published result](../ilvis0-measured-size/RESULT.md).

| Flight dates | Count | Median cost drop | Largest cost drop | Rank correlation of drop with radius departure |
| --- | ---: | ---: | ---: | ---: |
| All | 27 | 7.4% | 31.9% | 0.50 |
| Size reportable under the published rule | 14 | 12.0% | 31.9% | 0.46 |
| Standard globe fit met its stopping check | 9 | 7.5% | 17.0% | −0.20 |
| Standard globe fit missed its stopping check | 18 | 7.3% | 31.9% | 0.72 |

The rankings depend on which dates enter the comparison. Even among the nine
dates where the standard fit met its stopping check, the largest cost drop
exceeds the 4.6% seen on the made tracks. The denominators have different
meanings. For a made track the generating settings give a known cost. For a real
track we have the cost reached by an earlier search with the globe fixed. Its
stopping check cannot establish that it found the lowest possible cost.

## Which other settings moved?

Compared with the standard fits, the median absolute changes in the three
constant gyro offsets were 1.47, 2.70 and 2.33°/hour on the x, y and z axes.
Each fit allowed ±3°/hour on each axis. The y-axis gyro scale and the gravity
adjustment each moved by about two-thirds of its allowed displacement from
zero. We took absolute movements separately for each start before averaging
the pair. These are changes in what the fit asks of a sensor on the same
recording. Its actual offset over time remains unknown.

On 24 dates the two free searches agreed on cost within the published 1%
limit. On those dates the searches disagreed beyond the published tolerance
on size three times, turning seven times and rotation four times. These counts
can overlap. The gravity adjustments at those nearly equal costs differed by a
median 36% of their allowed displacement from zero.

## Do the gap and the difference between groups persist?

Among the 14 reportable midpoints, the nearest sizes on either side of 1 were
0.9917 and 1.0165. Eight of the other 13 midpoints fall inside that gap. The
six reportable dates used to make known-answer tracks had a median of 0.9995,
against 1.0241 for the other eight. Across all nine and 18 dates respectively,
the diagnostic midpoint medians are 1.0044 and 1.0060. Both patterns depend
strongly on applying the reporting rule. The original 14 remain the only
reported sizes.

The [paired results](result.json) list all 27 dates, both starts and all 26
shared settings. The builder reads the closed study's hash-checked searches
and fits nothing. Restore the [released evidence](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files)
and run `python -m lll.ilvis0_measured_size_diagnosis` with the analysis
package installed.
