# SPDX-License-Identifier: AGPL-3.0-or-later
import numpy as np

from lll import ilvis0_size_drift_correction as screen


def test_both_signs_reach_the_native_predictor_and_preserve_the_input(tmp_path):
    packets = 4100
    values = np.zeros((packets, 15))
    values[:, 14] = -9.81*.005
    times = np.arange(.25, 20.5, 1.)
    gps = np.column_stack((np.radians(-60.)+230*times/6371000., np.full_like(times,.3), np.full_like(times,10000.)))
    kernel, _ = screen.first.load_kernel(tmp_path)
    function, setter, _ = screen.globe.load_measured(tmp_path)
    charges = []
    problem, point = screen.globe.build_measured(values, times, gps, 3., screen.globe.STANDARD, kernel=kernel,
                            function=function, setter=setter, reserve=lambda **work: charges.append(work))
    theta = problem.base.theta
    original = theta.copy()
    assert not theta.flags.writeable
    clean = problem.prediction_tangent(point, screen.globe.MODEL)[0]
    ramp = screen.first.pitch_ramp(packets, .005, screen.first.END_DPH)
    increase = screen.changed_prediction(problem, point, ramp)
    decrease = screen.changed_prediction(problem, point, -ramp)
    assert np.linalg.norm(increase-clean) > 0 and np.linalg.norm(decrease-clean) > 0
    assert np.vdot(increase-clean, decrease-clean) < 0
    assert problem.base.theta is theta and np.array_equal(theta, original)
    assert charges == [dict(native_calls=1, packet_visits=packets)]*3
