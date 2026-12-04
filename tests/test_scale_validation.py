import unittest
import warnings

import numpy as np
from scipy.signal import BadCoefficients

from src.system_level.scale_validation import run_calibration
from src.system_level.system_simulator import LaserGyroSystemSimulator, SimulationParameters


class ScaleValidationTest(unittest.TestCase):
    def test_default_pi_has_no_coefficient_warning(self):
        with warnings.catch_warnings():
            warnings.simplefilter('error', BadCoefficients)
            simulator = LaserGyroSystemSimulator()
        controller = simulator.control_system.loops['frequency_lock'].controller_tf
        np.testing.assert_array_equal(controller.num, [1e6, 1e3])

    def test_step_and_low_speed_are_aligned_at_shared_samples(self):
        for profile, amplitude in [('step', 0.14), ('sine', 1e-5)]:
            with self.subTest(profile=profile):
                result = run_calibration(profile, amplitude, 5000, 20000)
                np.testing.assert_allclose(np.diff(result.time), 1 / 5000)
                self.assertAlmostEqual(result.bias_hz, 100000)
                self.assertAlmostEqual(result.measured_scale, result.reference_scale, places=5)
                np.testing.assert_allclose(result.beat_hz, result.reference_beat_hz, rtol=0, atol=1e-9)
                np.testing.assert_array_equal(result.beat_hz, result.comparison_beat_hz)
        self.assertLess(min(result.rotation), 0)
        self.assertGreater(max(result.rotation), 0)

    def test_constant_inputs_show_signed_shift_without_fitting_a_slope(self):
        for profile, sign in [('zero', 0), ('positive', 1), ('negative', -1)]:
            with self.subTest(profile=profile):
                result = run_calibration(profile, 0.14, 10000, 5000)
                self.assertIsNone(result.measured_scale)
                self.assertEqual(np.sign(result.beat_hz[0] - result.bias_hz), sign)

    def test_supplied_profile_rebuilds_sample_clock(self):
        simulator = LaserGyroSystemSimulator(SimulationParameters(sample_rate=5000, noise_enabled=False))
        simulator.simulate(np.zeros(100))
        result = simulator.simulate(np.zeros(150))
        np.testing.assert_array_equal(result['time'], np.arange(150) / 5000)
