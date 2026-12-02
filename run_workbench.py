#!/usr/bin/env python3
"""Launch the Gyro browser workbench.

Run from the repository root:
    python run_workbench.py
    python run_workbench.py --host 0.0.0.0 --port 8000

The launcher intentionally reuses the existing operator GUI and simulation
controller. It does not create synthetic telemetry or replace the physics core.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any

from gyro_config import validate_simulation_config

ROOT = Path(__file__).resolve().parent
OPERATOR_DIR = ROOT / "operator"
CONFIG_PATH = OPERATOR_DIR / "config" / "default_config.json"

# Existing GUI modules use top-level imports (gui.*, simulator.*). Add the
# operator package directory explicitly rather than relying on the caller's cwd.
if str(OPERATOR_DIR) not in sys.path:
    sys.path.insert(0, str(OPERATOR_DIR))


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    """Load and minimally validate the checked-in default configuration."""
    if not path.is_file():
        raise FileNotFoundError(f"Gyro configuration file not found: {path}")

    with path.open("r", encoding="utf-8") as stream:
        config = json.load(stream)

    try:
        return validate_simulation_config(config)
    except ValueError as exc:
        raise ValueError(f"Invalid Gyro configuration in {path}: {exc}") from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Gyro 激光陀螺仿真工作台")
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Web 服务监听地址（默认仅本机访问）",
    )
    parser.add_argument("--port", type=int, default=8000, help="Web 服务端口")
    parser.add_argument(
        "--config",
        type=Path,
        default=CONFIG_PATH,
        help="仿真配置 JSON 路径",
    )
    return parser


def run_flet_web_app(ft: Any, target: Any, host: str, port: int) -> None:
    """Start the browser workbench on Flet 0.28.x; tolerate a future ft.run API."""
    app_view = getattr(getattr(ft, "AppView", None), "WEB_BROWSER", None)
    runner = getattr(ft, "run", None)
    if callable(runner) and app_view is not None:
        runner(target, host=host, port=port, view=app_view)
        return

    legacy_view = app_view or getattr(ft, "WEB_BROWSER", None)
    legacy_app = getattr(ft, "app", None)
    if not callable(legacy_app) or legacy_view is None:
        raise RuntimeError(
            "当前 Flet 版本不提供兼容的 Web 启动接口；请安装 flet>=0.28.3,<1.0"
        )
    legacy_app(target=target, host=host, port=port, view=legacy_view)


def main() -> int:
    args = build_parser().parse_args()
    if not 1 <= args.port <= 65535:
        raise SystemExit("--port must be between 1 and 65535")

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    try:
        import flet as ft
        from gui.main_window import MainWindow
        from simulator.simulation_controller import SimulationController

        config = load_config(args.config)
        controller = SimulationController(config)

        def build_ui(page: ft.Page) -> None:
            page.title = "Gyro 激光陀螺仿真工作台"
            page.theme_mode = ft.ThemeMode.LIGHT
            page.window_width = 1280
            page.window_height = 900
            MainWindow(page, config, controller).build()

        logging.info("Starting Gyro workbench at http://%s:%s", args.host, args.port)
        run_flet_web_app(ft, build_ui, args.host, args.port)
    except Exception:
        logging.exception("Gyro workbench failed to start")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
