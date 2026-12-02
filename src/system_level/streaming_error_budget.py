from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, Optional

import numpy as np


@dataclass
class RunningStatistics:
    """Numerically stable online statistics using Welford's algorithm."""

    count: int = 0
    mean: float = 0.0
    m2: float = 0.0
    minimum: float = float("inf")
    maximum: float = float("-inf")

    def update(self, values: np.ndarray) -> None:
        samples = np.asarray(values, dtype=float)
        if samples.ndim != 1 or not np.all(np.isfinite(samples)):
            raise ValueError("统计样本必须是一维有限数值")
        for value in samples:
            self.count += 1
            delta = float(value) - self.mean
            self.mean += delta / self.count
            self.m2 += delta * (float(value) - self.mean)
            self.minimum = min(self.minimum, float(value))
            self.maximum = max(self.maximum, float(value))

    def as_dict(self) -> Dict[str, float]:
        if self.count == 0:
            raise ValueError("没有可用统计样本")
        variance = self.m2 / self.count
        return {
            "count": self.count,
            "mean": self.mean,
            "std": float(np.sqrt(max(variance, 0.0))),
            "min": self.minimum,
            "max": self.maximum,
        }


class MonteCarloErrorStream:
    """Chunk-fed Monte-Carlo error accumulator.

    It keeps only running moments and a bounded deterministic reservoir for
    approximate quantiles. It does not retain every Monte-Carlo sample.
    """

    def __init__(self, seed: Optional[int] = None, reservoir_size: int = 4096):
        if reservoir_size < 2:
            raise ValueError("reservoir_size 至少为 2")
        self.rng = np.random.default_rng(seed)
        self.reservoir_size = int(reservoir_size)
        self.stats = RunningStatistics()
        self.reservoir = np.empty(self.reservoir_size, dtype=float)
        self.reservoir_count = 0

    def update(self, chunk: np.ndarray) -> None:
        values = np.asarray(chunk, dtype=float)
        if values.ndim != 1 or not np.all(np.isfinite(values)):
            raise ValueError("Monte-Carlo 分块必须是一维有限数值")
        self.stats.update(values)
        for value in values:
            seen = self.stats.count
            if self.reservoir_count < self.reservoir_size:
                self.reservoir[self.reservoir_count] = value
                self.reservoir_count += 1
            else:
                slot = int(self.rng.integers(0, seen))
                if slot < self.reservoir_size:
                    self.reservoir[slot] = value

    def finalize(self) -> Dict[str, float]:
        result = self.stats.as_dict()
        sample = self.reservoir[:self.reservoir_count]
        result.update({
            "percentile_95": float(np.percentile(sample, 95)),
            "percentile_99": float(np.percentile(sample, 99)),
            "quantile_method": "reservoir_approximation",
            "reservoir_count": self.reservoir_count,
        })
        return result


def iter_error_source_chunks(
    error_sources: Iterable,
    n_samples: int,
    chunk_size: int = 1000,
    seed: Optional[int] = None,
):
    """Yield batch-paired error-source samples with independent source streams.

    Each source gets a child RNG derived from one SeedSequence. The batch and
    chunked paths therefore consume each distribution's random stream in the
    same order, independent of chunk boundaries, without materializing all
    source records at once.
    """
    if n_samples < 1 or chunk_size < 1:
        raise ValueError("n_samples 和 chunk_size 必须大于 0")
    sources = list(error_sources)
    child_sequences = np.random.SeedSequence(seed).spawn(len(sources))
    source_rngs = [np.random.default_rng(child) for child in child_sequences]

    for start in range(0, n_samples, chunk_size):
        size = min(chunk_size, n_samples - start)
        total = np.zeros(size, dtype=float)
        for source, rng in zip(sources, source_rngs):
            if source.distribution == "gaussian":
                contribution = rng.normal(source.mean, source.std, size)
            elif source.distribution == "uniform":
                half_width = np.sqrt(3.0) * source.std
                contribution = rng.uniform(
                    source.mean - half_width, source.mean + half_width, size
                )
            elif source.distribution == "triangular":
                half_width = np.sqrt(6.0) * source.std
                contribution = rng.triangular(
                    source.mean - half_width, source.mean,
                    source.mean + half_width, size
                )
            else:
                raise ValueError(f"不支持的误差分布: {source.distribution}")
            total += contribution
        yield total
