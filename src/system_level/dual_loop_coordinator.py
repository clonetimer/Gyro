from __future__ import annotations

from typing import Dict, Optional

import numpy as np

from .dither_control_stream import DitherControlStream
from .frequency_lock_plant import FrequencyLockClosedLoop


class DualLoopCoordinator:
    """Sample-synchronous scheduler for independent frequency and dither loops.

    The coordinator guarantees common chunk boundaries and sample counts. It
    deliberately does not inject cross-loop coupling by default: a physical
    coupling matrix must be identified from device measurements or a validated
    optical/electromechanical model before being enabled.
    """

    def __init__(
        self,
        frequency_lock: FrequencyLockClosedLoop,
        dither_control: DitherControlStream,
    ):
        self.frequency_lock = frequency_lock
        self.dither_control = dither_control
        self.processed_samples = 0

        frequency_dt = self.frequency_lock.controller.dt
        dither_dt = self.dither_control.demodulator.dt
        if not np.isclose(frequency_dt, dither_dt, rtol=1e-12, atol=0.0):
            raise ValueError("稳频环与抖动环采样周期必须一致")
        self.dt = float(frequency_dt)

    def reset(
        self,
        initial_frequency_error_hz: float = 0.0,
    ) -> None:
        self.frequency_lock.reset(initial_frequency_error_hz)
        self.dither_control.reset()
        self.processed_samples = 0

    def process_chunk(
        self,
        frequency_disturbance_hz: np.ndarray,
        optical_measurement: np.ndarray,
    ) -> Dict[str, np.ndarray]:
        frequency = np.asarray(frequency_disturbance_hz, dtype=float)
        optical = np.asarray(optical_measurement, dtype=float)
        if frequency.ndim != 1 or optical.ndim != 1:
            raise ValueError("双环输入必须是一维数组")
        if frequency.shape != optical.shape:
            raise ValueError("稳频环和抖动环输入采样数量必须一致")
        if not np.all(np.isfinite(frequency)) or not np.all(np.isfinite(optical)):
            raise ValueError("双环输入必须全部为有限数值")

        # Both loops advance exactly the same number of samples before the
        # coordinator emits a combined chunk. No synthetic cross-coupling.
        frequency_result = self.frequency_lock.process_chunk(frequency)
        dither_result = self.dither_control.process_chunk(optical)
        self.processed_samples += frequency.size

        return {
            **{f"frequency_lock_{key}": value for key, value in frequency_result.items()},
            **{f"dither_{key}": value for key, value in dither_result.items()},
            "sample_index": np.arange(
                self.processed_samples - frequency.size,
                self.processed_samples,
                dtype=np.int64,
            ),
            "time": np.arange(
                self.processed_samples - frequency.size,
                self.processed_samples,
                dtype=float,
            ) * self.dt,
        }

    def snapshot(self) -> Dict[str, object]:
        return {
            "processed_samples": self.processed_samples,
            "frequency_lock_samples": self.frequency_lock.sample_index,
            "dither_samples": self.dither_control.demodulator.state.sample_index,
            "sample_period_s": self.dt,
            "coupling_mode": "independent_synchronous_no_calibrated_cross_coupling",
        }
