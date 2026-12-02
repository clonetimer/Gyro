#!/usr/bin/env python3
"""Measure process RSS and elapsed time for the incremental Gyro pipeline.

Example:
  python scripts/benchmark_incremental_memory.py --samples 2000000 --chunk-size 50000

This is an opt-in engineering benchmark, not a CI timing assertion. It writes
real incremental session chunks to a ChunkedResultWriter and emits one JSON
record suitable for comparing runs on the same machine/environment.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import threading
import time
from pathlib import Path

import numpy as np
import psutil

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.system_level.streaming_session import StreamingGyroSession
from src.system_level.system_simulator import LaserGyroSystemSimulator, SimulationParameters
from operator.simulator.experiment_history import ChunkedResultWriter


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=1_000_000)
    parser.add_argument("--chunk-size", type=int, default=50_000)
    parser.add_argument("--sample-rate", type=float, default=100_000.0)
    parser.add_argument("--seed", type=int, default=20261202)
    parser.add_argument("--output-dir", type=Path, default=Path("benchmark-results"))
    parser.add_argument("--profile", choices=("step", "sine", "ramp"), default="sine")
    parser.add_argument("--fault", default="none")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.samples < 2 or args.chunk_size < 1 or args.sample_rate <= 0:
        raise SystemExit("--samples 必须 >=2，--chunk-size 和 --sample-rate 必须为正数")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    run_id = f"gyro-bench-{args.samples}-{args.chunk_size}-{args.seed}"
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
        for chunk in session.iter_chunks():
            writer.append(chunk)
            emitted += len(chunk["time"])
        summary = session.finalize()
        artifact_path = writer.finalize()
        writer = None
        elapsed = time.perf_counter() - started
        peak_rss[0] = max(peak_rss[0], process.memory_info().rss)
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
            "peak_rss_bytes": peak_rss[0],
            "peak_rss_delta_bytes": max(0, peak_rss[0] - baseline_rss),
            "elapsed_s": elapsed,
            "samples_per_second": emitted / elapsed if elapsed else None,
            "artifact_bytes": artifact_bytes,
            "artifact_path": str(Path(artifact_path).resolve()),
            "session_summary": summary,
            "measurement_note": (
                "RSS sampled every 10 ms; peak is process-wide and includes imports, "
                "model construction, compression buffers and the sampler interval."
            ),
        }
        print(json.dumps(report, ensure_ascii=False, indent=2))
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
