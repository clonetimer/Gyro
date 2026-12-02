from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = Path(os.environ.get("GYRO_ACCEPTANCE_EVIDENCE_DIR", ROOT / "acceptance-results"))
EVIDENCE.mkdir(parents=True, exist_ok=True)
PORT = 18765
BASE = "http://127.0.0.1:" + str(PORT)


def request(path: str, method: str = "GET", payload=None, timeout=5):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        BASE + path, data=data, method=method,
        headers={"Content-Type": "application/json"} if data is not None else {},
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        raw = response.read()
        if "json" in response.headers.get("Content-Type", ""):
            return json.loads(raw)
        return raw.decode("utf-8")


def main() -> int:
    config_path_source = ROOT / "operator" / "config" / "default_config.json"
    config = json.loads(config_path_source.read_text(encoding="utf-8"))
    config["output"]["output_dir"] = str(EVIDENCE / "run-data")
    config["simulation"].update({
        "duration": 0.2, "sample_rate": 2000,
        "noise_enabled": False, "disturbances_enabled": False,
        "fault_type": "none", "seed": 20261202,
    })
    config_path = EVIDENCE / "acceptance-smoke-config.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    log_path = EVIDENCE / "workbench-server.log"
    results = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "python": sys.version,
        "commit": os.environ.get("GYRO_BUILD_COMMIT") or (
            (ROOT / "BUILD_COMMIT.txt").read_text(encoding="utf-8").strip()
            if (ROOT / "BUILD_COMMIT.txt").exists() else "working-tree"
        ),
        "checks": {},
    }
    process = None
    try:
        with log_path.open("w", encoding="utf-8") as log:
            process = subprocess.Popen(
                [sys.executable, "run_web_workbench.py", "--host", "127.0.0.1",
                 "--port", str(PORT), "--config", str(config_path)],
                cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"},
            )
            deadline = time.monotonic() + 45
            health = None
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError("Web server exited before health check")
                try:
                    health = request("/api/v1/health", timeout=2)
                    break
                except (OSError, urllib.error.URLError):
                    time.sleep(0.25)
            if not health or not health.get("ok") or not health.get("frontend_available"):
                raise RuntimeError("Health/frontend check failed")
            results["checks"]["server_health"] = "PASS"

            accepted = request("/api/v1/runs", method="POST", payload={"mode": "fast", "speed": 1.0})
            if not accepted.get("accepted"):
                raise RuntimeError("Fast simulation was not accepted")
            deadline = time.monotonic() + 90
            status = {}
            run_id = None
            while time.monotonic() < deadline:
                status = request("/api/v1/status")
                run_id = status.get("run_id") or run_id
                # The smoke test uses a fresh, isolated output directory. A
                # completed run ID is therefore sufficient even if a very
                # short run finishes between two polling intervals.
                if not status.get("is_running") and run_id:
                    break
                time.sleep(0.25)
            else:
                raise TimeoutError("Fast simulation did not reach a terminal state within 90 seconds")
            record = request("/api/v1/runs/" + urllib.parse.quote(run_id, safe=""))
            if record.get("status") != "completed" or not record.get("artifact_path"):
                raise RuntimeError("Completed run has no persisted result artifact")
            results["run_id"] = run_id
            results["checks"]["fast_simulation_and_history"] = "PASS"

            count = int(record.get("summary", {}).get("time", {}).get("count", 0))
            if count < 2 or count > 100000:
                raise RuntimeError("Smoke run sample count outside expected bound: " + str(count))
            window = request("/api/v1/runs/" + urllib.parse.quote(run_id, safe="")
                             + "/window?" + urllib.parse.urlencode({
                                 "start": 0, "stop": count, "max_points": count,
                                 "downsample_mode": "stride",
                             }))
            times = window["data"]["time"]
            if len(times) != count:
                raise RuntimeError("Persisted raw time window sample count mismatch")
            dt = 1.0 / float(config["simulation"]["sample_rate"])
            max_dt_error = max(abs((times[i + 1] - times[i]) - dt) for i in range(len(times) - 1))
            if max_dt_error > max(1e-12, dt * 1e-8):
                raise RuntimeError("Timebase mismatch: max dt error=" + str(max_dt_error))
            results["timebase"] = {
                "sample_rate_hz": config["simulation"]["sample_rate"],
                "expected_dt_s": dt, "max_abs_dt_error_s": max_dt_error,
                "sample_count": count,
            }
            results["checks"]["persisted_timebase"] = "PASS"

            report = request("/api/v1/runs/" + urllib.parse.quote(run_id, safe="") + "/report")
            report_path = EVIDENCE / (run_id + "-report.txt")
            report_path.write_text(report, encoding="utf-8")
            analysis = request("/api/v1/runs/" + urllib.parse.quote(run_id, safe="")
                               + "/analysis?kind=time")
            if analysis.get("sample_count") != count:
                raise RuntimeError("Time analysis sample count does not match persisted run")
            results["checks"]["report_and_time_analysis"] = "PASS"
            results["report_file"] = report_path.name
            results["analysis_sample_count"] = analysis["sample_count"]
            results["overall"] = "PASS"
    except Exception as exc:
        results["overall"] = "FAIL"
        results["error"] = type(exc).__name__ + ": " + str(exc)
        if log_path.exists():
            results["server_log_tail"] = log_path.read_text(encoding="utf-8", errors="replace")[-12000:]
    finally:
        if process is not None:
            process.terminate()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        results["finished_at"] = datetime.now(timezone.utc).isoformat()
        (EVIDENCE / "acceptance-result.json").write_text(
            json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0 if results.get("overall") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
