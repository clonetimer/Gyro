from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

import numpy as np


@dataclass
class DiscreteLoopState:
    """Persistent state for one sample-by-sample discrete controller."""

    integral: float = 0.0
    previous_error: float = 0.0
    lowpass_output: float = 0.0
    sample_index: int = 0


class DiscreteControlLoop:
    """Causal discrete-time control-loop primitive with chunk-persistent state.

    This is deliberately separate from the legacy TransferFunction/filtfilt
    analysis paths. It defines a new causal execution contract for online use;
    model-specific plant coupling and calibrated loop dynamics remain future
    integration work.
    """

    def __init__(
        self,
        proportional_gain: float,
        integral_gain: float,
        derivative_gain: float = 0.0,
        dt: float = 1e-6,
        lowpass_cutoff_hz: Optional[float] = None,
    ):
        values = (proportional_gain, integral_gain, derivative_gain, dt)
        if not all(np.isfinite(value) for value in values):
            raise ValueError("控制器参数必须为有限数值")
        if dt <= 0:
            raise ValueError("dt 必须大于 0")
        if lowpass_cutoff_hz is not None:
            if not np.isfinite(lowpass_cutoff_hz) or lowpass_cutoff_hz <= 0:
                raise ValueError("低通截止频率必须为有限正数")
            if lowpass_cutoff_hz >= 0.5 / dt:
                raise ValueError("低通截止频率必须低于 Nyquist 频率")

        self.kp = float(proportional_gain)
        self.ki = float(integral_gain)
        self.kd = float(derivative_gain)
        self.dt = float(dt)
        self.lowpass_cutoff_hz = lowpass_cutoff_hz
        self.state = DiscreteLoopState()
        self.alpha = (
            1.0 - np.exp(-2.0 * np.pi * lowpass_cutoff_hz * self.dt)
            if lowpass_cutoff_hz is not None else 1.0
        )

    def reset(self) -> None:
        self.state = DiscreteLoopState()

    def step(self, measurement: float, reference: float = 0.0) -> Dict[str, float]:
        """Advance exactly one sample and return error/control/filtered output."""
        if not np.isfinite(measurement) or not np.isfinite(reference):
            raise ValueError("测量值和参考值必须为有限数值")

        error = float(reference - measurement)
        self.state.integral += error * self.dt
        derivative = (
            (error - self.state.previous_error) / self.dt
            if self.state.sample_index else 0.0
        )
        control = (
            self.kp * error
            + self.ki * self.state.integral
            + self.kd * derivative
        )
        self.state.previous_error = error
        self.state.lowpass_output += self.alpha * (control - self.state.lowpass_output)
        self.state.sample_index += 1

        return {
            "error": error,
            "control": float(control),
            "filtered_control": float(self.state.lowpass_output),
        }

    def process_chunk(
        self,
        measurements: np.ndarray,
        references: Optional[np.ndarray] = None,
    ) -> Dict[str, np.ndarray]:
        """Process sequential samples while retaining state between chunks."""
        values = np.asarray(measurements, dtype=float)
        if values.ndim != 1:
            raise ValueError("measurements 必须是一维数组")
        if not np.all(np.isfinite(values)):
            raise ValueError("measurements 必须全部为有限数值")
        if references is None:
            refs = np.zeros(values.size, dtype=float)
        else:
            refs = np.asarray(references, dtype=float)
            if refs.shape != values.shape or not np.all(np.isfinite(refs)):
                raise ValueError("references 必须与 measurements 等长且全部有限")

        errors = np.empty(values.size, dtype=float)
        controls = np.empty(values.size, dtype=float)
        filtered = np.empty(values.size, dtype=float)
        for index, (measurement, reference) in enumerate(zip(values, refs)):
            result = self.step(float(measurement), float(reference))
            errors[index] = result["error"]
            controls[index] = result["control"]
            filtered[index] = result["filtered_control"]

        return {
            "error": errors,
            "control": controls,
            "filtered_control": filtered,
        }
