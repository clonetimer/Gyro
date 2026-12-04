import unittest

import numpy as np

from src.system_level.control_loops import DitherControl, LoopParameters


def loop(waveform="sine"):
    parameters = LoopParameters("dither", "dither", 100, 45, 12, 0.1, 0.01)
    return DitherControl(parameters, dither_freq=500, modulation_type=waveform)


class DitherControlTest(unittest.TestCase):
    def test_default_legacy_alias_and_three_waveforms(self):
        time = np.arange(4) / 2000
        for name, expected in (
            ("sine", [0, 0.5, 0, -0.5]),
            ("sinusoidal", [0, 0.5, 0, -0.5]),
            ("square", [0.5, 0.5, -0.5, -0.5]),
            ("triangle", [-0.5, 0, 0.5, 0]),
        ):
            with self.subTest(name=name):
                np.testing.assert_allclose(loop(name).generate_dither_signal(time, 0.5), expected, atol=1e-15)

    def test_demodulator_frequency_response_uses_real_sample_rate(self):
        controller = loop()
        for fs in (10_000, 100_000):
            time = np.arange(fs) / fs
            interior = (time >= 0.1) & (time < 0.9)
            for hz in (30, 100, 300):
                with self.subTest(fs=fs, hz=hz):
                    tone = np.cos(2 * np.pi * hz * time)
                    actual = controller.demodulate(tone, np.ones_like(tone), sample_rate=fs)
                    gain = np.dot(actual[interior], tone[interior]) / np.dot(tone[interior], tone[interior])
                    ratio = np.tan(np.pi * hz / fs) / np.tan(np.pi * 100 / fs)
                    self.assertAlmostEqual(gain, 1 / (1 + ratio**8), places=7)

    def test_square_half_cycles_have_equal_sample_counts_on_aligned_grids(self):
        controller = loop("square")
        for fs in (5000, 20_000, 100_000):
            index = np.arange(fs // 5)
            samples_per_half_cycle = fs // 1000
            expected = np.where((index // samples_per_half_cycle) % 2 == 0, 0.5, -0.5)
            with self.subTest(fs=fs):
                np.testing.assert_array_equal(controller.generate_dither_signal(index / fs, 0.5), expected)

    def test_time_grid_drives_report_and_rejects_nonuniform_input(self):
        time = np.arange(2000) / 10_000
        controller = loop()
        controller.dither_amplitude = 0.4
        result = controller.simulate_dither_control(np.cos(2 * np.pi * 500 * time), time)
        np.testing.assert_array_equal(result["time"], time)
        self.assertAlmostEqual(result["sample_rate"], 10_000)
        self.assertEqual(result["demodulated"].shape, time.shape)
        time[100] += 0.00001
        with self.assertRaisesRegex(ValueError, "均匀"):
            controller.simulate_dither_control(np.zeros_like(time), time)

    def test_same_noise_same_device_and_zero_dither_counterfactual(self):
        time = np.arange(8000) / 20_000
        rotation = 0.08 * np.sin(2 * np.pi * 10 * time)
        noise = 0.003 * np.cos(2 * np.pi * 173 * time)
        interior = slice(400, -400)
        baseline = None
        for waveform in ("sine", "square", "triangle"):
            with self.subTest(waveform=waveform):
                controller = loop(waveform)
                result = controller.simulate_lock_in_demo(
                    rotation, time, amplitude=0.5, lock_in_threshold=0.12, noise=noise)
                if baseline is None:
                    baseline = result["no_dither"]
                np.testing.assert_array_equal(result["no_dither"], baseline)
                off = controller.simulate_lock_in_demo(
                    rotation, time, amplitude=0, lock_in_threshold=0.12, noise=noise)
                np.testing.assert_array_equal(off["recovered"], baseline)
                expected_dead_zone = np.sign(rotation + result["dither_signal"]) * np.maximum(
                    np.abs(rotation + result["dither_signal"]) - 0.12, 0)
                np.testing.assert_array_equal(result["raw_dithered"], expected_dead_zone + noise)
                before = np.linalg.norm((baseline - rotation)[interior])
                after = np.linalg.norm((result["recovered"] - rotation)[interior])
                self.assertLess(after, before)

    def test_unresolvable_dither_and_cutoff_are_rejected(self):
        controller = loop()
        controller.dither_amplitude = 0.5
        time = np.arange(100) / 1000
        with self.assertRaisesRegex(ValueError, "奈奎斯特"):
            controller.simulate_dither_control(np.zeros_like(time), time)
        with self.assertRaisesRegex(ValueError, "截止频率"):
            controller.demodulate(np.ones(100), np.ones(100), sample_rate=200)

    def test_disabled_dither_bypasses_filter_for_short_or_low_rate_runs(self):
        controller = loop()
        for time in (np.array([0.0]), np.arange(100) / 500):
            result = controller.simulate_dither_control(np.ones_like(time), time)
            np.testing.assert_array_equal(result["dither_signal"], np.zeros_like(time))
            np.testing.assert_array_equal(result["demodulated"], np.zeros_like(time))
            self.assertEqual(result["control_signal"], 0)
