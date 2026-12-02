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
