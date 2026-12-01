from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

import numpy as np

from .discrete_control import DiscreteControlLoop


@dataclass
class DitherState:
    sample_index: int = 0
    lowpass_output: float = 0.0


class CausalDitherDemodulator:
    """Causal synchronous demodulator with phase-continuous dither reference.

    The implementation uses a one-pole low-pass state rather than filtfilt, so
    it can operate sample-by-sample and retain state across chunks. Input
    scaling and the physical dither-to-optical-response coefficient must be
    calibrated against a real gyro model before this error is interpreted as
    a physical bias estimate.
    """

    def __init__(
        self,
        sample_rate_hz: float,
        dither_frequency_hz: float,
        dither_amplitude: float,
        lowpass_cutoff_hz: float,
        initial_phase_rad: float = 0.0,
    ):
        values = (
            sample_rate_hz,
            dither_frequency_hz,
            dither_amplitude,
            lowpass_cutoff_hz,
            initial_phase_rad,
        )
        if not all(np.isfinite(value) for value in values):
            raise ValueError("抖动解调参数必须为有限数值")
        if sample_rate_hz <= 0 or dither_frequency_hz <= 0:
            raise ValueError("采样率和抖动频率必须大于 0")
        if dither_frequency_hz >= sample_rate_hz / 2:
            raise ValueError("抖动频率必须低于 Nyquist 频率")
        if lowpass_cutoff_hz <= 0 or lowpass_cutoff_hz >= sample_rate_hz / 2:
            raise ValueError("低通截止频率必须处于 (0, Nyquist)")
        if dither_amplitude <= 0:
            raise ValueError("抖动幅度必须大于 0")

        self.sample_rate = float(sample_rate_hz)
        self.dt = 1.0 / self.sample_rate
        self.frequency = float(dither_frequency_hz)
        self.amplitude = float(dither_amplitude)
        self.cutoff = float(lowpass_cutoff_hz)
        self.phase0 = float(initial_phase_rad)
        self.alpha = 1.0 - np.exp(-2.0 * np.pi * self.cutoff * self.dt)
        self.state = DitherState()

    def reset(self) -> None:
        self.state = DitherState()

    def process_chunk(self, input_signal: np.ndarray) -> Dict[str, np.ndarray]:
        values = np.asarray(input_signal, dtype=float)
        if values.ndim != 1 or not np.all(np.isfinite(values)):
            raise ValueError("input_signal 必须是一维有限数值")
        n = values.size
        indices = self.state.sample_index + np.arange(n)
        phase = self.phase0 + 2.0 * np.pi * self.frequency * indices / self.sample_rate
        reference = self.amplitude * np.sin(phase)
        mixed = values * reference

        filtered = np.empty(n, dtype=float)
        output = self.state.lowpass_output
        for index, sample in enumerate(mixed):
            output += self.alpha * (float(sample) - output)
            filtered[index] = output

        self.state.lowpass_output = float(output)
        self.state.sample_index += n
        return {
            "dither_reference": reference,
            "demodulated": mixed,
            "demodulated_error": filtered,
        }


class DitherControlStream:
    """Chunk-persistent dither demodulation and optional discrete controller.

    This is a causal signal-processing/control primitive. It intentionally
    does not claim a calibrated mechanical dither actuator or optical
    bias-response plant; those require device-specific parameters.
    """

    def __init__(
        self,
        demodulator: CausalDitherDemodulator,
        controller: Optional[DiscreteControlLoop] = None,
    ):
        if controller is not None and not np.isclose(controller.dt, demodulator.dt):
            raise ValueError("抖动解调器与控制器采样周期必须一致")
        self.demodulator = demodulator
        self.controller = controller

    def reset(self) -> None:
        self.demodulator.reset()
        if self.controller is not None:
            self.controller.reset()

    def process_chunk(self, input_signal: np.ndarray) -> Dict[str, np.ndarray]:
        demodulated = self.demodulator.process_chunk(input_signal)
        if self.controller is not None:
            control = self.controller.process_chunk(
                demodulated["demodulated_error"]
            )
        else:
            zeros = np.zeros(len(input_signal), dtype=float)
            control = {
                "error": demodulated["demodulated_error"],
                "control": zeros,
                "filtered_control": zeros,
            }
        return {
            **demodulated,
            "control_error": control["error"],
            "control_output": control["control"],
            "filtered_control_output": control["filtered_control"],
        }
