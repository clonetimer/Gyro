from __future__ import annotations

import numpy as np
from fastapi.testclient import TestClient

from run_workbench import load_config
from gyro_web.api import create_app


def _app(tmp_path):
    config = load_config()
    config["output"]["output_dir"] = str(tmp_path / "results")
    return create_app(config=config)


def test_web_frontend_and_health_are_served_from_same_origin(tmp_path):
    with TestClient(_app(tmp_path)) as client:
        page = client.get("/")
        assert page.status_code == 200
        assert "Gyro" in page.text
        assert client.get("/assets/app.js").status_code == 200
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["ok"] is True
        assert health.json()["frontend_available"] is True


def test_config_update_validates_before_mutating_controller(tmp_path):
    with TestClient(_app(tmp_path)) as client:
        original = client.get("/api/v1/config").json()
        invalid = {**original, "simulation": {**original["simulation"], "duration": 0}}
        response = client.put("/api/v1/config", json=invalid)
        assert response.status_code == 422
        assert client.get("/api/v1/config").json()["simulation"]["duration"] == original["simulation"]["duration"]

        valid = {**original, "simulation": {**original["simulation"], "rotation_amplitude": 2.5}}
        response = client.put("/api/v1/config", json=valid)
        assert response.status_code == 200
        assert response.json()["config"]["simulation"]["rotation_amplitude"] == 2.5


def test_history_window_api_and_managed_delete(tmp_path):
    from simulator.experiment_history import save_result_artifact

    app = _app(tmp_path)
    with TestClient(app) as client:
        controller = app.state.controller
        record_id = controller.history_store.create_run(
            mode="fast", seed=17, config=controller.config
        )
        artifact = save_result_artifact(
            {
                "time": np.linspace(0, 1, 100),
                "rotation_rate": np.sin(np.linspace(0, 2 * np.pi, 100)),
                "beat_frequency": np.linspace(10, 20, 100),
            },
            tmp_path / "results" / "experiments",
            record_id,
        )
        controller.history_store.finish_run(
            record_id, status="completed",
            summary={"time": {"count": 100}, "processed_samples": 100},
            artifact_path=artifact,
        )

        records = client.get("/api/v1/runs").json()["items"]
        assert any(item["run_id"] == record_id for item in records)

        window = client.get(
            f"/api/v1/runs/{record_id}/window",
            params={"start": 10, "stop": 40, "max_points": 15},
        )
        assert window.status_code == 200
        assert len(window.json()["data"]["time"]) <= 15
        assert len(window.json()["data"]["rotation_rate"]) == len(window.json()["data"]["time"])

        deleted = client.delete(f"/api/v1/runs/{record_id}")
        assert deleted.status_code == 200
        assert controller.history_store.get_run(record_id) is None
        assert not __import__("pathlib").Path(artifact).exists()


def test_websocket_sends_initial_authoritative_status(tmp_path):
    with TestClient(_app(tmp_path)) as client:
        with client.websocket_connect("/api/v1/events") as websocket:
            event = websocket.receive_json()
            assert event["type"] == "snapshot"
            assert event["status"]["is_running"] is False


def test_start_endpoint_reports_launching_before_worker_initializes(tmp_path, monkeypatch):
    app = _app(tmp_path)
    controller = app.state.controller

    def accepted_start():
        controller._launching = True
        return True

    monkeypatch.setattr(controller, "start_simulation", accepted_start)
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/runs",
            json={"mode": "incremental", "speed": 1.0},
        )
        assert response.status_code == 202
        status = client.get("/api/v1/status").json()
        assert status["is_running"] is True
        assert status["progress_mode"] == "launching"
        assert status["progress_source"] == "worker_startup"


def test_scientific_analysis_uses_original_history_samples(tmp_path):
    from simulator.experiment_history import save_result_artifact

    app = _app(tmp_path)
    with TestClient(app) as client:
        controller = app.state.controller
        time_axis = np.linspace(0.0, 1.0, 1000)
        rate = 0.25 + 0.8 * np.sin(2 * np.pi * 7.0 * time_axis)
        run_id = controller.history_store.create_run(
            mode="fast", seed=23, config=controller.config
        )
        artifact = save_result_artifact(
            {"time": time_axis, "rotation_rate": rate},
            tmp_path / "results" / "experiments",
            run_id,
        )
        controller.history_store.finish_run(
            run_id, status="completed",
            summary={"time": {"count": time_axis.size}, "processed_samples": time_axis.size},
            artifact_path=artifact,
        )

        time_result = client.get(f"/api/v1/runs/{run_id}/analysis", params={"kind": "time"})
        assert time_result.status_code == 200
        assert time_result.json()["sample_count"] == 1000
        assert abs(time_result.json()["statistics"]["mean_rad_s"] - 0.25) < 1e-3

        frequency_result = client.get(
            f"/api/v1/runs/{run_id}/analysis", params={"kind": "frequency"}
        )
        assert frequency_result.status_code == 200
        assert abs(frequency_result.json()["statistics"]["dominant_frequency_hz"] - 7.0) < 1.1

        allan_result = client.get(
            f"/api/v1/runs/{run_id}/analysis", params={"kind": "allan"}
        )
        assert allan_result.status_code == 200
        assert len(allan_result.json()["tau_s"]) > 0
        assert "已标定" in allan_result.json()["interpretation_limit"]

        noise_result = client.get(
            f"/api/v1/runs/{run_id}/analysis", params={"kind": "noise"}
        )
        assert noise_result.status_code == 200
        assert sum(noise_result.json()["histogram_count"]) == 1000


def test_report_download_contains_provenance_and_scientific_limits(tmp_path):
    app = _app(tmp_path)
    with TestClient(app) as client:
        controller = app.state.controller
        run_id = controller.history_store.create_run(
            mode="fast", seed=42, config=controller.config
        )
        controller.history_store.finish_run(
            run_id,
            status="completed",
            summary={
                "processed_samples": 120,
                "time": {"count": 120, "min": 0.0, "max": 1.0, "mean": 0.5},
                "rotation_rate": {"count": 120, "min": -0.2, "max": 0.2, "mean": 0.0},
            },
        )
        response = client.get(f"/api/v1/runs/{run_id}/report")
        assert response.status_code == 200
        assert "attachment; filename=" in response.headers["content-disposition"]
        assert run_id in response.text
        assert "随机种子: 42" in response.text
        assert "不自动判定设备性能合格" in response.text


def test_compare_runs_reports_only_shared_metrics_and_config_differences(tmp_path):
    app = _app(tmp_path)
    with TestClient(app) as client:
        controller = app.state.controller
        first_config = controller.config
        second_config = {
            **first_config,
            "simulation": {**first_config["simulation"], "temperature": 30.0},
        }
        first_id = controller.history_store.create_run(
            mode="fast", seed=10, config=first_config
        )
        second_id = controller.history_store.create_run(
            mode="fast", seed=11, config=second_config
        )
        controller.history_store.finish_run(
            first_id,
            status="completed",
            summary={
                "time": {"count": 100, "min": 0.0, "max": 1.0, "mean": 0.5},
                "rotation_rate": {"count": 100, "min": -1.0, "max": 1.0, "mean": 0.0},
            },
        )
        controller.history_store.finish_run(
            second_id,
            status="completed",
            summary={
                "time": {"count": 120, "min": 0.0, "max": 1.2, "mean": 0.6},
                "rotation_rate": {"count": 120, "min": -2.0, "max": 2.0, "mean": 0.1},
                "beat_frequency": {"count": 120, "min": 1.0, "max": 3.0, "mean": 2.0},
            },
        )
        response = client.get(
            "/api/v1/runs/compare",
            params={"first_run_id": first_id, "second_run_id": second_id},
        )
        assert response.status_code == 200
        result = response.json()
        assert "rotation_rate" in result["metrics"]
        assert "beat_frequency" not in result["metrics"]
        assert any(item["field"] == "simulation.temperature" for item in result["configuration_differences"])
        assert any("随机种子" in warning for warning in result["warnings"])
        assert any("样本数" in warning for warning in result["warnings"])


def test_compare_runs_rejects_same_or_incomplete_runs(tmp_path):
    app = _app(tmp_path)
    with TestClient(app) as client:
        controller = app.state.controller
        run_id = controller.history_store.create_run(
            mode="fast", seed=1, config=controller.config
        )
        same = client.get(
            "/api/v1/runs/compare",
            params={"first_run_id": run_id, "second_run_id": run_id},
        )
        assert same.status_code == 422
        incomplete = client.get(
            "/api/v1/runs/compare",
            params={"first_run_id": run_id, "second_run_id": "missing"},
        )
        assert incomplete.status_code == 404
