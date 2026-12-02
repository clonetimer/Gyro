from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "operator" / "simulator" / "experiment_history.py"
SPEC = importlib.util.spec_from_file_location("gyro_experiment_history_test", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)
ExperimentHistoryStore = MODULE.ExperimentHistoryStore
summarize_result = MODULE.summarize_result
save_result_artifact = MODULE.save_result_artifact
load_result_artifact = MODULE.load_result_artifact
load_result_window = MODULE.load_result_window
compare_run_summaries = MODULE.compare_run_summaries
export_run_csv = MODULE.export_run_csv
ChunkedResultWriter = MODULE.ChunkedResultWriter


def test_history_store_persists_lifecycle_config_and_summary(tmp_path):
    store = ExperimentHistoryStore(tmp_path / "runs.sqlite3")
    config = {"simulation": {"duration": 2.0, "seed": 42}}
    run_id = store.create_run("incremental", 42, config)
    running = store.get_run(run_id)
    assert running["status"] == "running"
    assert running["config"] == config
    assert running["seed"] == 42

    store.finish_run(
        run_id,
        "completed",
        {"processed_samples": 101, "error_statistics": {"count": 101, "mean": 0.1}},
    )
    completed = store.get_run(run_id)
    assert completed["status"] == "completed"
    assert completed["finished_at"] is not None
    assert completed["summary"]["processed_samples"] == 101
    assert store.list_runs(limit=10, status="completed")[0]["run_id"] == run_id


def test_history_store_records_cancel_and_failure_terminals(tmp_path):
    store = ExperimentHistoryStore(tmp_path / "runs.sqlite3")
    cancelled = store.create_run("incremental", 1, {})
    failed = store.create_run("fast", None, {})
    store.finish_run(cancelled, "cancelled", {"processed_samples": 20})
    store.finish_run(failed, "failed", {}, "ValueError: bad input")
    assert store.get_run(cancelled)["status"] == "cancelled"
    assert store.get_run(failed)["error"] == "ValueError: bad input"


def test_history_summary_keeps_compact_metrics_not_full_arrays():
    result = {
        "time": np.array([0.0, 0.1, 0.2]),
        "rotation_rate": np.array([1.0, 2.0, 3.0]),
        "accumulated_phase": np.array([0.1, 0.2, 0.3]),
        "processed_samples": 3,
        "error_statistics": {"count": 3, "mean": 0.2},
    }
    summary = summarize_result(result)
    assert summary["time"]["count"] == 3
    assert summary["time"]["min"] == 0.0
    assert summary["time"]["max"] == 0.2
    assert summary["time"]["mean"] == pytest.approx(0.1, abs=1e-15)
    assert summary["rotation_rate"]["max"] == 3.0
    assert "accumulated_phase" in summary
    assert "raw_arrays" not in summary


def test_history_store_validates_terminal_state_and_limit(tmp_path):
    store = ExperimentHistoryStore(tmp_path / "runs.sqlite3")
    run_id = store.create_run("fast", None, {})
    with pytest.raises(ValueError, match="终态"):
        store.finish_run(run_id, "running")
    with pytest.raises(ValueError, match="limit"):
        store.list_runs(limit=0)


def test_npz_artifact_round_trip_and_history_link(tmp_path):
    store = ExperimentHistoryStore(tmp_path / "runs.sqlite3")
    run_id = store.create_run("fast", 77, {"simulation": {"seed": 77}})
    original = {
        "time": np.linspace(0.0, 1.0, 101),
        "rotation_rate": np.sin(np.linspace(0.0, 1.0, 101)),
        "beat_frequency": np.arange(101, dtype=np.float64),
    }
    artifact = save_result_artifact(original, tmp_path / "artifacts", run_id)
    assert artifact is not None
    restored = load_result_artifact(artifact)
    assert set(restored) == set(original)
    for key in original:
        assert np.array_equal(restored[key], original[key])
    store.finish_run(run_id, "completed", summarize_result(original), artifact_path=artifact)
    record = store.get_run(run_id)
    assert record["artifact_path"] == artifact
    assert record["summary"]["rotation_rate"]["count"] == 101


def test_npz_artifact_loader_rejects_object_arrays(tmp_path):
    unsafe = tmp_path / "unsafe.npz"
    np.savez(unsafe, payload=np.array([{"not": "safe"}], dtype=object))
    with pytest.raises(ValueError):
        load_result_artifact(unsafe)


def test_existing_history_database_migrates_artifact_path_column(tmp_path):
    import sqlite3

    database = tmp_path / "legacy.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.execute("""
            CREATE TABLE experiments (
                run_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                mode TEXT NOT NULL,
                seed INTEGER,
                status TEXT NOT NULL,
                config_json TEXT NOT NULL,
                summary_json TEXT NOT NULL DEFAULT '{}',
                error TEXT
            )
        """)
    store = ExperimentHistoryStore(database)
    record_id = store.create_run("fast", None, {})
    store.finish_run(record_id, "completed", {})
    record = store.get_run(record_id)
    assert record["artifact_path"] is None


def test_compare_run_summaries_reports_only_shared_metrics():
    first = {
        "run_id": "a", "status": "completed", "mode": "fast",
        "summary": {
            "beat_frequency": {"count": 100, "min": 90.0, "max": 110.0, "mean": 100.0},
            "rotation_rate": {"count": 100, "min": -1.0, "max": 1.0, "mean": 0.0},
        },
    }
    second = {
        "run_id": "b", "status": "completed", "mode": "realtime",
        "summary": {
            "beat_frequency": {"count": 100, "min": 92.0, "max": 112.0, "mean": 102.0},
            "frequency_shift": {"count": 100, "min": -2.0, "max": 2.0, "mean": 0.1},
        },
    }
    comparison = compare_run_summaries(first, second)
    assert comparison["run_ids"] == ["a", "b"]
    assert set(comparison["metrics"]) == {"beat_frequency"}
    assert comparison["metrics"]["beat_frequency"]["mean"]["delta"] == 2.0


def test_csv_export_contains_numeric_channels_and_time_axis(tmp_path):
    record = {"run_id": "csv-run", "artifact_path": None}
    arrays = {
        "time": np.array([0.0, 0.1, 0.2]),
        "rotation_rate": np.array([1.0, 2.0, 3.0]),
        "beat_frequency": np.array([100.0, 101.0, 102.0]),
    }
    record["artifact_path"] = save_result_artifact(arrays, tmp_path / "npz", record["run_id"])
    output = export_run_csv(record, tmp_path / "csv")
    assert Path(output).is_file()
    lines = Path(output).read_text(encoding="utf-8-sig").splitlines()
    assert lines[0] == "time,rotation_rate,beat_frequency"
    assert len(lines) == 4


def test_chunked_waveform_writer_round_trip_and_manifest(tmp_path):
    store = ExperimentHistoryStore(tmp_path / "runs.sqlite3")
    run_id = store.create_run("incremental", 19, {"simulation": {"seed": 19}})
    writer = ChunkedResultWriter(tmp_path / "experiments", run_id)
    time = np.linspace(0.0, 1.0, 11)
    rotation = np.sin(time)
    writer.append({"time": time[:4], "rotation_rate": rotation[:4]})
    writer.append({"time": time[4:8], "rotation_rate": rotation[4:8]})
    writer.append({"time": time[8:], "rotation_rate": rotation[8:]})
    manifest = writer.finalize()

    restored = load_result_artifact(manifest)
    assert np.array_equal(restored["time"], time)
    assert np.array_equal(restored["rotation_rate"], rotation)
    store.finish_run(run_id, "completed", {"processed_samples": 11}, artifact_path=manifest)
    assert store.get_run(run_id)["artifact_path"] == manifest


def test_chunked_writer_rejects_channel_shape_changes_and_abort_cleans(tmp_path):
    writer = ChunkedResultWriter(tmp_path / "experiments", "bad-run")
    writer.append({"time": np.arange(3), "signal": np.arange(3)})
    with pytest.raises(ValueError, match="通道集合"):
        writer.append({"time": np.arange(3)})
    root = writer.root
    writer.abort()
    assert not root.exists()


def test_history_filters_and_safe_artifact_deletion(tmp_path):
    store = ExperimentHistoryStore(tmp_path / "runs.sqlite3")
    completed = store.create_run("fast", 1, {"case": "normal"})
    failed = store.create_run("incremental", 2, {"case": "fault"})
    artifact = save_result_artifact(
        {"time": np.arange(3)}, tmp_path / "experiments", completed
    )
    store.finish_run(completed, "completed", {}, artifact_path=artifact)
    store.finish_run(failed, "failed", {}, "injected failure")

    assert [row["run_id"] for row in store.list_runs(mode="fast")] == [completed]
    assert [row["run_id"] for row in store.list_runs(status="failed")] == [failed]
    assert [row["run_id"] for row in store.list_runs(search="fault")] == [failed]
    assert store.delete_run(completed)
    assert not Path(artifact).exists()
    assert store.get_run(completed) is None
    assert not store.delete_run("missing")


def test_history_delete_refuses_artifact_outside_managed_directory(tmp_path):
    store = ExperimentHistoryStore(tmp_path / "runs.sqlite3")
    run_id = store.create_run("fast", None, {})
    outside = tmp_path / "outside.npz"
    np.savez(outside, time=np.arange(2))
    store.finish_run(run_id, "completed", {}, artifact_path=str(outside))
    with pytest.raises(ValueError, match="目录之外"):
        store.delete_run(run_id)
    assert store.get_run(run_id) is not None


def test_chunked_manifest_rejects_missing_or_escaping_chunk(tmp_path):
    import json

    writer = ChunkedResultWriter(tmp_path / "experiments", "manifest-run")
    writer.append({"time": np.arange(4), "signal": np.arange(4) * 2})
    manifest_path = Path(writer.finalize())
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["chunks"] = ["../outside.npz"]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="非法文件名"):
        load_result_artifact(manifest_path)


def test_chunked_window_loader_reads_only_intersecting_chunks_and_decimates(tmp_path, monkeypatch):
    writer = ChunkedResultWriter(tmp_path / "experiments", "window-run")
    time = np.arange(100, dtype=float) * 0.01
    signal = np.sin(time)
    for start in range(0, 100, 10):
        writer.append({
            "time": time[start:start + 10],
            "signal": signal[start:start + 10],
        })
    manifest = Path(writer.finalize())

    loaded_paths = []
    original_load = MODULE.np.load

    def tracking_load(file, *args, **kwargs):
        loaded_paths.append(Path(file).name)
        return original_load(file, *args, **kwargs)

    monkeypatch.setattr(MODULE.np, "load", tracking_load)
    window = load_result_window(
        manifest, start=25, stop=45, max_points=5, downsample_mode="stride"
    )

    assert len(loaded_paths) == 3
    assert set(loaded_paths) == {
        "chunk_00000002.npz", "chunk_00000003.npz", "chunk_00000004.npz"
    }
    assert np.array_equal(window["time"], time[25:45:4])
    assert np.array_equal(window["signal"], signal[25:45:4])


def test_chunked_window_loader_validates_window_bounds(tmp_path):
    writer = ChunkedResultWriter(tmp_path / "experiments", "window-bounds")
    writer.append({"time": np.arange(5), "signal": np.arange(5)})
    manifest = Path(writer.finalize())
    with pytest.raises(ValueError, match="stop"):
        load_result_window(manifest, start=4, stop=2)
    with pytest.raises(ValueError, match="start"):
        load_result_window(manifest, start=-1)


def test_minmax_window_decimation_preserves_narrow_spike(tmp_path):
    writer = ChunkedResultWriter(tmp_path / "experiments", "spike-run")
    time = np.arange(1000, dtype=float)
    signal = np.zeros(1000, dtype=float)
    signal[503] = 100.0
    writer.append({"time": time[:250], "signal": signal[:250]})
    writer.append({"time": time[250:500], "signal": signal[250:500]})
    writer.append({"time": time[500:750], "signal": signal[500:750]})
    writer.append({"time": time[750:], "signal": signal[750:]})
    manifest = Path(writer.finalize())

    preview = load_result_window(
        manifest, start=0, stop=1000, max_points=40,
        downsample_mode="minmax",
    )
    assert preview["signal"].size <= 40
    assert np.max(preview["signal"]) == 100.0
    assert time[503] in preview["time"]
