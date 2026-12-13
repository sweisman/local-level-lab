# Why did the later flight comparisons remain unresolved?

**Most failed because a search did not converge.** Of the 105 pairs that failed, 100 had at least one unsuccessful stop. The other five failed even after both searches met their stopping and replay checks.

Each pair starts two searches from different settings. Each stretch needs all eight pairs to agree. The tests cover four models and two assumptions about what the instrument may have subtracted before recording. These requirements differ from the original 53-stretch comparison.

| First unmet requirement | Recovered 16 | Further GPS 11 |
| --- | ---: | ---: |
| Convergence | 47 | 53 |
| Projected gradient or cost replay after convergence | 0 | 0 |
| Agreement on cost | 1 | 1 |
| Agreement on position after cost agrees | 3 | 0 |
| Passed every check | 77 | 34 |
| **All pairs** | **128** | **88** |

In **90 of the 100** nonconverging pairs at least one search reached its evaluation limit. Longer searches might help some of them. Longer searches alone would leave unexplained the three pairs that agreed on cost but differed by more than a centimetre in position.

## Could we identify promising flights beforehand?

We predicted the fraction of eight passing pairs for each date using the other 26. The simplest prediction was the average across those dates. The second used five dates with similar motion, location and clock behavior. The third also considered how many calibration and starting settings were difficult to distinguish.

| Prediction | Mean absolute error in pass fraction | Mean squared error for all eight passing |
| --- | ---: | ---: |
| Other dates' average | 20.7 percentage points | 0.0385 |
| Five similar dates | 23.5 percentage points | 0.0489 |
| Also consider weak settings | 19.5 percentage points | 0.0489 |

The small improvement for the fraction did not carry over to predicting a complete comparison. Only one of 27 dates passed every pair. All 27 later recordings used instrument type 6, while the original sample used types 8 and 21. Instrument, selection and qualification rules changed together. These results cannot isolate a hardware effect or justify dropping difficult flights.

## Can a single pitch offset explain different flights?

For each of 29 dates we used the other 28 to predict the pitch offset fitted on the omitted date. The table gives mean absolute error in degrees per hour with offsets allowed up to 10°/h. The geometric adjustment accounts for the angular rate associated with the route before learning the common offset. It is a test of how the fitted settings vary.

| Model | Common offset | By instrument type | With route adjustment | Searches meeting stopping check |
| --- | ---: | ---: | ---: | ---: |
| Globe with specified field | 0.075 | 0.077 | 0.075 | 11/29 |
| Stationary disc | 2.803 | 2.989 | 1.053 | 4/29 |
| Disc with specified field | 1.555 | 1.638 | 1.337 | 4/29 |

The route adjustment helped most for the stationary disc. The same ordering held at 30°/h. The globe is the reference for this particular adjustment. Every model had many unfinished searches, so these endpoints cannot establish actual calibration or qualify a new prediction rule. Predicting the offset a fit asks for is a different question from predicting GPS positions.

## Evidence and correction

The [plan](selection-plan.md) and [complete output](selection-results.json) cover both diagnostics. We verified the published endpoints against 432 phase receipts. Both diagnostic tasks completed with zero new fits.

The optional `exhausted` list in the original output counted recorded calls against a nominal limit of 200. A solver can report reaching its limit with only 198 or 199 recorded calls. Use the [corrected list](stops.json) based on termination messages. The original classifications and prediction errors do not depend on that list. [Readback code](../../analysis/lll/flight_stops.py) · [Receiver geography](receiver-summary.json) · [Qualification](selection-qualification.json) · [Tests](selection-tests.xml)

[Results](../CURRENT_STATUS.md) · [Limitations](../LIMITATIONS.md) · [Roadmap](../ANALYSIS_ROADMAP.md)
