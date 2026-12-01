from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "gyro_control_response_test"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT / "src" / "system_level")]
sys.modules[PACKAGE] = package


def load_module(name, filename):
    spec = importlib.util.spec_from_file_location(
        f"{PACKAGE}.{name}", ROOT / "src" / "system_level" / filename
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def control_modules():
    discrete = load_module("discrete_control", "discrete_control.py")
    plant = load_module("frequency_lock_plant", "frequency_lock_plant.py")
    dither = load_module("dither_control_stream", "dither_control_stream.py")
    return discrete, plant, dither


def test_frequency_lock_step_response_is_bounded_and_convergent(control_modules):
    discrete, plant, _ = control_modules
    dt = 0.001
    controller = discrete.DiscreteControlLoop(
        proportional_gain=0.2, integral_gain=0.0, derivative_gain=0.0,
        dt=dt, lowpass_cutoff_hz=40.0,
    )
    actuator = plant.FirstOrderFrequencyActuator(
        gain_hz_per_unit=1.0, time_constant_s=0.01, dt=dt,
        output_min=-10.0, output_max=10.0,
    )
    loop = plant.FrequencyLockClosedLoop(
        controller, actuator, initial_frequency_error_hz=5.0
    )
    result = loop.process_chunk(np.zeros(2000))
    residual = result["residual_frequency_error_hz"]
    assert np.all(np.isfinite(residual))
    assert np.max(np.abs(residual)) <= 5.0
    # Proportional-only loop retains the analytically expected static error.
    assert residual[-1] == pytest.approx(5.0 / (1.0 + 0.2), rel=2e-3)


def test_frequency_lock_rejects_disturbance_and_returns_to_near_zero(control_modules):
    discrete, plant, _ = control_modules
    dt = 0.001
    loop = plant.FrequencyLockClosedLoop(
        discrete.DiscreteControlLoop(0.15, 0.0, dt=dt, lowpass_cutoff_hz=30.0),
        plant.FirstOrderFrequencyActuator(1.0, 0.02, dt, -5.0, 5.0),
    )
    disturbance = np.zeros(3000)
    disturbance[500:550] = 0.5
    residual = loop.process_chunk(disturbance)["residual_frequency_error_hz"]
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
    optical = optical_amplitude * np.sin(
        2 * np.pi * frequency * time + phase
    )
    demod = dither.CausalDitherDemodulator(
        sample_rate, frequency, amplitude, lowpass_cutoff_hz=20.0,
        initial_phase_rad=phase,
    )
    result = demod.process_chunk(optical)
    expected_dc = optical_amplitude * amplitude / 2.0
    assert result["demodulated_error"][-1] == pytest.approx(expected_dc, abs=4e-4)
    assert np.all(np.isfinite(result["demodulated_error"]))


def test_dither_step_response_is_chunk_invariant(control_modules):
    _, _, dither = control_modules
    sample_rate = 10000.0
    count = 20000
    time = np.arange(count) / sample_rate
    signal = np.where(time < 0.2, 0.0, 0.3 * np.sin(2 * np.pi * 500 * time))

    def build():
        return dither.CausalDitherDemodulator(sample_rate, 500, 0.2, 30.0)

    whole = build().process_chunk(signal)["demodulated_error"]
    stream = build()
    pieces = [
        stream.process_chunk(signal[start:start + 311])["demodulated_error"]
        for start in range(0, count, 311)
    ]
    np.testing.assert_allclose(np.concatenate(pieces), whole, rtol=1e-12, atol=1e-12)
