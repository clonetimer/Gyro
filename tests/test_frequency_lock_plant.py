from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]
def load_module(name, filename):
    path = ROOT / "src" / "system_level" / filename
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


PACKAGE = "gyro_frequency_lock_test"
package = __import__("types").ModuleType(PACKAGE)
package.__path__ = [str(ROOT / "src" / "system_level")]
sys.modules[PACKAGE] = package
control_module = load_module(f"{PACKAGE}.discrete_control", "discrete_control.py")
plant_module = load_module(f"{PACKAGE}.frequency_lock_plant", "frequency_lock_plant.py")
DiscreteControlLoop = control_module.DiscreteControlLoop
FirstOrderFrequencyActuator = plant_module.FirstOrderFrequencyActuator
FrequencyLockClosedLoop = plant_module.FrequencyLockClosedLoop


def make_loop(initial_error=5.0):
    controller = DiscreteControlLoop(
        proportional_gain=0.2,
        integral_gain=0.0,
        derivative_gain=0.0,
        dt=0.001,
        lowpass_cutoff_hz=40.0,
    )
    actuator = FirstOrderFrequencyActuator(
        gain_hz_per_unit=1.0,
        time_constant_s=0.01,
        dt=0.001,
        output_min=-10.0,
        output_max=10.0,
    )
    return FrequencyLockClosedLoop(controller, actuator, initial_error)


def test_frequency_lock_closed_loop_is_chunk_boundary_invariant():
    disturbances = np.zeros(500)
    disturbances[100:120] = 0.25

    whole = make_loop().process_chunk(disturbances)
    loop = make_loop()
    chunks = []
    for start in range(0, len(disturbances), 37):
        chunks.append(loop.process_chunk(disturbances[start:start + 37]))

    for key in whole:
        stitched = np.concatenate([chunk[key] for chunk in chunks])
        np.testing.assert_allclose(stitched, whole[key], rtol=1e-13, atol=1e-13)


def test_frequency_lock_negative_feedback_reduces_initial_error():
    loop = make_loop(initial_error=5.0)
    result = loop.process_chunk(np.zeros(2000))
    residual = result["residual_frequency_error_hz"]
    assert np.all(np.isfinite(residual))
    assert abs(residual[-1]) < abs(residual[0])
    assert np.max(np.abs(residual)) <= 5.0


def test_frequency_lock_actuator_saturates_and_reset_replays():
    loop = make_loop(initial_error=5.0)
    first = loop.process_chunk(np.zeros(100))
    loop.reset(initial_frequency_error_hz=5.0)
    replay = loop.process_chunk(np.zeros(100))
    for key in first:
        np.testing.assert_array_equal(first[key], replay[key])

    saturated = FirstOrderFrequencyActuator(
        gain_hz_per_unit=100.0,
        time_constant_s=0.01,
        dt=0.001,
        output_min=-2.0,
        output_max=2.0,
    )
    assert abs(saturated.step(100.0)["actuator_output"]) <= 2.0


def test_frequency_lock_requires_matching_sample_periods():
    controller = DiscreteControlLoop(1.0, 0.0, dt=0.001)
    actuator = FirstOrderFrequencyActuator(1.0, 0.01, dt=0.002)
    with pytest.raises(ValueError, match="采样周期"):
        FrequencyLockClosedLoop(controller, actuator)


def test_frequency_lock_rejects_non_finite_disturbance():
    loop = make_loop()
    with pytest.raises(ValueError, match="有限数值"):
        loop.step(float("nan"))
