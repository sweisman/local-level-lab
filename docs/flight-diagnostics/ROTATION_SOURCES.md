# C01 · Where does Earth rotation enter a flight?

A pilot can bring an aircraft back to its intended track by looking at how far it has drifted. A computer can do the same. Neither needs to identify the cause of that error to respond to it. A computer estimating position from accelerometers faces a different problem. It must decide how a measured force changes velocity relative to the ground.

## Three quantities that can be confused

- **Earth rate** is the angular velocity of Earth's axes relative to inertial space. It can enter a gyro calculation even on the ground.
- **Coriolis acceleration** in Earth-fixed coordinates is −2 Ω × v. It depends on ground velocity v and vanishes when parked. The cross product gives a direction perpendicular to both vectors. The corresponding term in the *force needed to follow a specified path* has the opposite sign.
- **Transport** describes how local north, east and down change as the aircraft moves. It occurs even in a zero-background-field model on a curved surface. A separate centrifugal contribution is conventionally included in apparent gravity.

The [Central Flying School manual, AP3456, volume 7, chapter 9, paragraphs 6–7 and 51 onward](https://assets.publishing.service.gov.uk/media/5e18b074ed915d3b08797c2d/Volume_07_Avionics.pdf#page=50) distinguishes the corrections to the gyros and accelerometers. Its platform is an instrument inside the navigation system. Moving that platform does not itself roll the airplane. [Omerbashich's airborne navigation example, p. 5 of the PDF](https://ntrs.nasa.gov/api/citations/20020041935/downloads/20020041935.pdf#page=5) describes correcting acceleration before integration to obtain velocity and position.

## Where can I inspect the computation?

The published [PX4 flight software, version 1.16.0, lines 215–250](https://github.com/PX4/PX4-Autopilot/blob/v1.16.0/src/modules/ekf2/EKF/ekf.cpp#L215-L250) contains two different operations. Line 226 adjusts an angular increment. Line 244 calculates Coriolis acceleration from the previous velocity and the local rotation vector. Line 246 adds its contribution to estimated velocity alongside gravity and transport. That assignment updates the navigation estimate. It issues no bank command.

The independent [KF-GINS velocity calculation](https://github.com/i2Nav-WHU/KF-GINS/blob/main/src/kf-gins/insmech.cpp#L34-L100) also shows where twice the Earth rate enters. Inspectable implementations prove that this calculation exists. They do not identify the software installed on a particular flight. The [independent prediction experiment](ROTATION_PREDICTION.md) explains why that distinction matters.

## What is actually commanded?

| Evidence | What the example does | What it can establish |
|---|---|---|
| [FAA pilot handbook, ch. 16, navigation](https://www.faa.gov/sites/faa.gov/files/18_phak_ch16.pdf#page=9) | Works from course and wind to heading, then accounts for compass variation and deviation. | The illustrated procedure has no separate Coriolis calculation by the pilot. It does not cover every aircraft or mode. |
| [Park, Deyst and How, AIAA 2004-4900](https://doi.org/10.2514/6.2004-4900) and [MIT lecture 12](https://ocw.mit.edu/courses/16-333-aircraft-stability-and-control-fall-2004/03fb92311b62c652e222e14efb49573b_lecture_12.pdf#page=18) | Chooses a point ahead on the path and commands lateral acceleration from speed, distance and angle. The paper reports flight tests on two small unmanned aircraft. | An example of path tracking without a separate Earth-rate term in this guidance equation. Those flights did not isolate Coriolis. |
| [ArduPilot navigation filter](https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_NavEKF3/AP_NavEKF3_core.cpp#L709-L742) | Uses Earth rate in the attitude update. The displayed velocity step rotates velocity increments and adds gravity. There is no separate twice-rate cross product in that step. | An Earth-rate correction in attitude does not establish how the velocity update or steering is implemented. |
| [ArduPilot waypoint logic](https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_L1_Control/AP_L1_Control.cpp#L312), [flight modes](https://ardupilot.org/dev/docs/plane-adding-a-new-flight-mode.html) and [roll control](https://github.com/ArduPilot/ardupilot/blob/master/ArduPlane/Attitude.cpp#L139) | The L1 waypoint law forms a lateral demand from ground speed and path geometry. The flight mode supplies the roll target. The roll controller sends an aileron demand. | This steering path can use a corrected navigation estimate without adding an explicit Coriolis command of its own. These live source links describe one implementation and may move. |

This is a targeted review of examples. No example identifies the control law in the NASA flights. The [Applanix POS AV specifications](https://www.applanix.com/pdf/posav_specs_1212.pdf) describe measurement of the position and orientation of airborne survey sensors. They do not document how a particular aircraft steered, or settle the processing of its stored increments. The [archive guide](../ILVIS0.md) describes the remaining instrument questions. To attribute a deliberate correction we would need evidence such as the actual control law and mode, synchronized commands and navigation inputs, or the applicable pilot procedure and a record of its use.

## Why east and west are useful

[Bas Alberts, *Regional gravity field modeling using airborne gravimetry data*, appendix A, equation A.6](https://www.sgl.com/technicalpapers/RegGravFieldModusingAIRGrav.pdf#page=167) separates a speed-squared contribution from one proportional to east velocity. Only the latter changes sign on an exact reversal. For level flight at 250 m/s and 45° latitude, the conventional model predicts about 0.0258 m/s² of sideways support, equivalent to about 0.15° of bank if tilted lift supplies it all. The predicted difference in upward support between west and east is about 0.0516 m/s² at matched speed and height. These are predictions. A correction applied in processing a gravity survey is not a record of how its pilot steered.

[Guidance and measurement results](ROTATION.md) · [Controls and assumptions](rotation-plan.md)
