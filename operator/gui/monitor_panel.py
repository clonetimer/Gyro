#!/usr/bin/env python3
"""
激光陀螺仿真监控面板

该模块负责创建激光陀螺仿真的监控界面，用于实时显示仿真数据和控制仿真过程。
"""

import os
import sys
import logging
import base64
import io
import flet as ft
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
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
        self._stream_history = {"time": [], "rotation_rate": [], "beat_frequency": []}
        self._stream_chunk_count = 0
        self.signal_chart = ft.Image(src="", width=900, height=330, fit=ft.BoxFit.CONTAIN)
        self.mode_selector = ft.Dropdown(
            label="运行模式",
            value="fast",
            width=220,
            options=[
                ft.dropdown.Option("fast", text="快速仿真"),
                ft.dropdown.Option("realtime", text="实时展示（批量计算后回放）"),
                ft.dropdown.Option("incremental", text="分步仿真（实验模式）"),
            ],
        )
        self.speed_selector = ft.Dropdown(
            label="展示速度",
            value="1.0",
            disabled=True,
            width=130,
            options=[
                ft.dropdown.Option("0.5", text="0.5×"),
                ft.dropdown.Option("1.0", text="1× 实时"),
                ft.dropdown.Option("2.0", text="2×"),
                ft.dropdown.Option("5.0", text="5×"),
            ],
        )
        self.mode_note = ft.Text(
            "快速仿真：模型计算完成后直接查看完整结果。",
            size=11,
            color=ft.Colors.BLUE_GREY_300,
        )
        self.mode_selector.on_change = self._on_mode_changed

        # 初始化控制按钮
        self.start_button = ft.ElevatedButton(
            content="开始仿真",
            on_click=self._on_start_simulation,
            icon=ft.Icons.PLAY_ARROW,
            bgcolor=ft.Colors.GREEN
        )
        
        self.pause_button = ft.ElevatedButton(
            content="暂停 / 恢复",
            disabled=True,
            tooltip="仅分步实验模式支持在数据块边界暂停和恢复",
            on_click=self._on_pause_simulation,
            icon=ft.Icons.PAUSE,
        )
        
        self.stop_button = ft.ElevatedButton(
            content="停止",
            disabled=True,
            tooltip="仅分步实验模式支持协作式停止",
            on_click=self._on_stop_simulation,
            icon=ft.Icons.STOP,
        )
        
        # 初始化数据显示组件
        self.data_display = ft.Text(value="等待仿真数据...", size=14)
        self.history_display = ft.Text(value="暂无实验记录", size=11)
        self.history_refresh_button = ft.OutlinedButton(
            content="刷新历史记录", on_click=self._on_refresh_history
        )
        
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
                    ft.Row([self.mode_selector, self.speed_selector], wrap=True),
                    self.mode_note,
                    control_buttons,
                    ft.Divider(height=1),
                    ft.Text("仿真结果预览", size=16, weight=ft.FontWeight.BOLD),
                    self.data_display,
                    self.signal_chart,
                    ft.Divider(height=1),
                    self.performance_metrics,
                    ft.Divider(height=1),
                    ft.Text("实验历史", size=16, weight=ft.FontWeight.BOLD),
                    self.history_refresh_button,
                    self.history_display,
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
        self._stream_history = {"time": [], "rotation_rate": [], "beat_frequency": []}
        self.simulation_data = None
        self.data_display.value = "仿真运行中，等待模型数据..."
        self.signal_chart.src = ""
        self.page.update()
        try:
            self.simulation_controller.set_execution_mode(
                self.mode_selector.value,
                float(self.speed_selector.value),
            )
            started = self.simulation_controller.start_simulation()
            if not started:
                raise RuntimeError("已有仿真正在启动或运行，请等待当前实验结束")
            self._set_worker_controls(running=True)
        except Exception as ex:
            self._set_worker_controls(running=False)
            self.page.snack_bar = ft.SnackBar(content=ft.Text(f"无法启动仿真：{ex}"))
            self.page.snack_bar.open = True
            self.page.update()

    def _on_mode_changed(self, e):
        if self.mode_selector.value == "realtime":
            self.mode_note.value = (
                "实时展示：先完成真实模型计算，再按仿真时间轴逐段回放；不是在线求解。"
            )
            self.speed_selector.disabled = False
        elif self.mode_selector.value == "incremental":
            self.mode_note.value = (
                "分步实验模式：调用当前分块会话原型，按块推进信号/噪声/故障统计；"
                "可在块边界暂停、恢复和停止。控制环未标定，不代表完整物理闭环。"
            )
            self.speed_selector.disabled = True
        else:
            self.mode_note.value = "快速仿真：模型计算完成后直接查看完整结果。"
            self.speed_selector.disabled = True
        # Pause/stop are available only while an incremental worker is active.
        running = bool(
            getattr(self.simulation_controller, "is_running", False)
            or getattr(self.simulation_controller, "_launching", False)
        )
        can_control = self.mode_selector.value == "incremental" and running
        self.pause_button.disabled = not can_control
        self.stop_button.disabled = not can_control
        self.page.update()

    def _on_refresh_history(self, e=None):
        self.refresh_history()

    def refresh_history(self):
        try:
            records = self.simulation_controller.history_store.list_runs(limit=8)
            if not records:
                self.history_display.value = "暂无实验记录"
            else:
                lines = []
                for record in records:
                    summary = record.get("summary", {})
                    sample_count = summary.get(
                        "processed_samples",
                        summary.get("time", {}).get("count", "-")
                        if isinstance(summary.get("time"), dict) else "-",
                    )
                    seed = record.get("seed")
                    lines.append(
                        f"{record['created_at'][:19]} | {record['mode']} | "
                        f"{record['status']} | samples={sample_count} | seed={seed}"
                    )
                self.history_display.value = "\n".join(lines)
        except Exception as exc:
            self.history_display.value = f"历史记录读取失败：{exc}"
        self.page.update()

    def _set_worker_controls(self, running: bool):
        """Keep all mode selectors and run actions aligned with worker lifecycle."""
        self.start_button.disabled = running
        self.mode_selector.disabled = running
        self.speed_selector.disabled = running or self.mode_selector.value != "realtime"
        # The incremental runner is not controllable until its session has
        # actually been created and the worker reports "分步仿真开始".
        self.pause_button.disabled = True
        self.stop_button.disabled = True
        if not running:
            self.pause_button.text = "暂停 / 恢复"

    def update_run_status(self, status: str):
        """Update run controls from controller lifecycle callbacks."""
        if any(token in status for token in ("仿真开始", "分步仿真开始", "模型计算完成", "开始实时结果展示")):
            self._set_worker_controls(running=True)
            if "分步仿真开始" in status:
                self.pause_button.disabled = False
                self.stop_button.disabled = False
                self.pause_button.text = "暂停"
        elif "已暂停" in status:
            self.pause_button.text = "恢复"
        elif "已恢复" in status:
            self.pause_button.text = "暂停"
        elif any(token in status for token in (
            "仿真完成", "分步仿真已取消", "仿真失败", "初始化失败"
        )):
            self._set_worker_controls(running=False)
            self.refresh_history()
        self.page.update()

    def update_stream_data(self, data: Dict[str, Any]):
        """Update live readout from the current time-synchronized result chunk."""
        self.simulation_data = data
        self._append_stream_history(data)
        self._update_data_display()
        self._update_signal_chart()
    
    def _append_stream_history(self, data: Dict[str, Any]):
        for key in ("time", "rotation_rate", "beat_frequency"):
            values = data.get(key)
            if values is not None:
                self._stream_history[key].extend(np.asarray(values).reshape(-1).tolist())
        max_points = 6000
        for key in self._stream_history:
            if len(self._stream_history[key]) > max_points:
                self._stream_history[key] = self._stream_history[key][-max_points:]
        self._stream_chunk_count += 1

    def _update_signal_chart(self):
        time_axis = np.asarray(self._stream_history["time"], dtype=float)
        rotation = np.asarray(self._stream_history["rotation_rate"], dtype=float)
        beat = np.asarray(self._stream_history["beat_frequency"], dtype=float)
        if time_axis.size < 2 or rotation.size != time_axis.size or beat.size != time_axis.size:
            return
        # Bound rendering work while preserving the latest actual samples.
        stride = max(1, int(np.ceil(time_axis.size / 1200)))
        fig, axes = plt.subplots(2, 1, figsize=(9, 4.8), dpi=100, sharex=True)
        fig.patch.set_facecolor("#0b1d2a")
        for ax in axes:
            ax.set_facecolor("#102838")
            ax.tick_params(colors="#c6d8e0", labelsize=8)
            ax.xaxis.label.set_color("#c6d8e0")
            ax.yaxis.label.set_color("#c6d8e0")
            for spine in ax.spines.values():
                spine.set_color("#486475")
            ax.grid(True, alpha=0.2)
        axes[0].plot(time_axis[::stride], rotation[::stride], color="#42d6c5", linewidth=1.2)
        axes[0].set_ylabel("Angular rate (rad/s)")
        axes[0].set_title("Gyro output signals · computed samples", color="#e6f0f4", fontsize=10)
        axes[1].plot(time_axis[::stride], beat[::stride], color="#f2a65a", linewidth=1.1)
        axes[1].set_ylabel("Beat frequency (Hz)")
        axes[1].set_xlabel("Simulation time (s)")
        fig.tight_layout(pad=1.5)
        buffer = io.BytesIO()
        fig.savefig(buffer, format="png", facecolor=fig.get_facecolor(), bbox_inches="tight")
        plt.close(fig)
        self.signal_chart.src = base64.b64encode(buffer.getvalue()).decode("ascii")
        self.signal_chart.update()

    def _on_pause_simulation(self, e):
        """
        暂停仿真
        """
        self.logger.info("[INFO] 暂停/恢复分步仿真")
        status = self.simulation_controller.get_simulation_status()
        if status.get("is_paused"):
            self.simulation_controller.resume_simulation()
        else:
            self.simulation_controller.pause_simulation()
        self.page.update()
    
    def _on_stop_simulation(self, e):
        """
        停止仿真
        """
        self.logger.info("[INFO] 停止仿真")
        self.simulation_controller.stop_simulation()
        self.page.update()
    
    def update_data(self, data: Dict[str, Any]):
        """
        更新仿真数据
        
        Args:
            data: 仿真数据
        """
        self.simulation_data = data
        self._stream_history = {"time": [], "rotation_rate": [], "beat_frequency": []}
        self._append_stream_history(data)
        
        # 更新数据显示
        self._update_data_display()
        self._update_signal_chart()
        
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
