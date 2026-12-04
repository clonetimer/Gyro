import unittest

import numpy as np

from src.system_level.control_loops import FrequencyLockLoop, LoopParameters


def build_loop(kp=1e6, ki=1e3, kd=0.1):
    return FrequencyLockLoop(LoopParameters(
        name="frequency_lock", type="frequency_lock", bandwidth=10,
        phase_margin=60, gain_margin=10, proportional_gain=kp, integral_gain=ki,
        derivative_gain=kd,
    ))


class FrequencyLockTests(unittest.TestCase):
    def test_scalar_case_from_example_converges_at_nominal_default_gains(self):
        loop = build_loop()
        result = loop.simulate_lock_transient(1000.0, 0.1)
        self.assertEqual(result["freq_error"][0], 1000.0)
        self.assertEqual(result["peak_abs_error_hz"], 1000.0)
        self.assertTrue(result["settled"])
        self.assertLess(abs(result["final_error_hz"]), 1)
        self.assertAlmostEqual(0.01, result["lock_time_s"])
        self.assertAlmostEqual(0.02, result["lock_confirmed_time_s"])

    def test_positive_and_negative_detuning_match_closed_form_across_step_sizes(self):
        loop = build_loop(kp=100.0, ki=0, kd=0.5)
        for sample_rate in (1000, 4000):
            for initial_error in (25.0, -25.0):
                with self.subTest(sample_rate=sample_rate, error=initial_error):
                    result = loop.simulate_lock_transient(
                        initial_error, .15, sample_rate=sample_rate, target_frequency_hz=2000,
                    )
                    decay = 100 / 1.5
                    np.testing.assert_allclose(result["freq_error"], initial_error * np.exp(-decay * result["time"]),
                                               atol=1e-12)
                    np.testing.assert_allclose(result["control_signal"], decay * result["freq_error"], atol=1e-12)
                    np.testing.assert_allclose(result["measured_frequency_hz"] - 2000, result["freq_error"], atol=1e-12)
                    crossing_time = np.log(abs(initial_error)) / decay
                    self.assertGreaterEqual(result["lock_time_s"], crossing_time)
                    self.assertLess(result["lock_time_s"], crossing_time + 1 / sample_rate)
                    self.assertAlmostEqual(result["lock_confirmed_time_s"] - result["lock_time_s"], .01)
                    self.assertTrue(result["settled"])

    def test_later_disturbance_breaks_lock_and_reacquires_for_both_signs(self):
        loop = build_loop(kp=100, ki=0, kd=0)
        disturbance = np.r_[np.zeros(40), np.full(110, 10), np.full(110, -10)]
        result = loop.simulate_lock_transient(disturbance, sample_rate=1000)
        np.testing.assert_array_equal(result["disturbance_hz"], disturbance)
        self.assertEqual(len(result["time"]), len(disturbance))
        self.assertAlmostEqual(result["time"][-1], .259)
        self.assertAlmostEqual(result["freq_error"][40], 10.0)
        self.assertAlmostEqual(result["freq_error"][150], 10 * np.exp(-11) - 20)
        self.assertTrue(result["locked"][39])
        self.assertFalse(result["locked"][40])
        self.assertTrue(result["locked"][149])
        self.assertFalse(result["locked"][150])
        self.assertTrue(result["locked"][-1])
        self.assertAlmostEqual(result["lock_time_s"], 0)
        self.assertAlmostEqual(result["lock_confirmed_time_s"], .01)

    def test_pi_response_matches_critical_damping_solution_and_restarts_clean(self):
        loop = build_loop(kp=20, ki=100, kd=0)
        result = loop.simulate_lock_transient(50.0, .5, sample_rate=4000)
        expected = 50 * np.exp(-10 * result["time"]) * (1 - 10 * result["time"])
        np.testing.assert_allclose(result["freq_error"], expected, atol=1e-12)
        self.assertFalse(result["settled"])
        zero = loop.simulate_lock_transient(0.0, .05, sample_rate=4000)
        np.testing.assert_array_equal(zero["freq_error"], np.zeros_like(zero["time"]))
        np.testing.assert_array_equal(zero["control_signal"], np.zeros_like(zero["time"]))
        self.assertAlmostEqual(zero["lock_time_s"], 0)
        self.assertAlmostEqual(zero["lock_confirmed_time_s"], .01)

    def test_ideal_derivative_scales_later_disturbance_jump(self):
        loop = build_loop(kp=100, ki=0, kd=0.5)
        result = loop.simulate_lock_transient([0, 15, 15], sample_rate=1000)
        np.testing.assert_allclose(result["freq_error"], [0, 10, 10 * np.exp(-100 / 1500)])

    def test_hold_time_does_not_report_lock_before_confirmation(self):
        result = build_loop().simulate_lock_transient(0.0, .005, sample_rate=1000)
        self.assertFalse(result["settled"])
        self.assertIsNone(result["lock_time_s"])
        self.assertTrue(np.all(~result["locked"]))

    def test_linear_frequency_and_step_plots_include_feedback_plant(self):
        loop = build_loop(kp=100, ki=0, kd=0)
        frequency = np.array([1., 10., 100.])
        expected = 100 / (100 + 2j * np.pi * frequency)
        magnitude, phase = loop.frequency_response(frequency)
        np.testing.assert_allclose(magnitude, 20 * np.log10(np.abs(expected)))
        np.testing.assert_allclose(phase, np.angle(expected, deg=True))
        time, response = loop.step_response(np.linspace(0, .1, 101))
        np.testing.assert_allclose(response, 1 - np.exp(-100 * time), atol=1e-12)
