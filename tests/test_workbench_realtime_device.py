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
from gui.monitor_panel import MonitorPanel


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


def _make_monitor_panel_for_lifecycle_test(mode="fast"):
    from types import SimpleNamespace

    panel = MonitorPanel.__new__(MonitorPanel)
    panel.mode_selector = SimpleNamespace(value=mode, disabled=False)
    panel.speed_selector = SimpleNamespace(disabled=(mode != "realtime"))
    panel.start_button = SimpleNamespace(disabled=False)
    panel.pause_button = SimpleNamespace(disabled=True, text="暂停 / 恢复")
    panel.stop_button = SimpleNamespace(disabled=True)
    panel.page = SimpleNamespace(update=lambda: None)
    panel.refresh_history_calls = 0
    panel.refresh_history = lambda: setattr(
        panel, "refresh_history_calls", panel.refresh_history_calls + 1
    )
    return panel


def test_fast_and_realtime_modes_lock_controls_until_terminal_status():
    for mode in ("fast", "realtime"):
        panel = _make_monitor_panel_for_lifecycle_test(mode)
        panel.update_run_status("仿真开始")
        assert panel.start_button.disabled is True
        assert panel.mode_selector.disabled is True
        assert panel.speed_selector.disabled is True
        assert panel.pause_button.disabled is True
        assert panel.stop_button.disabled is True

        panel.update_run_status("仿真完成")
        assert panel.start_button.disabled is False
        assert panel.mode_selector.disabled is False
        assert panel.speed_selector.disabled is (mode != "realtime")
        assert panel.refresh_history_calls == 1


def test_incremental_controls_follow_pause_resume_cancel_lifecycle():
    panel = _make_monitor_panel_for_lifecycle_test("incremental")
    panel.update_run_status("仿真开始")
    assert panel.start_button.disabled is True
    assert panel.pause_button.disabled is True

    panel.update_run_status("分步仿真开始")
    assert panel.pause_button.disabled is False
    assert panel.stop_button.disabled is False
    assert panel.pause_button.text == "暂停"

    panel.update_run_status("分步仿真已暂停（当前数据块已完成）")
    assert panel.pause_button.text == "恢复"

    panel.update_run_status("分步仿真已恢复")
    assert panel.pause_button.text == "暂停"

    panel.update_run_status("分步仿真已取消")
    assert panel.start_button.disabled is False
    assert panel.pause_button.disabled is True
    assert panel.stop_button.disabled is True
    assert panel.refresh_history_calls == 1


def test_initialization_failure_restores_run_controls():
    panel = _make_monitor_panel_for_lifecycle_test("fast")
    panel.update_run_status("仿真开始")
    panel.update_run_status("初始化失败: test error")
    assert panel.start_button.disabled is False
    assert panel.mode_selector.disabled is False
    assert panel.refresh_history_calls == 1


def test_idle_mode_selection_never_enables_pause_or_stop():
    from types import SimpleNamespace

    panel = _make_monitor_panel_for_lifecycle_test("fast")
    panel.mode_note = SimpleNamespace(value="")
    panel.simulation_controller = SimpleNamespace(is_running=False, _launching=False)
    panel.pause_button.disabled = True
    panel.stop_button.disabled = True
    panel.speed_selector.disabled = True

    panel.mode_selector.value = "incremental"
    panel._on_mode_changed(None)
    assert panel.pause_button.disabled is True
    assert panel.stop_button.disabled is True
    assert panel.speed_selector.disabled is True

    panel.mode_selector.value = "realtime"
    panel._on_mode_changed(None)
    assert panel.pause_button.disabled is True
    assert panel.stop_button.disabled is True
    assert panel.speed_selector.disabled is False


def test_main_window_builds_all_workbench_tabs_with_real_flet_controls():
    from run_workbench import load_config
    from gui.main_window import MainWindow

    class FakePage:
        def __init__(self):
            self.controls = []
            self.title = ""
            self.theme_mode = None
        def add(self, *controls):
            self.controls.extend(controls)
        def update(self):
            pass

    class FakeController:
        def set_status_callback(self, callback):
            self.status_callback = callback
        def set_progress_callback(self, callback):
            self.progress_callback = callback
        def set_data_callback(self, callback):
            self.data_callback = callback
        def set_stream_callback(self, callback):
            self.stream_callback = callback

    page = FakePage()
    window = MainWindow(page, load_config(), FakeController())
    window.build()

    assert len(page.controls) == 1
    assert window.tabs is not None
    assert [tab.text for tab in window.tabs.tabs] == [
        "配置", "监控", "分析", "回放", "设备示意"
    ]
    assert window.config_panel is not None
    assert window.monitor_panel is not None
    assert window.analysis_panel is not None
    assert window.replay_panel is not None
    assert window.device_panel is not None
    assert window.status_bar is not None
    assert window.progress_bar is not None
