"""Launch the ring laser gyro simulation workbench."""
import argparse
import json
from pathlib import Path
import sys

OPERATOR_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = OPERATOR_ROOT.parent


def main():
    parser = argparse.ArgumentParser(description="激光陀螺仿真工作台")
    parser.add_argument("--web", action="store_true", help="在本机浏览器打开")
    parser.add_argument("--port", type=int, default=8550)
    parser.add_argument("--config", type=Path, default=OPERATOR_ROOT / "config" / "default_config.json")
    parser.add_argument("--check", action="store_true", help="检查配置与运行依赖")
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding="utf-8"))
        if not isinstance(config.get("simulation"), dict):
            raise ValueError("配置缺少 simulation")
    except (OSError, ValueError, AttributeError) as exc:
        parser.error(str(exc))

    sys.path.insert(0, str(PROJECT_ROOT))
    import flet as ft
    from gui.main_window import MainWindow
    from gui.palette import BACKGROUND, SIGNAL
    from simulator.simulation_controller import SimulationController

    controller = SimulationController(config)
    if args.check:
        print(f"配置与仿真控制器已加载 · {args.config}")
        return

    def show(page: ft.Page):
        page.title = "激光陀螺仿真工作台"
        page.theme_mode = ft.ThemeMode.LIGHT
        page.theme = ft.Theme(color_scheme_seed=SIGNAL)
        page.bgcolor = BACKGROUND
        page.padding = 0
        page.window.width = 1200
        page.window.height = 900
        MainWindow(page, config, SimulationController(config) if args.web else controller).build()

    if args.web:
        ft.app(target=show, host="127.0.0.1", port=args.port, view=ft.AppView.WEB_BROWSER)
    else:
        ft.app(target=show)


if __name__ == "__main__":
    main()
