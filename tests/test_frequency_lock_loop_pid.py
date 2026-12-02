from __future__ import annotations

import pytest

from src.system_level.control_loops import FrequencyLockLoop, LoopParameters


def _loop(*, kp=0.0, ki=0.0, kd=0.0):
    return FrequencyLockLoop(
        LoopParameters(
            name="test-frequency-lock",
            type="frequency_lock",
            bandwidth=100.0,
            phase_margin=45.0,
            gain_margin=6.0,
            proportional_gain=kp,
            integral_gain=ki,
            derivative_gain=kd,
        )
    )


def test_frequency_lock_applies_proportional_term_on_first_sample():
    loop = _loop(kp=2.0)
    assert loop.lock(3.0, 1.0, dt=0.01) == pytest.approx(4.0)


def test_frequency_lock_integral_term_accumulates_trapezoidal_error():
    loop = _loop(ki=2.0)
    loop.lock(2.0, 0.0, dt=0.1)
    output = loop.lock(2.0, 0.0, dt=0.1)
    # Integral error: 0.5*(0+2)*0.1 + 0.5*(2+2)*0.1 = 0.3
    assert loop.integral_error == pytest.approx(0.3)
    assert output == pytest.approx(0.6)


def test_frequency_lock_derivative_term_is_scaled_by_timestep():
    loop = _loop(kd=0.5)
    loop.lock(1.0, 0.0, dt=0.1)
    output = loop.lock(2.0, 0.0, dt=0.1)
    assert output == pytest.approx(5.0)


def test_frequency_lock_transient_resets_pid_state_between_runs():
    loop = _loop(kp=0.1, ki=0.01, kd=0.001)
    import numpy as np

    first = loop.simulate_lock_transient(np.asarray([10.0]), duration=0.02)
    state_after_first = (loop.integral_error, loop.last_error)
    second = loop.simulate_lock_transient(np.asarray([10.0]), duration=0.02)
    assert first["control_signal"].shape == second["control_signal"].shape
    assert state_after_first == pytest.approx((loop.integral_error, loop.last_error))
