from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

from run_workbench import ROOT, load_config


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def test_browser_workbench_starts_and_connects_to_api(tmp_path):
    port = _free_port()
    config = load_config()
    config["output"]["output_dir"] = str(tmp_path / "results")
    config["simulation"].update({
        "duration": 0.05,
        "sample_rate": 2000,
        "noise_enabled": False,
        "disturbances_enabled": False,
        "fault_type": "none",
        "seed": 271828,
    })
    config_path = tmp_path / "browser-smoke-config.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    log_path = tmp_path / "workbench.log"

    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            [
                sys.executable, "run_web_workbench.py",
                "--host", "127.0.0.1", "--port", str(port),
                "--config", str(config_path),
            ],
            cwd=ROOT,
            stdout=log,
            stderr=subprocess.STDOUT,
            env=os.environ.copy(),
        )
        try:
            base_url = f"http://127.0.0.1:{port}"
            deadline = time.monotonic() + 30
            ready = False
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise AssertionError(log_path.read_text(encoding="utf-8"))
                try:
                    with urlopen(base_url + "/api/v1/health", timeout=1) as response:
                        ready = response.status == 200
                    if ready:
                        break
                except Exception:
                    time.sleep(0.25)
            assert ready, log_path.read_text(encoding="utf-8")

            with sync_playwright() as playwright:
                browser = playwright.chromium.launch()
                page = browser.new_page(viewport={"width": 1440, "height": 1000})
                page.goto(base_url, wait_until="networkidle")
                assert "Gyro" in page.title()
                page.locator("#connection").wait_for()
                page.wait_for_function(
                    "document.querySelector('#connection').textContent === '服务已连接'",
                    timeout=10000,
                )
                assert page.locator("#config-form").is_visible()
                assert page.locator("#start-run").is_visible()
                config_text = page.locator("#config-form").inner_text()
                assert "默认 1 MHz" in config_text
                assert "不得超过 200 万点" in config_text
                assert "当前频移公式未直接使用" in config_text

                page.locator('[data-view="history"]').click()
                assert page.locator("#history-rows").is_visible()
                assert page.locator("#refresh-history").is_visible()

                page.locator('[data-view="device"]').click()
                assert page.locator("#view-device").is_visible()
                page.locator('[data-component="cavity"]').click()
                assert "环形谐振腔" in page.locator("#component-detail").inner_text()

                page.locator('[data-view="compare"]').click()
                assert page.locator("#compare-first").is_visible()
                assert page.locator("#run-compare").is_visible()

                page.locator('[data-view="help"]').click()
                assert page.locator("#view-help").is_visible()
                assert "开始一次仿真实验" in page.locator("#view-help").inner_text()
                assert "不是在线逐步积分" in page.locator("#view-help").inner_text()

                page.locator('[data-view="simulation"]').click()
                assert page.locator("#run-mode").is_visible()
                page.locator("#start-run").click()
                page.wait_for_function(
                    "document.querySelector('#status-message').textContent === '仿真完成'",
                    timeout=30000,
                )
                run_id = page.locator("#run-id").inner_text()
                assert run_id and run_id != "—"

                page.locator('[data-view="history"]').click()
                page.wait_for_function(
                    "document.querySelectorAll('#history-rows [data-open]').length >= 1",
                    timeout=10000,
                )
                page.locator(f'[data-open="{run_id}"]').click()
                page.locator("#history-detail").wait_for(state="visible", timeout=10000)

                page.locator("#window-start").fill("0")
                page.locator("#window-stop").fill("100")
                page.locator("#window-points").fill("10")
                with page.expect_download() as csv_info:
                    page.locator("#export-window").click()
                csv_path = tmp_path / "raw.csv"
                csv_info.value.save_as(csv_path)
                import csv
                with csv_path.open(encoding="utf-8-sig", newline="") as stream:
                    rows = list(csv.DictReader(stream))
                assert len(rows) == 100
                assert "time" in rows[0] and "rotation_rate" in rows[0]
                # Export fidelity is independent of the legacy model's inclusive
                # time-grid convention. Compare every timestamp against the artifact.
                original = page.request.get(
                    f"{base_url}/api/v1/runs/{run_id}/window",
                    params={"start": 0, "stop": 100, "max_points": 100},
                )
                assert original.ok
                raw = original.json()["data"]
                for key in ("time", "rotation_rate"):
                    assert [float(row[key]) for row in rows] == raw[key]
                # The nominal sample-rate discrepancy is tracked separately;
                # do not silently redefine the simulator's physical time grid here.

                with page.expect_download() as download_info:
                    page.locator("#download-report").click()
                report_download = download_info.value
                assert report_download.suggested_filename.endswith(".txt")

                page.locator('[data-view="analysis"]').click()
                page.locator("#run-analysis").click()
                page.wait_for_function(
                    "document.querySelector('#analysis-summary').textContent.includes('statistics')",
                    timeout=10000,
                )
                # Exercise the real chunk-boundary pause/resume/cancel controls.
                page.locator('[data-view="simulation"]').click()
                page.locator('[name="duration"]').fill("1")
                page.locator('[name="sample_rate"]').fill("2000000")
                page.locator('[name="noise_enabled"]').uncheck()
                page.locator('[name="disturbances_enabled"]').uncheck()
                page.locator("#run-mode").select_option("incremental")
                page.locator("#start-run").click()
                page.wait_for_function(
                    "document.querySelector('#pause-run').disabled === false",
                    timeout=30000,
                )
                page.locator("#pause-run").click()
                page.wait_for_function(
                    "document.querySelector('#run-state').textContent === '已暂停'",
                    timeout=10000,
                )
                paused_samples = page.locator("#processed").inner_text()
                page.wait_for_timeout(150)
                assert page.locator("#processed").inner_text() == paused_samples
                page.locator("#pause-run").click()
                page.wait_for_function(
                    "document.querySelector('#status-message').textContent === '仿真完成'",
                    timeout=60000,
                )

                page.locator("#start-run").click()
                page.wait_for_function(
                    "document.querySelector('#stop-run').disabled === false",
                    timeout=30000,
                )
                page.locator("#stop-run").click()
                page.wait_for_function(
                    "document.querySelector('#status-message').textContent === '仿真已取消'",
                    timeout=30000,
                )
                browser.close()
        finally:
            process.terminate()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
