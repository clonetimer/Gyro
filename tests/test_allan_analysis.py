from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest


MODULE_PATH = Path(__file__).resolve().parents[1] / "src" / "system_level" / "allan_analysis.py"
SPEC = importlib.util.spec_from_file_location("gyro_allan_analysis_test", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)
overlapping_allan_deviation = MODULE.overlapping_allan_deviation


def direct_overlapping_allan(rate, dt, m):
    averages = np.array([
        np.mean(rate[start:start + m])
        for start in range(len(rate) - m + 1)
    ])
    differences = averages[m:] - averages[:-m]
    return np.sqrt(0.5 * np.mean(differences ** 2)), differences.size


def test_overlapping_allan_matches_direct_reference_and_tau_units():
    rate = np.random.default_rng(20261201).normal(0.0, 0.02, 4096)
    dt = 0.002
    sizes = [1, 2, 4, 8, 16, 32]
    result = overlapping_allan_deviation(rate, dt, sizes)

    assert np.array_equal(result["cluster_size"], sizes)
    assert np.allclose(result["tau"], np.asarray(sizes) * dt)
    for index, m in enumerate(sizes):
        expected, terms = direct_overlapping_allan(rate, dt, m)
        assert result["allan_deviation"][index] == pytest.approx(expected, rel=1e-12)
        assert result["terms"][index] == terms


def test_overlapping_allan_rejects_nonuniform_time_inputs_at_caller_contract():
    with pytest.raises(ValueError, match="至少包含 4"):
        overlapping_allan_deviation(np.ones(3), 0.1)
    with pytest.raises(ValueError, match="有限正数"):
        overlapping_allan_deviation(np.ones(10), 0.0)
    with pytest.raises(ValueError, match="有限数值"):
        overlapping_allan_deviation(np.array([0, 1, np.nan, 2]), 0.1)


def test_overlapping_allan_white_rate_noise_scales_with_tau():
    rng = np.random.default_rng(77)
    rate = rng.normal(0.0, 1.0, 200000)
    result = overlapping_allan_deviation(rate, 0.001, [1, 2, 4, 8, 16, 32])
    # White rate noise: Allan deviation proportional to tau^-1/2.
    slopes = np.polyfit(
        np.log10(result["tau"]),
        np.log10(result["allan_deviation"]),
        1,
    )
    assert slopes[0] == pytest.approx(-0.5, abs=0.08)
