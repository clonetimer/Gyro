from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "gyro_dither_control_test"
package = __import__("types").ModuleType(PACKAGE)
package.__path__ = [str(ROOT / "src" / "system_level")]
sys.modules[PACKAGE] = package

def load(name, filename):
    path = ROOT / "src" / "system_level" / filename
    spec = importlib.util.spec_from_file_location(f"{PACKAGE}.{name}", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module

discrete = load("discrete_control", "discrete_control.py")
dither = load("dither_control_stream", "dither_control_stream.py")
DiscreteControlLoop = discrete.DiscreteControlLoop
CausalDitherDemodulator = dither.CausalDitherDemodulator
DitherControlStream = dither.DitherControlStream


def make_stream():
    demodulator = CausalDitherDemodulator(
        sample_rate_hz=10000,
        dither_frequency_hz=500,
        dither_amplitude=0.2,
        lowpass_cutoff_hz=40,
    )
    controller = DiscreteControlLoop(
        proportional_gain=0.8,
        integral_gain=0.1,
        derivative_gain=0.0,
        dt=1 / 10000,
        lowpass_cutoff_hz=20,
    )
    return DitherControlStream(demodulator, controller)


def test_dither_demodulation_is_chunk_boundary_invariant():
    time = np.arange(5000) / 10000
    input_signal = 0.3 * np.sin(2 * np.pi * 500 * time + 0.2) + 0.01
    whole = make_stream().process_chunk(input_signal)
    stream = make_stream()
    pieces = [
        stream.process_chunk(input_signal[start:start + 137])
        for start in range(0, len(input_signal), 137)
    ]
    for key in whole:
        chunked = np.concatenate([piece[key] for piece in pieces])
        np.testing.assert_allclose(chunked, whole[key], rtol=1e-13, atol=1e-13)


def test_dither_reference_phase_continues_across_chunks():
    stream = make_stream()
    first = stream.process_chunk(np.zeros(17))
    second = stream.process_chunk(np.zeros(19))
    joined = np.concatenate([first["dither_reference"], second["dither_reference"]])
    expected = 0.2 * np.sin(2 * np.pi * 500 * np.arange(36) / 10000)
    np.testing.assert_allclose(joined, expected, rtol=1e-13, atol=1e-13)


def test_dither_stream_reset_replays_same_output():
    values = np.random.default_rng(8).normal(size=500)
    stream = make_stream()
    first = stream.process_chunk(values)
    stream.reset()
    replay = stream.process_chunk(values)
    for key in first:
        np.testing.assert_array_equal(first[key], replay[key])


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"sample_rate_hz": 0}, "采样率"),
        ({"dither_frequency_hz": 6000}, "Nyquist"),
        ({"lowpass_cutoff_hz": 5000}, "Nyquist"),
        ({"dither_amplitude": 0}, "幅度"),
    ],
)
def test_dither_demodulator_rejects_invalid_parameters(kwargs, message):
    config = {
        "sample_rate_hz": 10000,
        "dither_frequency_hz": 500,
        "dither_amplitude": 0.2,
        "lowpass_cutoff_hz": 40,
    }
    config.update(kwargs)
    with pytest.raises(ValueError, match=message):
        CausalDitherDemodulator(**config)
