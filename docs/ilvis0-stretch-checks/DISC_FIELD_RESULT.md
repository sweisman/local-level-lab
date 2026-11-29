# The disc still fits far worse than the globe when given the same field

The published comparison gave the background rotation field to the globe
only. This check gave the same field to the flat disc on the selected NASA
stretches. On all 52 stretches with a result, the globe's cost stayed lower.
The closest stretch had a disc cost 42 times the globe's. One stretch has no
result. [Fixed plan](DISC_FIELD_PLAN.md) · [Per-stretch table](disc-field.csv)

The **cost** is the sum of squared differences between the GPS positions and
the positions computed from the recorded motion data, after each candidate's
adjustable settings are fitted. Lower is better.

| | No earlier removal | Removal allowed |
| --- | ---: | ---: |
| Stretches fitted | 52 | 52 |
| Stretches with the globe's cost lower | 52 | 52 |
| Disc cost divided by globe cost, smallest | 42 | 42 |
| Disc cost divided by globe cost, median | 5,271 | 4,354 |
| Disc cost divided by globe cost, largest | 139,732 | 116,665 |
| New disc fits that met the stopping check | 28 | 20 |

"Removal allowed" lets a common fraction of the field have been subtracted
before the data were recorded. The globe cost is the lower of the two
published globe fits for the same case. On every stretch that was the globe
with the field. The stopping check is the solver's own test that it has
reached a best point.

- In 13 of the 52 stretches the disc's cost was under 1,000 times the
  globe's. In one it was under 100: 29 October 2015, at 42 times.
- The field usually helped the disc. Its cost fell below the published
  no-field disc cost on 32 stretches without removal and 31 with removal,
  typically to about 0.35 and 0.40 of that cost. On the others it rose, by
  up to 4 and 8 times.

## Fits that did not finish

Each fit was limited to 200 model evaluations. A fit that reached the limit
before meeting the stopping check gives an upper limit on that candidate's
cost: more evaluations could only lower it.

- Both new disc fits met the stopping check on 18 stretches. The plan counts
  only these as resolved. The globe's cost was lower on all 18, and the
  smallest ratio among them was 318.
- On the other 34 stretches at least one disc fit reached the limit first.
  They are marked in the table and do not count as resolved. The smallest
  ratio among them was 42.
- On 7 stretches the fit with removal allowed ended at a higher cost than
  the fit without it, although it can reproduce that fit. Those fits had not
  reached their best.

## The stretch with no result

The stretch of 27 October 2009 was being fitted when the original run was
interrupted on 25 November 2026. The recovery attempt on 28 November stopped
before any model evaluation, because the software looked for the recording
in the wrong folder. The fixed rules allow two attempts per stretch, so no
third was made. A fit file left behind by the interrupted attempt is not
sealed and is not used here.

## What this does and does not show

The disc's much larger cost in the published comparison is not explained by
the field it was missing. With the same field, the same recordings and the
same limits, the disc remained at least 42 times worse on every fitted
stretch, and at least 318 times worse where its fits finished.

The limits matter. Every candidate's constant gyro offset was held within
1°/hour, as in the published fits. A [separate check](GYRO_ALLOWANCE_RESULT.md)
allowed wider offsets. There the disc with the field came close to the
globe's cost on three stretches near the North Pole, and stayed at least 9
times worse in the south. The disc is the specified
pole-centred disc; other flat layouts were not fitted. These are fitted
preferences on recordings already used in development. They carry no
statistical significance and do not replace confirmation on independent
flights.

The original run charged 18,034 of its 21,306 allowed model evaluations and
sealed 104 new fits. Nothing was refitted. Six focused software tests passed
before launch. [Saved metrics and receipt](disc-field-result.json) ·
[Review finding S3](../red-team-20261125/README.md#s3-the-disc-was-rarely-given-the-background-field)

The saved fits are attached to the release `evidence-stretch-checks-20261128`.
Restore them before running the command below.
[Release files](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files)

```sh
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py \
  --workers 1 --threads 1 -- ~/venv/bin/python -m lll.ilvis0_stretch_checks_report disc-field
```
