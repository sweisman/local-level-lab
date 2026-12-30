# C02–C05 · Guidance and force controls

[Background and literature](ROTATION_SOURCES.md) · [Software](../../analysis/lll/flight_rotation.py)

This separate development experiment leaves the completed curvature work, including failed gates, unchanged. The original 53 stretches passed the specified shape comparison before any field interpretation. Here we hold globe geometry, apparent gravity and local transport fixed. Switching off one acceleration is a diagnostic intervention. It does not simulate a different complete Earth model.

## C02 · Is a separate steering term necessary?

Use a short-range, constant-latitude model of a level turn. Positive bank and displacement are to the right of the intended ground track. Airspeed V is held by ideal thrust. Let ψ be air heading relative to track, x be cross-track displacement, and w the along and across wind components. Ground velocity is air velocity plus wind. The lateral part of the rotating-frame acceleration projected to the right of the air heading is

    d = 2 k Ω sin(latitude) (V + w_along cos ψ + w_across sin ψ)
    dx/dt = V sin ψ + w_across
    dψ/dt = (g tan(bank) + d) / V

Hold altitude ideally, omit vertical coupling, and use the prescribed local wind as a kinematic input. Start level, on track, aligned. Command bank by converting the sum of the enabled lateral accelerations with atan2(sum, g), limited to ±30°. Actual bank follows with a one-second time constant. The four cases use neither command, feedback alone (−0.008 x − 0.16 dx/dt), explicit cancellation alone (−d), or both. Explicit cancellation has exact parameters and wind. Feedback sees only track displacement and cross-track ground speed. It has perfect position and velocity, no latitude, airspeed, disturbance or Earth rate. The simulation tests existence of a controller in this model. It cannot tell us which equipment flew a route.

Cross −70°, −45°, 0°, 45°, 70° with 100, 175 and 250 m/s, four cardinal tracks, k = +1, 0 or −1 and calm or a wind pulse. The pulse blows north at 8 and east at 12 m/s times sin²(π(t−60)/120) between 60 and 180 seconds. Integrate 300 seconds at 0.1 s. Use exact bank response, midpoint bank and heading, and wind at the step start. Record displacement, heading deviation, commanded and actual bank every ten seconds, peak excursions and integrated absolute bank command.

Require all open calm endpoints to agree with the analytic circular arc within 0.00001 m. Require both feedback modes to finish within 10 m, peak within 10 m in calm and 200 m in wind, for every case. These chosen demonstration limits do not certify equipment. Report the other cases even if they drift.

## C03 and C04 · Inventory before using accelerometers

Use the original fixed NASA selection, all 53 stretches and the existing 27 recording groups, including the saved representative in each. Use the endpoint chord in the mean local frame. Mark east/west if at least 80% of horizontal speed is along that axis, north/south control at most 20%, otherwise oblique. Inventory every opposite east/west pair within 15° of reciprocal course, 10 m/s speed, 150 m height and 100 km midpoint separation. A usable reversal also requires nonoverlapping intervals in the same source, installation signature and sensor type. No joining files, selection by residual or treating two recorders as independent repetitions. Without a usable reversal, no paired vertical inference.

## Can acceleration magnitude distinguish the signs?

The [force calculation](../../analysis/lll/coriolis_force.py) uses no gyro or fused attitude. A rotation preserves vector length. This provides a constraint without assuming heading equals course or roll equals zero. It sacrifices force direction. Both gyro processing cases give the identical statistic. The gyro rotation rate and acceleration rate are separate software inputs.

At consecutive whole 60-second windows anchored to the first fix, use the start, centre and end in Earth-fixed Cartesian metres. Compute centred first and second differences with 30 s spacing, then rotate to local north, east, down at the centre. The second difference already includes curvature. Subtract downward apparent normal gravity (Somigliana formula and −0.000003086 m/s² per metre height). Add 2 Ω × v with the conventional rate of 0.00007292115 rad/s. Compare the vector norm to the triangular time-weighted mean of packet force magnitudes peaking at the centre, zero at the ends. The triangle matches the second difference's acceleration weights. Averaging magnitudes and taking the magnitude after averaging can differ under changing motion. This approximation is a diagnostic only. Leave incomplete trailing windows unused. Never fill gaps.

Generate 240 seconds from analytic local-frame equations at 8,500 m, nominal 220 m/s at the midpoint, constant coordinate rates, four cardinal courses, latitudes −60° and +45°, each true rate multiplier −1, 0, +1. Use 48,000 sensor increments with varying yaw per case and 241 one-second positions. Run clean and perturbed copies. Use the [N12 position error law](errors-plan.md) with the first draw in the south and the second in the north, shared across headings and signs. In sensor axes add gains of +300, −300, +500 parts per million, offsets of 1, −2, 3 mm/s², total linear changes of 1, 0, 2 mm/s² and independent Gaussian noise with 2 mm/s² standard deviation per sample. Noise seed is 303400 + course + latitude in degrees. These are assumptions, not measured device bounds.

Test lateral and vertical acceleration separately with the other component held at truth, then the two together. Rank the three fixed signs by root mean square discrepancy across the four windows. Call differences of at most 0.000001 m/s² between the two smallest errors ties. Require the generating sign in every case, except require a tie for vertical on north/south legs. A trial passes only if all three tests pass. Keep wrong answers and ties separate. No inference from a tally of correlated windows.

## C05 · Gate on estimating a free rate

Each channel requires every corresponding control to pass. Require reciprocal coverage for vertical and all joint controls for combining channels. A magnitude ambiguity, an unknown tilt, persistent bias, unmeasured lever arm or missing calibration can prevent recovery. Even success here would require new full trajectory, nuisance rank, uncertainty and independent error qualification before estimating a free coefficient. Keep the [previous failed precision and path tests](../ANALYSIS_ROADMAP.md) closed. No observed fit or estimate is allowed by this freeze. A separate descriptive packet summary may proceed regardless of outcome.

## Execution

One worker, one numerical thread, 90 s wall allowance. One inventory block of 53 stretches, one vectorized 1,440-case block of 3,000 steps each and 48 independent generated blocks of 48,000 increments each. Precharge each block and seal its results separately. No native fits. Freeze source, tests, runtime and inputs through the shared runner. The separately tested recovery policy permits at most two attempts per unfinished task, eight technical interruptions and the same wall cap on recovery. Reuse completed outcomes including failures. No protected flights.
