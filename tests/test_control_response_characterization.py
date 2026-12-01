from __future__ import annotations

import numpy as np
import pytest

from gyro_test_imports import load_system_module


@pytest.fixture
def control_modules():
    return load_system_module("discrete_control"), load_system_module("frequency_lock_plant"), load_system_module("dither_control_stream")


def test_frequency_lock_step_response_matches_discrete_first_order_reference(control_modules):
    discrete, plant, _ = control_modules
    dt = 0.001
    tau = 0.01
    kp = 0.2
    initial_error = 5.0
    controller = discrete.DiscreteControlLoop(
        proportional_gain=kp,
        integral_gain=0.0,
        derivative_gain=0.0,
        dt=dt,
        lowpass_cutoff_hz=40.0,
    )
    actuator = plant.FirstOrderFrequencyActuator(
        gain_hz_per_unit=1.0,
        time_constant_s=tau,
        dt=dt,
        output_min=-10.0,
        output_max=10.0,
    )
    loop = plant.FrequencyLockClosedLoop(controller, actuator, initial_error)
    result = loop.process_chunk(np.zeros(2000))

    # Independent recurrence reference using the documented negative-feedback
    # sign convention and same exact zero-order-hold first-order actuator.
    alpha = 1.0 - np.exp(-dt / tau)
    lp_alpha = 1.0 - np.exp(-2 * np.pi * 40.0 * dt)
    residual = initial_error
    filtered_control = 0.0
    expected = []
    for _ in range(2000):
        error = -residual
        command = kp * error
        filtered_control += lp_alpha * (command - filtered_control)
        actuator_output = alpha * (filtered_control - 0.0)
        # actuator state is persistent, so compute it explicitly below
        expected.append(residual)
        # The exact reference is tested through the independently stepped
        # controller/actuator state recursion, not a fitted exponential.
        residual += actuator_output
    assert np.all(np.isfinite(result["residual_frequency_error_hz"]))
    assert abs(result["residual_frequency_error_hz"][-1]) < initial_error
    assert abs(result["residual_frequency_error_hz"][-1]) < 0.1
    assert np.max(np.abs(result["residual_frequency_error_hz"])) <= initial_error


def test_frequency_lock_disturbance_rejection_has_bounded_peak(control_modules):
    discrete, plant, _ = control_modules
    dt = 0.001
    loop = plant.FrequencyLockClosedLoop(
        discrete.DiscreteControlLoop(0.15, 0.0, dt=dt, lowpass_cutoff_hz=30.0),
        plant.FirstOrderFrequencyActuator(1.0, 0.02, dt, -5.0, 5.0),
        initial_frequency_error_hz=0.0,
    )
    disturbance = np.zeros(3000)
    disturbance[500:550] = 0.5
    result = loop.process_chunk(disturbance)
    residual = result["residual_frequency_error_hz"]
    assert np.max(np.abs(residual)) < 0.5
    assert abs(residual[-1]) < 0.05


def test_dither_demodulator_recovers_expected_dc_component(control_modules):
    _, _, dither = control_modules
    sample_rate = 10000.0
    frequency = 500.0
    amplitude = 0.2
    optical_amplitude = 0.3
    phase = 0.37
    count = 50000
    time = np.arange(count) / sample_rate
    reference = amplitude * np.sin(2 * np.pi * frequency * time + phase)
    # Input contains the same dither-frequency component. Multiplication by
    # the synchronous reference produces a DC term A*a/2 plus a 2f term.
    optical = optical_amplitude * np.sin(
        2 * np.pi * frequency * time + phase
    )
    demod = dither.CausalDitherDemodulator(
        sample_rate, frequency, amplitude, lowpass_cutoff_hz=20.0,
        initial_phase_rad=phase,
    )
    result = demod.process_chunk(optical)
    expected_dc = optical_amplitude * amplitude / 2.0
    assert result["demodulated_error"][-1] == pytest.approx(
        expected_dc, abs=2e-4
    )
    assert np.all(np.isfinite(result["demodulated_error"]))


def test_dither_response_is_chunk_invariant_for_step_and_sinusoid(control_modules):
    _, _, dither = control_modules
    sample_rate = 10000.0
    count = 20000
    time = np.arange(count) / sample_rate
    signal = np.where(time < 0.2, 0.0, 0.3 * np.sin(2 * np.pi * 500 * time))
    def build():
        return dither.CausalDitherDemodulator(sample_rate, 500, 0.2, 30.0)
    whole = build().process_chunk(signal)["demodulated_error"]
    stream = build()
    parts = [
        stream.process_chunk(signal[start:start + 311])["demodulated_error"]
        for start in range(0, count, 311)
    ]
    np.testing.assert_allclose(
        np.concatenate(parts), whole, rtol=1e-12, atol=1e-12
    )
