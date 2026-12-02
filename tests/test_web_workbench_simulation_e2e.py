from __future__ import annotations

import numpy as np

from fastapi.testclient import TestClient

from run_workbench import load_config
from gyro_web.api import create_app
from simulator.experiment_history import load_result_window


def test_fast_simulation_runs_through_api_and_persists_reportable_evidence(tmp_path):
    config = load_config()
    config["output"]["output_dir"] = str(tmp_path / "results")
    config["simulation"].update(
        {
            "duration": 0.05,
            "sample_rate": 2000,
            "noise_enabled": False,
            "disturbances_enabled": False,
            "fault_type": "none",
            "seed": 314159,
        }
    )
    app = create_app(config=config)
    controller = app.state.controller
    terminal_callbacks = []
    original_status_callback = controller.status_callback

    def observe_status(message):
        terminal_callbacks.append((message, controller.get_simulation_status()["is_running"]))
        if original_status_callback:
            original_status_callback(message)

    controller.set_status_callback(observe_status)

    with TestClient(app) as client:
        accepted = client.post("/api/v1/runs", json={"mode": "fast", "speed": 1.0})
        assert accepted.status_code == 202

        worker = controller.simulation_thread
        assert worker is not None
        worker.join(timeout=30)
        assert not worker.is_alive(), "short fast simulation did not finish within 30 seconds"

        records = controller.history_store.list_runs(limit=1, status="completed")
        assert records
        record = records[0]
        run_id = record["run_id"]
        record = controller.history_store.get_run(run_id)
        assert record is not None
        assert record["status"] == "completed"
        assert record["artifact_path"]
        final_status = client.get("/api/v1/status").json()
        assert final_status["is_running"] is False
        assert final_status["run_id"] == run_id
        assert terminal_callbacks[-1] == ("仿真完成", False)
        assert record["summary"]["time"]["count"] >= 2
        original = load_result_window(
            record["artifact_path"],
            start=0,
            stop=record["summary"]["time"]["count"],
            max_points=record["summary"]["time"]["count"],
        )
        assert original["time"].size == record["summary"]["time"]["count"]
        np.testing.assert_allclose(
            np.diff(original["time"]),
            1.0 / config["simulation"]["sample_rate"],
            rtol=1e-10,
            atol=1e-15,
        )

        listed = client.get("/api/v1/runs", params={"status": "completed"})
        assert listed.status_code == 200
        assert any(item["run_id"] == run_id for item in listed.json()["items"])

        report = client.get(f"/api/v1/runs/{run_id}/report")
        assert report.status_code == 200
        assert run_id in report.text
        assert "314159" in report.text

        analysis = client.get(
            f"/api/v1/runs/{run_id}/analysis",
            params={"kind": "time"},
        )
        assert analysis.status_code == 200
        assert analysis.json()["sample_count"] == record["summary"]["time"]["count"]
