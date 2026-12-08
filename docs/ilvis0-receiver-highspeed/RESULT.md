# GPS found 11 additional high-speed stretches inside the published motion range

The 84-entry retention list contains 83 distinct recordings. We scanned
every one under the fixed four-minute, 700 km/hour receiver rule. All 83
scans completed. Forty-nine files supplied one candidate each, on 49
recorded dates, totaling 364.2 minutes. The other 34 supplied none.
Every candidate had enough GPS positions to check its motion.

| Relation to the earlier 16 recovered intervals | Inside the published GPS motion range | Outside |
| --- | ---: | ---: |
| Overlaps one on the same recorder | 14 | 2 |
| Other file and interval | 11 | 22 |
| Total | 25 | 24 |

The 11 additional stretches inside the range total **82.7 minutes**.
They meet the speed floor and have GPS climb and course-change measures
within the limits from the 53 published stretches. A later comparison of
their clock times with the [original selection](../ilvis0-highspeed-segments-20261008/eligible-stretches.csv)
found six dates absent from the original selection. The other five are on
dates represented there, at different recorded times. They are not 11
independent confirmations.

The screen uses the GPS antenna trajectory and the timing and status of
the inertial samples. It cannot establish aircraft bank, sensor mounting
or how well a fitted parameter can be measured. The next check for the 11
is installation and timing continuity and parameter information under a
fixed fitting plan. None of the 49 candidates was fitted.

[Selection rule](PLAN.md) · [All 49 intervals](candidates.csv) · [All 83 file outcomes and receipts](result.json) · [Evidence archive](../REPOSITORY_STORAGE.md#large-evidence-kept-as-release-files)

With the saved study folder restored, rebuild the table without reading an
original recording.

```sh
env PYTHONPATH=analysis ~/venv/bin/python analysis/tests/run_numerical.py --threads 1 -- ~/venv/bin/python -m lll.ilvis0_receiver_highspeed_report
```
