from __future__ import annotations

import json
import math
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np


def _json_safe(value: Any) -> Any:
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def summarize_result(result: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Create a compact, JSON-safe summary without persisting full arrays."""
    if not isinstance(result, dict):
        return {}
    summary: Dict[str, Any] = {}
    for key in ("processed_samples", "fault_type", "execution_contract",
                "controller_samples", "frequency_lock_samples", "dither_samples",
                "error_statistics", "monte_carlo_error_statistics"):
        if key in result:
            summary[key] = _json_safe(result[key])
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
    error_budget = result.get("error_budget")
    if isinstance(error_budget, dict):
        mc = error_budget.get("monte_carlo")
        if isinstance(mc, dict):
            stats = mc.get("statistics")
            if stats is not None:
                summary["batch_monte_carlo_statistics"] = _json_safe(stats)
        if "rss_error" in error_budget:
            summary["rss_error"] = _json_safe(error_budget["rss_error"])
    return summary


class ExperimentHistoryStore:
    """SQLite-backed append/update experiment index; large arrays stay external."""

    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
        connection = sqlite3.connect(str(self.database_path), timeout=10.0)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self):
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
                    error TEXT
                )
            """)
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_experiments_created_at "
                "ON experiments(created_at DESC)"
            )

    def create_run(self, mode: str, seed: Optional[int], config: Dict[str, Any]) -> str:
        run_id = uuid.uuid4().hex
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO experiments
                   (run_id, created_at, started_at, mode, seed, status, config_json, summary_json)
                   VALUES (?, ?, ?, ?, ?, 'running', ?, '{}')""",
                (run_id, now, now, mode, seed, json.dumps(_json_safe(config), ensure_ascii=False)),
            )
        return run_id

    def finish_run(
        self,
        run_id: str,
        status: str,
        summary: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
    ) -> None:
        if status not in {"completed", "cancelled", "failed"}:
            raise ValueError("终态必须为 completed/cancelled/failed")
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as connection:
            cursor = connection.execute(
                """UPDATE experiments
                   SET finished_at=?, status=?, summary_json=?, error=?
                   WHERE run_id=?""",
                (
                    now,
                    status,
                    json.dumps(_json_safe(summary or {}), ensure_ascii=False),
                    error,
                    run_id,
                ),
            )
            if cursor.rowcount != 1:
                raise KeyError(f"实验记录不存在: {run_id}")

    def list_runs(self, limit: int = 50, status: Optional[str] = None) -> List[Dict[str, Any]]:
        if limit < 1 or limit > 500:
            raise ValueError("limit 必须在 1 到 500 之间")
        query = "SELECT * FROM experiments"
        parameters: list[Any] = []
        if status is not None:
            query += " WHERE status=?"
            parameters.append(status)
        query += " ORDER BY created_at DESC LIMIT ?"
        parameters.append(limit)
        with self._connect() as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [self._decode_row(row) for row in rows]

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM experiments WHERE run_id=?", (run_id,)
            ).fetchone()
        return self._decode_row(row) if row else None

    @staticmethod
    def _decode_row(row: sqlite3.Row) -> Dict[str, Any]:
        item = dict(row)
        item["config"] = json.loads(item.pop("config_json"))
        item["summary"] = json.loads(item.pop("summary_json"))
        return item
