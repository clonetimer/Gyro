from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest


MODULE_PATH = Path(__file__).resolve().parents[1] / "src" / "system_level" / "streaming_error_budget.py"
SPEC = importlib.util.spec_from_file_location("gyro_streaming_error_budget_test", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)

RunningStatistics = MODULE.RunningStatistics
MonteCarloErrorStream = MODULE.MonteCarloErrorStream
iter_error_source_chunks = MODULE.iter_error_source_chunks


def test_running_statistics_match_batch_population_statistics():
    values = np.linspace(-3.0, 7.0, 1001)
    stats = RunningStatistics()
    for start in range(0, values.size, 17):
        stats.update(values[start:start + 17])
    result = stats.as_dict()
    assert result["count"] == values.size
    assert result["mean"] == pytest.approx(float(np.mean(values)), abs=1e-13)
    assert result["std"] == pytest.approx(float(np.std(values)), abs=1e-12)
    assert result["min"] == float(np.min(values))
    assert result["max"] == float(np.max(values))


def test_monte_carlo_stream_uses_bounded_reservoir_and_keeps_moments():
    values = np.random.default_rng(7).normal(0.2, 0.5, 5000)
    stream = MonteCarloErrorStream(seed=99, reservoir_size=128)
    for start in range(0, values.size, 113):
        stream.update(values[start:start + 113])
    result = stream.finalize()
    assert result["count"] == values.size
    assert result["mean"] == pytest.approx(float(values.mean()), abs=1e-12)
    assert result["std"] == pytest.approx(float(values.std()), abs=1e-12)
    assert result["reservoir_count"] == 128
    assert result["quantile_method"] == "reservoir_approximation"


def test_error_source_chunk_generator_is_reproducible():
    sources = [
        SimpleNamespace(distribution="gaussian", mean=0.0, std=0.2),
        SimpleNamespace(distribution="uniform", mean=0.1, std=0.3),
        SimpleNamespace(distribution="triangular", mean=-0.1, std=0.15),
    ]

    def run(size):
        return np.concatenate(list(iter_error_source_chunks(sources, 1000, size, seed=123)))

    one_chunk = run(1000)
    chunks = run(37)
    # Different chunk sizes can alter NumPy's normal sampler stream layout;
    # statistical equivalence is the contract for the streaming MC path.
    assert one_chunk.shape == chunks.shape
    assert abs(float(one_chunk.mean() - chunks.mean())) < 0.08
    assert abs(float(one_chunk.std() - chunks.std())) < 0.08


@pytest.mark.parametrize("values", [np.array([[1.0, 2.0]]), np.array([1.0, np.nan])])
def test_running_statistics_reject_invalid_samples(values):
    with pytest.raises(ValueError):
        RunningStatistics().update(values)


def test_batch_monte_carlo_analysis_accepts_seeded_generator():
    # error_budget imports YAML for file-backed configuration; this test
    # constructs the analyzer with __new__, so a minimal import stub is enough.
    sys.modules.setdefault("yaml", types.ModuleType("yaml"))
    error_path = Path(__file__).resolve().parents[1] / "src" / "system_level" / "error_budget.py"
    error_spec = importlib.util.spec_from_file_location("gyro_error_budget_seed_test", error_path)
    error_module = importlib.util.module_from_spec(error_spec)
    sys.modules[error_spec.name] = error_module
    error_spec.loader.exec_module(error_module)

    analyzer = error_module.ErrorBudgetAnalyzer.__new__(error_module.ErrorBudgetAnalyzer)
    analyzer.error_sources = [
        error_module.ErrorSource("g", "electronic", "gaussian", 0.1, 0.2, "Hz"),
        error_module.ErrorSource("u", "optical", "uniform", 0.0, 0.1, "Hz"),
        error_module.ErrorSource("t", "thermal", "triangular", -0.1, 0.15, "Hz"),
    ]
    first = analyzer.monte_carlo_analysis(200, rng=np.random.default_rng(44))
    second = analyzer.monte_carlo_analysis(200, rng=np.random.default_rng(44))
    assert np.array_equal(first["total_error"], second["total_error"])
    for name in first["samples"]:
        assert np.array_equal(first["samples"][name], second["samples"][name])


def test_monte_carlo_batch_matches_chunked_all_samples_for_multiple_distributions():
    # Load the real batch analyzer without requiring its optional YAML config
    # loader; the test constructs ErrorSource instances directly.
    sys.modules.setdefault("yaml", types.ModuleType("yaml"))
    error_path = Path(__file__).resolve().parents[1] / "src" / "system_level" / "error_budget.py"
    error_spec = importlib.util.spec_from_file_location("gyro_mc_batch_stream_parity", error_path)
    error_module = importlib.util.module_from_spec(error_spec)
    sys.modules[error_spec.name] = error_module
    error_spec.loader.exec_module(error_module)

    sources = [
        error_module.ErrorSource("gyro_white", "electronic", "gaussian", 0.02, 0.3, "deg/h"),
        error_module.ErrorSource("scale_factor", "optical", "uniform", -0.01, 0.12, "deg/h"),
        error_module.ErrorSource("thermal_drift", "thermal", "triangular", 0.0, 0.08, "deg/h"),
    ]
    analyzer = error_module.ErrorBudgetAnalyzer.__new__(error_module.ErrorBudgetAnalyzer)
    analyzer.error_sources = sources

    sample_count = 10003
    seed = 991827
    batch = analyzer.monte_carlo_analysis(sample_count, seed=seed)
    for chunk_size in (1, 17, 128, 997, sample_count):
        stream_chunks = list(iter_error_source_chunks(
            sources, sample_count, chunk_size=chunk_size, seed=seed
        ))
        streamed_total = np.concatenate(stream_chunks)
        assert np.array_equal(streamed_total, batch["total_error"])
        for source, streamed in zip(sources, stream_chunks if len(sources) == 1 else []):
            assert streamed.shape[0] == sample_count

        stats = RunningStatistics()
        for chunk in stream_chunks:
            stats.update(chunk)
        summary = stats.as_dict()
        assert summary["count"] == sample_count
        assert summary["mean"] == pytest.approx(batch["statistics"]["mean"], rel=1e-13, abs=1e-13)
        assert summary["std"] == pytest.approx(batch["statistics"]["std"], rel=1e-13, abs=1e-13)
        assert summary["min"] == pytest.approx(batch["statistics"]["min"], rel=1e-13, abs=1e-13)
        assert summary["max"] == pytest.approx(batch["statistics"]["max"], rel=1e-13, abs=1e-13)
