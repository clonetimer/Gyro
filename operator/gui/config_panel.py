#!/usr/bin/env python3
"""
激光陀螺仿真配置面板

该模块负责创建激光陀螺仿真的配置界面，允许用户设置仿真参数。
"""

import os
import sys
import logging
import json
import flet as ft
from typing import Dict, Any, List

from gui.palette import INK, MUTED, RULE, SIGNAL, SURFACE

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(script_dir))
sys.path.append(project_root)

class ConfigPanel:
    """
    激光陀螺仿真配置面板
    
    该类负责创建和管理仿真参数配置界面。
    """
    
    def __init__(self, page: ft.Page, config: Dict[str, Any], simulation_controller):
        """
        初始化配置面板
        
        Args:
            page: Flet页面对象
            config: 仿真配置字典
            simulation_controller: 仿真控制器对象
        """
        self.page = page
        self.config = config
        self.simulation_controller = simulation_controller
        
        # 初始化配置字段
        self.fields = {
            "duration": ft.TextField(label="仿真时长 (s)", value=str(config["simulation"]["duration"]), width=200),
            "sample_rate": ft.TextField(label="采样率 (Hz)", value=str(config["simulation"]["sample_rate"]), width=200),
            "temperature": ft.TextField(label="温度 (°C)", value=str(config["simulation"]["temperature"]), width=200),
            "rotation_profile": ft.Dropdown(
                label="角速度输入",
                options=[
                    ft.dropdown.Option("sine", "正弦"),
                    ft.dropdown.Option("step", "阶跃"),
                    ft.dropdown.Option("ramp", "斜坡"),
                    ft.dropdown.Option("random", "随机")
                ],
                value=config["simulation"]["rotation_profile"],
                width=200
            ),
            "rotation_amplitude": ft.TextField(label="旋转幅度 (rad/s)", value=str(config["simulation"]["rotation_amplitude"]), width=200),
            # 噪声设置
            "noise_enabled": ft.Checkbox(label="启用噪声", value=config["simulation"]["noise_enabled"], on_change=self._on_noise_toggled),
            "noise_level": ft.Slider(
                label="噪声水平",
                min=0.1,
                max=1.0,
                value=config["simulation"].get("noise_level", 0.5),
                divisions=10,
                width=150,
                disabled=not config["simulation"]["noise_enabled"],
                on_change=self._on_slider_changed
            ),
            "noise_level_value": ft.Text(
                value=f"{config['simulation'].get('noise_level', 0.5):.1f}",
                width=50,
                text_align=ft.TextAlign.CENTER
            ),
            # 故障设置
            "fault_type": ft.Dropdown(
                label="故障类型",
                options=[
                    ft.dropdown.Option("none", text="无故障"),
                    ft.dropdown.Option("optical_imperfection", text="光学缺陷"),
                    ft.dropdown.Option("detector_noise", text="探测器噪声"),
                    ft.dropdown.Option("amplifier_offset", text="放大器偏移"),
                    ft.dropdown.Option("thermal_drift", text="热漂移"),
                    ft.dropdown.Option("mechanical_vibration", text="机械振动"),
                    ft.dropdown.Option("cavity_leak", text="谐振腔漏气"),
                    ft.dropdown.Option("mirror_loss", text="反射镜损耗"),
                    ft.dropdown.Option("electrode_short", text="电极短路"),
                    ft.dropdown.Option("control_loop_failure", text="控制环路故障")
                ],
                value=config["simulation"].get("fault_type", "none"),
                width=200
            ),
            "fault_severity": ft.Slider(
                label="故障严重程度",
                min=0.1,
                max=1.0,
                value=config["simulation"].get("fault_severity", 0.5),
                divisions=10,
                width=150,
                on_change=self._on_slider_changed
            ),
            "fault_severity_value": ft.Text(
                value=f"{config['simulation'].get('fault_severity', 0.5):.1f}",
                width=50,
                text_align=ft.TextAlign.CENTER
            ),
            # 故障注入时间设置
            "fault_injection_time": ft.Slider(
                label="故障注入时间 (s)",
                min=0.0,
                max=config["simulation"]["duration"],
                value=config["simulation"].get("fault_injection_time", 0.0),
                divisions=10,
                width=150,
                on_change=self._on_slider_changed
            ),
            "fault_injection_time_value": ft.Text(
                value=f"{config['simulation'].get('fault_injection_time', 0.0):.1f}",
                width=50,
                text_align=ft.TextAlign.CENTER
            )
        }
        
        # 初始化状态
        self.save_button = None
        self.load_button = None
        self.apply_button = None
        self.reset_button = None
        
        # 日志记录
        self.logger = logging.getLogger(__name__)
        self.logger.info("[SUCCESS] 配置面板初始化完成")
    
    def build(self):
        def field(name, *, wide=False):
            control = self.fields[name]
            control.width = None
            control.col = {"xs": 12 if wide else 6, "md": 4}
            return control

        def slider(name, label):
            control = self.fields[name]
            control.width = None
            control.expand = True
            reading = self.fields[f"{name}_value"]
            reading.width = 38
            return ft.Column(
                [ft.Text(label, color=MUTED, size=12), ft.Row([control, reading], spacing=2)],
                spacing=0, col={"xs": 12, "md": 6},
            )

        settings = ft.ResponsiveRow([
            field("rotation_profile"),
            field("rotation_amplitude"),
            field("duration"),
            field("sample_rate"),
            field("temperature"),
        ], spacing=12, run_spacing=12)

        noise_and_fault = ft.ResponsiveRow([
            self.fields["noise_enabled"],
            slider("noise_level", "噪声水平"),
            field("fault_type", wide=True),
            slider("fault_severity", "故障严重程度"),
            slider("fault_injection_time", "故障注入时间 (s)"),
        ], spacing=12, run_spacing=10)
        self.fields["noise_enabled"].col = {"xs": 12, "md": 6}

        self._create_buttons()
        actions = ft.Row(
            [self.apply_button, self.save_button, self.load_button, self.reset_button],
            spacing=8, run_spacing=4, wrap=True,
        )
        return ft.ListView(
            padding=16, spacing=16,
            controls=[
                ft.Text("仿真配置", size=25, weight=ft.FontWeight.W_700, color=INK),
                ft.Container(
                    ft.Column([
                        ft.Text("输入工况", size=16, weight=ft.FontWeight.W_600, color=INK),
                        settings,
                        actions,
                    ], spacing=14),
                    bgcolor=SURFACE, padding=14,
                    border=ft.border.all(1, RULE), border_radius=8,
                ),
                ft.ExpansionTile(
                    title=ft.Text("噪声与故障", size=15, weight=ft.FontWeight.W_600, color=INK),
                    controls=[noise_and_fault], controls_padding=14, maintain_state=True,
                ),
                self._create_description_group(),
            ],
        )

    def _create_buttons(self):
        """
        创建操作按钮
        """
        # 保存按钮
        self.save_button = ft.ElevatedButton(
            text="保存配置",
            on_click=self._on_save_config,
            icon=ft.Icons.SAVE
        )
        
        # 加载按钮
        self.load_button = ft.ElevatedButton(
            text="加载配置",
            on_click=self._on_load_config,
            icon=ft.Icons.UPLOAD_FILE
        )
        
        # 应用按钮
        self.apply_button = ft.FilledButton(
            text="应用配置",
            on_click=self._on_apply_config,
            icon=ft.Icons.CHECK,
            bgcolor=SIGNAL
        )
        
        # 重置按钮
        self.reset_button = ft.OutlinedButton(
            text="重置",
            on_click=self._on_reset_config,
            icon=ft.Icons.REFRESH
        )
    
    def _on_save_config(self, e):
        """
        保存配置到文件
        """
        try:
            # 更新配置字典
            self._update_config_from_fields()
            
            # 保存到文件
            config_path = os.path.join(script_dir, "..", "config", "user_config.json")
            with open(config_path, "w") as f:
                json.dump(self.config, f, indent=2)
            
            # 显示成功消息
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text("配置已保存"),
                action="关闭"
            )
            self.page.snack_bar.open = True
            self.page.update()
            
            self.logger.info("[SUCCESS] 配置已保存到文件")
        except Exception as ex:
            # 显示错误消息
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text(f"保存配置失败: {ex}"),
                action="关闭",
                bgcolor=ft.Colors.RED
            )
            self.page.snack_bar.open = True
            self.page.update()
            
            self.logger.error(f"[ERROR] 保存配置失败: {ex}")
    
    def _on_load_config(self, e):
        """
        从文件加载配置
        """
        try:
            # 加载配置文件
            config_path = os.path.join(script_dir, "..", "config", "user_config.json")
            if os.path.exists(config_path):
                with open(config_path, "r") as f:
                    loaded_config = json.load(f)
                
                # 更新配置字典
                self.config.update(loaded_config)
                
                # 更新界面字段
                self._update_fields_from_config()
                
                # 显示成功消息
                self.page.snack_bar = ft.SnackBar(
                    content=ft.Text("配置已加载"),
                    action="关闭"
                )
                self.page.snack_bar.open = True
                self.page.update()
                
                self.logger.info("[SUCCESS] 配置已从文件加载")
            else:
                # 显示错误消息
                self.page.snack_bar = ft.SnackBar(
                    content=ft.Text("配置文件不存在"),
                action="关闭",
                bgcolor=ft.Colors.RED
                )
                self.page.snack_bar.open = True
                self.page.update()
                
                self.logger.warning("[WARNING] 配置文件不存在")
        except Exception as ex:
            # 显示错误消息
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text(f"加载配置失败: {ex}"),
                action="关闭",
                bgcolor=ft.Colors.RED
            )
            self.page.snack_bar.open = True
            self.page.update()
            
            self.logger.error(f"[ERROR] 加载配置失败: {ex}")
    
    def _on_apply_config(self, e):
        """
        应用当前配置到仿真控制器
        """
        try:
            # 更新配置字典
            self._update_config_from_fields()
            
            # 应用配置到仿真控制器
            self.simulation_controller.update_config(self.config)
            
            # 显示成功消息
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text("配置已应用"),
                action="关闭"
            )
            self.page.snack_bar.open = True
            self.page.update()
            
            self.logger.info("[SUCCESS] 配置已应用到仿真控制器")
        except Exception as ex:
            # 显示错误消息
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text(f"应用配置失败: {ex}"),
                action="关闭",
                bgcolor=ft.Colors.RED
            )
            self.page.snack_bar.open = True
            self.page.update()
            
            self.logger.error(f"[ERROR] 应用配置失败: {ex}")
    
    def _on_reset_config(self, e):
        """
        重置配置为默认值
        """
        try:
            # 加载默认配置
            default_config_path = os.path.join(script_dir, "..", "config", "default_config.json")
            with open(default_config_path, "r") as f:
                default_config = json.load(f)
            
            # 更新配置字典
            self.config.update(default_config)
            
            # 更新界面字段
            self._update_fields_from_config()
            
            # 应用配置到仿真控制器
            self.simulation_controller.update_config(self.config)
            
            # 显示成功消息
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text("配置已重置为默认值"),
                action="关闭"
            )
            self.page.snack_bar.open = True
            self.page.update()
            
            self.logger.info("[SUCCESS] 配置已重置为默认值")
        except Exception as ex:
            # 显示错误消息
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text(f"重置配置失败: {ex}"),
                action="关闭",
                bgcolor=ft.Colors.RED
            )
            self.page.snack_bar.open = True
            self.page.update()
            
            self.logger.error(f"[ERROR] 重置配置失败: {ex}")
    
    def _update_config_from_fields(self):
        """
        从界面字段更新配置字典
        """
        self.config["simulation"]["duration"] = float(self.fields["duration"].value)
        self.config["simulation"]["sample_rate"] = float(self.fields["sample_rate"].value)
        self.config["simulation"]["temperature"] = float(self.fields["temperature"].value)
        self.config["simulation"]["rotation_profile"] = self.fields["rotation_profile"].value
        self.config["simulation"]["rotation_amplitude"] = float(self.fields["rotation_amplitude"].value)
        self.config["simulation"]["noise_enabled"] = self.fields["noise_enabled"].value
        self.config["simulation"]["disturbances_enabled"] = self.fields["disturbances_enabled"].value
    
    def _update_fields_from_config(self):
        """
        从配置字典更新界面字段
        """
        self.fields["duration"].value = str(self.config["simulation"]["duration"])
        self.fields["sample_rate"].value = str(self.config["simulation"]["sample_rate"])
        self.fields["temperature"].value = str(self.config["simulation"]["temperature"])
        self.fields["rotation_profile"].value = self.config["simulation"]["rotation_profile"]
        self.fields["rotation_amplitude"].value = str(self.config["simulation"]["rotation_amplitude"])
        self.fields["noise_enabled"].value = self.config["simulation"]["noise_enabled"]
        self.fields["disturbances_enabled"].value = self.config["simulation"]["disturbances_enabled"]
        
        # 更新页面
        self.page.update()
    
    def _on_noise_toggled(self, e):
        """
        处理噪声启用/禁用切换
        """
        # 启用或禁用噪声水平滑块
        self.fields["noise_level"].disabled = not self.fields["noise_enabled"].value
        # 更新页面
        self.page.update()
    
    def _on_slider_changed(self, e):
        """
        处理滑块值变化，更新数值显示
        """
        # 更新噪声水平数值
        if hasattr(e.control, 'label') and e.control.label == "噪声水平":
            self.fields["noise_level_value"].value = f"{e.control.value:.1f}"
        # 更新故障严重程度数值
        elif hasattr(e.control, 'label') and e.control.label == "故障严重程度":
            self.fields["fault_severity_value"].value = f"{e.control.value:.1f}"
        # 更新故障注入时间数值
        elif hasattr(e.control, 'label') and e.control.label == "故障注入时间 (s)":
            self.fields["fault_injection_time_value"].value = f"{e.control.value:.1f}"
        # 更新页面
        self.page.update()
    
    def _update_config_from_fields(self):
        """
        从界面字段更新配置字典
        """
        # 更新仿真时长
        duration = float(self.fields["duration"].value)
        self.config["simulation"]["duration"] = duration
        
        # 更新其他仿真参数
        self.config["simulation"]["sample_rate"] = float(self.fields["sample_rate"].value)
        self.config["simulation"]["temperature"] = float(self.fields["temperature"].value)
        self.config["simulation"]["rotation_profile"] = self.fields["rotation_profile"].value
        self.config["simulation"]["rotation_amplitude"] = float(self.fields["rotation_amplitude"].value)
        self.config["simulation"]["noise_enabled"] = self.fields["noise_enabled"].value
        self.config["simulation"]["noise_level"] = self.fields["noise_level"].value
        self.config["simulation"]["fault_type"] = self.fields["fault_type"].value
        self.config["simulation"]["fault_severity"] = self.fields["fault_severity"].value
        self.config["simulation"]["fault_injection_time"] = self.fields["fault_injection_time"].value
        
        # 当仿真时长变化时，更新故障注入时间滑块的最大值
        self.fields["fault_injection_time"].max = duration
        self.fields["fault_injection_time"].update()
    
    def _update_fields_from_config(self):
        """
        从配置字典更新界面字段
        """
        self.fields["duration"].value = str(self.config["simulation"]["duration"])
        self.fields["sample_rate"].value = str(self.config["simulation"]["sample_rate"])
        self.fields["temperature"].value = str(self.config["simulation"]["temperature"])
        self.fields["rotation_profile"].value = self.config["simulation"]["rotation_profile"]
        self.fields["rotation_amplitude"].value = str(self.config["simulation"]["rotation_amplitude"])
        self.fields["noise_enabled"].value = self.config["simulation"]["noise_enabled"]
        self.fields["noise_level"].value = self.config["simulation"].get("noise_level", 0.5)
        self.fields["noise_level_value"].value = f"{self.config['simulation'].get('noise_level', 0.5):.1f}"
        self.fields["noise_level"].disabled = not self.config["simulation"]["noise_enabled"]
        self.fields["fault_type"].value = self.config["simulation"].get("fault_type", "none")
        self.fields["fault_severity"].value = self.config["simulation"].get("fault_severity", 0.5)
        self.fields["fault_severity_value"].value = f"{self.config['simulation'].get('fault_severity', 0.5):.1f}"
        # 更新故障注入时间滑块的最大值（根据仿真时长）
        duration = self.config["simulation"]["duration"]
        self.fields["fault_injection_time"].max = duration
        self.fields["fault_injection_time"].value = self.config["simulation"].get("fault_injection_time", 0.0)
        self._update_hardware_reference()
        self.fields["fault_injection_time_value"].value = f"{self.config['simulation'].get('fault_injection_time', 0.0):.1f}"
        # 实时更新滑块最大值，确保与仿真时长同步
        self.fields["fault_injection_time"].update()
        
        # 更新页面
        self.page.update()
    
    def _create_description_group(self):
        self.hardware_reference = ft.Text(size=13, color=MUTED, selectable=True)
        self._update_hardware_reference()
        return ft.ExpansionTile(
            title=ft.Text("配置文件中的硬件参数", size=15, weight=ft.FontWeight.W_600, color=INK),
            controls=[self.hardware_reference],
            expanded_cross_axis_alignment=ft.CrossAxisAlignment.START,
            controls_padding=14,
        )

    def _update_hardware_reference(self):
        hardware = self.config["laser_gyro"]
        self.hardware_reference.value = (
            f"腔长 {hardware['cavity_length']:g} m\n"
            f"激光波长 {hardware['laser_wavelength'] * 1e9:g} nm\n"
            f"反射镜反射率 {hardware['mirror_reflectivity']:g}\n"
            f"探测器响应度 {hardware['detector_responsivity']:g}\n"
            f"前置放大器增益 {hardware['preamp_gain']:g}"
        )

    def update_config(self, new_config: Dict[str, Any]):
        """
        更新配置
        
        Args:
            new_config: 新的仿真配置
        """
        self.config.update(new_config)
        self._update_fields_from_config()
        self.logger.info("[SUCCESS] 配置面板已更新")
