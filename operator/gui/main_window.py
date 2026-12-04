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

from gui.palette import INK, MUTED, RULE, SIGNAL, SURFACE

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
        
        # 初始化标签页控制器
        self.tabs = None
        
        # 初始化状态组件
        self.status_label = None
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
        
        # 创建标签页
        self._create_tabs()
        
        # 创建状态栏和进度条
        self._create_status_bar()
        
        # 创建主布局
        main_layout = ft.Column(
            [
                ft.Container(
                    ft.Text("激光陀螺仿真工作台", size=19, weight=ft.FontWeight.W_700, color=INK),
                    padding=ft.padding.symmetric(horizontal=16, vertical=12),
                    bgcolor=SURFACE,
                ),
                self.tabs,
                self.progress_bar,
                ft.Container(
                    self.status_label,
                    padding=ft.padding.symmetric(horizontal=16, vertical=8),
                    bgcolor=SURFACE,
                    border=ft.border.only(top=ft.BorderSide(1, RULE)),
                ),
            ],
            expand=True,
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        
        # 将主布局添加到页面
        self.page.add(main_layout)
        self.page.on_resized = self._on_resize
        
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
    
    def _create_tabs(self):
        """
        创建标签页
        """
        from gui.scale_panel import ScalePanel

        self.tabs = ft.Tabs(
            selected_index=0,
            animation_duration=0,
            label_color=SIGNAL,
            unselected_label_color=MUTED,
            divider_color=RULE,
            indicator_color=SIGNAL,
            label_padding=ft.padding.symmetric(horizontal=6),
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
                    text="标度校核",
                    content=ScalePanel(self.page).build()
                )
            ],
            expand=True
        )
        self._size_navigation(self.page.width)

    def _size_navigation(self, width):
        wide = width is None or width >= 600
        self.tabs.scrollable = wide
        self.tabs.tab_alignment = ft.TabAlignment.START if wide else ft.TabAlignment.FILL
        self.tabs.label_padding = ft.padding.symmetric(horizontal=16 if wide else 2)

    def _on_resize(self, event):
        self._size_navigation(event.width)
        self.tabs.update()
    
    def _create_status_bar(self):
        """
        创建状态栏和进度条
        """
        # 状态栏
        self.status_label = ft.Text("仿真就绪", size=12, color=MUTED)
        
        # 进度条
        self.progress_bar = ft.ProgressBar(
            height=3,
            bgcolor=RULE,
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
    
    def _on_status_update(self, status: str):
        """
        状态更新回调函数
        
        Args:
            status: 新的状态字符串
        """
        # 更新状态栏
        self.status_label.value = status
        
        # 根据状态更新颜色
        if "失败" in status or "错误" in status:
            self.status_label.color = ft.Colors.RED_800
        elif "完成" in status:
            self.status_label.color = ft.Colors.GREEN_800
        else:
            self.status_label.color = SIGNAL
        
        # 更新页面
        self.page.update()
        
        # 记录日志
        self.logger.info(f"[INFO] 状态更新: {status}")
    
    def _on_progress_update(self, progress: float):
        """
        进度更新回调函数
        
        Args:
            progress: 进度值（0-100）
        """
        # 更新进度条
        self.progress_bar.value = progress / 100
        
        self.progress_bar.visible = 0 < progress < 100
        
        # 更新页面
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
        
        self.logger.info("[INFO] 配置已更新")
    
    def refresh_ui(self):
        """
        刷新用户界面
        """
        self.page.update()
        self.logger.info("[INFO] 界面已刷新")
