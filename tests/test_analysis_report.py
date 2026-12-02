from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OPERATOR = ROOT / "operator"
if str(OPERATOR) not in sys.path:
    sys.path.insert(0, str(OPERATOR))

from gui.analysis_panel import AnalysisPanel


class FakeController:
    execution_mode = "fast"


def test_report_contains_observed_statistics_and_explicit_validation_limits():
    panel = AnalysisPanel.__new__(AnalysisPanel)
    panel.config = {
        "simulation": {
            "duration": 1.0,
            "sample_rate": 100.0,
            "seed": 12,
            "fault_type": "none",
        }
    }
    panel.simulation_data = {
        "time": np.array([0.0, 0.5, 1.0]),
        "rotation_rate": np.array([1.0, 2.0, 3.0]),
        "beat_frequency": np.array([100.0, 101.0, 102.0]),
    }
    panel.simulation_controller = FakeController()

    report = panel._generate_report_content()

    assert "count=3" in report
    assert "rotation_rate" in report
    assert "mean=2" in report
    assert "不自动判定设备性能合格" in report
    assert "不得将未标定 surrogate 的输出解释为实测性能" in report
    assert "性能指标符合设计要求" not in report
