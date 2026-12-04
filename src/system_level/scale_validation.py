"""Compare deterministic beat-frequency telemetry at two sample rates."""

from dataclasses import dataclass

import numpy as np

from .system_simulator import LaserGyroSystemSimulator, SimulationParameters


SAMPLE_RATES = (5000, 10000, 20000)
PROFILES = {
    "zero": "零速",
    "positive": "恒定正转",
    "negative": "恒定反转",
    "step": "角速度阶跃",
    "sine": "低速正弦过零",
}
DURATION = 0.4


@dataclass
class ScaleCalibration:
    time: np.ndarray
    rotation: np.ndarray
    beat_hz: np.ndarray
    reference_beat_hz: np.ndarray
    comparison_beat_hz: np.ndarray
    bias_hz: float
    reference_scale: float
    measured_scale: float | None
    reference_max_error_hz: float
    comparison_max_error_hz: float


def _run(profile: str, amplitude: float, sample_rate: int):
    params = SimulationParameters(duration=DURATION, sample_rate=sample_rate, noise_enabled=False)
    simulator = LaserGyroSystemSimulator(params)
    sample = np.arange(round(DURATION * sample_rate))
    time = sample / sample_rate
    if profile == "step":
        rotation = amplitude * (sample >= round(DURATION * sample_rate / 2))
    elif profile == "sine":
        rotation = amplitude * np.sin(2 * np.pi * time / DURATION)
    else:
        rotation = np.full(len(sample), {"zero": 0, "positive": amplitude, "negative": -amplitude}[profile])
    return simulator, simulator.simulate(rotation)


def run_calibration(profile: str, amplitude: float, rate: int, comparison_rate: int) -> ScaleCalibration:
    if profile not in PROFILES or rate not in SAMPLE_RATES or comparison_rate not in SAMPLE_RATES:
        raise ValueError("请选择支持的输入工况和采样率。")
    if rate == comparison_rate:
        raise ValueError("请选择两种不同的采样率。")
    if not np.isfinite(amplitude) or amplitude <= 0:
        raise ValueError("角速度幅值须为有限的正数。")

    simulator, primary = _run(profile, amplitude, rate)
    _, comparison = _run(profile, amplitude, comparison_rate)
    bias = float(simulator.sagnac.beat_frequency(np.zeros(1))[0])
    cavity = simulator.sagnac.cavity
    reference_scale = 4 * cavity.area / (cavity.wavelength * cavity.perimeter)
    rotation = primary["true_rotation_rate"]
    beat = primary["beat_frequency"]
    reference = bias + reference_scale * rotation
    shared_rate = min(rate, comparison_rate)
    shared_primary = beat[::rate // shared_rate]
    shared_comparison = comparison["beat_frequency"][::comparison_rate // shared_rate]
    measured_scale = None
    if np.ptp(rotation) > 0:
        centered = rotation - rotation.mean()
        measured_scale = float(np.dot(centered, beat - beat.mean()) / np.dot(centered, centered))
    return ScaleCalibration(
        primary["time"], rotation, beat, reference, shared_comparison, bias, reference_scale, measured_scale,
        float(np.max(np.abs(beat - reference))),
        float(np.max(np.abs(shared_primary - shared_comparison))),
    )
