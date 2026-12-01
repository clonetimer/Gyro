#!/usr/bin/env python3
"""
激光陀螺仿真监控面板

该模块负责创建激光陀螺仿真的监控界面，用于实时显示仿真数据和控制仿真过程。
"""

import os
import sys
import logging
import flet as ft
import numpy as np
from typing import Dict, Any, List

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(script_dir))
sys.path.append(project_root)

class MonitorPanel:
    """
    激光陀螺仿真监控面板
    
    该类负责创建和管理仿真监控界面，包括实时数据显示和仿真控制。
    """
    
    def __init__(self, page: ft.Page, config: Dict[str, Any], simulation_controller):
        """
        初始化监控面板
        
        Args:
            page: Flet页面对象
            config: 仿真配置字典
            simulation_controller: 仿真控制器对象
        """
        self.page = page
        self.config = config
        self.simulation_controller = simulation_controller
        
        # 初始化仿真数据
        self.simulation_data = None
        
        # 初始化控制按钮
        self.start_button = ft.ElevatedButton(
            text="开始仿真",
            on_click=self._on_start_simulation,
            icon=ft.Icons.PLAY_ARROW,
            bgcolor=ft.Colors.GREEN
        )
        
        self.pause_button = ft.ElevatedButton(
            text="暂停（暂不可用）",
            disabled=True,
            tooltip="当前仿真内核以单次同步调用执行，尚不支持安全暂停",
            icon=ft.Icons.PAUSE,
            bgcolor=ft.Colors.GREY_400
        )
        
        self.stop_button = ft.ElevatedButton(
            text="停止（暂不可用）",
            disabled=True,
            tooltip="当前仿真内核尚不支持可靠中断",
            icon=ft.Icons.STOP,
            bgcolor=ft.Colors.GREY_400
        )
        
        # 初始化数据显示组件
        self.data_display = ft.Text(value="等待仿真数据...", size=14)
        
        # 初始化性能指标显示
        self.performance_metrics = ft.Column(
            [
                ft.Text("性能指标", size=16, weight=ft.FontWeight.BOLD),
                ft.Text("零偏稳定性: -"),
                ft.Text("角度随机游走: -"),
                ft.Text("标度因数非线性度: -"),
                ft.Text("带宽: -"),
                ft.Text("噪声基底: -")
            ],
            spacing=5
        )
        
        # 日志记录
        self.logger = logging.getLogger(__name__)
        self.logger.info("[SUCCESS] 监控面板初始化完成")
    
    def build(self):
        """
        构建监控面板界面
        """
        # 创建控制按钮组
        control_buttons = ft.Row(
            [
                self.start_button,
                self.pause_button,
                self.stop_button
            ],
            spacing=10
        )
        
        # 创建监控区域
        monitor_area = ft.Container(
            content=ft.Column(
                [
                    ft.Text("运行监控", size=18, weight=ft.FontWeight.BOLD),
                    ft.Divider(height=1),
                    control_buttons,
                    ft.Divider(height=1),
                    ft.Text("仿真结果预览", size=16, weight=ft.FontWeight.BOLD),
                    self.data_display,
                    ft.Divider(height=1),
                    self.performance_metrics
                ],
                spacing=10
            ),
            padding=ft.padding.all(20),
            expand=True
        )
        
        # 创建主布局
        main_layout = ft.Column(
            [
                monitor_area
            ],
            expand=True,
            spacing=10
        )
        
        return main_layout
    
    def _on_start_simulation(self, e):
        """
        开始仿真
        """
        self.logger.info("[INFO] 开始仿真")
        self.simulation_controller.start_simulation()
    
    def _on_pause_simulation(self, e):
        """
        暂停仿真
        """
        self.logger.info("[INFO] 暂停仿真")
        self.simulation_controller.pause_simulation()
    
    def _on_stop_simulation(self, e):
        """
        停止仿真
        """
        self.logger.info("[INFO] 停止仿真")
        self.simulation_controller.stop_simulation()
    
    def update_data(self, data: Dict[str, Any]):
        """
        更新仿真数据
        
        Args:
            data: 仿真数据
        """
        self.simulation_data = data
        
        # 更新数据显示
        self._update_data_display()
        
        # 更新性能指标
        self._update_performance_metrics()
    
    def _update_data_display(self):
        """
        更新数据显示
        """
        if not self.simulation_data:
            self.data_display.value = "等待仿真数据..."
            return
        
        # 获取关键数据
        time = self.simulation_data.get("time", [0])
        rotation_rate = self.simulation_data.get("rotation_rate", [0])
        beat_frequency = self.simulation_data.get("beat_frequency", [0])
        accumulated_phase = self.simulation_data.get("accumulated_phase", [0])
        
        # 显示最新数据点
        latest_time = time[-1] if isinstance(time, (list, np.ndarray)) and len(time) > 0 else 0
        latest_rotation = rotation_rate[-1] if isinstance(rotation_rate, (list, np.ndarray)) and len(rotation_rate) > 0 else 0
        latest_beat = beat_frequency[-1] if isinstance(beat_frequency, (list, np.ndarray)) and len(beat_frequency) > 0 else 0
        latest_phase = accumulated_phase[-1] if isinstance(accumulated_phase, (list, np.ndarray)) and len(accumulated_phase) > 0 else 0
        
        display_text = f"当前时间: {latest_time:.3f} s\n"
        display_text += f"旋转速率: {latest_rotation:.6f} rad/s\n"
        display_text += f"拍频: {latest_beat:.6f} Hz\n"
        display_text += f"累积相位: {latest_phase:.6f} rad\n"
        display_text += f"数据点数量: {len(time)} 点"
        
        self.data_display.value = display_text
        self.page.update()
    
    def _update_performance_metrics(self):
        """
        更新性能指标显示
        """
        if not self.simulation_data:
            return
        
        # 计算性能指标
        metrics = self.simulation_controller.calculate_performance_metrics()
        
        if metrics:
            # 更新性能指标显示
            self.performance_metrics.controls[1].value = f"零偏稳定性: {metrics.get('bias_stability', 0):.6f} rad/s"
            self.performance_metrics.controls[2].value = f"角度随机游走: {metrics.get('angle_random_walk', 0):.6f} rad/s^0.5"
            self.performance_metrics.controls[3].value = f"标度因数非线性度: {metrics.get('scale_factor_nonlinearity', 0):.4f} %"
            self.performance_metrics.controls[4].value = f"带宽: {metrics.get('bandwidth', 0):.2f} Hz"
            self.performance_metrics.controls[5].value = f"噪声基底: {metrics.get('noise_floor', 0):.6f} rad/s"
            
            self.page.update()
    
    def update_config(self, new_config: Dict[str, Any]):
        """
        更新配置
        
        Args:
            new_config: 新的仿真配置
        """
        self.config.update(new_config)
        self.logger.info("[SUCCESS] 监控面板配置已更新")
