#!/usr/bin/env python3
"""Start the Gyro browser workbench (FastAPI + native HTML/CSS/JavaScript)."""
from __future__ import annotations

import argparse
import logging
from pathlib import Path

from gyro_config import validate_simulation_config
from run_workbench import load_config
from gyro_web.api import create_app


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Gyro 激光陀螺 Web 仿真工作台")
    parser.add_argument("--host", default="127.0.0.1", help="默认仅允许本机访问")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--config", type=Path, default=None)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if not 1 <= args.port <= 65535:
        raise SystemExit("--port must be between 1 and 65535")
    config = validate_simulation_config(load_config(args.config) if args.config else load_config())
    app = create_app(config=config)
    import uvicorn

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.info("Starting Gyro Web workbench at http://%s:%s", args.host, args.port)
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
