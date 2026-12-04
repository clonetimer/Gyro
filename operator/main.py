"""Launch the ring laser gyro simulation workbench."""
import argparse
import json
from pathlib import Path
import sys
from threading import Thread
import time
import webbrowser

OPERATOR_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = OPERATOR_ROOT.parent


def main():
    parser = argparse.ArgumentParser(description="激光陀螺仿真工作台")
    parser.add_argument("--web", action="store_true", help="使用本机网页工作台（兼容旧启动方式）")
    parser.add_argument("--no-browser", action="store_true", help="启动服务，手动打开网页")
    parser.add_argument("--port", type=int, default=8550)
    parser.add_argument("--config", type=Path, default=OPERATOR_ROOT / "config" / "default_config.json")
    parser.add_argument("--check", action="store_true", help="检查配置与运行依赖")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("端口须为 0 至 65535，0 表示由系统分配")
    sys.path[:0] = [str(OPERATOR_ROOT), str(PROJECT_ROOT)]
    import uvicorn
    from web_app import create_app

    try:
        config = json.loads(args.config.read_text(encoding="utf-8"))
        if not isinstance(config, dict) or not isinstance(config.get("simulation"), dict):
            raise ValueError("配置缺少 simulation")
        web_root = OPERATOR_ROOT / "web"
        if not (web_root / "index.html").is_file():
            raise ValueError("缺少工作台网页 operator/web/index.html")
        app = create_app(config, web_root)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    if args.check:
        print(f"网页工作台与仿真 API 已加载 · {args.config}")
        return

    server_config = uvicorn.Config(app, host="127.0.0.1", port=args.port)
    server = uvicorn.Server(server_config)
    with server_config.bind_socket() as listener:
        host, port = listener.getsockname()[:2]
        url = f"http://{host}:{port}"
        print(url, flush=True)

        if not args.no_browser:
            def open_workbench():
                for _ in range(100):
                    if server.started:
                        webbrowser.open(url)
                        return
                    time.sleep(.05)

            Thread(target=open_workbench, daemon=True).start()
        server.run(sockets=[listener])


if __name__ == "__main__":
    main()
