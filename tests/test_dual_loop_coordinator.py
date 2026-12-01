from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "gyro_dual_loop_test"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT / "src" / "system_level")]
sys.modules[PACKAGE] = package


def load(name, filename):
    spec = importlib.util.spec_from_file_location(
        f"{PACKAGE}.{name}", ROOT / "src" / "system_level" / filename
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


control = load("discrete_control", "discrete_control.py")
frequency = load("frequency_lock_plant", "frequency_lock_plant.py")
dither = load("dither_control_stream", "dither_control_stream.py")
coordinator = load("dual_loop_coordinator", "dual_loop_coordinator.py")

DiscreteControlLoop = control.DiscreteControlLoop
FirstOrderFrequencyActuator = frequency.FirstOrderFrequencyActuator
FrequencyLockClosedLoop = frequency.FrequencyLockClosedLoop
CausalDitherDemodulator = dither.CausalDitherDemodulator
DitherControlStream = dither.DitherControlStream
DualLoopCoordinator = coordinator.DualLoopCoordinator


def make_coordinator():
    dt = 1 / 10000
    frequency_loop = FrequencyLockClosedLoop(
        DiscreteControlLoop(0.2, 0.0, dt=dt, lowpass_cutoff_hz=40),
        FirstOrderFrequencyActuator(1.0, 0.01, dt, -10.0, 10.0),
        initial_frequency_error_hz=1.0,
    )
    dither_loop = DitherControlStream(
        CausalDitherDemodulator(10000, 500, 0.2, 40),
        DiscreteControlLoop(0.8, 0.1, dt=dt, lowpass_cutoff_hz=20),
    )
    return DualLoopCoordinator(frequency_loop, dither_loop)


def test_dual_loop_coordinator_keeps_sample_synchronous_chunks():
    coordinator = make_coordinator()
    frequency = np.zeros(1000)
    frequency[200:240] = 0.1
    optical = 0.2 * np.sin(2 * np.pi * 500 * np.arange(1000) / 10000)
    outputs = []
    for start in range(0, 1000, 73):
        outputs.append(
            coordinator.process_chunk(
                frequency[start:start + 73],
                optical[start:start + 73],
            )
        )
    snapshot = coordinator.snapshot()
    assert snapshot["processed_samples"] == 1000
    assert snapshot["frequency_lock_samples"] == 1000
    assert snapshot["dither_samples"] == 1000
    assert snapshot["coupling_mode"] == "independent_synchronous_no_calibrated_cross_coupling"
    assert sum(len(chunk["sample_index"]) for chunk in outputs) == 1000
    assert np.concatenate([chunk["sample_index"] for chunk in outputs]).tolist() == list(range(1000))


def test_dual_loop_coordinator_rejects_mismatched_sample_periods():
    frequency_loop = FrequencyLockClosedLoop(
        DiscreteControlLoop(0.2, 0.0, dt=0.001),
        FirstOrderFrequencyActuator(1.0, 0.01, 0.001),
    )
    dither_loop = DitherControlStream(CausalDitherDemodulator(10000, 500, 0.2, 40))
    with pytest.raises(ValueError, match="采样周期"):
        DualLoopCoordinator(frequency_loop, dither_loop)


def test_dual_loop_coordinator_rejects_mismatched_chunk_lengths():
    coordinator = make_coordinator()
    with pytest.raises(ValueError, match="采样数量"):
        coordinator.process_chunk(np.zeros(4), np.zeros(3))


def test_dual_loop_coordinator_reset_restarts_both_loops():
    coordinator = make_coordinator()
    frequency = np.zeros(30)
    optical = np.ones(30)
    first = coordinator.process_chunk(frequency, optical)
    coordinator.reset(initial_frequency_error_hz=1.0)
    replay = coordinator.process_chunk(frequency, optical)
    for key in first:
        assert np.array_equal(first[key], replay[key])
    assert coordinator.snapshot()["processed_samples"] == 30
