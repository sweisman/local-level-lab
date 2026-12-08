# Can a coarse position allowance settle the ESA comparison?

The opened development flight already gives a way to check this proposal.
Use the first 400 GPS reports to fit each model and the next 120 for scoring.
Select each primary by converged training cost. Require all three forecasts
under each of the four fixed combinations of onboard processing and inertial
error convention. A missing or nonconverged primary makes that combination
unjudged. A group needs agreement across all four. [Development plan](../prediction-observed-development/ESA_400_120_MODEL_MATRIX_PLAN.md)

Let *b* be an independently justified upper bound in metres on horizontal
position error at each report in the scoring coordinates. For a sealed
forecast with measured horizontal root-mean-square error *E*, the triangle
inequality puts the error against the unknown true positions between
max(0, *E* − *b*) and *E* + *b*. This holds even if the same receiver error
persists throughout the flight. Two forecasts are separated by this check
only if the larger error exceeds the smaller by **more than 2*b***. A tie
or touching bounds leaves their order unresolved. Treat training errors
which alter the forecast itself separately from scoring-position errors.

First compare the better globe with the stationary disc. A disc preference
requires it to beat both globes. A globe preference also requires the
preferred globe to meet the absolute accuracy limits on training and
withheld reports, including height and maxima, throughout the supported
error ranges. Compare fields only in the same groups that passed shape.
These comparisons describe robustness to the stated bounds. Confirmation
also needs calibrated group tests under candidate-specific aircraft errors
and the predeclared group decision. [Group decision method](../FLIGHT_GROUP_DECISION.md)

On the development flight, two settings had complete predictions with
horizontal errors of 5.18 m, 2,589.50 m and 3,997.37 m. The two strict
horizontal ordering cutoffs for the best globe are about 1,292 m against
the other globe and 1,996 m against the disc. But only **4.82 m** of
conservative allowance remains before the best globe reaches the existing
10 m withheld horizontal RMS limit under this bound. Training, height
and maximum errors can narrow that further. Neither number estimates GPS
error. In both zero-removal settings the disc lacked a converged primary.
The complete four-setting rule therefore abstains on this flight even at
zero added GPS error. [Development results](../prediction-observed-development/ESA_400_120_MODEL_MATRIX_INTERPRETATION.md)

The seven reserved groups remain unopened. The proposed rule still needs
independent horizontal and vertical aircraft error bounds, a qualified
training and scoring pipeline, and a fixed cohort decision with calibrated
per-group tests. No allowance is justified by how well it preserves the
development ranking. [Cohort preflight](../external-imu-data/ESA_CONFIRMATION_PREFLIGHT.md)
