"""Validation helpers for user-facing Gyro simulation configuration.

Keep these checks independent of Flet so they can be exercised in CI and reused
by the launcher, GUI, and future APIs.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

ROTATION_PROFILES = frozenset({"sine", "step", "ramp", "random"})
FAULT_TYPES = frozenset(
    {
        "none",
        "optical_imperfection",
        "detector_noise",
        "amplifier_offset",
        "thermal_drift",
        "mechanical_vibration",
        "cavity_leak",
        "mirror_loss",
        "electrode_short",
        "control_loop_failure",
    }
)

# The current system simulator materializes several float64 arrays at once.
# Bound workbench requests to avoid accidental multi-gigabyte allocations.
MAX_SIMULATION_SAMPLES = 2_000_000


def _finite_number(value: Any, field: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} 必须是有效数字") from exc
    if not math.isfinite(number):
        raise ValueError(f"{field} 必须是有限数值")
    return number


def validate_simulation_config(config: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and normalize a full Gyro config without mutating the input."""
    if not isinstance(config, Mapping):
        raise ValueError("配置必须是 JSON 对象")
    simulation = config.get("simulation")
    if not isinstance(simulation, Mapping):
        raise ValueError("缺少 simulation 仿真配置")

    duration = _finite_number(simulation.get("duration"), "仿真时长")
    sample_rate = _finite_number(simulation.get("sample_rate"), "采样率")
    temperature = _finite_number(simulation.get("temperature"), "环境温度")
    amplitude = _finite_number(simulation.get("rotation_amplitude"), "旋转幅度")
    noise_level = _finite_number(simulation.get("noise_level", 0.5), "噪声水平")
    fault_severity = _finite_number(simulation.get("fault_severity", 0.5), "故障严重程度")
    injection_time = _finite_number(simulation.get("fault_injection_time", 0.0), "故障注入时间")

    if duration <= 0:
        raise ValueError("仿真时长必须大于 0 s")
    if sample_rate <= 0:
        raise ValueError("采样率必须大于 0 Hz")
    sample_count = duration * sample_rate
    if sample_count < 2:
        raise ValueError("仿真至少需要 2 个采样点，请增加时长或采样率")
    if sample_count > MAX_SIMULATION_SAMPLES:
        raise ValueError(
            f"当前配置需要 {sample_count:,.0f} 个采样点，超过工作台上限 "
            f"{MAX_SIMULATION_SAMPLES:,}；请缩短仿真时长或降低采样率"
        )
    if temperature <= -273.15:
        raise ValueError("环境温度不能低于绝对零度（-273.15 °C）")
    if amplitude < 0:
        raise ValueError("旋转幅度不能为负数")
    if not 0.1 <= noise_level <= 1.0:
        raise ValueError("噪声水平范围为 0.1–1.0")
    if not 0.1 <= fault_severity <= 1.0:
        raise ValueError("故障严重程度范围为 0.1–1.0")
    if not 0 <= injection_time <= duration:
        raise ValueError("故障注入时间必须位于 0 到仿真时长之间")

    profile = simulation.get("rotation_profile")
    if not isinstance(profile, str) or profile not in ROTATION_PROFILES:
        raise ValueError(f"不支持的旋转工况：{profile!r}")
    fault_type = simulation.get("fault_type", "none")
    if not isinstance(fault_type, str) or fault_type not in FAULT_TYPES:
        raise ValueError(f"不支持的故障类型：{fault_type!r}")

    for flag in ("noise_enabled", "disturbances_enabled"):
        if flag in simulation and not isinstance(simulation[flag], bool):
            raise ValueError(f"{flag} 必须为布尔值")

    laser_gyro = config.get("laser_gyro", {})
    if not isinstance(laser_gyro, Mapping):
        raise ValueError("laser_gyro 必须是对象")
    positive_laser_fields = {
        "laser_wavelength": "激光波长",
        "cavity_length": "谐振腔长度",
        "cavity_area": "谐振腔面积",
        "cavity_perimeter": "谐振腔周长",
        "cavity_finesse": "谐振腔精细度",
    }
    normalized_laser = dict(laser_gyro)
    for field, label in positive_laser_fields.items():
        if field in laser_gyro:
            number = _finite_number(laser_gyro[field], label)
            if number <= 0:
                raise ValueError(f"{label}必须大于 0")
            normalized_laser[field] = number
    wavelength = normalized_laser.get("laser_wavelength")
    
    normalized = {key: value for key, value in config.items()}
    normalized_simulation = dict(simulation)
    normalized_simulation.update(
        {
            "duration": duration,
            "sample_rate": sample_rate,
            "temperature": temperature,
            "rotation_amplitude": amplitude,
            "noise_level": noise_level,
            "fault_severity": fault_severity,
            "fault_injection_time": injection_time,
            "fault_type": fault_type,
        }
    )
    normalized["simulation"] = normalized_simulation
    if laser_gyro:
        normalized["laser_gyro"] = normalized_laser
    return normalized
