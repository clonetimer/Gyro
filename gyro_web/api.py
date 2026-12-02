"""FastAPI control plane for the Gyro browser workbench.

The API owns orchestration and transport only. The existing simulation
controller, physical model, history store and chunked NPZ format remain the
source of truth.
"""
from __future__ import annotations

import asyncio
import copy
import json
import sys
import types
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal

import numpy as np
from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[1]
OPERATOR_DIR = ROOT / "operator"
if str(OPERATOR_DIR) not in sys.path:
    sys.path.insert(0, str(OPERATOR_DIR))

# The legacy src/__init__.py eagerly imports circuit, device, optimizer and
# dashboard stacks unrelated to the system-level workbench. Expose the source
# tree as a namespace package here so importing the real system simulator does
# not pull optional modules into the web server process.
src_package = sys.modules.setdefault("src", types.ModuleType("src"))
if not hasattr(src_package, "__path__"):
    src_package.__path__ = [str(ROOT / "src")]
system_package = sys.modules.setdefault(
    "src.system_level", types.ModuleType("src.system_level")
)
if not hasattr(system_package, "__path__"):
    system_package.__path__ = [str(ROOT / "src" / "system_level")]

from gyro_config import validate_simulation_config
from run_workbench import load_config
from simulator.simulation_controller import SimulationController
from simulator.experiment_history import compare_run_summaries, json_safe, load_result_window, summarize_result
from .reporting import build_experiment_report, compare_experiments

API_VERSION = "gyro-workbench-api.v1"
WEB_ROOT = Path(__file__).with_name("static")


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["fast", "realtime", "incremental"] = "fast"
    speed: Literal[0.5, 1.0, 2.0, 5.0] = 1.0


class EventHub:
    """Thread-safe bridge from controller callbacks to browser WebSockets."""

    def __init__(self) -> None:
        self.loop: asyncio.AbstractEventLoop | None = None
        self.subscribers: set[asyncio.Queue[dict[str, Any]]] = set()

    def publish(self, event: dict[str, Any]) -> None:
        loop = self.loop
        if loop is None or loop.is_closed():
            return

        def deliver() -> None:
            for queue in tuple(self.subscribers):
                if queue.full():
                    try:
                        queue.get_nowait()
                    except asyncio.QueueEmpty:
                        pass
                try:
                    queue.put_nowait(event)
                except asyncio.QueueFull:
                    pass

        try:
            loop.call_soon_threadsafe(deliver)
        except RuntimeError:
            # The ASGI lifespan may be shutting down while a worker emits its
            # final callback. The persisted run status remains authoritative.
            return


def _preview_chunk(chunk: dict[str, Any], max_points: int = 240) -> dict[str, Any]:
    """Convert a worker chunk to a small JSON-safe preview, never the raw chunk."""
    preview: dict[str, Any] = {}
    for key in ("time", "rotation_rate", "beat_frequency", "frequency_shift"):
        value = chunk.get(key)
        if value is None:
            continue
        array = np.asarray(value, dtype=float).reshape(-1)
        if array.size == 0:
            continue
        stride = max(1, int(np.ceil(array.size / max_points)))
        preview[key] = array[::stride][:max_points].tolist()
    return preview


def create_app(
    *,
    config: dict[str, Any] | None = None,
    config_path: Path | None = None,
    controller: SimulationController | None = None,
) -> FastAPI:
    """Build an isolated API/workbench instance for production and tests."""
    initial_config = validate_simulation_config(
        copy.deepcopy(config) if config is not None else load_config(config_path or ROOT / "operator" / "config" / "default_config.json")
    )
    runtime = controller or SimulationController(initial_config)
    events = EventHub()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        events.loop = asyncio.get_running_loop()
        yield
        events.loop = None

    app = FastAPI(
        title="Gyro Laser Gyroscope Workbench API",
        version=API_VERSION,
        description="Browser workbench API for validated laser-gyro simulation, run control and experiment evidence.",
        lifespan=lifespan,
    )
    app.state.controller = runtime
    app.state.event_hub = events

    last_run_id: str | None = None

    def status_payload() -> dict[str, Any]:
        nonlocal last_run_id
        payload = runtime.get_simulation_status()
        if runtime._history_run_id:
            last_run_id = runtime._history_run_id
        if runtime._launching and not runtime.is_running:
            payload["is_running"] = True
            payload["progress_mode"] = "launching"
            payload["progress_source"] = "worker_startup"
        # Keep the most recent run identifier visible after the worker clears
        # its transient _history_run_id during cleanup.
        payload["run_id"] = runtime._history_run_id or last_run_id
        payload["execution_mode"] = runtime.execution_mode
        payload["message"] = "running" if payload.get("is_running") else "idle"
        return json_safe(payload)

    def on_status(message: str) -> None:
        events.publish({"type": "status", "message": message, "status": status_payload()})

    def on_progress(progress: float) -> None:
        events.publish({"type": "progress", "progress": float(progress), "status": status_payload()})

    def on_data(result: dict[str, Any]) -> None:
        events.publish({"type": "result_ready", "summary": summarize_result(result), "preview": _preview_chunk(result), "status": status_payload()})

    def on_stream(chunk: dict[str, Any]) -> None:
        events.publish({"type": "stream_preview", "preview": _preview_chunk(chunk), "status": status_payload()})

    runtime.set_status_callback(on_status)
    runtime.set_progress_callback(on_progress)
    runtime.set_data_callback(on_data)
    runtime.set_stream_callback(on_stream)

    if WEB_ROOT.is_dir():
        app.mount("/assets", StaticFiles(directory=WEB_ROOT), name="gyro-assets")

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        index_file = WEB_ROOT / "index.html"
        if not index_file.is_file():
            raise HTTPException(status_code=503, detail="Gyro web frontend is not installed")
        return FileResponse(index_file, media_type="text/html", headers={"Cache-Control": "no-store"})

    @app.get("/api/v1/health")
    def health() -> dict[str, Any]:
        return {
            "ok": True,
            "api_version": API_VERSION,
            "frontend_available": (WEB_ROOT / "index.html").is_file(),
            "simulation_running": bool(runtime.is_running or runtime._launching),
        }

    @app.get("/api/v1/config")
    def get_config() -> dict[str, Any]:
        return json_safe(runtime.config)

    @app.put("/api/v1/config")
    def put_config(candidate: dict[str, Any]) -> dict[str, Any]:
        try:
            validated = validate_simulation_config(candidate)
            runtime.update_config(validated)
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {"ok": True, "config": json_safe(runtime.config)}

    @app.get("/api/v1/status")
    def get_status() -> dict[str, Any]:
        return status_payload()

    @app.post("/api/v1/runs", status_code=202)
    def start_run(request: RunRequest) -> dict[str, Any]:
        if runtime.is_running or runtime._launching:
            raise HTTPException(status_code=409, detail="已有仿真正在启动或运行")
        try:
            runtime.set_execution_mode(request.mode, request.speed)
            started = runtime.start_simulation()
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if not started:
            raise HTTPException(status_code=409, detail="仿真启动请求被拒绝")
        return {"accepted": True, "mode": request.mode, "status": status_payload()}

    @app.post("/api/v1/control/pause")
    def pause_run() -> dict[str, Any]:
        if not runtime.pause_simulation():
            raise HTTPException(status_code=409, detail="当前运行状态不支持暂停")
        return {"ok": True, "status": status_payload()}

    @app.post("/api/v1/control/resume")
    def resume_run() -> dict[str, Any]:
        if not runtime.resume_simulation():
            raise HTTPException(status_code=409, detail="当前运行状态不支持恢复")
        return {"ok": True, "status": status_payload()}

    @app.post("/api/v1/control/stop")
    def stop_run() -> dict[str, Any]:
        if not runtime.stop_simulation():
            raise HTTPException(status_code=409, detail="当前模式不支持停止")
        return {"ok": True, "status": status_payload()}

    @app.get("/api/v1/runs")
    def list_runs(
        limit: int = Query(50, ge=1, le=500),
        status: str | None = None,
        mode: str | None = None,
        search: str | None = None,
    ) -> dict[str, Any]:
        try:
            records = runtime.history_store.list_runs(
                limit=limit, status=status, mode=mode, search=search
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {"items": json_safe(records), "count": len(records)}

    @app.get("/api/v1/runs/compare")
    def compare_runs(
        first_run_id: str = Query(..., min_length=1),
        second_run_id: str = Query(..., min_length=1),
    ) -> dict[str, Any]:
        if first_run_id == second_run_id:
            raise HTTPException(status_code=422, detail="请选择两条不同的实验记录")
        first = runtime.history_store.get_run(first_run_id)
        second = runtime.history_store.get_run(second_run_id)
        if first is None or second is None:
            raise HTTPException(status_code=404, detail="其中一条实验记录不存在")
        if first.get("status") != "completed" or second.get("status") != "completed":
            raise HTTPException(status_code=409, detail="只有已完成实验可以进行对比")
        return json_safe(compare_experiments(first, second, compare_run_summaries))

    @app.get("/api/v1/runs/{run_id}")
    def get_run(run_id: str) -> dict[str, Any]:
        record = runtime.history_store.get_run(run_id)
        if record is None:
            raise HTTPException(status_code=404, detail="实验记录不存在")
        return json_safe(record)

    @app.get("/api/v1/runs/{run_id}/report")
    def download_run_report(run_id: str) -> PlainTextResponse:
        record = runtime.history_store.get_run(run_id)
        if record is None:
            raise HTTPException(status_code=404, detail="实验记录不存在")
        report_text = build_experiment_report(record)
        return PlainTextResponse(
            report_text,
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="gyro-{run_id}.txt"'},
        )

    @app.get("/api/v1/runs/{run_id}/window")
    def get_run_window(
        run_id: str,
        start: int = Query(0, ge=0),
        stop: int | None = Query(None, ge=0),
        max_points: int = Query(20000, ge=1, le=100000),
        downsample_mode: Literal["minmax", "stride"] = "minmax",
    ) -> dict[str, Any]:
        record = runtime.history_store.get_run(run_id)
        if record is None:
            raise HTTPException(status_code=404, detail="实验记录不存在")
        if record.get("status") != "completed":
            raise HTTPException(status_code=409, detail="只有已完成实验可以回放")
        artifact = record.get("artifact_path")
        if not artifact:
            raise HTTPException(status_code=404, detail="实验没有可回放的数据工件")
        try:
            window = load_result_window(
                artifact, start=start, stop=stop,
                max_points=max_points, downsample_mode=downsample_mode,
            )
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {
            "run_id": run_id,
            "start": start,
            "stop": stop,
            "max_points": max_points,
            "downsample_mode": downsample_mode,
            "data": json_safe(window),
        }

    @app.get("/api/v1/runs/{run_id}/analysis")
    def analyze_run(
        run_id: str,
        kind: Literal["time", "frequency", "allan", "noise"] = "time",
        start: int = Query(0, ge=0),
        stop: int | None = Query(None, ge=0),
    ) -> dict[str, Any]:
        """Analyze original samples from an experiment window, not chart-decimated data."""
        record = runtime.history_store.get_run(run_id)
        if record is None:
            raise HTTPException(status_code=404, detail="实验记录不存在")
        if record.get("status") != "completed":
            raise HTTPException(status_code=409, detail="只有已完成实验可以分析")
        artifact = record.get("artifact_path")
        if not artifact:
            raise HTTPException(status_code=404, detail="实验没有可分析的数据工件")
        total = int((record.get("summary") or {}).get("time", {}).get("count", 0))
        end = total if stop is None else min(int(stop), total)
        if end - start < (4 if kind == "allan" else 2):
            raise HTTPException(status_code=422, detail="分析窗口样本数不足")
        if end - start > 2_000_000:
            raise HTTPException(status_code=413, detail="单次分析窗口最多支持 2,000,000 个原始样本")
        try:
            window = load_result_window(
                artifact, start=start, stop=end,
                max_points=max(1, end - start), downsample_mode="stride",
            )
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if "time" not in window or "rotation_rate" not in window:
            raise HTTPException(status_code=422, detail="实验工件缺少 time/rotation_rate 通道")
        time_axis = np.asarray(window["time"], dtype=float)
        rate = np.asarray(window["rotation_rate"], dtype=float)
        if rate.ndim != 1 or rate.size < 2 or not np.all(np.isfinite(rate)):
            raise HTTPException(status_code=422, detail="旋转速率数据无效")
        if time_axis.size != rate.size or not np.all(np.isfinite(time_axis)):
            raise HTTPException(status_code=422, detail="时间轴与旋转速率长度不一致")
        deltas = np.diff(time_axis)
        if np.any(deltas <= 0):
            raise HTTPException(status_code=422, detail="时间轴必须严格递增")
        sample_period = float(np.median(deltas))
        if not np.allclose(deltas, sample_period, rtol=1e-5, atol=max(1e-12, sample_period * 1e-8)):
            raise HTTPException(status_code=422, detail="当前分析要求近似均匀采样时间轴")

        mean = float(np.mean(rate))
        centered = rate - mean
        std = float(np.std(rate))
        common = {
            "run_id": run_id,
            "kind": kind,
            "sample_count": int(rate.size),
            "start_sample": start,
            "stop_sample": end,
            "time_start_s": float(time_axis[0]),
            "time_stop_s": float(time_axis[-1]),
            "sample_rate_hz": float(1.0 / sample_period),
        }
        preview_limit = 1600

        if kind == "time":
            stride = max(1, int(np.ceil(rate.size / preview_limit)))
            return json_safe({
                **common,
                "statistics": {
                    "mean_rad_s": mean,
                    "std_rad_s": std,
                    "min_rad_s": float(np.min(rate)),
                    "max_rad_s": float(np.max(rate)),
                    "rms_rad_s": float(np.sqrt(np.mean(rate * rate))),
                    "peak_to_peak_rad_s": float(np.ptp(rate)),
                },
                "time_s": time_axis[::stride][:preview_limit],
                "rotation_rate_rad_s": rate[::stride][:preview_limit],
            })

        if kind == "frequency":
            spectrum = np.fft.rfft(centered)
            frequencies = np.fft.rfftfreq(rate.size, d=sample_period)
            psd = (np.abs(spectrum) ** 2) / (rate.size * (1.0 / sample_period))
            if rate.size > 1:
                if rate.size % 2 == 0:
                    psd[1:-1] *= 2.0
                else:
                    psd[1:] *= 2.0
            dominant_index = int(np.argmax(psd[1:]) + 1) if psd.size > 1 else 0
            stride = max(1, int(np.ceil(frequencies.size / preview_limit)))
            return json_safe({
                **common,
                "statistics": {
                    "dominant_frequency_hz": float(frequencies[dominant_index]),
                    "dominant_psd_rad2_s2_per_hz": float(psd[dominant_index]),
                    "frequency_resolution_hz": float(1.0 / (rate.size * sample_period)),
                    "nyquist_hz": float(0.5 / sample_period),
                },
                "frequency_hz": frequencies[::stride][:preview_limit],
                "psd_rad2_s2_per_hz": psd[::stride][:preview_limit],
                "method": "one-sided periodogram from demeaned original rate samples",
            })

        if kind == "allan":
            from src.system_level.allan_analysis import overlapping_allan_deviation

            result = overlapping_allan_deviation(rate, sample_period)
            return json_safe({
                **common,
                "statistics": {
                    "minimum_allan_deviation": float(np.min(result["allan_deviation"])),
                    "tau_at_minimum_s": float(result["tau"][np.argmin(result["allan_deviation"])]),
                    "cluster_count": int(result["tau"].size),
                },
                "tau_s": result["tau"],
                "allan_deviation_rad_s": result["allan_deviation"],
                "terms": result["terms"],
                "estimator": "overlapping adjacent cluster averages",
                "interpretation_limit": (
                    "这是输入旋转速率序列的重叠 Allan deviation；只有在输入为已标定、"
                    "平稳的陀螺速率记录并完成适当去趋势时，才可解释为陀螺偏置稳定性指标。"
                ),
            })

        residual = centered
        residual_std = float(np.std(residual))
        if residual_std > 0:
            standardized = residual / residual_std
            skewness = float(np.mean(standardized ** 3))
            excess_kurtosis = float(np.mean(standardized ** 4) - 3.0)
        else:
            skewness = 0.0
            excess_kurtosis = 0.0
        counts, edges = np.histogram(residual, bins=40)
        centers = (edges[:-1] + edges[1:]) / 2.0
        return json_safe({
            **common,
            "statistics": {
                "centered_mean_rad_s": float(np.mean(residual)),
                "std_rad_s": residual_std,
                "skewness": skewness,
                "excess_kurtosis": excess_kurtosis,
                "min_rad_s": float(np.min(residual)),
                "max_rad_s": float(np.max(residual)),
            },
            "histogram_center_rad_s": centers,
            "histogram_count": counts,
            "interpretation_limit": "该分布是所选旋转速率窗口去均值后的残差分布，不等同于独立噪声源的分离结果。",
        })

    @app.delete("/api/v1/runs/{run_id}")
    def delete_run(run_id: str) -> dict[str, Any]:
        if runtime.is_running and runtime._history_run_id == run_id:
            raise HTTPException(status_code=409, detail="不能删除正在运行的实验")
        try:
            deleted = runtime.history_store.delete_run(run_id)
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        if not deleted:
            raise HTTPException(status_code=404, detail="实验记录不存在")
        return {"ok": True, "run_id": run_id}

    @app.websocket("/api/v1/events")
    async def websocket_events(websocket: WebSocket) -> None:
        await websocket.accept()
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=32)
        events.subscribers.add(queue)
        try:
            await websocket.send_json({"type": "snapshot", "status": status_payload()})
            while True:
                event = await queue.get()
                await websocket.send_json(event)
        except WebSocketDisconnect:
            pass
        finally:
            events.subscribers.discard(queue)

    return app

