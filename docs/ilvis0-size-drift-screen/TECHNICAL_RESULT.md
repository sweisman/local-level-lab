# The first drift screen stopped before testing either sign

All three tasks reproduced the unchanged GPS track and stopped with
`ValueError: assignment destination is read-only`. The fitting code
protects the original gyro increments. The screen attempted to put the
pitch change into that protected array. It charged one prediction per
date, three in total. No drifted track, fitted radius or cost comparison
was produced. The three task failures are final.

[Original plan](PLAN.md) · [Failure receipts](technical-result.json)
