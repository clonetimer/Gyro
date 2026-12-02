"""Evidence-only experiment report and comparison helpers for the Web UI."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping

METRIC_LABELS = {
    "time": ("时间", "s"),
    "rotation_rate": ("旋转速率", "rad/s"),
    "frequency_shift": ("萨格纳克频移", "Hz"),
    "beat_frequency": ("拍频", "Hz"),
    "phase_output": ("相位输出", "rad"),
    "accumulated_phase": ("累积相位", "rad"),
}
CONFIG_LABELS = {
    "duration": ("仿真时长", "s"),
    "sample_rate": ("采样率", "Hz"),
    "temperature": ("环境温度", "°C"),
    "rotation_profile": ("旋转工况", ""),
    "rotation_amplitude": ("旋转幅度", "rad/s"),
    "noise_enabled": ("启用噪声", ""),
    "noise_level": ("噪声水平", ""),
    "disturbances_enabled": ("启用扰动", ""),
    "fault_type": ("故障类型", ""),
    "fault_severity": ("故障严重程度", ""),
    "fault_injection_time": ("故障注入时间", "s"),
    "seed": ("随机种子", ""),
}


def _format_value(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.9g}"
    if isinstance(value, (dict, list, tuple)):
        return str(value)
    if value is None:
        return "未记录"
    return str(value)


def build_experiment_report(record: Mapping[str, Any], *, generated_at: str | None = None) -> str:
    """Build a reproducible report from persisted metadata and summary evidence.

    The report deliberately avoids reading/embedding raw waveform arrays and
    never upgrades uncalibrated simulation outputs into device qualification.
    """
    config = record.get("config") or {}
    simulation = config.get("simulation") or {}
    laser = config.get("laser_gyro") or {}
    summary = record.get("summary") or {}
    created = generated_at or datetime.now().astimezone().isoformat(timespec="seconds")
    lines = [
        "激光陀螺仿真实验报告",
        "=" * 64,
        f"报告生成时间: {created}",
        f"实验编号: {record.get('run_id', '未记录')}",
        f"实验状态: {record.get('status', '未记录')}",
        f"执行模式: {record.get('mode', '未记录')}",
        f"随机种子: {record.get('seed', simulation.get('seed', '未指定'))}",
        f"创建时间: {record.get('created_at', '未记录')}",
        f"开始时间: {record.get('started_at', '未记录')}",
        f"结束时间: {record.get('finished_at', '未记录')}",
        "",
        "1. 仿真工况",
        "-" * 40,
    ]
    for key, (label, unit) in CONFIG_LABELS.items():
        if key not in simulation:
            continue
        suffix = f" {unit}" if unit else ""
        lines.append(f"{label}: {_format_value(simulation[key])}{suffix}")
    lines.extend(["", "2. 激光陀螺关键参数", "-" * 40])
    laser_labels = {
        "laser_wavelength": ("激光波长", "m"),
        "cavity_length": ("谐振腔长度", "m"),
        "cavity_area": ("谐振腔面积", "m²"),
        "cavity_perimeter": ("谐振腔周长", "m"),
        "cavity_finesse": ("谐振腔精细度", ""),
    }
    for key, (label, unit) in laser_labels.items():
        if key in laser:
            lines.append(f"{label}: {_format_value(laser[key])}{(' ' + unit) if unit else ''}")

    lines.extend(["", "3. 仿真数据统计", "-" * 40])
    found = False
    for key, (label, unit) in METRIC_LABELS.items():
        metric = summary.get(key)
        if not isinstance(metric, Mapping):
            continue
        found = True
        lines.append(f"[{label}]")
        for stat in ("count", "min", "max", "mean"):
            if stat in metric:
                suffix = f" {unit}" if unit and stat != "count" else ""
                lines.append(f"  {stat}: {_format_value(metric[stat])}{suffix}")
    if not found:
        lines.append("当前实验没有持久化的通道统计信息。")
    if "error_statistics" in summary:
        lines.extend(["", "误差统计:", _format_value(summary["error_statistics"])])
    if "error" in record and record.get("error"):
        lines.extend(["", "运行错误:", _format_value(record["error"])])

    lines.extend([
        "",
        "4. 结果解释与验证边界",
        "-" * 40,
        "本报告仅汇总本次仿真的配置、持久化统计量和运行记录，不自动判定设备性能合格。",
        "零偏稳定性、角度随机游走、标度因数非线性度、带宽等指标，只有在单位、",
        "标定工况、采样条件和估计方法经过专项验证后，才可作为设备性能结论。",
        "未标定 surrogate 或未经独立验证的模型输出不得解释为实测性能。",
        "Allan deviation 应结合输入记录的标定、平稳性和去趋势条件解释。",
        "",
        "5. 数据与复现说明",
        "-" * 40,
        f"数据样本数: {_format_value(summary.get('processed_samples', summary.get('time', {}).get('count') if isinstance(summary.get('time'), Mapping) else None))}",
        f"数据工件: {('存在' if record.get('artifact_path') else '未记录')}",
        "原始数值数组保存在实验数据工件中；本报告不替代原始数据和完整分析结果。",
        "",
        "=" * 64,
        "报告结束",
    ])
    return "\n".join(lines) + "\n"


def compare_experiments(first: Mapping[str, Any], second: Mapping[str, Any], summary_comparator) -> dict[str, Any]:
    """Compare two completed runs and disclose configuration differences."""
    comparison = summary_comparator(dict(first), dict(second))
    config_a = first.get("config") or {}
    config_b = second.get("config") or {}

    def flatten(value: Mapping[str, Any], prefix: str = "") -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, item in value.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            if isinstance(item, Mapping):
                result.update(flatten(item, path))
            else:
                result[path] = item
        return result

    left, right = flatten(config_a), flatten(config_b)
    differences = []
    for key in sorted(set(left) | set(right)):
        a, b = left.get(key), right.get(key)
        if a != b:
            differences.append({"field": key, "first": a, "second": b})
    comparison["configuration_differences"] = differences
    comparison["warnings"] = []
    if first.get("seed") != second.get("seed"):
        comparison["warnings"].append("两个实验的随机种子不同，随机噪声 realization 不应直接视为配对比较。")
    count_a = (first.get("summary") or {}).get("time", {})
    count_b = (second.get("summary") or {}).get("time", {})
    if isinstance(count_a, Mapping) and isinstance(count_b, Mapping):
        if count_a.get("count") != count_b.get("count"):
            comparison["warnings"].append("两个实验的样本数不同，统计量比较需结合记录长度解释。")
    if not comparison.get("metrics"):
        comparison["warnings"].append("两个实验没有可直接比较的共同持久化统计指标。")
    return comparison
