from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

import numpy as np

from .discrete_control import DiscreteControlLoop


@dataclass
class FirstOrderActuatorState:
    output: float = 0.0
    sample_index: int = 0


class FirstOrderFrequencyActuator:
    """Explicit first-order frequency actuator/plant surrogate.

    This is an engineering placeholder for integration and numerical tests,
    not a calibrated laser-cavity/PZT/thermal actuator model. Its parameters
    must be replaced by measured actuator gain, time constant and limits
    before making physical performance claims.
    """

    def __init__(
        self,
        gain_hz_per_unit: float,
        time_constant_s: float,
        dt: float,
        output_min: float = -np.inf,
        output_max: float = np.inf,
    ):
        values = (gain_hz_per_unit, time_constant_s, dt, output_min, output_max)
        if not all(np.isfinite(value) or np.isinf(value) for value in values):
            raise ValueError("执行器参数必须为有效数值")
        if time_constant_s <= 0 or dt <= 0:
            raise ValueError("执行器时间常数和采样周期必须大于 0")
        if output_min >= output_max:
            raise ValueError("执行器输出下限必须小于上限")
        if not np.isfinite(gain_hz_per_unit):
            raise ValueError("执行器增益必须为有限数值")

        self.gain = float(gain_hz_per_unit)
        self.tau = float(time_constant_s)
        self.dt = float(dt)
        self.output_min = float(output_min)
        self.output_max = float(output_max)
        self.alpha = 1.0 - np.exp(-self.dt / self.tau)
        self.state = FirstOrderActuatorState()

    def reset(self) -> None:
        self.state = FirstOrderActuatorState()

    def step(self, command: float) -> Dict[str, float]:
        if not np.isfinite(command):
            raise ValueError("执行器指令必须为有限数值")
        target = np.clip(
            self.gain * float(command), self.output_min, self.output_max
        )
        self.state.output += self.alpha * (target - self.state.output)
        self.state.sample_index += 1
        return {
            "command": float(command),
            "actuator_output": float(self.state.output),
        }

    def process_chunk(self, commands: np.ndarray) -> Dict[str, np.ndarray]:
        values = np.asarray(commands, dtype=float)
        if values.ndim != 1 or not np.all(np.isfinite(values)):
            raise ValueError("commands 必须是一维有限数值")
        output = np.empty(values.size, dtype=float)
        for index, command in enumerate(values):
            output[index] = self.step(float(command))["actuator_output"]
        return {"actuator_output": output}


class FrequencyLockClosedLoop:
    """Causal controller + first-order actuator + frequency-error plant.

    The plant state is residual cavity frequency error. The actuator output
    corrects that error sample by sample. Sign convention:
        error = measured_frequency - reference_frequency
        controller uses reference - measured (negative feedback)
        actuator correction is added to residual error.
    Controller gains must therefore be chosen for this sign convention.
    """

    def __init__(
        self,
        controller: DiscreteControlLoop,
        actuator: FirstOrderFrequencyActuator,
        initial_frequency_error_hz: float = 0.0,
        reference_frequency_hz: float = 0.0,
    ):
        if not np.isfinite(initial_frequency_error_hz) or not np.isfinite(reference_frequency_hz):
            raise ValueError("频率初始误差和参考值必须为有限数值")
        if not np.isclose(controller.dt, actuator.dt):
            raise ValueError("控制器与执行器采样周期必须一致")
        self.controller = controller
        self.actuator = actuator
        self.frequency_error_hz = float(initial_frequency_error_hz)
        self.reference_frequency_hz = float(reference_frequency_hz)
        self.previous_actuator_correction_hz = 0.0
        self.sample_index = 0

    def reset(self, initial_frequency_error_hz: float = 0.0) -> None:
        if not np.isfinite(initial_frequency_error_hz):
            raise ValueError("初始频率误差必须为有限数值")
        self.controller.reset()
        self.actuator.reset()
        self.frequency_error_hz = float(initial_frequency_error_hz)
        self.previous_actuator_correction_hz = 0.0
        self.sample_index = 0

    def step(self, disturbance_hz: float = 0.0) -> Dict[str, float]:
        if not np.isfinite(disturbance_hz):
            raise ValueError("频率扰动必须为有限数值")
        measured = self.frequency_error_hz + float(disturbance_hz)
        control = self.controller.step(
            measurement=measured,
            reference=self.reference_frequency_hz,
        )
        actuator = self.actuator.step(control["filtered_control"])
        # The actuator output is an absolute correction state. Apply only its
        # change to the residual frequency error; adding the full actuator
        # output every sample would repeatedly integrate the same correction.
        correction_delta = (
            actuator["actuator_output"] - self.previous_actuator_correction_hz
        )
        # disturbance_hz is an additive measurement disturbance, not a
        # per-sample integrated plant increment. Only actuator motion changes
        # the stored residual plant state.
        self.frequency_error_hz += correction_delta
        self.previous_actuator_correction_hz = actuator["actuator_output"]
        self.sample_index += 1
        return {
            "measured_frequency_error_hz": float(measured),
            "controller_error": control["error"],
            "control_command": control["control"],
            "actuator_correction_hz": actuator["actuator_output"],
            "residual_frequency_error_hz": float(self.frequency_error_hz),
        }

    def process_chunk(self, disturbances_hz: np.ndarray) -> Dict[str, np.ndarray]:
        values = np.asarray(disturbances_hz, dtype=float)
        if values.ndim != 1 or not np.all(np.isfinite(values)):
            raise ValueError("disturbances_hz 必须是一维有限数值")
        keys = (
            "measured_frequency_error_hz",
            "controller_error",
            "control_command",
            "actuator_correction_hz",
            "residual_frequency_error_hz",
        )
        result = {key: np.empty(values.size, dtype=float) for key in keys}
        for index, disturbance in enumerate(values):
            sample = self.step(float(disturbance))
            for key in keys:
                result[key][index] = sample[key]
        return result
