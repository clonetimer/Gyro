from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]
PACKAGE_NAME = "gyro_step_kernel_test"
package = types.ModuleType(PACKAGE_NAME)
package.__path__ = [str(ROOT / "src" / "system_level")]
sys.modules[PACKAGE_NAME] = package

sagnac_module = types.ModuleType(f"{PACKAGE_NAME}.sagnac")


class SagnacEffect:
    def beat_frequency(self, rotation):
        return 100_000.0 + 12.5 * np.asarray(rotation)

    def frequency_shift(self, rotation):
        return 12.5 * np.asarray(rotation)

    def phase_shift(self, rotation, integration_time):
        return 2 * np.pi * 12.5 * np.asarray(rotation) * integration_time


class CavityParameters:
    pass


sagnac_module.SagnacEffect = SagnacEffect
sagnac_module.CavityParameters = CavityParameters
sys.modules[sagnac_module.__name__] = sagnac_module

control_module = types.ModuleType(f"{PACKAGE_NAME}.control_loops")
for name in ("ControlSystem", "FrequencyLockLoop", "DitherControl", "LoopParameters"):
    setattr(control_module, name, type(name, (), {}))
sys.modules[control_module.__name__] = control_module

error_module = types.ModuleType(f"{PACKAGE_NAME}.error_budget")
error_module.ErrorBudgetAnalyzer = type("ErrorBudgetAnalyzer", (), {})
error_module.ErrorSource = type("ErrorSource", (), {})
sys.modules[error_module.__name__] = error_module

module_path = ROOT / "src" / "system_level" / "system_simulator.py"
spec = importlib.util.spec_from_file_location(f"{PACKAGE_NAME}.system_simulator", module_path)
system_module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = system_module
spec.loader.exec_module(system_module)
LaserGyroSystemSimulator = system_module.LaserGyroSystemSimulator
FaultInjectionStream = system_module.FaultInjectionStream


def make_simulator(sample_rate=20, duration=1.0):
    simulator = LaserGyroSystemSimulator.__new__(LaserGyroSystemSimulator)
    simulator.params = SimpleNamespace(
        sample_rate=sample_rate,
        duration=duration,
        rotation_profile="sine",
        rotation_amplitude=2.0,
    )
    simulator.sagnac = SagnacEffect()
    simulator.time_vector = None
    return simulator


@pytest.mark.parametrize("chunk_size", [1, 3, 7, 100])
def test_incremental_ideal_signal_chunks_match_batch_equations(chunk_size):
    simulator = make_simulator(sample_rate=20, duration=1.0)
    rotation = np.linspace(-2.0, 2.0, 21)

    chunks = list(simulator.iter_ideal_signal_chunks(rotation, chunk_size=chunk_size))
    stitched = {
        key: np.concatenate([chunk[key] for chunk in chunks])
        for key in ("time", "rotation_rate", "frequency_shift", "beat_frequency",
                    "phase_output", "accumulated_phase")
    }

    time_axis = np.arange(rotation.size, dtype=float) / 20.0
    frequency_shift = 12.5 * rotation
    beat = 100_000.0 + frequency_shift
    expected = {
        "time": time_axis,
        "rotation_rate": rotation,
        "frequency_shift": frequency_shift,
        "beat_frequency": beat,
        "phase_output": 2 * np.pi * frequency_shift / 20,
        "accumulated_phase": np.cumsum(2 * np.pi * beat) / 20,
    }
    for key, expected_values in expected.items():
        np.testing.assert_allclose(stitched[key], expected_values, rtol=1e-13, atol=1e-13)


def test_incremental_kernel_rejects_invalid_chunk_size():
    simulator = make_simulator()
    with pytest.raises(ValueError, match="chunk_size"):
        list(simulator.iter_ideal_signal_chunks(np.ones(4), chunk_size=0))


@pytest.mark.parametrize(
    "rotation",
    [
        np.ones((2, 2)),
        np.array([1.0]),
        np.array([1.0, np.nan]),
    ],
)
def test_incremental_kernel_rejects_invalid_rotation_profile(rotation):
    simulator = make_simulator()
    with pytest.raises(ValueError):
        list(simulator.iter_ideal_signal_chunks(rotation, chunk_size=2))


def test_chunked_noise_is_seeded_and_independent_of_chunk_boundaries():
    rotation = np.linspace(-1.0, 1.0, 31)

    def run(chunk_size):
        simulator = make_simulator(sample_rate=30, duration=1.0)
        simulator.params.noise_enabled = True
        simulator.params.noise_level = 0.4
        # Keep this unit test independent of SciPy while preserving the
        # generator contract: one RNG realization over the full record.
        simulator._generate_flicker_noise = (
            lambda n, rng=None: rng.standard_normal(n) * 1e-7
        )
        return list(
            simulator.iter_noisy_signal_chunks(
                rotation, chunk_size=chunk_size, seed=20261201,
                include_brownian=True,
            )
        )

    chunks_a = run(1)
    chunks_b = run(7)

    for key in (
        "time", "rotation_rate", "frequency_shift", "white_noise",
        "flicker_noise", "brownian_noise", "noisy_frequency_shift",
    ):
        a = np.concatenate([chunk[key] for chunk in chunks_a])
        b = np.concatenate([chunk[key] for chunk in chunks_b])
        assert np.allclose(a, b, rtol=1e-12, atol=1e-15)

    brownian = np.concatenate([chunk["brownian_noise"] for chunk in chunks_a])
    increments = np.diff(np.concatenate([[0.0], brownian]))
    assert np.all(np.isfinite(increments))
    assert np.any(np.abs(increments) > 0)


def test_chunked_noise_disabled_leaves_frequency_shift_unchanged():
    simulator = make_simulator(sample_rate=20, duration=1.0)
    simulator.params.noise_enabled = False
    rotation = np.linspace(-1.0, 1.0, 9)
    chunks = list(simulator.iter_noisy_signal_chunks(rotation, chunk_size=4, seed=1))
    for chunk in chunks:
        assert np.array_equal(
            chunk["noisy_frequency_shift"], chunk["frequency_shift"]
        )
        assert np.count_nonzero(chunk["white_noise"]) == 0
        assert np.count_nonzero(chunk["flicker_noise"]) == 0
        assert np.count_nonzero(chunk["brownian_noise"]) == 0


@pytest.mark.parametrize(
    "fault_type",
    [
        "optical_imperfection",
        "detector_noise",
        "amplifier_offset",
        "thermal_drift",
        "mechanical_vibration",
        "cavity_leak",
        "mirror_loss",
        "electrode_short",
        "control_loop_failure",
    ],
)
def test_fault_stream_is_independent_of_chunk_boundaries(fault_type):
    time_axis = np.arange(31, dtype=float) / 30.0
    baseline = np.linspace(-0.01, 0.02, time_axis.size)
    config = {
        "fault_type": fault_type,
        "fault_severity": 0.6,
        "fault_injection_time": 0.37,
    }

    def run(chunk_size):
        state = FaultInjectionStream(time_axis, config, adjusted_rss_error=0.002, seed=42)
        return np.concatenate([
            state.apply_chunk(baseline[start:start + chunk_size])
            for start in range(0, baseline.size, chunk_size)
        ])

    one_sample = run(1)
    seven_samples = run(7)
    assert np.allclose(one_sample, seven_samples, rtol=1e-12, atol=1e-15)
    assert np.array_equal(one_sample[time_axis < 0.37], baseline[time_axis < 0.37])
    assert np.all(np.isfinite(one_sample))


def test_amplifier_offset_uses_pre_fault_running_mean_across_chunks():
    time_axis = np.arange(9, dtype=float) / 8.0
    baseline = np.arange(1.0, 10.0)
    state = FaultInjectionStream(
        time_axis,
        {
            "fault_type": "amplifier_offset",
            "fault_severity": 0.5,
            "fault_injection_time": 0.5,
        },
        adjusted_rss_error=0.01,
        seed=1,
    )
    output = np.concatenate([
        state.apply_chunk(baseline[:3]),
        state.apply_chunk(baseline[3:6]),
        state.apply_chunk(baseline[6:]),
    ])
    expected_offset = np.mean(baseline[:4]) * 0.5 * 5.0
    assert np.array_equal(output[:4], baseline[:4])
    np.testing.assert_allclose(output[4:], baseline[4:] + expected_offset)


def test_fault_stream_uses_explicit_sample_period_for_streaming_sessions():
    sample_rate = 2000.0
    sample_count = 100
    duration = sample_count / sample_rate
    stream = FaultInjectionStream(
        None,
        {"fault_type": "thermal_drift", "fault_severity": 0.5, "fault_injection_time": 0.01},
        adjusted_rss_error=0.001,
        seed=7,
        total_samples=sample_count,
        duration=duration,
        sample_period=1.0 / sample_rate,
    )
    expected_time = np.arange(sample_count, dtype=float) / sample_rate
    assert stream.time_step == pytest.approx(1.0 / sample_rate)
    assert stream.injection_index == 20
    np.testing.assert_allclose(stream._time_chunk(0, sample_count), expected_time, atol=1e-15)


def test_fault_stream_rejects_oversized_chunks():
    time_axis = np.arange(5, dtype=float) / 4.0
    state = FaultInjectionStream(time_axis, {"fault_type": "none"}, 0.0)
    state.apply_chunk(np.ones(3))
    with pytest.raises(ValueError, match="超过时间轴"):
        state.apply_chunk(np.ones(3))


def test_noisy_incremental_chunks_include_beat_frequency_for_monitor_chart():
    simulator = make_simulator(sample_rate=20, duration=1.0)
    simulator.params.noise_enabled = False
    rotation = np.linspace(-1.0, 1.0, 11)
    chunks = list(simulator.iter_noisy_signal_chunks(rotation, chunk_size=4, seed=5))
    stitched = np.concatenate([chunk["beat_frequency"] for chunk in chunks])
    np.testing.assert_allclose(stitched, 100_000.0 + 12.5 * rotation)


def test_batch_simulate_matches_incremental_ideal_signal_path_when_noise_and_faults_disabled():
    simulator = make_simulator(sample_rate=20, duration=1.0)
    simulator.params.noise_enabled = False
    simulator.params.disturbances_enabled = False
    simulator.params.temperature = 25.0
    simulator.params.laser_wavelength = 632.8e-9
    simulator.params.cavity_finesse = 1000.0

    class ZeroErrorBudget:
        def monte_carlo_analysis(self, samples, rng=None):
            return {"samples": samples}
        def sensitivity_analysis(self):
            return {}
        def rss_error(self):
            return 0.0

    class ControlSystem:
        def simulate(self, disturbances, time_axis):
            return {
                "frequency_lock": np.zeros(len(time_axis)),
                "dither_control": np.zeros(len(time_axis)),
            }

    simulator.error_budget = ZeroErrorBudget()
    simulator.control_system = ControlSystem()
    simulator.sagnac.cavity = SimpleNamespace(finesse=1000.0)
    simulator.sagnac.sensitivity = lambda shot_noise_limit=False: 1.0
    simulator.fault_config = {"fault_type": "none"}
    simulator.params.rotation_profile = "sine"
    simulator.params.rotation_amplitude = 1.25

    batch = simulator.simulate()
    rotation = batch["rotation_rate"]
    chunks = list(simulator.iter_noisy_signal_chunks(rotation, chunk_size=6, seed=17))
    streamed = {
        key: np.concatenate([chunk[key] for chunk in chunks])
        for key in ("time", "rotation_rate", "frequency_shift", "beat_frequency")
    }
    ideal_chunks = list(simulator.iter_ideal_signal_chunks(rotation, chunk_size=6))
    streamed["phase_output"] = np.concatenate(
        [chunk["phase_output"] for chunk in ideal_chunks]
    )
    streamed["accumulated_phase"] = np.concatenate(
        [chunk["accumulated_phase"] for chunk in ideal_chunks]
    )

    for key in (
        "time", "rotation_rate", "frequency_shift", "beat_frequency",
        "phase_output", "accumulated_phase",
    ):
        np.testing.assert_allclose(
            streamed[key], batch[key], rtol=1e-12, atol=1e-12,
            err_msg=f"batch/incremental mismatch: {key}",
        )


def test_incremental_noise_defaults_to_batch_white_and_flicker_only_contract():
    simulator = make_simulator(sample_rate=20, duration=1.0)
    simulator.params.noise_enabled = True
    simulator.params.noise_level = 0.4
    simulator._generate_flicker_noise = (
        lambda n, rng=None: np.zeros(n, dtype=float)
    )
    rotation = np.linspace(-1.0, 1.0, 11)
    chunks = list(
        simulator.iter_noisy_signal_chunks(rotation, chunk_size=3, seed=9)
    )
    brownian = np.concatenate([chunk["brownian_noise"] for chunk in chunks])
    assert np.count_nonzero(brownian) == 0


def test_incremental_brownian_noise_is_explicit_opt_in():
    simulator = make_simulator(sample_rate=20, duration=1.0)
    simulator.params.noise_enabled = True
    simulator.params.noise_level = 0.4
    simulator._generate_flicker_noise = (
        lambda n, rng=None: np.zeros(n, dtype=float)
    )
    rotation = np.linspace(-1.0, 1.0, 11)
    chunks = list(
        simulator.iter_noisy_signal_chunks(
            rotation, chunk_size=3, seed=9, include_brownian=True
        )
    )
    brownian = np.concatenate([chunk["brownian_noise"] for chunk in chunks])
    assert np.any(np.abs(brownian) > 0)


def test_streaming_white_and_pink_noise_statistics():
    simulator = make_simulator(sample_rate=1000, duration=10.0)
    simulator.params.noise_enabled = True
    simulator.params.noise_level = 0.7
    rotation = np.zeros(10001, dtype=float)
    chunks = list(
        simulator.iter_noisy_signal_chunks(
            rotation, chunk_size=997, seed=20261201
        )
    )
    white = np.concatenate([chunk["white_noise"] for chunk in chunks])
    pink = np.concatenate([chunk["flicker_noise"] for chunk in chunks])
    brownian = np.concatenate([chunk["brownian_noise"] for chunk in chunks])

    assert np.std(white) == pytest.approx(1e-3 * 0.7, rel=0.04)
    assert np.std(pink) == pytest.approx(1e-7 * 0.7, rel=0.12)
    assert np.count_nonzero(brownian) == 0


def test_seeded_streaming_noise_is_reproducible_and_chunk_invariant():
    simulator = make_simulator(sample_rate=100, duration=1.0)
    simulator.params.noise_enabled = True
    simulator.params.noise_level = 0.6
    rotation = np.linspace(-0.5, 0.5, 101)

    def collect(chunk_size):
        chunks = list(simulator.iter_noisy_signal_chunks(
            rotation, chunk_size=chunk_size, seed=8128
        ))
        assert chunks, f"no chunks generated for {chunk_size=}"
        result = {}
        for key in ("white_noise", "flicker_noise", "brownian_noise",
                    "noisy_frequency_shift"):
            values = [chunk[key] for chunk in chunks if key in chunk]
            assert values and all(value.size > 0 for value in values), key
            result[key] = np.concatenate(values)
        return result

    baseline = collect(101)
    for chunk_size in (1, 13, 37, 101):
        candidate = collect(chunk_size)
        for key in baseline:
            assert np.array_equal(candidate[key], baseline[key]), key

def test_batch_simulate_seed_replays_stochastic_outputs():
    simulator = make_simulator(sample_rate=20, duration=1.0)
    simulator.params.noise_enabled = True
    simulator.params.noise_level = 0.3
    simulator.params.disturbances_enabled = False
    simulator.params.temperature = 25.0
    simulator.sagnac.cavity = SimpleNamespace(finesse=1000.0)
    simulator.sagnac.sensitivity = lambda shot_noise_limit=False: 1.0
    simulator._generate_flicker_noise = (
        lambda n, rng=None: rng.standard_normal(n) * 1e-7
    )

    class ErrorBudget:
        def monte_carlo_analysis(self, n_samples, rng=None, seed=None):
            random_source = rng if rng is not None else np.random.default_rng(seed)
            return {"samples": random_source.normal(size=n_samples)}
        def sensitivity_analysis(self):
            return {}
        def rss_error(self):
            return 0.01

    class ControlSystem:
        def simulate(self, disturbances, time_axis):
            return {"frequency_lock": np.zeros(len(time_axis)),
                    "dither_control": np.zeros(len(time_axis))}

    simulator.error_budget = ErrorBudget()
    simulator.control_system = ControlSystem()
    simulator.fault_config = {"fault_type": "detector_noise",
                              "fault_severity": 0.5,
                              "fault_injection_time": 0.2}
    first = simulator.simulate(seed=31415)
    second = simulator.simulate(seed=31415)
    for key in ("frequency_shift", "phase_output", "accumulated_phase"):
        assert np.array_equal(first[key], second[key])
    assert np.array_equal(
        first["error_budget"]["monte_carlo"]["samples"],
        second["error_budget"]["monte_carlo"]["samples"],
    )


def test_flicker_noise_has_approximately_inverse_frequency_psd_slope():
    simulator = make_simulator(sample_rate=4096, duration=2.0)
    noise = simulator._generate_flicker_noise(
        8192, rng=np.random.default_rng(20261201)
    )
    spectrum = np.fft.rfft(noise)
    power = np.abs(spectrum) ** 2
    frequencies = np.fft.rfftfreq(noise.size, d=1 / 4096)
    mask = (frequencies >= 5.0) & (frequencies <= 1500.0)
    slope = np.polyfit(np.log10(frequencies[mask]), np.log10(power[mask]), 1)[0]
    assert np.std(noise) == pytest.approx(1e-7, rel=1e-10)
    assert slope == pytest.approx(-1.0, abs=0.03)


def test_brownian_random_walk_psd_has_inverse_square_slope():
    sample_rate = 4096.0
    sample_count = 65536
    rng = np.random.default_rng(20261201)
    brownian = np.cumsum(rng.standard_normal(sample_count) * 1e-7)

    segment_size = 4096
    periodograms = []
    for start in range(0, sample_count - segment_size + 1, segment_size // 2):
        segment = brownian[start:start + segment_size]
        segment = segment - np.mean(segment)
        periodograms.append(np.abs(np.fft.rfft(segment)) ** 2)
    mean_power = np.mean(periodograms, axis=0)
    frequencies = np.fft.rfftfreq(segment_size, d=1.0 / sample_rate)
    mask = (frequencies >= 3.0) & (frequencies <= 1000.0)
    slope = np.polyfit(
        np.log10(frequencies[mask]), np.log10(mean_power[mask]), 1
    )[0]
    assert slope == pytest.approx(-2.0, abs=0.2)


@pytest.mark.parametrize(
    "fault_type",
    [
        "optical_imperfection",
        "detector_noise",
        "amplifier_offset",
        "thermal_drift",
        "mechanical_vibration",
        "cavity_leak",
        "mirror_loss",
        "electrode_short",
        "control_loop_failure",
    ],
)
def test_fault_stream_matches_legacy_batch_fault_formula(fault_type):
    # Use the production streaming fault processor loaded in this test module.
    time_axis = np.linspace(0.0, 1.0, 101)
    baseline = np.random.default_rng(3).normal(0.0, 0.02, time_axis.size)
    severity = 0.4
    adjusted_rss = 0.003
    injection_time = 0.37
    injection_index = int(np.searchsorted(time_axis, injection_time, side="left"))
    seed = 512

    expected = baseline.copy()
    rng = np.random.default_rng(seed)
    active = slice(injection_index, None)
    random_scales = {
        "optical_imperfection": 2.0,
        "detector_noise": 3.0,
        "cavity_leak": 2.5,
        "mirror_loss": 1.5,
        "electrode_short": 4.0,
        "control_loop_failure": 3.5,
    }
    if fault_type in random_scales:
        term = rng.normal(
            0.0, adjusted_rss * severity * random_scales[fault_type],
            time_axis.size,
        )
        expected[active] += term[active]
    elif fault_type == "amplifier_offset":
        expected[active] += np.mean(baseline[:injection_index]) * severity * 5.0
    elif fault_type == "thermal_drift":
        drift = np.linspace(0.0, adjusted_rss * severity * 4.0, time_axis.size)
        expected[active] += drift[active]
    elif fault_type == "mechanical_vibration":
        vibration = (
            np.sin(2 * np.pi * 10.0 * time_axis)
            * adjusted_rss * severity * 3.0
        )
        expected[active] += vibration[active]

    stream = FaultInjectionStream(
        time_axis,
        {
            "fault_type": fault_type,
            "fault_severity": severity,
            "fault_injection_time": injection_time,
        },
        adjusted_rss,
        seed=seed,
    )
    actual = np.concatenate([
        stream.apply_chunk(baseline[start:start + 17])
        for start in range(0, baseline.size, 17)
    ])
    np.testing.assert_allclose(actual, expected, rtol=1e-13, atol=1e-13)


@pytest.mark.parametrize(
    ("fault_type", "noise_enabled", "brownian_enabled"),
    [
        ("none", False, False),
        ("detector_noise", True, False),
        ("thermal_drift", True, True),
        ("mechanical_vibration", True, False),
        ("control_loop_failure", True, True),
    ],
)
def test_b7_composite_signal_noise_fault_statistics_are_chunk_invariant(
    fault_type, noise_enabled, brownian_enabled
):
    sample_count = 4097
    sample_rate = 100.0
    duration = (sample_count - 1) / sample_rate
    rotation = 0.4 * np.sin(2 * np.pi * 0.7 * np.arange(sample_count) / sample_rate)
    seed = 20261202
    fault_config = {
        "fault_type": fault_type,
        "fault_severity": 0.35,
        "fault_injection_time": 12.345,
    }

    def execute(chunk_size):
        simulator = make_simulator(sample_rate=sample_rate, duration=duration)
        simulator.params.noise_enabled = noise_enabled
        simulator.params.noise_level = 0.45
        chunks = list(simulator.iter_noisy_signal_chunks(
            rotation, chunk_size=chunk_size, seed=seed,
            include_brownian=brownian_enabled,
        ))
        time_axis = np.linspace(0.0, duration, sample_count)
        fault = FaultInjectionStream(
            time_axis, fault_config, adjusted_rss_error=2e-4, seed=seed + 1
        )
        output = []
        for chunk in chunks:
            baseline_error = (
                chunk["noisy_frequency_shift"] - chunk["frequency_shift"]
            )
            faulted = fault.apply_chunk(baseline_error)
            measured = chunk["frequency_shift"] + faulted
            output.append({
                "measured": measured,
                "white": chunk["white_noise"],
                "flicker": chunk["flicker_noise"],
                "brownian": chunk["brownian_noise"],
                "fault_error": faulted,
                "beat": chunk["beat_frequency"],
            })
        arrays = {
            key: np.concatenate([item[key] for item in output])
            for key in output[0]
        }
        measured_all = arrays["measured"]
        stats = {
            "count": int(measured_all.size),
            "mean": float(np.mean(measured_all)),
            "std": float(np.std(measured_all)),
            "min": float(np.min(measured_all)),
            "max": float(np.max(measured_all)),
        }
        return arrays, stats
    reference, reference_stats = execute(sample_count)
    for chunk_size in (1, 17, 128, 511):
        candidate, candidate_stats = execute(chunk_size)
        for key in reference:
            np.testing.assert_allclose(
                candidate[key], reference[key], rtol=1e-12, atol=1e-18,
                err_msg=f"{fault_type=} {noise_enabled=} {brownian_enabled=} {key=}",
            )
        for key in ("count", "mean", "std", "min", "max"):
            assert candidate_stats[key] == pytest.approx(
                reference_stats[key], rel=1e-13, abs=1e-13
            )


def test_streaming_pink_noise_is_chunk_boundary_invariant_and_bounded():
    PinkNoiseStream = system_module.PinkNoiseStream
    expected_stream = PinkNoiseStream(np.random.default_rng(123), rows=16)
    expected = expected_stream.generate(10003)

    candidate_stream = PinkNoiseStream(np.random.default_rng(123), rows=16)
    pieces = [
        candidate_stream.generate(size)
        for size in (1, 17, 128, 997, 8860)
    ]
    actual = np.concatenate(pieces)
    assert np.array_equal(actual, expected)
    assert candidate_stream.values.shape == (16,)
    assert candidate_stream.counter == 10003


def test_streaming_pink_noise_has_approximately_inverse_frequency_psd():
    pink = system_module.PinkNoiseStream(
        np.random.default_rng(42), rows=16
    ).generate(262144)
    segment_size = 8192
    periodograms = []
    for start in range(0, pink.size - segment_size + 1, segment_size // 2):
        segment = pink[start:start + segment_size]
        segment = segment - np.mean(segment)
        periodograms.append(np.abs(np.fft.rfft(segment)) ** 2)
    power = np.mean(periodograms, axis=0)
    frequency = np.fft.rfftfreq(segment_size, d=1.0 / 4096.0)
    mask = (frequency >= 2.0) & (frequency <= 100.0)
    slope = np.polyfit(
        np.log10(frequency[mask]), np.log10(power[mask]), 1
    )[0]
    assert slope == pytest.approx(-1.0, abs=0.15)
    assert np.std(pink) == pytest.approx(1e-7, rel=0.08)


def test_noisy_signal_stream_does_not_materialize_full_flicker_record():
    sample_count = 10003
    rotation = np.zeros(sample_count)
    simulator = make_simulator(sample_rate=100, duration=sample_count / 100)
    simulator.params.noise_enabled = True
    simulator.params.noise_level = 0.5
    chunks = simulator.iter_noisy_signal_chunks(
        rotation, chunk_size=127, seed=20261202
    )
    first = next(chunks)
    assert first["flicker_noise"].size == 127
    assert first["white_noise"].size == 127
    assert first["brownian_noise"].size == 127


@pytest.mark.parametrize("profile_type", ["step", "sine", "ramp"])
@pytest.mark.parametrize("chunk_size", [1, 7, 64])
def test_deterministic_rotation_profiles_are_generated_in_bounded_chunks(profile_type, chunk_size):
    simulator = make_simulator(sample_rate=20, duration=1.0)
    simulator.params.rotation_profile = profile_type
    chunks = list(simulator.iter_rotation_profile_chunks(chunk_size=chunk_size))
    times = np.concatenate([item[0] for item in chunks])
    rotation = np.concatenate([item[1] for item in chunks])

    reference_time = np.arange(20, dtype=float) / 20.0
    amplitude = simulator.params.rotation_amplitude
    if profile_type == "step":
        expected = np.where(reference_time >= 1.0 / 3.0, amplitude, 0.0)
    elif profile_type == "sine":
        expected = amplitude * np.sin(2 * np.pi * reference_time)
    else:
        expected = amplitude * reference_time

    np.testing.assert_allclose(times, reference_time, rtol=0.0, atol=1e-15)
    np.testing.assert_allclose(rotation, expected, rtol=1e-13, atol=1e-13)
    assert all(len(item[0]) <= chunk_size and len(item[1]) <= chunk_size for item in chunks)


def test_incremental_noisy_kernel_does_not_materialize_full_time_or_rotation_arrays():
    simulator = make_simulator(sample_rate=20, duration=1.0)
    simulator.params.rotation_profile = "sine"
    simulator.params.noise_enabled = False
    chunks = list(simulator.iter_noisy_signal_chunks(
        rotation_profile=None, chunk_size=3, seed=123
    ))
    assert sum(len(chunk["time"]) for chunk in chunks) == 20
    assert all(len(chunk["time"]) <= 3 for chunk in chunks)
    assert simulator.time_vector is None
    np.testing.assert_allclose(
        np.concatenate([chunk["rotation_rate"] for chunk in chunks]),
        2.0 * np.sin(2 * np.pi * np.arange(20, dtype=float) / 20.0),
        rtol=1e-13, atol=1e-13,
    )




def test_nominal_duration_and_sample_rate_define_half_open_uniform_time_grid():
    simulator = make_simulator(sample_rate=2000, duration=0.05)
    rotation = simulator.generate_rotation_profile("sine")
    expected_count = int(0.05 * 2000)
    assert rotation.size == expected_count
    assert simulator.time_vector[0] == 0.0
    assert simulator.time_vector[-1] == pytest.approx((expected_count - 1) / 2000)
    np.testing.assert_allclose(np.diff(simulator.time_vector), 1.0 / 2000, atol=1e-15)
    assert simulator.time_vector[-1] < simulator.params.duration

def test_random_rotation_profile_is_not_silently_chunk_filtered():
    simulator = make_simulator(sample_rate=20, duration=1.0)
    simulator.params.rotation_profile = "random"
    with pytest.raises(ValueError, match="依赖整段 filtfilt"):
        list(simulator.iter_rotation_profile_chunks(chunk_size=4))


@pytest.mark.parametrize("fault_type", [
    "optical_imperfection", "detector_noise", "cavity_leak",
    "mirror_loss", "electrode_short", "control_loop_failure",
    "thermal_drift", "mechanical_vibration", "amplifier_offset",
])
def test_fault_stream_without_full_time_axis_matches_legacy_axis_path(fault_type):
    count = 37
    duration = 1.0
    time_axis = np.linspace(0.0, duration, count)
    baseline = np.linspace(-0.01, 0.02, count)
    config = {
        "fault_type": fault_type,
        "fault_severity": 0.6,
        "fault_injection_time": 0.37,
    }

    def run(use_axis, chunk_size):
        stream = FaultInjectionStream(
            time_axis if use_axis else None,
            config,
            adjusted_rss_error=0.002,
            seed=1234,
            total_samples=None if use_axis else count,
            duration=None if use_axis else duration,
        )
        chunks = [
            stream.apply_chunk(baseline[start:start + chunk_size])
            for start in range(0, count, chunk_size)
        ]
        if not use_axis:
            assert stream.time_axis is None
            assert not hasattr(stream, "random_fault_record")
        return np.concatenate(chunks)

    reference = run(True, count)
    np.testing.assert_allclose(run(False, 1), reference, rtol=1e-12, atol=1e-15)
    np.testing.assert_allclose(run(False, 7), reference, rtol=1e-12, atol=1e-15)


def test_streaming_kernel_honors_explicit_sample_count_over_float_product():
    simulator = make_simulator(sample_rate=20, duration=1.0)
    simulator.params.rotation_profile = "ramp"
    simulator.params.noise_enabled = False
    chunks = list(simulator.iter_noisy_signal_chunks(
        rotation_profile=None, chunk_size=4, seed=7, sample_count=21
    ))
    time_axis = np.concatenate([chunk["time"] for chunk in chunks])
    rotation = np.concatenate([chunk["rotation_rate"] for chunk in chunks])
    assert time_axis.size == 21
    assert rotation.size == 21
    np.testing.assert_allclose(time_axis, np.arange(21, dtype=float) / 20.0, atol=1e-15)
