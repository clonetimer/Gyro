from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest


MODULE_PATH = Path(__file__).resolve().parents[1] / "src" / "system_level" / "discrete_control.py"
SPEC = importlib.util.spec_from_file_location("gyro_discrete_control_test", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)
DiscreteControlLoop = MODULE.DiscreteControlLoop


def make_loop():
    return DiscreteControlLoop(
        proportional_gain=2.0,
        integral_gain=0.5,
        derivative_gain=0.01,
        dt=0.001,
        lowpass_cutoff_hz=40.0,
    )


def test_discrete_control_output_is_independent_of_chunk_boundaries():
    measurements = np.sin(np.linspace(0, 3.0, 101))
    references = np.full_like(measurements, 0.1)

    one_chunk = make_loop().process_chunk(measurements, references)

    loop = make_loop()
    pieces = []
    for start in range(0, measurements.size, 13):
        pieces.append(
            loop.process_chunk(
                measurements[start:start + 13],
                references[start:start + 13],
            )
        )

    for key in ("error", "control", "filtered_control"):
        chunked = np.concatenate([piece[key] for piece in pieces])
        np.testing.assert_allclose(chunked, one_chunk[key], rtol=1e-13, atol=1e-13)


def test_discrete_control_state_can_be_reset():
    loop = make_loop()
    first = loop.process_chunk(np.array([0.2, 0.3]))
    loop.reset()
    after_reset = loop.process_chunk(np.array([0.2, 0.3]))
    for key in first:
        np.testing.assert_array_equal(first[key], after_reset[key])


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"dt": 0.0}, "dt"),
        ({"dt": float("nan")}, "有限数值"),
        ({"lowpass_cutoff_hz": 500.0}, "Nyquist"),
    ],
)
def test_discrete_control_rejects_invalid_configuration(kwargs, message):
    config = {
        "proportional_gain": 1.0,
        "integral_gain": 0.0,
        "dt": 0.001,
    }
    config.update(kwargs)
    with pytest.raises(ValueError, match=message):
        DiscreteControlLoop(**config)


def test_discrete_control_rejects_non_finite_samples():
    loop = make_loop()
    with pytest.raises(ValueError, match="有限数值"):
        loop.process_chunk(np.array([0.0, np.inf]))
