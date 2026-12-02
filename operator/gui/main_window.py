#!/usr/bin/env python3
"""
激光陀螺仿真平台主窗口

该模块负责创建激光陀螺仿真平台的主窗口，包含配置面板、监控面板和分析面板。
"""

import os
import sys
import logging
import flet as ft
from typing import Dict, Any

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(script_dir))
sys.path.append(project_root)

class MainWindow:
    """
    激光陀螺仿真平台主窗口
    
    该类负责创建和管理主窗口的各个组件，包括配置面板、监控面板和分析面板。
    """
    
    def __init__(self, page: ft.Page, config: Dict[str, Any], simulation_controller):
        """
        初始化主窗口
        
        Args:
            page: Flet页面对象
            config: 仿真配置字典
            simulation_controller: 仿真控制器对象
        """
        self.page = page
        self.config = config
        self.simulation_controller = simulation_controller
        
        # 初始化各个面板
        self.config_panel = None
        self.monitor_panel = None
        self.analysis_panel = None
        self.replay_panel = None
        self.device_panel = None
        
        # 初始化标签页控制器
        self.tabs = None
        
        # 初始化状态组件
        self.status_bar = None
        self.progress_bar = None
        
        # 日志记录
        self.logger = logging.getLogger(__name__)
        self.logger.info("[SUCCESS] 主窗口初始化完成")
    
    def build(self):
        """
        构建主窗口界面
        """
        # 创建各个面板
        self._create_config_panel()
        self._create_monitor_panel()
        self._create_analysis_panel()
        self._create_replay_panel()
        self._create_device_panel()
        
        # 创建标签页
        self._create_tabs()
        
        # 创建状态栏和进度条
        self._create_status_bar()
        
        # 创建主布局
        main_layout = ft.Column(
            [
                self.tabs,
                ft.Divider(height=1),
                self.status_bar,
                self.progress_bar
            ],
            expand=True,
            spacing=0
        )
        
        # 将主布局添加到页面
        self.page.add(main_layout)
        
        # 设置回调函数
        self._setup_callbacks()
        
        self.logger.info("[SUCCESS] 主窗口界面构建完成")
    
    def _create_config_panel(self):
        """
        创建配置面板
        """
        from gui.config_panel import ConfigPanel
        self.config_panel = ConfigPanel(self.page, self.config, self.simulation_controller)
    
    def _create_monitor_panel(self):
        """
        创建监控面板
        """
        from gui.monitor_panel import MonitorPanel
        self.monitor_panel = MonitorPanel(self.page, self.config, self.simulation_controller)
    
    def _create_analysis_panel(self):
        """
        创建分析面板
        """
        from gui.analysis_panel import AnalysisPanel
        self.analysis_panel = AnalysisPanel(self.page, self.config, self.simulation_controller)
    
    def _create_replay_panel(self):
        """
        创建回放面板
        """
        from gui.replay_panel import ReplayPanel
        self.replay_panel = ReplayPanel(self.page, self.config, self.simulation_controller)
    
    def _create_device_panel(self):
        """Create model-linked laser gyro equipment schematic."""
        from gui.device_panel import DevicePanel
        self.device_panel = DevicePanel(self.page, self.config)
    
    def _create_tabs(self):
        """
        创建标签页
        """
        self.tabs = ft.Tabs(
            selected_index=0,
            animation_duration=300,
            tabs=[
                ft.Tab(
                    text="配置",
                    content=self.config_panel.build()
                ),
                ft.Tab(
                    text="监控",
                    content=self.monitor_panel.build()
                ),
                ft.Tab(
                    text="分析",
                    content=self.analysis_panel.build()
                ),
                ft.Tab(
                    text="回放",
                    content=self.replay_panel.build()
                ),
                ft.Tab(
                    text="设备示意",
                    content=self.device_panel.build()
                )
            ],
            expand=True
        )
    
    def _create_status_bar(self):
        """
        创建状态栏和进度条
        """
        # 状态栏
        self.status_bar = ft.Row(
            [
                ft.Text(
                    value="就绪",
                    size=12,
                    color=ft.Colors.GREEN,
                    expand=True
                ),
                ft.Text(
                    value="状态: 未运行",
                    size=12,
                    color=ft.Colors.BLUE,
                    expand=True
                )
            ],
            height=30,
            vertical_alignment=ft.MainAxisAlignment.CENTER
        )
        
        # 进度条
        self.progress_bar = ft.ProgressBar(
            width="100%",
            height=5,
            bgcolor=ft.Colors.GREY_200,
            value=0.0,
            visible=False
        )
    
    def _setup_callbacks(self):
        """
        设置回调函数
        """
        # 设置仿真控制器的回调函数
        self.simulation_controller.set_status_callback(self._on_status_update)
        self.simulation_controller.set_progress_callback(self._on_progress_update)
        self.simulation_controller.set_data_callback(self._on_data_update)
        self.simulation_controller.set_stream_callback(self._on_stream_update)
    
    def _on_status_update(self, status: str):
        """Reflect kernel lifecycle state; use indeterminate progress while running."""
        self.status_bar.controls[1].value = f"状态: {status}"
        if self.monitor_panel:
            self.monitor_panel.update_run_status(status)

        if "失败" in status or "错误" in status:
            self.status_bar.controls[1].color = ft.Colors.RED
        elif "完成" in status:
            self.status_bar.controls[1].color = ft.Colors.GREEN
        else:
            self.status_bar.controls[1].color = ft.Colors.BLUE

        if "仿真开始" in status:
            # Batch solve has no internal stage callbacks; show indeterminate activity.
            self.progress_bar.value = None
            self.progress_bar.visible = True
        elif "开始实时结果展示" in status:
            # This progress belongs to time-synchronized playback of computed results.
            self.progress_bar.value = 0.0
            self.progress_bar.visible = True
        elif any(token in status for token in ("仿真完成", "仿真失败", "初始化失败")):
            self.progress_bar.value = 1.0 if "完成" in status else 0.0
            self.progress_bar.visible = False

        self.page.update()
        self.logger.info(f"[INFO] 状态更新: {status}")

    def _on_progress_update(self, progress: float):
        """Accept only kernel-reported completion; intermediate percentages are not inferred."""
        if 0 <= progress < 100:
            self.progress_bar.value = progress / 100.0
            self.progress_bar.visible = True
            self.status_bar.controls[0].value = f"实时结果展示 {progress:.0f}%"
            self.status_bar.controls[0].color = ft.Colors.BLUE
        elif progress >= 100:
            self.progress_bar.value = 1.0
            self.progress_bar.visible = False
            self.status_bar.controls[0].value = "仿真完成"
            self.status_bar.controls[0].color = ft.Colors.GREEN
        self.page.update()

    def _on_data_update(self, data: Dict[str, Any]):
        """
        数据更新回调函数
        
        Args:
            data: 仿真数据
        """
        # 更新监控面板
        if self.monitor_panel:
            self.monitor_panel.update_data(data)
        
        # 更新分析面板
        if self.analysis_panel:
            self.analysis_panel.update_data(data)
        
        self.logger.info("[INFO] 接收到仿真数据，已更新面板")
    
    def _on_stream_update(self, data: Dict[str, Any]):
        """Forward time-synchronized computed samples to the monitor panel."""
        if self.monitor_panel:
            self.monitor_panel.update_stream_data(data)
        self.page.update()
    
    def update_config(self, new_config: Dict[str, Any]):
        """
        更新配置
        
        Args:
            new_config: 新的仿真配置
        """
        self.config.update(new_config)
        
        # 更新仿真控制器配置
        self.simulation_controller.update_config(new_config)
        
        # 更新各个面板的配置
        if self.config_panel:
            self.config_panel.update_config(new_config)
        if self.monitor_panel:
            self.monitor_panel.update_config(new_config)
        if self.analysis_panel:
            self.analysis_panel.update_config(new_config)
        if self.replay_panel:
            self.replay_panel.update_config(new_config)
        if self.device_panel:
            self.device_panel.update_config(self.config)
        
        self.logger.info("[INFO] 配置已更新")
    
    def refresh_ui(self):
        """
        刷新用户界面
        """
        self.page.update()
        self.logger.info("[INFO] 界面已刷新")
