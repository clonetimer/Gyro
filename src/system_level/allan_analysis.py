from __future__ import annotations

from typing import Dict, Iterable, Optional

import numpy as np


def overlapping_allan_deviation(
    rate_samples: np.ndarray,
    sample_period_s: float,
    cluster_sizes: Optional[Iterable[int]] = None,
) -> Dict[str, np.ndarray]:
    """Compute overlapping Allan deviation for uniformly sampled rate data.

    For cluster size m, adjacent m-sample averages are compared at every
    possible starting index. The estimator is:
        sigma_A^2(tau) = 1/2 mean[(avg(y[i+m:i+2m])-avg(y[i:i+m]))^2]
    with tau=m*sample_period_s.

    This is an overlapping Allan deviation of the supplied rate sequence;
    it is not a gyro bias-stability claim unless the input is a calibrated,
    stationary gyro-rate record with appropriate detrending and units.
    """
    values = np.asarray(rate_samples, dtype=float)
    if values.ndim != 1 or values.size < 4:
        raise ValueError("rate_samples 必须是一维且至少包含 4 个样本")
    if not np.all(np.isfinite(values)):
        raise ValueError("rate_samples 必须全部为有限数值")
    if not np.isfinite(sample_period_s) or sample_period_s <= 0:
        raise ValueError("sample_period_s 必须为有限正数")

    if cluster_sizes is None:
        max_m = max(1, (values.size - 1) // 2)
        sizes = np.unique(
            np.maximum(1, np.floor(np.logspace(0, np.log10(max_m), 24)).astype(int))
        )
    else:
        sizes = np.asarray(list(cluster_sizes), dtype=int)
        if sizes.ndim != 1 or sizes.size == 0 or np.any(sizes < 1):
            raise ValueError("cluster_sizes 必须是非空正整数序列")
        sizes = np.unique(sizes)

    valid_sizes = sizes[sizes <= (values.size - 1) // 2]
    if valid_sizes.size == 0:
        raise ValueError("记录长度不足以计算指定的 Allan cluster size")

    taus = []
    deviations = []
    counts = []
    cumulative = np.concatenate(([0.0], np.cumsum(values, dtype=float)))
    for m in valid_sizes:
        # Adjacent m-sample averages for all overlapping starting positions.
        first = (cumulative[m:values.size - m + 1] - cumulative[:values.size - 2 * m + 1]) / m
        second = (cumulative[2 * m:] - cumulative[m:values.size - m + 1]) / m
        differences = second - first
        variance = 0.5 * float(np.mean(differences * differences))
        taus.append(float(m * sample_period_s))
        deviations.append(float(np.sqrt(max(variance, 0.0))))
        counts.append(int(differences.size))

    return {
        "tau": np.asarray(taus, dtype=float),
        "allan_deviation": np.asarray(deviations, dtype=float),
        "allan_variance": np.asarray(deviations, dtype=float) ** 2,
        "cluster_size": valid_sizes.astype(int),
        "terms": np.asarray(counts, dtype=int),
        "estimator": np.asarray(["overlapping_adjacent_cluster_averages"] * len(taus)),
    }
