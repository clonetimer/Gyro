#!/usr/bin/env python3
"""
激光陀螺仿真平台主应用

该应用是激光陀螺仿真平台的主入口，负责初始化和启动整个仿真系统。
"""

import os
import sys
import json
import logging
import argparse
from pathlib import Path

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.append(project_root)

# 导入Flet模块
import flet as ft

# 配置日志系统
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(project_root, 'operator.log'), encoding='utf-8'),
        logging.StreamHandler()
    ],
    encoding='utf-8'
)
logger = logging.getLogger(__name__)

class LaserGyroSimulationApp:
    """
    激光陀螺仿真平台主应用类
    """
    
    def __init__(self):
        """
        初始化应用
        """
        self.config = self.load_config()
        self.app = None
        self.simulation_controller = None
        self.main_window = None
        
    def load_config(self):
        """
        加载配置文件
        """
        config_path = os.path.join(script_dir, 'config', 'default_config.json')
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            logger.info(f"成功加载配置文件: {config_path}")
            return config
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}")
            # 使用默认配置
            return {
                "simulation": {
                    "duration": 1.0,
                    "sample_rate": 1000000,
                    "temperature": 25.0,
                    "rotation_profile": "sine",
                    "rotation_amplitude": 5.0,
                    "noise_enabled": True,
                    "disturbances_enabled": True
                }
            }
    
    def save_config(self):
        """
        保存配置文件
        """
        config_path = os.path.join(script_dir, 'config', 'default_config.json')
        try:
            with open(config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
            logger.info(f"成功保存配置文件: {config_path}")
        except Exception as e:
            logger.error(f"保存配置文件失败: {e}")
    
    def init_simulation_controller(self):
        """
        初始化仿真控制器
        """
        from simulator.simulation_controller import SimulationController
        self.simulation_controller = SimulationController(self.config)
    
    def build_ui(self, page: ft.Page):
        """
        构建用户界面
        """
        from gui.main_window import MainWindow
        
        # 设置页面属性
        page.title = "激光陀螺仿真平台"
        page.window_width = 1200
        page.window_height = 1000
        page.theme_mode = ft.ThemeMode.LIGHT
        
        # 创建主窗口
        self.main_window = MainWindow(page, self.config, self.simulation_controller)
        self.main_window.build()
    
    def run(self, web_mode=False, host="0.0.0.0", port=8550):
        """
        运行应用
        
        Args:
            web_mode: 是否以web模式运行
            host: web模式下的主机地址
            port: web模式下的端口
        """
        logger.info("启动激光陀螺仿真平台")
        
        # 初始化仿真控制器
        self.init_simulation_controller()
        
        # 启动Flet应用
        if web_mode:
            # Web模式配置
            logger.info(f"以Web模式启动，访问地址: http://{host}:{port}")
            ft.app(
                target=self.build_ui,
                host=host,
                port=port,
                web_renderer="html"
            )
        else:
            # 本地模式配置
            logger.info("以本地模式启动")
            ft.app(
                target=self.build_ui,
                web_renderer="html"
            )
        
        logger.info("激光陀螺仿真平台已关闭")


def main():
    """
    主函数
    """
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="激光陀螺仿真平台")
    parser.add_argument(
        "--web", 
        action="store_true", 
        help="以Web模式运行应用，允许局域网访问"
    )
    parser.add_argument(
        "--host", 
        default="0.0.0.0", 
        help="Web模式下的主机地址，默认: 0.0.0.0"
    )
    parser.add_argument(
        "--port", 
        type=int, 
        default=8550, 
        help="Web模式下的端口，默认: 8550"
    )
    
    args = parser.parse_args()
    
    try:
        app = LaserGyroSimulationApp()
        app.run(web_mode=args.web, host=args.host, port=args.port)
    except Exception as e:
        logger.error(f"应用运行失败: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
