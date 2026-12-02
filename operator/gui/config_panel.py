#!/usr/bin/env python3
"""
激光陀螺仿真配置面板

该模块负责创建激光陀螺仿真的配置界面，允许用户设置仿真参数。
"""

import os
import sys
import logging
import json
import copy
import flet as ft
from typing import Dict, Any, List

from gyro_config import validate_simulation_config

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
                label="旋转剖面",
                options=[
                    ft.dropdown.Option("sine"),
                    ft.dropdown.Option("step"),
                    ft.dropdown.Option("ramp"),
                    ft.dropdown.Option("random")
                ],
                value=config["simulation"]["rotation_profile"],
                width=200
            ),
            "rotation_amplitude": ft.TextField(label="旋转幅度 (rad/s)", value=str(config["simulation"]["rotation_amplitude"]), width=200),
            "cavity_length": ft.TextField(label="腔长 (m)", value=str(config["laser_gyro"]["cavity_length"]), width=200),
            "laser_wavelength": ft.TextField(label="激光波长 (nm)", value=str(config["laser_gyro"]["laser_wavelength"] * 1e9), width=200),
            "cavity_area": ft.TextField(label="腔面积 (m²)", value=str(config["laser_gyro"].get("cavity_area", 0.028)), width=200),
            "cavity_perimeter": ft.TextField(label="腔周长 (m)", value=str(config["laser_gyro"].get("cavity_perimeter", 0.6)), width=200),
            "cavity_finesse": ft.TextField(label="腔精细度", value=str(config["laser_gyro"].get("cavity_finesse", 1000)), width=200),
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
        """
        构建配置面板界面
        """
        # 创建仿真参数分组
        simulation_group = ft.Container(
            content=ft.Column(
                [
                    ft.Text("仿真参数", size=16, weight=ft.FontWeight.BOLD),
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    self.fields["duration"],
                                    self.fields["sample_rate"],
                                    self.fields["temperature"]
                                ],
                                spacing=10
                            ),
                            ft.Column(
                                [
                                    self.fields["rotation_profile"],
                                    self.fields["rotation_amplitude"]
                                ],
                                spacing=10
                            )
                        ],
                        spacing=20
                    )
                ],
                spacing=10
            ),
            padding=ft.padding.all(10),
            bgcolor=ft.Colors.GREY_50,
            border_radius=ft.border_radius.all(5)
        )
        
        # 创建故障和噪声参数分组
        fault_noise_group = ft.Container(
            content=ft.Column(
                [
                    ft.Text("故障与噪声设置", size=16, weight=ft.FontWeight.BOLD),
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    self.fields["noise_enabled"],
                                    ft.Row(
                                        [
                                            self.fields["noise_level"],
                                            self.fields["noise_level_value"]
                                        ],
                                        alignment=ft.MainAxisAlignment.START,
                                        spacing=5
                                    )
                                ],
                                spacing=10
                            ),
                            ft.Column(
                                [
                                    self.fields["fault_type"],
                                    ft.Row(
                                        [
                                            self.fields["fault_severity"],
                                            self.fields["fault_severity_value"]
                                        ],
                                        alignment=ft.MainAxisAlignment.START,
                                        spacing=5
                                    ),
                                    ft.Row(
                                        [
                                            self.fields["fault_injection_time"],
                                            self.fields["fault_injection_time_value"]
                                        ],
                                        alignment=ft.MainAxisAlignment.START,
                                        spacing=5
                                    )
                                ],
                                spacing=10
                            )
                        ],
                        spacing=20
                    )
                ],
                spacing=10
            ),
            padding=ft.padding.all(10),
            bgcolor=ft.Colors.GREY_50,
            border_radius=ft.border_radius.all(5),
            margin=ft.margin.only(top=10)
        )
        
        # 创建激光陀螺参数分组
        laser_gyro_group = ft.Container(
            content=ft.Column(
                [
                    ft.Text("激光陀螺参数", size=16, weight=ft.FontWeight.BOLD),
                    ft.Text("(高级配置)", size=12, color=ft.Colors.GREY_600),
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    self.fields["cavity_length"],
                                    self.fields["laser_wavelength"],
                                    self.fields["cavity_area"],
                                    self.fields["cavity_perimeter"],
                                    self.fields["cavity_finesse"],
                                    ft.TextField(label="反射镜反射率（暂未接入系统级求解）", value=str(self.config["laser_gyro"]["mirror_reflectivity"]), width=200, disabled=True),
                                    ft.TextField(label="探测器响应度（暂未接入系统级求解）", value=str(self.config["laser_gyro"]["detector_responsivity"]), width=200, disabled=True),
                                    ft.TextField(label="前置放大器增益（暂未接入系统级求解）", value=str(self.config["laser_gyro"]["preamp_gain"]), width=200, disabled=True)
                                ],
                                spacing=10
                            ),
                            ft.Column(
                                [
                                    ft.TextField(label="探测器响应度", value=str(self.config["laser_gyro"]["detector_responsivity"]), width=200),
                                    ft.TextField(label="前置放大器增益", value=str(self.config["laser_gyro"]["preamp_gain"]), width=200)
                                ],
                                spacing=10
                            )
                        ],
                        spacing=20
                    )
                ],
                spacing=10
            ),
            padding=ft.padding.all(10),
            bgcolor=ft.Colors.GREY_50,
            border_radius=ft.border_radius.all(5),
            margin=ft.margin.only(top=10)
        )
        
        # 创建按钮组
        self._create_buttons()
        button_group = ft.Row(
            [
                self.save_button,
                self.load_button,
                self.apply_button,
                self.reset_button
            ],
            spacing=10,
            alignment=ft.MainAxisAlignment.END
        )
        
        # 创建参数说明区域
        description_group = self._create_description_group()
        
        # 创建主布局
        main_layout = ft.Row(
            [
                ft.Column(
                    [
                        simulation_group,
                        fault_noise_group,
                        laser_gyro_group,
                        button_group
                    ],
                    expand=True,
                    spacing=10
                ),
                description_group
            ],
            expand=True,
            spacing=10
        )
        
        return main_layout
    
    def _create_buttons(self):
        """
        创建操作按钮
        """
        # 保存按钮
        self.save_button = ft.ElevatedButton(
            content="保存配置",
            on_click=self._on_save_config,
            icon=ft.Icons.SAVE
        )
        
        # 加载按钮
        self.load_button = ft.ElevatedButton(
            content="加载配置",
            on_click=self._on_load_config,
            icon=ft.Icons.UPLOAD_FILE
        )
        
        # 应用按钮
        self.apply_button = ft.ElevatedButton(
            content="应用配置",
            on_click=self._on_apply_config,
            icon=ft.Icons.CHECK,
            bgcolor=ft.Colors.GREEN
        )
        
        # 重置按钮
        self.reset_button = ft.OutlinedButton(
            content="重置",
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
                validated_config = validate_simulation_config(loaded_config)
                self.config.clear()
                self.config.update(validated_config)
                self.simulation_controller.update_config(self.config)
                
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
        """Validate the complete candidate config before applying any mutation."""
        candidate = copy.deepcopy(self.config)
        simulation = candidate.setdefault("simulation", {})
        simulation.update(
            {
                "duration": self.fields["duration"].value,
                "sample_rate": self.fields["sample_rate"].value,
                "temperature": self.fields["temperature"].value,
                "rotation_profile": self.fields["rotation_profile"].value,
                "rotation_amplitude": self.fields["rotation_amplitude"].value,
                "noise_enabled": self.fields["noise_enabled"].value,
                "disturbances_enabled": self.fields["disturbances_enabled"].value,
                "noise_level": self.fields["noise_level"].value,
                "fault_type": self.fields["fault_type"].value,
                "fault_severity": self.fields["fault_severity"].value,
                "fault_injection_time": self.fields["fault_injection_time"].value,
            }
        )
        laser = candidate.setdefault("laser_gyro", {})
        laser.update({
            "cavity_length": self.fields["cavity_length"].value,
            "laser_wavelength": float(self.fields["laser_wavelength"].value) * 1e-9,
            "cavity_area": self.fields["cavity_area"].value,
            "cavity_perimeter": self.fields["cavity_perimeter"].value,
            "cavity_finesse": self.fields["cavity_finesse"].value,
        })
        validated = validate_simulation_config(candidate)
        self.config.clear()
        self.config.update(validated)

        duration = self.config["simulation"]["duration"]
        injection_time = min(self.config["simulation"]["fault_injection_time"], duration)
        self.fields["fault_injection_time"].max = duration
        self.fields["fault_injection_time"].value = injection_time
        self.fields["fault_injection_time_value"].value = f"{injection_time:.1f}"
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
        self.fields["cavity_length"].value = str(self.config["laser_gyro"]["cavity_length"])
        self.fields["laser_wavelength"].value = str(self.config["laser_gyro"]["laser_wavelength"] * 1e9)
        self.fields["cavity_area"].value = str(self.config["laser_gyro"].get("cavity_area", 0.028))
        self.fields["cavity_perimeter"].value = str(self.config["laser_gyro"].get("cavity_perimeter", 0.6))
        self.fields["cavity_finesse"].value = str(self.config["laser_gyro"].get("cavity_finesse", 1000))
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
        self.fields["fault_injection_time_value"].value = f"{self.config['simulation'].get('fault_injection_time', 0.0):.1f}"
        # 实时更新滑块最大值，确保与仿真时长同步
        self.fields["fault_injection_time"].update()
        
        # 更新页面
        self.page.update()
    
    def _create_description_group(self):
        """
        创建参数说明区域
        """
        # 参数说明内容
        descriptions = {
            "仿真时长": "仿真总时长，单位秒。必须大于 0；与采样率的乘积决定总采样点数。",
            "采样率": "每秒采样次数，单位 Hz。仿真总采样点数不得超过 2,000,000，以限制内存占用。",
            "环境温度": "仿真环境温度，单位 °C；不能低于绝对零度。",
            "旋转剖面": "选择正弦、阶跃、斜坡或随机旋转输入。",
            "旋转幅度": "输入旋转速率幅值，单位 rad/s；当前配置要求非负。",
            "噪声水平": "按比例调节白噪声、1/f噪声和布朗噪声幅值。值越大，随机噪声越强。范围：0.1-1.0",
            "故障类型": "选择一种已实现的故障模式；当前支持9种故障，另有无故障工况。",
            "故障严重程度": "调节故障影响程度，值越大，故障影响越明显。范围：0.1-1.0",
            "故障注入时间": "设置故障开始注入的时间点，范围从0到仿真时长。单位：秒。",
            "腔长": "激光谐振腔的几何长度，单位 m。已传入腔体参数对象；当前萨格纳克频移公式由面积、周长和波长决定，不直接使用腔长。",
            "腔面积": "环形光路包围面积，单位 m²，直接参与萨格纳克频移计算。",
            "腔周长": "环形光路周长，单位 m，直接参与萨格纳克频移计算。",
            "腔精细度": "谐振腔精细度，参与当前模型的灵敏度/误差调整。",
            "激光波长": "激光波长，单位 nm，直接参与萨格纳克频移计算。",
            "反射镜反射率": "激光谐振腔反射镜的反射率，影响腔的精细度",
            "探测器响应度": "光电探测器的响应度，影响信号检测灵敏度",
            "前置放大器增益": "前置放大器的增益，影响信号放大倍数"
        }
        
        # 创建说明控件
        description_controls = []
        for param, desc in descriptions.items():
            description_controls.append(
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(param, size=14, weight=ft.FontWeight.BOLD),
                            ft.Text(desc, size=12, color=ft.Colors.GREY_600)
                        ],
                        spacing=5
                    ),
                    padding=ft.padding.all(10),
                    bgcolor=ft.Colors.GREY_50,
                    border_radius=ft.border_radius.all(5),
                    margin=ft.margin.only(bottom=10)
                )
            )
        
        # 创建说明面板
        description_panel = ft.Container(
            content=ft.Column(
                [
                    ft.Text("参数说明", size=16, weight=ft.FontWeight.BOLD),
                    ft.Divider(height=1),
                    *description_controls
                ],
                spacing=10
            ),
            width=300,
            padding=ft.padding.all(10),
            bgcolor=ft.Colors.GREY_100,
            border_radius=ft.border_radius.all(5)
        )
        
        return description_panel
    
    def update_config(self, new_config: Dict[str, Any]):
        """
        更新配置
        
        Args:
            new_config: 新的仿真配置
        """
        self.config.update(new_config)
        self._update_fields_from_config()
        self.logger.info("[SUCCESS] 配置面板已更新")
