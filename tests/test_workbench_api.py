from pathlib import Path
import json
import sys
import unittest

from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "operator"))
from web_app import create_app


class WorkbenchApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / "operator/config/default_config.json").open(encoding="utf-8") as config:
            cls.client = TestClient(create_app(json.load(config)))

    def request_json(self, method, url, **kwargs):
        response = self.client.request(method, url, **kwargs)
        self.assertEqual(response.status_code, 200, response.text[:500])
        return response.json()

    def test_local_page_assets_and_default_config(self):
        self.assertIn("text/html", self.client.get("/").headers["content-type"])
        self.assertIn("text/css", self.client.get("/assets/workbench.css").headers["content-type"])
        config = self.request_json("GET", "/api/config")
        self.assertEqual(config["simulation"]["sample_rate"], 1_000_000)
        self.assertIn(5000, config["options"]["frequency_lock_sample_rates"])

    def test_run_raw_frames_and_exports_match(self):
        result = self.request_json("POST", "/api/runs", json={
            "duration": 0.6, "sample_rate": 10_000, "rotation_profile": "step",
            "rotation_amplitude": 0.14, "noise_enabled": False,
        })
        self.assertEqual(result["metadata"]["sample_count"], 6000)
        self.assertEqual(result["metadata"]["preview_count"], 5000)
        run_path = f"/api/runs/{result['run_id']}"
        paging = self.request_json("GET", f"{run_path}/samples?start=5998&count=10")
        self.assertEqual(paging["indices"], [5998, 5999])
        self.assertEqual(paging["signals"]["estimated_rotation_rate"], [0.14, 0.14])
        exported = self.request_json("GET", f"{run_path}/export?format=json")
        self.assertEqual(exported["indices"], list(range(6000)))
        self.assertEqual(exported["signals"]["estimated_rotation_rate"][-1], 0.14)
        self.assertEqual(len(exported["signals"]["beat_frequency"]), 6000)
        self.assertEqual(exported["metrics"], result["metrics"])
        lines = self.client.get(f"{run_path}/export?format=jsonl").text.splitlines()
        self.assertEqual(len(lines), 6000)
        self.assertEqual(json.loads(lines[-1])["sample_index"], 5999)
        response = self.client.get(f"{run_path}/export?format=csv")
        self.assertIn("attachment", response.headers["content-disposition"])
        self.assertTrue(response.text.startswith("sample_index,time,rotation_rate"))
        self.assertEqual(len(response.text.splitlines()), 6001)
        self.assertEqual(self.client.get(f"{run_path}/samples?start=6000").status_code, 422)
        self.assertEqual(self.client.post("/api/runs", json={"duration": 2}).status_code, 422)

    def test_scale_calibration_uses_both_sample_grids(self):
        result = self.request_json("POST", "/api/scale", json={"rate": 5000, "comparison_rate": 20000})
        self.assertEqual(len(result["time"]), 2000)
        self.assertAlmostEqual(result["measured_scale"], 294985.250737, places=5)
        self.assertLess(result["comparison_max_error_hz"], 1e-9)

    def test_lock_and_dither_results_and_invalid_sampling(self):
        for rate in (5000, 20000):
            with self.subTest(rate=rate):
                locked = self.request_json("POST", "/api/loops/frequency-lock",
                                           json={"sample_rate": rate, "freq_perturbation": -1000})
                self.assertEqual(locked["lock_time_s"], 1 / rate)
                self.assertAlmostEqual(locked["lock_confirmed_time_s"], 1 / rate + 0.01)
                self.assertTrue(locked["settled"])
                self.assertLess(abs(locked["steady_error_hz"]), 1e-5)
                dithered = self.request_json("POST", "/api/loops/dither",
                                             json={"sample_rate": rate, "waveform": "square"})
                self.assertLess(dithered["metrics"]["recovered_rms"], dithered["metrics"]["no_dither_rms"])
        self.assertEqual(self.client.post("/api/loops/frequency-lock", json={"sample_rate": 0}).status_code, 422)
        self.assertEqual(self.client.post("/api/loops/dither", json={"sample_rate": 1000}).status_code, 422)
