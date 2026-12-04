from dataclasses import replace
import unittest

import numpy as np

from src.system_level.system_simulator import LaserGyroSystemSimulator, SimulationParameters


class OperatorMeasurementTests(unittest.TestCase):
    def setUp(self):
        self.params = SimulationParameters(duration=0.2, sample_rate=10_000, noise_enabled=False)
        self.step = np.r_[np.zeros(1000), np.full(1000, 0.14)]

    def test_noise_off_gives_deterministic_phase_and_angle_rate_units(self):
        model = LaserGyroSystemSimulator(self.params)
        first = model.simulate(self.step)
        second = model.simulate(self.step)
        np.testing.assert_array_equal(first["accumulated_phase"], second["accumulated_phase"])
        np.testing.assert_allclose(second["estimated_rotation_rate"], self.step, atol=1e-14)
        self.assertAlmostEqual(model.calculate_performance_metrics()["dynamic_range"], 0.14)
        self.assertLess(model.calculate_performance_metrics()["scale_factor_nonlinearity"], 1e-10)

    def test_zero_rate_retains_carrier_and_marks_unavailable_fit(self):
        model = LaserGyroSystemSimulator(self.params)
        result = model.simulate(np.zeros(2000))
        metrics = model.calculate_performance_metrics()
        np.testing.assert_allclose(result["beat_frequency"], 100_000.0)
        np.testing.assert_allclose(result["estimated_rotation_rate"], 0.0, atol=1e-15)
        self.assertEqual(metrics["dynamic_range"], 0.0)
        self.assertEqual(metrics["noise_floor"], 0.0)
        self.assertIsNone(metrics["linearity_error"])
        self.assertIsNone(metrics["scale_factor_nonlinearity"])

    def test_noise_strength_and_seed_propagate_through_frequency_and_phase(self):
        nominal = replace(self.params, noise_enabled=True, noise_level=0.25, random_seed=77)
        small = LaserGyroSystemSimulator(nominal).simulate(self.step)
        repeated = LaserGyroSystemSimulator(nominal).simulate(self.step)
        large = LaserGyroSystemSimulator(replace(nominal, noise_level=0.50)).simulate(self.step)
        np.testing.assert_array_equal(small["accumulated_phase"], repeated["accumulated_phase"])
        np.testing.assert_array_equal(small["estimated_rotation_rate"], repeated["estimated_rotation_rate"])
        np.testing.assert_allclose(
            large["estimated_rotation_rate"] - self.step,
            2 * (small["estimated_rotation_rate"] - self.step),
            atol=1e-14, rtol=1e-8,
        )
        self.assertGreater(np.std(small["estimated_rotation_rate"] - self.step), 0.0)
        increment_hz = np.diff(large["accumulated_phase"], prepend=0) * nominal.sample_rate / (2 * np.pi)
        np.testing.assert_allclose(increment_hz, large["beat_frequency"], atol=3e-8, rtol=1e-12)
