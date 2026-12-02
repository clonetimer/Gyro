from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "gyro_stream_session_test"
package = types.ModuleType(PACKAGE)
package.__path__ = []
sys.modules[PACKAGE] = package

random_module = types.ModuleType(f"{PACKAGE}.random_streams")
def derive_component_seeds(seed):
    if seed is None:
        return {name: None for name in ("signal_noise", "phase_error", "fault_injection", "monte_carlo")}
    children = np.random.SeedSequence(seed).spawn(4)
    return {name: int(child.generate_state(1, dtype=np.uint64)[0]) for name, child in zip(("signal_noise", "phase_error", "fault_injection", "monte_carlo"), children)}
random_module.derive_component_seeds = derive_component_seeds
sys.modules[random_module.__name__] = random_module

discrete_module = types.ModuleType(f"{PACKAGE}.discrete_control")
class DiscreteControlLoop:
    def __init__(self):
        self.state = types.SimpleNamespace(sample_index=0)
    def process_chunk(self, measurements):
        self.state.sample_index += len(measurements)
        return {
            "error": -measurements,
            "control": -2 * measurements,
            "filtered_control": -measurements,
        }
discrete_module.DiscreteControlLoop = DiscreteControlLoop
sys.modules[discrete_module.__name__] = discrete_module

frequency_module = types.ModuleType(f"{PACKAGE}.frequency_lock_plant")
class FrequencyLockClosedLoop:
    pass
frequency_module.FrequencyLockClosedLoop = FrequencyLockClosedLoop
sys.modules[frequency_module.__name__] = frequency_module

stats_module = types.ModuleType(f"{PACKAGE}.streaming_error_budget")
class MonteCarloErrorStream:
    def __init__(self, seed=None, reservoir_size=2048):
        self.values = []
    def update(self, values):
        self.values.extend(np.asarray(values).tolist())
    def finalize(self):
        values = np.asarray(self.values)
        return {"count": len(values), "mean": float(values.mean()), "std": float(values.std())}
class RunningStatistics:
    def __init__(self):
        self.values = []
    def update(self, values):
        self.values.extend(np.asarray(values).tolist())
    def as_dict(self):
        values = np.asarray(self.values)
        return {"count": len(values), "mean": float(values.mean()), "std": float(values.std()), "min": float(values.min()), "max": float(values.max())}
def iter_error_source_chunks(sources, n_samples, chunk_size, seed):
    rng = np.random.default_rng(seed)
    for start in range(0, n_samples, chunk_size):
        size = min(chunk_size, n_samples - start)
        total = np.zeros(size)
        for source in sources:
            total += rng.normal(source.mean, source.std, size)
        yield total
stats_module.MonteCarloErrorStream = MonteCarloErrorStream
stats_module.RunningStatistics = RunningStatistics
stats_module.iter_error_source_chunks = iter_error_source_chunks
sys.modules[stats_module.__name__] = stats_module

dual_module = types.ModuleType(f"{PACKAGE}.dual_loop_coordinator")
class DualLoopCoordinator:
    pass
dual_module.DualLoopCoordinator = DualLoopCoordinator
sys.modules[dual_module.__name__] = dual_module

dither_module = types.ModuleType(f"{PACKAGE}.dither_control_stream")
class DitherControlStream:
    pass
dither_module.DitherControlStream = DitherControlStream
sys.modules[dither_module.__name__] = dither_module

sim_module = types.ModuleType(f"{PACKAGE}.system_simulator")
class FaultInjectionStream:
    def __init__(self, time_axis, fault_config, adjusted_rss_error, seed=None, total_samples=None, duration=None):
        self.position = 0
        self.config = fault_config
        self.scale = adjusted_rss_error
    def apply_chunk(self, baseline):
        self.position += len(baseline)
        if self.config.get("fault_type") == "none":
            return np.asarray(baseline).copy()
        return np.asarray(baseline) + self.scale
class LaserGyroSystemSimulator:
    pass
sim_module.FaultInjectionStream = FaultInjectionStream
sim_module.LaserGyroSystemSimulator = LaserGyroSystemSimulator
sys.modules[sim_module.__name__] = sim_module

module_path = ROOT / "src" / "system_level" / "streaming_session.py"
spec = importlib.util.spec_from_file_location(f"{PACKAGE}.streaming_session", module_path)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)
StreamingGyroSession = module.StreamingGyroSession


class FakeErrorBudget:
    def rss_error(self):
        return 0.25


class FakeSimulator:
    def __init__(self):
        self.params = types.SimpleNamespace(duration=1.0)
        self.error_budget = FakeErrorBudget()
    def iter_noisy_signal_chunks(self, rotation, chunk_size, seed, sample_count=None):
        for start in range(0, len(rotation), chunk_size):
            end = min(start + chunk_size, len(rotation))
            values = rotation[start:end]
            yield {
                "time": np.linspace(0.0, 1.0, len(rotation))[start:end],
                "rotation_rate": values,
                "frequency_shift": 2 * values,
                "white_noise": np.zeros(len(values)),
                "flicker_noise": np.zeros(len(values)),
                "brownian_noise": np.zeros(len(values)),
                "noisy_frequency_shift": 2 * values + 0.1,
            }


def test_streaming_session_composes_signal_fault_control_and_statistics():
    rotation = np.linspace(0.0, 1.0, 23)
    session = StreamingGyroSession(
        FakeSimulator(),
        rotation,
        chunk_size=5,
        seed=42,
        fault_config={"fault_type": "detector_noise"},
        controller=DiscreteControlLoop(),
    )
    chunks = list(session.iter_chunks())
    final = session.finalize()

    assert len(chunks) == 5
    assert final["processed_samples"] == len(rotation)
    assert final["controller_samples"] == len(rotation)
    assert final["fault_type"] == "detector_noise"
    assert final["error_statistics"]["count"] == len(rotation)
    assert all("control_output" in chunk for chunk in chunks)
    assert np.allclose(
        np.concatenate([chunk["measured_signal"] for chunk in chunks]),
        2 * rotation + 0.35,
    )


def test_streaming_session_rejects_missing_error_budget_scale():
    simulator = FakeSimulator()
    simulator.error_budget = None
    with pytest.raises(ValueError, match="adjusted_rss_error"):
        StreamingGyroSession(simulator, np.ones(3))


def test_streaming_session_rejects_invalid_rotation_and_chunk_size():
    with pytest.raises(ValueError, match="chunk_size"):
        StreamingGyroSession(FakeSimulator(), np.ones(3), chunk_size=0)
    with pytest.raises(ValueError, match="有限数值"):
        StreamingGyroSession(FakeSimulator(), np.array([1.0, np.nan]))


def test_streaming_session_forwards_frequency_lock_results():
    class FakeFrequencyLock:
        def __init__(self):
            self.sample_index = 0
        def process_chunk(self, disturbances):
            self.sample_index += len(disturbances)
            return {"residual_frequency_error_hz": np.asarray(disturbances) * 0.5}

    rotation = np.linspace(0.0, 1.0, 11)
    lock = FakeFrequencyLock()
    session = StreamingGyroSession(
        FakeSimulator(), rotation, chunk_size=4,
        fault_config={"fault_type": "none"}, frequency_lock=lock,
    )
    chunks = list(session.iter_chunks())
    final = session.finalize()
    residual = np.concatenate([
        chunk["frequency_lock_residual_frequency_error_hz"] for chunk in chunks
    ])
    assert residual.shape == rotation.shape
    assert final["frequency_lock_samples"] == len(rotation)


def test_streaming_session_forwards_dither_control_outputs():
    class FakeDither:
        def __init__(self):
            self.demodulator = types.SimpleNamespace(
                state=types.SimpleNamespace(sample_index=0)
            )
        def process_chunk(self, signal):
            values = np.asarray(signal)
            self.demodulator.state.sample_index += len(values)
            return {"demodulated_error": values * 0.1, "control_output": values * 0.2}

    rotation = np.linspace(0.0, 1.0, 13)
    dither = FakeDither()
    session = StreamingGyroSession(
        FakeSimulator(), rotation, chunk_size=5,
        fault_config={"fault_type": "none"}, dither_control=dither,
    )
    chunks = list(session.iter_chunks())
    final = session.finalize()
    output = np.concatenate([chunk["dither_control_output"] for chunk in chunks])
    assert output.shape == rotation.shape
    assert final["dither_samples"] == len(rotation)


def test_streaming_session_forwards_coordinated_dual_loop_outputs():
    class FakeDualLoop:
        def __init__(self):
            self.frequency_lock = types.SimpleNamespace(sample_index=0)
            self.dither_control = types.SimpleNamespace(
                demodulator=types.SimpleNamespace(
                    state=types.SimpleNamespace(sample_index=0)
                )
            )
        def process_chunk(self, frequency_input, optical_input):
            size = len(frequency_input)
            self.frequency_lock.sample_index += size
            self.dither_control.demodulator.state.sample_index += size
            return {
                "frequency_lock_residual_frequency_error_hz": np.asarray(frequency_input) * 0.5,
                "dither_control_output": np.asarray(optical_input) * 0.2,
            }

    rotation = np.linspace(0.0, 1.0, 15)
    dual = FakeDualLoop()
    session = StreamingGyroSession(
        FakeSimulator(), rotation, chunk_size=4,
        fault_config={"fault_type": "none"}, dual_loop=dual,
    )
    chunks = list(session.iter_chunks())
    final = session.finalize()
    assert final["frequency_lock_samples"] == len(rotation)
    assert final["dither_samples"] == len(rotation)
    assert len(np.concatenate([
        chunk["frequency_lock_residual_frequency_error_hz"] for chunk in chunks
    ])) == len(rotation)
    assert len(np.concatenate([
        chunk["dither_control_output"] for chunk in chunks
    ])) == len(rotation)


def test_streaming_session_rejects_dual_loop_and_individual_loops_together():
    with pytest.raises(ValueError, match="不能同时指定"):
        StreamingGyroSession(
            FakeSimulator(), np.ones(3), dual_loop=object(),
            frequency_lock=object(),
        )


def test_streaming_session_finalizes_monte_carlo_error_budget_summary():
    simulator = FakeSimulator()
    simulator.error_budget.error_sources = [
        types.SimpleNamespace(distribution="gaussian", mean=0.1, std=0.2),
        types.SimpleNamespace(distribution="gaussian", mean=-0.05, std=0.1),
    ]
    session = StreamingGyroSession(
        simulator, np.linspace(0.0, 1.0, 31), chunk_size=7, seed=123,
        fault_config={"fault_type": "none"},
    )
    list(session.iter_chunks())
    result = session.finalize()
    mc = result["monte_carlo_error_statistics"]
    assert mc["sample_count"] == 1000
    assert mc["count"] == 1000
    assert mc["seed"] == derive_component_seeds(123)["monte_carlo"]
    assert np.isfinite(mc["mean"])
    assert np.isfinite(mc["std"])
