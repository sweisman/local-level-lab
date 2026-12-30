# C06 · Can aircraft gyros alone predict the required force?

Use the original 27 representatives in the [force readout](rotation-force-plan.md). Require identical source digests, selection, receiver support, packet counts and extraction provenance. Use the original shape result first. Keep the globe geometry fixed. No fitted field, field subtraction, accelerometer alignment, fused attitude, flight-control information or protected files.

## Test of uniqueness

Assume ideal converted angle increments, one finite rotation per packet, with the existing empirical conversion. Even give the gyro an exact starting orientation, the same for all candidates. In fixed Earth axes let D be a recorded packet rotation, U the orientation from body to Earth axes at packet start and E the hypothesized rotation of Earth axes during that packet. The implied next orientation is Eᵀ U D. Neither the GPS track nor the gyro alone gives a second measurement of that orientation. The argument holds for any initial rotation. For illustration use identity in Earth-fixed axes as a coordinate choice, without claiming this is a plausible aircraft alignment.

Compute ordered products of all packet rotations. At each accumulated time left-multiply by the inverse rotation of the reference frame. Test reference rates of −12, 0 and +12 degrees/hour about the Earth-fixed polar axis. These arbitrary probes have no fitted or preferred value. Do the construction separately on nominal and header clocks. From the two adjacent orientations reconstruct each D via Uᵀ E U_next using the individual packet duration. Require maximum absolute matrix entry error below 10⁻⁹ and final orientation separation from the zero case within 10⁻⁸ degree of absolute rate times elapsed hours. Preserve every failure.

For each possible rate calculate the additional rightward and upward specific force, 2 Ω × v projected using each previous window’s receiver velocity. Compare the range of predictions possible for the same gyro file. No scoring or estimating a field from observed forces. With unrestricted onboard removal, the angular construction refers only to a retained rate and the ambiguity can only increase. Neither possible orientation is asserted to match independently observed attitude, aircraft dynamics or accelerometer readings. The check concerns uniqueness from the gyro channel alone.

## Limits

One charged block per representative, 27 starts and six orientations per packet across two clocks, no native searches. Four single-thread workers for at most 300 seconds. Shared frozen software and recovery qualification, at most two attempts per unfinished task, eight technical interruptions and the same recovery wall limit. No reruns of completed work. An independent estimate requires an outside motion reference or a separate calibrated gyro experiment.
