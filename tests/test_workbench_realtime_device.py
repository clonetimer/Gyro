from __future__ import annotations

import base64
import sys
import types
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
OPERATOR_DIR = ROOT / "operator"
if str(OPERATOR_DIR) not in sys.path:
    sys.path.insert(0, str(OPERATOR_DIR))

# Isolate the controller's streaming contract from the optional full model stack.
# The production controller receives these two symbols from the real system model.
fake_src = types.ModuleType("src")
fake_src.__path__ = []
fake_system_level = types.ModuleType("src.system_level")
fake_system_level.__path__ = []
fake_model = types.ModuleType("src.system_level.system_simulator")


class FakeSimulationParameters:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


class FakeLaserGyroSystemSimulator:
    pass


fake_model.SimulationParameters = FakeSimulationParameters
fake_model.LaserGyroSystemSimulator = FakeLaserGyroSystemSimulator
sys.modules.setdefault("src", fake_src)
sys.modules.setdefault("src.system_level", fake_system_level)
sys.modules.setdefault("src.system_level.system_simulator", fake_model)

from simulator.simulation_controller import SimulationController
from gui.device_panel import _make_schematic


@pytest.fixture
def controller():
    return SimulationController(
        {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 20,
                "temperature": 25.0,
                "rotation_profile": "sine",
                "rotation_amplitude": 1.0,
                "noise_enabled": False,
                "disturbances_enabled": False,
                "noise_level": 0.5,
            },
            "laser_gyro": {
                "laser_wavelength": 543e-9,
                "cavity_length": 0.12,
                "cavity_area": 0.031,
                "cavity_perimeter": 0.72,
                "cavity_finesse": 850,
            }
        }
    )


def test_execution_mode_validation(controller):
    controller.set_execution_mode("realtime", 2.0)
    assert controller.execution_mode == "realtime"
    assert controller.realtime_speed == 2.0

    with pytest.raises(ValueError, match="执行模式"):
        controller.set_execution_mode("live_magic", 1.0)
    with pytest.raises(ValueError, match="展示速度"):
        controller.set_execution_mode("realtime", 3.0)


def test_realtime_mode_streams_actual_result_slices(controller, monkeypatch):
    chunks = []
    progress = []
    controller.set_stream_callback(chunks.append)
    controller.set_progress_callback(progress.append)
    controller.set_execution_mode("realtime", 5.0)
    monkeypatch.setattr("simulator.simulation_controller.time.sleep", lambda _seconds: None)

    time_axis = np.linspace(0.0, 1.0, 21)
    values = np.arange(21, dtype=float)
    controller._stream_completed_results(
        {
            "time": time_axis,
            "rotation_rate": values,
            "beat_frequency": values * 10,
            "accumulated_phase": values / 10,
            "error_budget": {"rss_error": 0.1},
        }
    )

    assert len(chunks) == 21
    assert np.concatenate([chunk["time"] for chunk in chunks]).tolist() == time_axis.tolist()
    assert np.concatenate([chunk["rotation_rate"] for chunk in chunks]).tolist() == values.tolist()
    assert all("error_budget" not in chunk for chunk in chunks)
    assert progress[-1] == 100.0
    assert controller.is_streaming is False


def test_device_schematic_is_a_rendered_png():
    image_bytes = base64.b64decode(_make_schematic())
    assert image_bytes.startswith(b"\x89PNG\r\n\x1a\n")
    assert len(image_bytes) > 10_000


def test_configured_laser_and_cavity_parameters_reach_system_parameters(controller):
    assert controller.sim_params.laser_wavelength == pytest.approx(543e-9)
    assert controller.sim_params.cavity_length == pytest.approx(0.12)
    assert controller.sim_params.cavity_area == pytest.approx(0.031)
    assert controller.sim_params.cavity_perimeter == pytest.approx(0.72)
    assert controller.sim_params.cavity_finesse == pytest.approx(850)


def test_controller_rejects_duplicate_worker_launch(controller, monkeypatch):
    import threading

    entered = threading.Event()
    release = threading.Event()
    launches = []

    def worker():
        launches.append(1)
        entered.set()
        release.wait(timeout=2)
        controller.is_running = False
        with controller._start_lock:
            controller._launching = False

    monkeypatch.setattr(controller, "_simulation_thread_func", worker)
    assert controller.start_simulation() is True
    assert entered.wait(timeout=1)
    assert controller.start_simulation() is False
    assert len(launches) == 1
    release.set()
    controller.simulation_thread.join(timeout=2)
    assert not controller.simulation_thread.is_alive()


def test_controller_cancel_request_is_preserved_until_worker_boundary(controller):
    controller.set_execution_mode("incremental")
    controller._launching = True
    assert controller.stop_simulation() is True
    assert controller._stream_cancel_requested is True
    controller._stream_pause_event.wait(timeout=0.1)
    assert controller._stream_cancel_requested is True


def test_controller_status_reports_runner_samples_and_pause(controller):
    from types import SimpleNamespace

    runner = SimpleNamespace(
        state=SimpleNamespace(value="paused"),
        session=SimpleNamespace(processed_samples=25),
    )
    controller.streaming_runner = runner
    controller._stream_total_samples = 100
    controller.is_running = True

    status = controller.get_simulation_status()
    assert status["is_paused"] is True
    assert status["is_running"] is True
    assert status["processed_samples"] == 25
    assert status["total_samples"] == 100
    assert status["progress"] == 25.0
    assert status["progress_source"] == "streaming_session_runner"


def test_controller_persists_completed_batch_run(controller, tmp_path, monkeypatch):
    from types import SimpleNamespace
    from simulator.experiment_history import ExperimentHistoryStore

    store = ExperimentHistoryStore(tmp_path / "history.sqlite3")
    controller.history_store = store
    controller.config["simulation"]["seed"] = 2468
    controller.config["output"] = {"output_dir": str(tmp_path / "results")}
    controller.init_simulation = lambda: True
    controller.simulator = SimpleNamespace(
        simulate=lambda seed=None: {
            "time": np.array([0.0, 0.1, 0.2]),
            "rotation_rate": np.array([1.0, 2.0, 3.0]),
            "beat_frequency": np.array([100.0, 101.0, 102.0]),
        }
    )
    controller._simulation_thread_func()
    records = store.list_runs(limit=1)
    assert len(records) == 1
    assert records[0]["status"] == "completed"
    assert records[0]["mode"] == "fast"
    assert records[0]["seed"] == 2468
    assert records[0]["summary"]["rotation_rate"]["count"] == 3
    assert records[0]["summary"]["beat_frequency"]["mean"] == 101.0
    assert records[0]["artifact_path"] is not None
    assert Path(records[0]["artifact_path"]).is_file()


def test_controller_persists_failed_initialization(controller, tmp_path):
    from simulator.experiment_history import ExperimentHistoryStore

    store = ExperimentHistoryStore(tmp_path / "history.sqlite3")
    controller.history_store = store
    controller.init_simulation = lambda: False
    controller._simulation_thread_func()
    records = store.list_runs(limit=1)
    assert len(records) == 1
    assert records[0]["status"] == "failed"
    assert records[0]["error"] == "仿真初始化失败"
