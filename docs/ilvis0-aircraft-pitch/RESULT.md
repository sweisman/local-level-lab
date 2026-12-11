# Can the aircraft attitude record detect a small change in pitch-gyro offset?

On six NASA flight dates, we added a known change to the survey gyroscope that measures pitch, the aircraft's nose-up or nose-down rotation. We used the aircraft's own one-second orientation record to try to distinguish a rising offset, a falling offset and the original recording. The method recovered all three on two dates. On the other four, the original recording already looked like a rising or falling offset. The rule fixed before the test required success on every date and setting, so the five proposed flight comparisons did not proceed. [Published plan](PLAN.md) · [Source recordings](../ncar-aircraft-records/README.md)

## What the method could distinguish

The rising change ran from −0.1 to +0.1°/hour over 400 or 500 seconds. The falling change ran the other way. We scored each recording on its own, using two packet clocks, two time shifts and two ways of averaging the readings. Those settings reuse the same six flights.

| Change added to the survey gyro | Called unchanged | Called rising | Called falling | Correct out of 80 |
| --- | ---: | ---: | ---: | ---: |
| None | 32 | 32 | 16 | 32 |
| Rising | 0 | 64 | 16 | 64 |
| Falling | 8 | 24 | 48 | 48 |

The table below gives correct readings out of all settings tried for each change. All 240 readings had a unique closest match.

| Control flight in 2015 | Window lengths (s) | Unchanged | Rising | Falling |
| --- | --- | ---: | ---: | ---: |
| 24 September | 400, 500 | 16/16 | 16/16 | 16/16 |
| 5 October | 400 | 0/8 | 8/8 | 0/8 |
| 7 October | 400, 500 | 0/16 | 0/16 | 16/16 |
| 12 October | 400, 500 | 0/16 | 16/16 | 0/16 |
| 20 October | 400, 500 | 16/16 | 16/16 | 16/16 |
| 22 October | 400 | 0/8 | 8/8 | 0/8 |

Comparing each modified recording with its unchanged copy shows where the method fell short. In all 80 settings the added change moved the estimated trend by the expected amount to within 0.005% of its size. But the apparent trend in the unchanged recordings already ranged from −8.13 to +3.63 times the size of the added change. On an actual flight there is no matching copy with a known offset to subtract. These readings leave the cause of the original pitch difference and its relation to the fitted globe size unresolved. [Earlier paired-recorder result](../ilvis0-radius-recorder/RESULT.md) · [Globe-size diagnosis](../ilvis0-measured-size-diagnosis/RESULT.md)

## Evidence and reproduction

All six date tasks finished with zero execution errors. The study used its 276 planned operations, including 240 classifications. It ran zero Earth-model fits and zero comparisons on the five target flights. The saved measurements include the three scores for every classification. The receipts bind those measurements to the six completed tasks and their recorded charges. [Measurements](result.json) · [Verified receipts](receipts.json)

From the repository root, this command prints the number correct and the total for each change using the saved measurements.

```sh
jq -r '[.dates[].data.rows[]] | group_by(.arm)[] | [.[0].arm, (map(select(.choice == .arm)) | length), length] | @tsv' docs/ilvis0-aircraft-pitch/result.json
```
