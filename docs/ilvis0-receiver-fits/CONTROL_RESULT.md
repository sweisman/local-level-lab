# How close were the saved searches to the track that generated the data?

Fourteen of 15 last rounds recovered the cost by the earlier rule, which allowed up to 10% above the cost at the generating settings. On **none of the 15** did the predicted track come within one centimetre RMS of the noise-free trajectory on all three axes. In each case the fitter saw a track with noise added. Across cases, the largest of the three axis errors ranged from 6.8 to 33.7 cm.

| Generating model | Searches at 1°/hour | Last round recovered the cost | Range of largest axis RMS error |
| --- | ---: | ---: | ---: |
| Globe with the specified field | 5 | 5 | 6.8–33.7 cm |
| Stationary disc | 5 | 4 | 7.5–33.7 cm |
| Disc with the specified field | 5 | 5 | 6.8–33.5 cm |

Twelve searches had distinct first and last rounds. One met both the cost and centimetre agreement limits between rounds. On that globe track, made from the 24 September 2015 stretch, the forecasts agreed within two micrometres RMS per axis. Both were about 24.6 cm from the generating track in height, and neither round passed its stopping check. Three other searches finished in a single round and supplied no between-round comparison. These were continued searches from one starting point. They illustrate why agreement on cost or track cannot establish centimetre accuracy on a real flight.

## Evidence record

The original worker made all 42 predictions. On all 15 tasks it reproduced the noisy track hash and the generating and endpoint costs, wrote the trajectory comparison, and then returned an incomplete completion record. The runner recorded 15 failures and sealed each saved comparison. That campaign ended before any observed fit. A separate readback verified all 15 receipts, charges, identities, cost comparisons, and artifact hashes using zero new predictions. The original failures remain recorded. [Original outcomes](control-result.json) · [Verified measurements for all 15 searches](verified-replays.json) · [Readback conditions](CORRECTION.md)

[Fixed replay plan](PLAN.md#check-against-tracks-with-a-known-origin) · [Selected endpoints and generating costs](control-endpoints.json) · [Earlier searches](../ilvis0-known-answer-finish/RESULT.md)
