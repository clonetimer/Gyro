from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "src" / "system_level" / "random_streams.py"
SPEC = importlib.util.spec_from_file_location("gyro_random_streams_test", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def test_named_stream_seeds_are_reproducible_and_independent():
    first = MODULE.derive_component_seeds(123456)
    second = MODULE.derive_component_seeds(123456)
    assert first == second
    assert set(first) == {
        "signal_noise", "phase_error", "fault_injection", "monte_carlo"
    }
    assert len(set(first.values())) == len(first)


def test_component_generators_do_not_share_draw_sequences():
    streams = MODULE.component_generators(99)
    noise = streams["signal_noise"].normal(size=100)
    fault = streams["fault_injection"].normal(size=100)
    phase = streams["phase_error"].normal(size=100)
    mc = streams["monte_carlo"].normal(size=100)
    assert not np.array_equal(noise, fault)
    assert not np.array_equal(noise, phase)
    assert not np.array_equal(noise, mc)


def test_none_seed_preserves_global_rng_compatibility():
    streams = MODULE.component_generators(None)
    assert all(stream is np.random for stream in streams.values())
