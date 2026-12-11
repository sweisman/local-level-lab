# Timing changes the direction of the pitch difference between two NASA recorders

On 24 October 2009, two instruments recorded 660.69 seconds of the same flight. With both recorders on their logged times, all four comparisons favored a falling difference in pitch rate. With the time shift chosen from the first half of the recording, three favored a rising difference and one still favored a falling difference. The fixed rule required the same direction throughout, so the follow-up on tracks with a known answer did not qualify. [Plan published before the run](PLAN.md)

This flight had the largest cost reduction in the earlier size study. The reported radius was 1.035 times the standard radius, and the cost fell by 31.9% when size, turning and field were freed. The earlier standard fit missed its stopping check. The paired readings leave the cause of that reduction open. [Size-study results](../ilvis0-measured-size-diagnosis/RESULT.md)

## What changed when the clocks were aligned?

The first half supplied the relative mounting rotation, constant rate offset and choice of time shift. The second half supplied five complete one-minute averages per setting. We compared those averages with a constant pitch difference and with rising and falling differences spanning 0.2°/hour across the full overlap. The table also gives the mean pitch difference over the later half after removing the earlier offset, measured as IMU8 minus the aligned IMU21. A positive shift uses later IMU21 packets.

| Packet clock | Window | Earlier-selected shift | Trend at zero shift | Mean at zero (°/hour) | Trend at selected shift | Mean at selected shift (°/hour) |
| --- | ---: | ---: | --- | ---: | --- | ---: |
| Nominal 200 Hz | 0.25 s | +5 ms | Falling | −0.629 | Rising | −1.035 |
| Nominal 200 Hz | 1 s | 0 ms | Falling | −0.536 | Falling | −0.536 |
| Elapsed header time | 0.25 s | −10 ms | Falling | −0.635 | Rising | +0.506 |
| Elapsed header time | 1 s | −5 ms | Falling | −0.687 | Rising | +0.238 |

The direction within the five minutes and the change in mean between flight halves answer different questions. In the first row the minute averages favored a rise under the selected shift, while the later mean was lower than the earlier reference. The one-second nominal comparison selected zero shift, so its two columns use identical readings. All settings reuse the same flight.

Both instruments logged zero mounting angles under the inferred legacy installation format. The additional rotations estimated on the earlier data ranged from 1.36° to 1.81° across settings and alignments. A relative alignment can absorb timing, mounting and processing differences. An error shared by both instruments cancels in their difference.

## Evidence and reproduction

The single task completed all 500 planned operations with zero execution errors, Earth-model fits or reserved ESA reads. The [full measurements](result.json) include all five minute values in every comparison, all three trend discrepancies, the earlier shift curves and source hashes. The [task receipt](task-receipt.json) binds the measurements, allowance and outcome. The [input layout](layout.json.gz) identifies both originals.

From the repository root, this command prints the trend preferred by the five minute averages under each alignment. It uses only the published measurements.

```sh
jq -r '.comparison.rows[] | [.clock, .width_s, .clock_comparison.shift_s, .minutes.alignments.zero.preferred, .minutes.alignments.shifted.preferred] | @tsv' docs/ilvis0-radius-recorder/result.json
```
