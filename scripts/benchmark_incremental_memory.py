#!/usr/bin/env python3
"""Measure RSS, compute, chunk-write and window-replay costs for Gyro.

Run each chunk size in a fresh process so the process-wide RSS high-water mark
is comparable. Example PowerShell:
  python scripts/benchmark_incremental_memory.py --samples 2000000 --chunk-size 10000
  python scripts/benchmark_incremental_memory.py --samples 2000000 --chunk-size 50000
  python scripts/benchmark_incremental_memory.py --samples 2000000 --chunk-size 100000

This is an opt-in engineering benchmark, not a CI timing assertion.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import sys
import threading
import time
import types
from pathlib import Path

import numpy as np
import psutil

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Load only the system-level namespace. The top-level src/__init__.py eagerly
# imports unrelated circuit/device/visualization stacks that are not part of
# this benchmark and would add unrelated optional dependencies.
src_package = types.ModuleType("src")
src_package.__path__ = [str(ROOT / "src")]
sys.modules.setdefault("src", src_package)
system_package = types.ModuleType("src.system_level")
system_package.__path__ = [str(ROOT / "src" / "system_level")]
sys.modules.setdefault("src.system_level", system_package)

from src.system_level.streaming_session import StreamingGyroSession
from src.system_level.system_simulator import LaserGyroSystemSimulator, SimulationParameters

# Load this helper by file path: the repository's operator/ directory shares
# a name with Python's stdlib operator module and may already be cached.
_HISTORY_PATH = ROOT / "operator" / "simulator" / "experiment_history.py"
_SPEC = importlib.util.spec_from_file_location("gyro_benchmark_history", _HISTORY_PATH)
_HISTORY = importlib.util.module_from_spec(_SPEC)
assert _SPEC is not None and _SPEC.loader is not None
sys.modules[_SPEC.name] = _HISTORY
_SPEC.loader.exec_module(_HISTORY)
ChunkedResultWriter = _HISTORY.ChunkedResultWriter
load_result_window = _HISTORY.load_result_window


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=1_000_000)
    parser.add_argument("--chunk-size", type=int, default=50_000)
    parser.add_argument("--sample-rate", type=float, default=100_000.0)
    parser.add_argument("--seed", type=int, default=20261202)
    parser.add_argument("--output-dir", type=Path, default=Path("benchmark-results"))
    parser.add_argument("--profile", choices=("step", "sine", "ramp"), default="sine")
    parser.add_argument("--fault", default="none")
    parser.add_argument("--replay-points", type=int, default=20_000)
    parser.add_argument("--replay-window-samples", type=int, default=100_000)
    parser.add_argument("--report-json", type=Path, default=None)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.samples < 2 or args.chunk_size < 1 or args.sample_rate <= 0 or args.replay_points < 2 or args.replay_window_samples < 2:
        raise SystemExit("samples/replay-points 必须 >=2，chunk-size/sample-rate 必须为正数")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    run_id = f"gyro-bench-{args.samples}-{args.chunk_size}-{args.seed}-{time.time_ns()}"
    process = psutil.Process(os.getpid())
    baseline_rss = process.memory_info().rss
    peak_rss = [baseline_rss]
    sampling = [True]

    def sample_rss() -> None:
        while sampling[0]:
            try:
                peak_rss[0] = max(peak_rss[0], process.memory_info().rss)
            except psutil.Error:
                pass
            time.sleep(0.01)

    sampler = threading.Thread(target=sample_rss, name="rss-sampler", daemon=True)
    sampler.start()
    started = time.perf_counter()
    writer = None
    try:
        duration = args.samples / args.sample_rate
        params = SimulationParameters(
            duration=duration,
            sample_rate=args.sample_rate,
            rotation_profile=args.profile,
            rotation_amplitude=1.0,
            noise_enabled=True,
            noise_level=0.5,
        )
        simulator = LaserGyroSystemSimulator(params)
        session = StreamingGyroSession(
            simulator=simulator,
            rotation_profile=None,
            sample_count=args.samples,
            chunk_size=args.chunk_size,
            seed=args.seed,
            fault_config={"fault_type": args.fault, "fault_severity": 0.5,
                          "fault_injection_time": duration * 0.25},
        )
        writer = ChunkedResultWriter(args.output_dir, run_id)
        emitted = 0
        compute_elapsed = 0.0
        write_elapsed = 0.0
        loop_started = time.perf_counter()
        for chunk in session.iter_chunks():
            chunk_ready = time.perf_counter()
            compute_elapsed += chunk_ready - loop_started
            write_started = time.perf_counter()
            writer.append(chunk)
            write_elapsed += time.perf_counter() - write_started
            emitted += len(chunk["time"])
            loop_started = time.perf_counter()

        summary = session.finalize()
        finalize_started = time.perf_counter()
        artifact_path = writer.finalize()
        finalize_write_elapsed = time.perf_counter() - finalize_started
        writer = None

        # Capture post-compute/write memory before replay. Replay only a bounded
        # sample window; loading the entire record would intentionally allocate
        # O(total_samples) arrays and contaminate the streaming memory result.
        rss_after_write = process.memory_info().rss
        replay_window_start = max(0, (emitted - args.replay_window_samples) // 2)
        replay_window_stop = min(emitted, replay_window_start + args.replay_window_samples)
        replay_started = time.perf_counter()
        replay = load_result_window(
            artifact_path, start=replay_window_start, stop=replay_window_stop,
            max_points=min(args.replay_points, replay_window_stop - replay_window_start),
            downsample_mode="minmax",
        )
        replay_elapsed = time.perf_counter() - replay_started
        rss_after_replay = process.memory_info().rss
        elapsed = time.perf_counter() - started
        final_memory_info = process.memory_info()
        peak_rss[0] = max(peak_rss[0], final_memory_info.rss)
        # Windows exposes a process-lifetime peak working set through psutil;
        # use it in addition to periodic sampling so short allocation spikes
        # are not missed by the 10 ms sampler.
        native_peak_rss = getattr(final_memory_info, "peak_rss", None)
        if native_peak_rss is None:
            native_peak_rss = getattr(final_memory_info, "peak_wset", None)
        effective_peak_rss = max(
            peak_rss[0],
            int(native_peak_rss) if native_peak_rss is not None else 0,
        )
        artifact_bytes = sum(
            item.stat().st_size for item in Path(artifact_path).parent.glob("*.npz")
        )
        report = {
            "benchmark": "gyro_incremental_pipeline",
            "run_id": run_id,
            "platform": platform.platform(),
            "python": platform.python_version(),
            "numpy": np.__version__,
            "psutil": psutil.__version__,
            "samples_requested": args.samples,
            "samples_emitted": emitted,
            "chunk_size": args.chunk_size,
            "sample_rate_hz": args.sample_rate,
            "duration_s": duration,
            "profile": args.profile,
            "fault": args.fault,
            "seed": args.seed,
            "baseline_rss_bytes": baseline_rss,
            "peak_rss_bytes": effective_peak_rss,
            "peak_rss_delta_bytes": max(0, effective_peak_rss - baseline_rss),
            "sampled_peak_rss_bytes": peak_rss[0],
            "native_peak_rss_bytes": int(native_peak_rss) if native_peak_rss is not None else None,
            "peak_rss_measurement": (
                "native_process_peak_working_set_plus_sampling"
                if native_peak_rss is not None else "10ms_periodic_rss_sampling_only"
            ),
            "compute_loop_s": compute_elapsed,
            "chunk_write_s": write_elapsed,
            "manifest_finalize_s": finalize_write_elapsed,
            "window_replay_s": replay_elapsed,
            "window_replay_start_sample": replay_window_start,
            "window_replay_stop_sample": replay_window_stop,
            "window_replay_samples_requested": replay_window_stop - replay_window_start,
            "window_replay_points": len(replay.get("time", [])),
            "rss_after_chunk_write_bytes": rss_after_write,
            "rss_after_window_replay_bytes": rss_after_replay,
            "elapsed_total_s": elapsed,
            "samples_per_second": emitted / elapsed if elapsed else None,
            "artifact_bytes": artifact_bytes,
            "artifact_path": str(Path(artifact_path).resolve()),
            "session_summary": summary,
            "measurement_note": (
                "RSS is sampled every 10 ms; Windows native process peak working "
                "set is also used when psutil exposes it. Peak includes imports, "
                "model construction, compression buffers and replay. Run each "
                "case in a fresh process and compare identical environments."
            ),
        }
        rendered = json.dumps(report, ensure_ascii=False, indent=2)
        if args.report_json is not None:
            args.report_json.parent.mkdir(parents=True, exist_ok=True)
            temporary = args.report_json.with_suffix(args.report_json.suffix + ".tmp")
            temporary.write_text(rendered + "\n", encoding="utf-8")
            os.replace(temporary, args.report_json)
        print(rendered)
        return 0
    except Exception:
        if writer is not None:
            writer.abort()
        raise
    finally:
        sampling[0] = False
        sampler.join(timeout=1.0)


if __name__ == "__main__":
    raise SystemExit(main())
