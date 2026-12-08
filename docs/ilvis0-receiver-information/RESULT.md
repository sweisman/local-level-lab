# Installation, timing and information on the 11 additional stretches

11 of 11 stretches passed the installation and timing audit. The study completed 88 of 88 possible derivative checks and ran zero observed fits.

| Flight date and stretch | Installation | Native packets / GPS epochs | Minimum timing margin after latency (s) | Full rank at both cutoffs | Weak settings per check |
| --- | --- | ---: | ---: | ---: | ---: |
| 2010-04-21 · 73767abb | Message 1 | 93,678 / 469 | 0.04498 | 8 / 8 | 12–16 |
| 2009-11-05 · d941bb0b | Message 1 | 92,279 / 462 | 0.04543 | 8 / 8 | 11–19 |
| 2010-11-04 · ca328764 | Message 1 | 92,679 / 464 | 0.04532 | 8 / 8 | 16–18 |
| 2010-11-20 · 5814e7d6 | Message 1 | 92,479 / 463 | 0.04567 | 8 / 8 | 13–19 |
| 2009-10-21 · 649a7e6c | Message 1 | 95,479 / 478 | 0.04609 | 8 / 8 | 10–15 |
| 2012-05-09 · a28e328d | Message 1 | 60,479 / 303 | 0.04514 | 8 / 8 | 13–15 |
| 2009-10-27 · a5ac56cc | Message 1 | 94,079 / 471 | 0.04582 | 8 / 8 | 8–13 |
| 2009-10-29 · f37eaa19 | Message 1 | 93,679 / 469 | 0.04513 | 8 / 8 | 10–13 |
| 2009-10-20 · e6929f67 | Message 1 | 92,279 / 462 | 0.04665 | 8 / 8 | 11–16 |
| 2009-11-04 · ad2500c4 | Message 1 | 93,479 / 468 | 0.04532 | 8 / 8 | 12–18 |
| 2009-10-24 · f33df729 | Message 1 | 92,479 / 463 | 0.04561 | 8 / 8 | 10–14 |

The timing margin is the time left after reserving 0.15 seconds for latency on both clocks. The installation check verified the message in effect at each native packet. Legacy Message 1 mounting angles have an empirically inferred layout.

A setting is counted as weak here when a full normalized unit changes the weighted GPS residual by less than one unit after other settings compensate at the finer cutoff. The assumed GPS errors and the derivatives at one starting point limit the interpretation.

[Fixed plan](PLAN.md) · [Installation details, timing, parameter sensitivities and receipts](result.json)
