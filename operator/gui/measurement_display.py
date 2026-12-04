"""台架监控、分析和报告共用的指标名称与单位。"""

from math import isfinite


PERFORMANCE_METRICS = (
    ("bias_stability", "零偏稳定性（Allan）", "rad/s"),
    ("angle_random_walk", "短时等效随机游走", "rad/√s"),
    ("scale_factor_nonlinearity", "标度因数非线性度", "%"),
    ("bandwidth", "带宽（模型估算）", "Hz"),
    ("noise_floor", "零速噪声基底", "rad/s"),
    ("dynamic_range", "本次输出角速度峰值", "rad/s"),
    ("linearity_error", "线性度误差", "rad/s"),
)


def format_performance_metrics(metrics):
    readings = []
    for key, label, unit in PERFORMANCE_METRICS:
        value = metrics.get(key)
        display = f"{value:.6g} {unit}" if value is not None and isfinite(value) else "—"
        readings.append(f"{label}：{display}")
    return readings
