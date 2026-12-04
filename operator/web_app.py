"""Local HTTP adapter for the ring laser gyro workbench."""

from collections import OrderedDict
import csv
from dataclasses import asdict
from io import StringIO
import json
from pathlib import Path
from threading import Lock
from typing import Literal
from uuid import uuid4

from fastapi import Body, FastAPI, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
import numpy as np
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from simulator.simulation_controller import SimulationController
from src.system_level.control_loops import DitherControl, FrequencyLockLoop, LoopParameters
from src.system_level.scale_validation import PROFILES, SAMPLE_RATES, run_calibration


MAX_RUN_SAMPLES = 1_000_000
MAX_LOOP_SAMPLES = 50_000
PAGE_SIZE = 5_000
RUN_CACHE_SIZE = 2
RAW_SIGNALS = ("time", "rotation_rate", "estimated_rotation_rate", "beat_frequency",
               "frequency_shift", "phase_output", "accumulated_phase")


class RunSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    duration: float = Field(default=1.0, gt=0)
    sample_rate: float = Field(default=1_000_000, gt=0)
    temperature: float = 25.0
    rotation_profile: Literal["sine", "step", "ramp", "random"] = "sine"
    rotation_amplitude: float = Field(default=5.0, ge=0, le=10_000)
    noise_enabled: bool = True
    noise_level: float = Field(default=0.5, ge=0, le=1)
    random_seed: int | None = Field(default=None, ge=0, le=2**32 - 1)
    disturbances_enabled: bool = True
    fault_type: Literal[
        "none", "optical_imperfection", "detector_noise", "amplifier_offset", "thermal_drift",
        "mechanical_vibration", "cavity_leak", "mirror_loss", "electrode_short", "control_loop_failure",
    ] = "none"
    fault_severity: float = Field(default=0.5, ge=0, le=1)
    fault_injection_time: float = Field(default=0, ge=0)


class ModelSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class ScaleSettings(ModelSettings):
    profile: Literal["zero", "positive", "negative", "step", "sine"] = "step"
    amplitude: float = Field(default=0.14, gt=0, le=10_000)
    rate: Literal[5000, 10000, 20000] = 5000
    comparison_rate: Literal[5000, 10000, 20000] = 20000


class FrequencyLockSettings(ModelSettings):
    freq_perturbation: float = Field(default=1000, ge=-10_000_000, le=10_000_000)
    duration: float = Field(default=0.1, gt=0)
    sample_rate: float = Field(default=5000, gt=0)
    target_frequency_hz: float = Field(default=100_000, ge=0)
    lock_threshold_hz: float = Field(default=1, gt=0)
    lock_hold_s: float = Field(default=0.01, ge=0)


class DitherSettings(ModelSettings):
    waveform: Literal["sine", "sinusoidal", "square", "triangle"] = "sine"
    frequency_hz: float = Field(default=500, gt=0)
    amplitude: float = Field(default=0.5, ge=0, le=10_000)
    sample_rate: int = Field(default=20000, gt=0)
    cutoff_hz: float = Field(default=100, gt=0)
    duration: float = Field(default=0.1, gt=0)
    rotation_amplitude: float = Field(default=0.1, ge=0, le=10_000)
    rotation_frequency_hz: float = Field(default=10, gt=0)
    lock_in_threshold: float = Field(default=0.12, ge=0, le=10_000)
    noise_std: float = Field(default=0.02, ge=0, le=10_000)
    random_seed: int = Field(default=42, ge=0, le=2**32 - 1)


def _sample_count(duration, rate, *, minimum, maximum, include_end=False):
    requested = duration * rate
    if not np.isfinite(requested) or requested > maximum + 1:
        raise HTTPException(422, detail=f"采样点数最多为 {maximum:,}。请缩短时长或降低采样率。")
    size = int(np.nextafter(requested, np.inf)) + 1 if include_end else int(requested)
    if not minimum <= size <= maximum:
        raise HTTPException(422, detail=f"采样点数须为 {minimum} 至 {maximum:,}。")
    return size


def _model_result(values):
    return {key: value.tolist() if isinstance(value, np.ndarray) else value for key, value in values.items()}


def _validation_detail(error, prefix=()):
    return [{"loc": [*prefix, *issue["loc"]], "msg": issue["msg"], "type": issue["type"]}
            for issue in error.errors()]


def _raw_samples(signals, indices):
    return {key: values[indices].tolist() for key, values in signals.items()}


def _export_records(signals, target_format):
    size = len(signals["time"])
    names = ("sample_index", *signals)
    buffer = StringIO()
    writer = csv.writer(buffer)
    if target_format == "csv":
        writer.writerow(names)
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate()
    for start in range(0, size, 1024):
        stop = min(start + 1024, size)
        rows = zip(range(start, stop), *(values[start:stop].tolist() for values in signals.values()))
        if target_format == "csv":
            writer.writerows(rows)
        else:
            for row in rows:
                buffer.write(json.dumps(dict(zip(names, row)), separators=(",", ":"), allow_nan=False) + "\n")
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate()


def _export_json(run_id, metadata, metrics, signals):
    count = len(signals["time"])
    header = {"run_id": run_id, "metadata": {**metadata, "preview_count": count}, "metrics": metrics}
    yield json.dumps(header, ensure_ascii=False, allow_nan=False)[:-1] + ',"indices":['
    for start in range(0, count, 1024):
        if start:
            yield ","
        yield ",".join(map(str, range(start, min(start + 1024, count))))
    yield '],"signals":{'
    for index, (name, values) in enumerate(signals.items()):
        yield ("," if index else "") + json.dumps(name) + ":["
        for start in range(0, count, 1024):
            if start:
                yield ","
            yield json.dumps(values[start:start + 1024].tolist(), separators=(",", ":"), allow_nan=False)[1:-1]
        yield "]"
    yield "}}"


def create_app(configuration, web_root=None):
    defaults = RunSettings.model_validate({key: value for key, value in configuration["simulation"].items()
                                           if key in RunSettings.model_fields})
    base_config = {**configuration, "simulation": defaults.model_dump()}
    public_config = {
        **base_config,
        "defaults": {
            "scale": ScaleSettings().model_dump(),
            "frequency_lock": FrequencyLockSettings().model_dump(),
            "dither": DitherSettings().model_dump(),
        },
        "options": {
            "rotation_profiles": {"sine": "正弦", "step": "阶跃", "ramp": "斜坡", "random": "随机"},
            "scale_profiles": PROFILES,
            "scale_sample_rates": SAMPLE_RATES,
            "frequency_lock_sample_rates": (100, 5000, 20000),
            "dither_sample_rates": (5000, 20000, 100000),
            "dither_waveforms": {"sine": "正弦", "square": "方波", "triangle": "三角波"},
            "max_run_samples": MAX_RUN_SAMPLES,
            "max_page_samples": PAGE_SIZE,
        },
    }
    root = Path(web_root) if web_root else Path(__file__).with_name("web")
    app = FastAPI(title="激光陀螺仿真工作台", redoc_url=None)
    cache = OrderedDict()
    cache_lock = Lock()
    simulation_lock = Lock()

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request, exc):
        return JSONResponse(status_code=422, content={"detail": _validation_detail(exc)})

    def lookup(run_id):
        with cache_lock:
            record = cache.get(run_id)
        if record is None:
            raise HTTPException(404, detail="该运行记录已过期或不存在。")
        return record

    @app.get("/api/config")
    def get_config():
        return public_config

    @app.post("/api/runs")
    def create_run(overrides: dict = Body(default_factory=dict)):
        try:
            settings = RunSettings.model_validate({**base_config["simulation"], **overrides})
        except ValidationError as exc:
            raise HTTPException(422, detail=_validation_detail(exc, ("body",))) from exc
        configured = settings.model_dump()
        minimum = 16 if settings.rotation_profile == "random" else 2
        count = _sample_count(settings.duration, settings.sample_rate,
                              minimum=minimum, maximum=MAX_RUN_SAMPLES)
        if settings.fault_type != "none" and settings.fault_injection_time > settings.duration:
            raise HTTPException(422, detail="故障注入时间须在仿真时长内。")
        controller = SimulationController({**base_config, "simulation": configured})
        try:
            with simulation_lock:
                if not controller.init_simulation():
                    raise HTTPException(500, detail="仿真器初始化失败。")
                result = controller.simulator.simulate()
                controller.simulation_results = result
                metrics = controller.calculate_performance_metrics()
        except ValueError as exc:
            raise HTTPException(422, detail=str(exc)) from exc
        signals = {key: result[key] for key in RAW_SIGNALS}
        indices = np.linspace(0, count - 1, min(count, PAGE_SIZE), dtype=int)
        run_id = uuid4().hex
        metadata = {
            "sample_count": count,
            "preview_count": len(indices),
            "sample_rate_hz": settings.sample_rate,
            "duration_s": settings.duration,
            "configuration": configured,
            "beat_bias_frequency": result["beat_bias_frequency"],
            "scale_factor_hz_per_rad_s": result["scale_factor_hz_per_rad_s"],
        }
        with cache_lock:
            cache[run_id] = (metadata, metrics, signals)
            if len(cache) > RUN_CACHE_SIZE:
                cache.popitem(last=False)
        return {
            "run_id": run_id,
            "metadata": metadata,
            "metrics": metrics,
            "indices": indices.tolist(),
            "signals": _raw_samples(signals, indices),
        }

    @app.get("/api/runs/{run_id}/samples")
    def run_samples(run_id: str, start: int = Query(default=0, ge=0),
                    count: int = Query(default=PAGE_SIZE, ge=1, le=PAGE_SIZE)):
        _, _, signals = lookup(run_id)
        size = len(signals["time"])
        if start >= size:
            raise HTTPException(422, detail="起始帧超出了运行记录。")
        indices = np.arange(start, min(start + count, size))
        return {"run_id": run_id, "sample_count": size, "indices": indices.tolist(),
                "signals": _raw_samples(signals, indices)}

    @app.get("/api/runs/{run_id}/export")
    def export_run(run_id: str, format: Literal["csv", "jsonl", "json"] = "csv"):
        metadata, metrics, signals = lookup(run_id)
        media_types = {"csv": "text/csv", "jsonl": "application/x-ndjson", "json": "application/json"}
        chunks = (_export_json(run_id, metadata, metrics, signals) if format == "json"
                  else _export_records(signals, format))
        return StreamingResponse(
            chunks, media_type=media_types[format],
            headers={"Content-Disposition": f'attachment; filename="gyro-{run_id}.{format}"'},
        )

    @app.post("/api/scale")
    def calibrate(settings: ScaleSettings = Body(default_factory=ScaleSettings)):
        try:
            result = run_calibration(**settings.model_dump())
        except ValueError as exc:
            raise HTTPException(422, detail=str(exc)) from exc
        return {**settings.model_dump(), **_model_result(asdict(result))}

    @app.post("/api/loops/frequency-lock")
    def frequency_lock(settings: FrequencyLockSettings = Body(default_factory=FrequencyLockSettings)):
        _sample_count(settings.duration, settings.sample_rate, minimum=2,
                      maximum=MAX_LOOP_SAMPLES, include_end=True)
        parameters = LoopParameters("frequency_lock", "frequency_lock", 10, 60, 10, 1e6, 1e3, 0.1)
        try:
            result = FrequencyLockLoop(parameters).simulate_lock_transient(**settings.model_dump())
        except ValueError as exc:
            raise HTTPException(422, detail=str(exc)) from exc
        tail = result["time"] >= result["time"][-1] - settings.lock_hold_s
        return {
            **_model_result(result),
            "sample_count": len(result["time"]),
            "steady_error_hz": float(result["freq_error"][tail].mean()) if result["settled"] else None,
        }

    @app.post("/api/loops/dither")
    def dither(settings: DitherSettings = Body(default_factory=DitherSettings)):
        count = _sample_count(settings.duration, settings.sample_rate, minimum=16, maximum=MAX_LOOP_SAMPLES)
        if settings.rotation_frequency_hz >= settings.sample_rate / 2:
            raise HTTPException(422, detail="输入角速度的变化频率必须低于奈奎斯特频率。")
        time = np.arange(count) / settings.sample_rate
        rotation = settings.rotation_amplitude * np.sin(2 * np.pi * settings.rotation_frequency_hz * time)
        noise = np.random.default_rng(settings.random_seed).normal(0, settings.noise_std, count)
        parameters = LoopParameters("dither", "dither", settings.cutoff_hz, 45, 12, 0.1, 0.01)
        control = DitherControl(parameters, settings.frequency_hz, modulation_type=settings.waveform)
        try:
            result = control.simulate_lock_in_demo(rotation, time, amplitude=settings.amplitude,
                                                   lock_in_threshold=settings.lock_in_threshold, noise=noise)
        except ValueError as exc:
            raise HTTPException(422, detail=str(exc)) from exc
        interior = (time >= .02) & (time < settings.duration - .02)
        if not np.any(interior):
            interior = slice(None)
        metrics = {f"{key}_rms": float(np.sqrt(np.mean((result[key][interior] - rotation[interior]) ** 2)))
                   for key in ("no_dither", "recovered")}
        return {**_model_result(result), "configuration": settings.model_dump(), "metrics": metrics,
                "sample_count": count}

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(root / "index.html")

    app.mount("/assets", StaticFiles(directory=root, check_dir=False), name="workbench-assets")
    return app
