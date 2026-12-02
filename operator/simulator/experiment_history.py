from __future__ import annotations

import json
import math
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np


def json_safe(value: Any) -> Any:
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def save_result_artifact(result: Optional[Dict[str, Any]], artifact_dir: str | Path,
                         run_id: str) -> Optional[str]:
    """Persist numeric result arrays in a pickle-free compressed NPZ artifact."""
    if not isinstance(result, dict):
        return None
    arrays = {
        key: np.asarray(value)
        for key, value in result.items()
        if isinstance(value, (np.ndarray, list, tuple))
        and np.asarray(value).ndim > 0
        and np.asarray(value).dtype.kind in "biufc"
    }
    if not arrays:
        return None
    directory = Path(artifact_dir)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{run_id}.npz"
    temporary = target.with_suffix(".npz.tmp")
    with temporary.open("wb") as stream:
        np.savez_compressed(stream, **arrays)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, target)
    return str(target.resolve())


class ChunkedResultWriter:
    """Bounded-memory chunk writer for incremental experiment waveforms."""

    def __init__(self, artifact_dir: str | Path, run_id: str):
        self.root = Path(artifact_dir).resolve() / f"{run_id}.chunks"
        self.root.mkdir(parents=True, exist_ok=False)
        self.run_id = run_id
        self.chunk_files: list[str] = []
        self.chunk_sizes: list[int] = []
        self.channels: Optional[list[str]] = None
        self.sample_count = 0
        self.closed = False

    def append(self, chunk: Dict[str, Any]) -> None:
        if self.closed:
            raise RuntimeError("分步结果写入器已关闭")
        arrays = {
            str(key): np.asarray(value)
            for key, value in chunk.items()
            if isinstance(value, (np.ndarray, list, tuple))
            and np.asarray(value).ndim == 1
            and np.asarray(value).dtype.kind in "biufc"
        }
        if not arrays:
            return
        lengths = {value.size for value in arrays.values()}
        if len(lengths) != 1:
            raise ValueError("分步数据块的通道长度不一致")
        keys = sorted(arrays)
        if self.channels is None:
            self.channels = keys
        elif keys != self.channels:
            raise ValueError("分步数据块的通道集合发生变化")
        index = len(self.chunk_files)
        name = f"chunk_{index:08d}.npz"
        target = self.root / name
        temporary = target.with_suffix(".npz.tmp")
        with temporary.open("wb") as stream:
            np.savez_compressed(stream, **arrays)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
        self.chunk_files.append(name)
        chunk_length = next(iter(lengths))
        self.chunk_sizes.append(int(chunk_length))
        self.sample_count += chunk_length

    def finalize(self) -> str:
        if self.closed:
            raise RuntimeError("分步结果写入器已关闭")
        manifest = {
            "format": "gyro-chunked-npz-v1",
            "run_id": self.run_id,
            "channels": self.channels or [],
            "sample_count": self.sample_count,
            "chunk_count": len(self.chunk_files),
            "chunks": self.chunk_files,
            "chunk_sizes": self.chunk_sizes,
        }
        target = self.root / "manifest.json"
        temporary = self.root / "manifest.json.tmp"
        with temporary.open("w", encoding="utf-8") as stream:
            json.dump(manifest, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
        self.closed = True
        return str(target.resolve())

    def abort(self) -> None:
        if self.closed:
            return
        import shutil
        shutil.rmtree(self.root, ignore_errors=True)
        self.closed = True


def load_result_artifact(artifact_path: str | Path) -> Dict[str, np.ndarray]:
    """Load numeric arrays only; pickle/object arrays are never enabled."""
    path = Path(artifact_path).expanduser().resolve()
    if path.is_file() and path.name == "manifest.json":
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if manifest.get("format") != "gyro-chunked-npz-v1":
            raise ValueError("不支持的分步结果工件格式")
        channels = manifest.get("channels", [])
        filenames = manifest.get("chunks", [])
        if not isinstance(channels, list) or not isinstance(filenames, list):
            raise ValueError("分步工件清单结构无效")
        collected: Dict[str, list[np.ndarray]] = {key: [] for key in channels}
        total_samples = 0
        for filename in filenames:
            if not isinstance(filename, str) or Path(filename).name != filename:
                raise ValueError("分步工件清单包含非法文件名")
            chunk_path = (path.parent / filename).resolve()
            try:
                chunk_path.relative_to(path.parent.resolve())
            except ValueError:
                raise ValueError("分步工件清单包含目录外路径")
            if not chunk_path.is_file():
                raise FileNotFoundError(f"分步数据块缺失: {filename}")
            with np.load(chunk_path, allow_pickle=False) as archive:
                if set(archive.files) != set(channels):
                    raise ValueError("分步数据块通道与清单不一致")
                lengths = set()
                for key in channels:
                    values = np.array(archive[key], copy=True)
                    if values.ndim != 1 or values.dtype.kind not in "biufc":
                        raise ValueError("分步数据块包含非一维数值通道")
                    collected[key].append(values)
                    lengths.add(values.size)
                if len(lengths) != 1:
                    raise ValueError("分步数据块通道长度不一致")
                total_samples += next(iter(lengths))
        if total_samples != int(manifest.get("sample_count", -1)):
            raise ValueError("分步工件样本数与清单不一致")
        return {
            key: np.concatenate(parts) if parts else np.asarray([], dtype=float)
            for key, parts in collected.items()
        }
    if not path.is_file() or path.suffix.lower() != ".npz":
        raise FileNotFoundError(f"实验结果文件不存在或格式不支持: {path}")
    with np.load(path, allow_pickle=False) as archive:
        return {key: np.array(archive[key], copy=True) for key in archive.files}


def _minmax_indices(window: Dict[str, np.ndarray], max_points: int) -> np.ndarray:
    lengths = [value.shape[0] for value in window.values() if value.ndim >= 1]
    count = min(lengths) if lengths else 0
    if count <= max_points:
        return np.arange(count, dtype=int)
    candidates = [
        (key, value) for key, value in window.items()
        if key != "time" and value.ndim == 1 and value.dtype.kind in "iuf"
    ]
    if not candidates:
        candidates = [
            (key, value) for key, value in window.items()
            if value.ndim == 1 and value.dtype.kind in "iuf"
        ]
    if not candidates:
        stride = max(1, int(np.ceil(count / max_points)))
        return np.arange(0, count, stride, dtype=int)[:max_points]
    signal = candidates[0][1][:count]
    bucket_count = max(1, max_points // 2)
    edges = np.linspace(0, count, bucket_count + 1, dtype=int)
    selected = {0, count - 1}
    for left, right in zip(edges[:-1], edges[1:]):
        if right <= left:
            continue
        segment = signal[left:right]
        finite = np.isfinite(segment)
        if not np.any(finite):
            continue
        safe = np.where(finite, segment, np.nan)
        selected.add(left + int(np.nanargmin(safe)))
        selected.add(left + int(np.nanargmax(safe)))
    indices = np.asarray(sorted(selected), dtype=int)
    if indices.size > max_points:
        # Preserve endpoints and uniformly trim the min/max candidate set.
        keep = np.linspace(0, indices.size - 1, max_points, dtype=int)
        indices = indices[keep]
    return indices


def load_result_window(
    artifact_path: str | Path,
    start: int = 0,
    stop: Optional[int] = None,
    max_points: int = 20000,
    downsample_mode: str = "minmax",
) -> Dict[str, np.ndarray]:
    """Read a bounded sample window and decimate it for interactive plotting.

    Chunked manifests load only intersecting chunk files. A single compressed
    NPZ has no random-access index, so it must be decompressed before slicing.
    """
    if start < 0 or max_points < 1:
        raise ValueError("start 必须非负且 max_points 必须大于 0")
    if downsample_mode not in {"minmax", "stride"}:
        raise ValueError("downsample_mode 必须为 minmax 或 stride")
    path = Path(artifact_path).expanduser().resolve()
    if path.is_file() and path.name == "manifest.json":
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if manifest.get("format") != "gyro-chunked-npz-v1":
            raise ValueError("不支持的分步结果工件格式")
        total = int(manifest.get("sample_count", -1))
        end = total if stop is None else min(int(stop), total)
        if end < start:
            raise ValueError("stop 必须大于或等于 start")
        channels = manifest.get("channels", [])
        filenames = manifest.get("chunks", [])
        if not isinstance(channels, list) or not isinstance(filenames, list):
            raise ValueError("分步工件清单结构无效")
        collected: Dict[str, list[np.ndarray]] = {key: [] for key in channels}
        chunk_sizes = manifest.get("chunk_sizes")
        if chunk_sizes is not None and (
            not isinstance(chunk_sizes, list)
            or len(chunk_sizes) != len(filenames)
            or any(not isinstance(size, int) or size < 0 for size in chunk_sizes)
        ):
            raise ValueError("分步工件 chunk_sizes 索引无效")
        cursor = 0
        for index, filename in enumerate(filenames):
            if not isinstance(filename, str) or Path(filename).name != filename:
                raise ValueError("分步工件清单包含非法文件名")
            chunk_length_hint = chunk_sizes[index] if chunk_sizes is not None else None
            chunk_start = cursor
            chunk_end = cursor + chunk_length_hint if chunk_length_hint is not None else None
            if chunk_end is not None and (chunk_end <= start or chunk_start >= end):
                cursor = chunk_end
                continue
            chunk_path = (path.parent / filename).resolve()
            try:
                chunk_path.relative_to(path.parent.resolve())
            except ValueError:
                raise ValueError("分步工件清单包含目录外路径")
            if not chunk_path.is_file():
                raise FileNotFoundError(f"分步数据块缺失: {filename}")
            with np.load(chunk_path, allow_pickle=False) as archive:
                if set(archive.files) != set(channels):
                    raise ValueError("分步数据块通道与清单不一致")
                lengths = set()
                values_by_key = {}
                for key in channels:
                    values = archive[key]
                    if values.ndim != 1 or values.dtype.kind not in "biufc":
                        raise ValueError("分步数据块包含非一维数值通道")
                    values_by_key[key] = values
                    lengths.add(values.size)
                if len(lengths) != 1:
                    raise ValueError("分步数据块通道长度不一致")
                chunk_length = next(iter(lengths))
                if chunk_length_hint is not None and chunk_length != chunk_length_hint:
                    raise ValueError("数据块长度与 manifest 索引不一致")
                chunk_end = cursor + chunk_length
                overlap_start, overlap_end = max(start, cursor), min(end, chunk_end)
                if overlap_start < overlap_end:
                    local_start, local_end = overlap_start - cursor, overlap_end - cursor
                    for key, values in values_by_key.items():
                        collected[key].append(np.array(values[local_start:local_end], copy=True))
                cursor = chunk_end
        if cursor != total:
            raise ValueError("分步工件样本数与清单不一致")
        window = {
            key: np.concatenate(parts) if parts else np.asarray([], dtype=float)
            for key, parts in collected.items()
        }
    else:
        window = load_result_artifact(path)
        lengths = {value.shape[0] for value in window.values() if value.ndim >= 1}
        if len(lengths) > 1:
            raise ValueError("NPZ 各通道长度不一致")
        total = next(iter(lengths), 0)
        end = total if stop is None else min(int(stop), total)
        if end < start:
            raise ValueError("stop 必须大于或等于 start")
        window = {
            key: value[start:end] if value.ndim >= 1 else value
            for key, value in window.items()
        }

    if not window:
        return window
    sample_count = max((value.shape[0] for value in window.values() if value.ndim >= 1), default=0)
    if sample_count <= max_points:
        return window
    if downsample_mode == "minmax":
        indices = _minmax_indices(window, max_points)
    else:
        stride = max(1, int(np.ceil(sample_count / max_points)))
        indices = np.arange(0, sample_count, stride, dtype=int)[:max_points]
    return {
        key: value[indices] if value.ndim >= 1 else value
        for key, value in window.items()
    }


def summarize_result(result: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Build a compact result index; do not persist full time-series arrays."""
    if not isinstance(result, dict):
        return {}
    summary: Dict[str, Any] = {}
    for key in ("processed_samples", "fault_type", "execution_contract",
                "controller_samples", "frequency_lock_samples", "dither_samples",
                "error_statistics", "monte_carlo_error_statistics"):
        if key in result:
            summary[key] = json_safe(result[key])
    for key in ("time", "rotation_rate", "frequency_shift", "beat_frequency",
                "phase_output", "accumulated_phase"):
        value = result.get(key)
        if isinstance(value, (list, tuple, np.ndarray)):
            array = np.asarray(value, dtype=float)
            finite = array[np.isfinite(array)]
            summary[key] = {
                "count": int(array.size),
                "min": float(np.min(finite)) if finite.size else None,
                "max": float(np.max(finite)) if finite.size else None,
                "mean": float(np.mean(finite)) if finite.size else None,
            }
    budget = result.get("error_budget")
    if isinstance(budget, dict):
        monte_carlo = budget.get("monte_carlo")
        if isinstance(monte_carlo, dict) and "statistics" in monte_carlo:
            summary["batch_monte_carlo_statistics"] = json_safe(monte_carlo["statistics"])
        if "rss_error" in budget:
            summary["rss_error"] = json_safe(budget["rss_error"])
    return summary


class ExperimentHistoryStore:
    """SQLite-backed experiment index; raw result arrays remain outside SQLite."""

    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS experiments (
                    run_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    finished_at TEXT,
                    mode TEXT NOT NULL,
                    seed INTEGER,
                    status TEXT NOT NULL,
                    config_json TEXT NOT NULL,
                    summary_json TEXT NOT NULL DEFAULT '{}',
                    artifact_path TEXT,
                    error TEXT
                )
            """)
            columns = {row["name"] for row in connection.execute("PRAGMA table_info(experiments)")}
            if "artifact_path" not in columns:
                connection.execute("ALTER TABLE experiments ADD COLUMN artifact_path TEXT")
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_experiments_created_at "
                "ON experiments(created_at DESC)"
            )

    def _connect(self):
        connection = sqlite3.connect(str(self.database_path), timeout=10.0)
        connection.row_factory = sqlite3.Row
        return connection

    def create_run(self, mode: str, seed: Optional[int], config: Dict[str, Any]) -> str:
        run_id = uuid.uuid4().hex
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO experiments
                   (run_id, created_at, started_at, mode, seed, status, config_json, summary_json)
                   VALUES (?, ?, ?, ?, ?, 'running', ?, '{}')""",
                (run_id, now, now, mode, seed, json.dumps(json_safe(config), ensure_ascii=False)),
            )
        return run_id

    def finish_run(self, run_id: str, status: str,
                   summary: Optional[Dict[str, Any]] = None,
                   error: Optional[str] = None,
                   artifact_path: Optional[str] = None) -> None:
        if status not in {"completed", "cancelled", "failed"}:
            raise ValueError("终态必须为 completed/cancelled/failed")
        with self._connect() as connection:
            cursor = connection.execute(
                """UPDATE experiments
                   SET finished_at=?, status=?, summary_json=?, artifact_path=?, error=?
                   WHERE run_id=?""",
                (datetime.now(timezone.utc).isoformat(), status,
                 json.dumps(json_safe(summary or {}), ensure_ascii=False),
                 artifact_path, error, run_id),
            )
            if cursor.rowcount != 1:
                raise KeyError(f"实验记录不存在: {run_id}")

    def list_runs(
        self, limit: int = 50, status: Optional[str] = None,
        mode: Optional[str] = None, search: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        if not 1 <= limit <= 500:
            raise ValueError("limit 必须在 1 到 500 之间")
        query = "SELECT * FROM experiments"
        clauses: list[str] = []
        args: list[Any] = []
        if status is not None:
            clauses.append("status=?")
            args.append(status)
        if mode is not None:
            clauses.append("mode=?")
            args.append(mode)
        if search:
            clauses.append("(run_id LIKE ? OR config_json LIKE ? OR error LIKE ?)")
            term = f"%{search}%"
            args.extend((term, term, term))
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY created_at DESC LIMIT ?"
        args.append(limit)
        with self._connect() as connection:
            rows = connection.execute(query, args).fetchall()
        return [self._decode(row) for row in rows]

    def delete_run(self, run_id: str, delete_artifact: bool = True) -> bool:
        """Delete one history row and only its artifact inside the managed directory."""
        record = self.get_run(run_id)
        if record is None:
            return False
        artifact = record.get("artifact_path")
        if delete_artifact and artifact:
            artifact_path = Path(artifact).resolve()
            managed_root = (self.database_path.parent / "experiments").resolve()
            try:
                artifact_path.relative_to(managed_root)
            except ValueError:
                raise ValueError("拒绝删除实验目录之外的文件")
            if artifact_path.is_file() and artifact_path.name == "manifest.json" and artifact_path.parent.name.endswith(".chunks"):
                import shutil
                shutil.rmtree(artifact_path.parent)
            elif artifact_path.is_file():
                artifact_path.unlink()
            elif artifact_path.is_dir():
                import shutil
                shutil.rmtree(artifact_path)
        with self._connect() as connection:
            connection.execute("DELETE FROM experiments WHERE run_id=?", (run_id,))
        return True

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM experiments WHERE run_id=?", (run_id,)
            ).fetchone()
        return self._decode(row) if row else None

    @staticmethod
    def _decode(row: sqlite3.Row) -> Dict[str, Any]:
        item = dict(row)
        item["config"] = json.loads(item.pop("config_json"))
        item["summary"] = json.loads(item.pop("summary_json"))
        return item


def compare_run_summaries(first: Dict[str, Any], second: Dict[str, Any]) -> Dict[str, Any]:
    """Compare only metrics present in both persisted summaries."""
    first_summary = first.get("summary", {})
    second_summary = second.get("summary", {})
    metrics = ("rotation_rate", "frequency_shift", "beat_frequency", "phase_output")
    comparison: Dict[str, Any] = {
        "run_ids": [first.get("run_id"), second.get("run_id")],
        "status": [first.get("status"), second.get("status")],
        "mode": [first.get("mode"), second.get("mode")],
        "metrics": {},
    }
    for metric in metrics:
        left = first_summary.get(metric)
        right = second_summary.get(metric)
        if not isinstance(left, dict) or not isinstance(right, dict):
            continue
        entry = {}
        for statistic in ("count", "min", "max", "mean"):
            a, b = left.get(statistic), right.get(statistic)
            if isinstance(a, (int, float)) and isinstance(b, (int, float)):
                entry[statistic] = {"first": a, "second": b, "delta": b - a}
        if entry:
            comparison["metrics"][metric] = entry
    return comparison


def export_run_csv(record: Dict[str, Any], output_dir: str | Path) -> Optional[str]:
    """Export one completed run's persisted numeric channels as a tidy CSV."""
    artifact_path = record.get("artifact_path")
    if not artifact_path:
        raise ValueError("该实验没有可导出的原始结果工件")
    arrays = load_result_artifact(artifact_path)
    one_dimensional = {
        key: value for key, value in arrays.items()
        if value.ndim == 1 and value.dtype.kind in "biuf"
    }
    if not one_dimensional:
        raise ValueError("NPZ 中没有可导出的一维数值通道")
    lengths = {value.size for value in one_dimensional.values()}
    if len(lengths) != 1:
        raise ValueError("各数据通道长度不一致，不能导出为统一 CSV")
    import csv

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{record['run_id']}.csv"
    temporary = target.with_suffix(".csv.tmp")
    keys = list(one_dimensional)
    with temporary.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(keys)
        for row in zip(*(one_dimensional[key] for key in keys)):
            writer.writerow([json_safe(value) for value in row])
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, target)
    return str(target.resolve())
