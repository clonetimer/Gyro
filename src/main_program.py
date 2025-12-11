"""交互仿真界面主程序

该模块实现了一个直观易用的交互仿真界面，用于陀螺仪仿真的配置、控制和可视化。
界面包含陀螺仪选择、故障注入、仿真配置、仿真控制、实时可视化和仿真日志等功能。
"""

import sys
import os

# 添加项目根目录到 Python 路径，确保能找到interface模块
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import flet as ft
import threading
import time
from typing import List, Dict, Any
from datetime import datetime
from interface.base import App, Page
from interface.components import (
    Button, IconButton, FloatingActionButton,
    Input, TextField, NumericInput, Slider, Checkbox, Switch,
    Dropdown, RadioGroup,
    DataTable,
    Container, Card, Column, Row,
    Text,
    ProgressBar, CircularProgress,
    LineChart, BarChart
)
from interface.utils import ConfigManager, config_manager
from interface.events import EventBus, event_bus, subscribe, publish

class GyroSimulationApp:
    """陀螺仪仿真应用类
    
    该类实现了陀螺仪仿真的交互界面，包括：
    1. 陀螺仪选择界面
    2. 故障注入功能
    3. 仿真任务配置
    4. 仿真控制（启动/暂停/中止）
    5. 实时仿真可视化
    6. 仿真日志系统
    7. 仿真回放功能
    """
    
    def __init__(self, page: Page):
        """初始化仿真应用
        
        Args:
            page: Flet Page对象
        """
        self.page = page
        self.is_simulation_running = False
        self.is_simulation_paused = False
        self.simulation_thread = None
        self.simulation_data = []
        self.logs = []
        # 仿真结果保存路径
        self.RESULTS_DIR = "d:/Project/py/Gyro/results"
        self.simulation_id = None
        
        # 初始化界面组件
        self.init_components()
        
        # 布局界面
        self.layout()
        
        # 绑定事件
        self.bind_events()
    
    def init_components(self):
        """初始化界面组件"""
        # 1. 陀螺仪选择界面
        self.gyro_dropdown = Dropdown(
            label="选择陀螺仪型号",
            options=[
                ("gyro1", "陀螺仪型号1"),
                ("gyro2", "陀螺仪型号2"),
                ("gyro3", "陀螺仪型号3")
            ],
            value="gyro1"
        )
        
        # 2. 故障注入功能
        # 保存故障注入组件为实例变量，以便后续访问
        self.drift_checkbox = Checkbox(label="陀螺仪漂移", value=False)
        self.drift_input = Input(label="漂移量", value="0.0")
        
        self.bias_checkbox = Checkbox(label="陀螺仪偏差", value=False)
        self.bias_input = Input(label="偏差值", value="0.0")
        
        self.noise_checkbox = Checkbox(label="陀螺仪噪声", value=False)
        self.noise_input = Input(label="噪声强度", value="0.1")
        
        self.fault_injection_panel = Column(
            spacing=10,
            controls=[
                Row(
                    controls=[
                        self.drift_checkbox,
                        self.drift_input
                    ]
                ),
                Row(
                    controls=[
                        self.bias_checkbox,
                        self.bias_input
                    ]
                ),
                Row(
                    controls=[
                        self.noise_checkbox,
                        self.noise_input
                    ]
                ),
                Button(text="应用故障", on_click=self.apply_faults)
            ]
        )
        
        # 3. 仿真任务配置
        # 创建并保存仿真参数输入组件为实例变量
        self.duration_input = Input(label="秒", value="60", width=100)
        self.sample_rate_input = Input(label="Hz", value="100", width=100)
        self.temperature_input = Input(label="°C", value="25", width=100)
        self.voltage_input = Input(label="V", value="5.0", width=100)
        
        self.simulation_config_panel = Column(
            spacing=10,
            controls=[
                Row(
                    controls=[
                        Text("仿真时长:"),
                        self.duration_input,
                        Text("采样率:"),
                        self.sample_rate_input
                    ]
                ),
                Row(
                    controls=[
                        Text("温度:"),
                        self.temperature_input,
                        Text("电压:"),
                        self.voltage_input
                    ]
                ),
                Button(text="保存配置", on_click=self.save_config),
                Button(text="加载配置", on_click=self.load_config)
            ]
        )
        
        # 4. 仿真控制
        self.start_button = Button(
            text="启动仿真",
            on_click=self.start_simulation,
            color="white",
            bgcolor="green"
        )
        
        self.pause_button = Button(
            text="暂停仿真",
            on_click=self.pause_simulation,
            color="white",
            bgcolor="orange"
        )
        
        self.abort_button = Button(
            text="中止仿真",
            on_click=self.abort_simulation,
            color="white",
            bgcolor="red"
        )
        
        self.simulation_controls = Row(
            spacing=10,
            controls=[
                self.start_button,
                self.pause_button,
                self.abort_button
            ]
        )
        
        # 5. 实时仿真可视化
        self.real_time_chart = LineChart(
            width=800,
            height=400,
            title="实时仿真数据",
            xlabel="时间(s)",
            ylabel="陀螺仪输出"
        )
        
        self.status_bar = ProgressBar(
            value=0,
            width=800,
            label="仿真进度"
        )
        
        # 添加实时仿真时间显示
        self.simulation_time = Text(
            value="00:00:00.000",
            size=24,
            weight="bold",
            color="blue"
        )
        self.start_time = None
        
        # 6. 仿真日志系统
        self.log_container = Container(
            content=ft.ListView(
                controls=[],
                height=200,
                spacing=5
            ),
            border=ft.border.all(1, ft.Colors.GREY_300),
            border_radius=5,
            padding=10
        )
        
        # 7. 仿真回放功能
        # 创建文件选择器
        self.file_picker = ft.FilePicker()
        
        # 创建选择文件输入框
        self.replay_file_input = Input(label="选择回放文件", width=300)
        
        self.replay_panel = Column(
            spacing=10,
            controls=[
                Row(
                    controls=[
                        self.replay_file_input,
                        Button(text="浏览", on_click=self.browse_replay_file)
                    ]
                ),
                Row(
                    controls=[
                        Button(text="加载数据", on_click=self.load_replay_data),
                        Button(text="开始回放", on_click=self.start_replay),
                        Button(text="停止回放", on_click=self.stop_replay)
                    ]
                )
            ]
        )
    
    def layout(self):
        """布局界面组件"""
        # 设置页面标题
        self.page.title = "陀螺仪仿真系统"
        
        # 设置文件选择器的结果处理程序
        def on_file_picked(e):
            if e.files:
                file_path = e.files[0].path
                self.replay_file_input._properties["value"] = file_path
                # 更新输入框显示
                self.replay_file_input.update()
                self.log(f"已选择文件: {file_path}")
        
        self.file_picker.on_result = on_file_picked
        
        # 创建主容器，使用原生Flet控件而不是自定义Container
        main_container = ft.Container(
            expand=True,
            padding=20,
            content=ft.Column(
                expand=True,
                spacing=20,
                controls=[
                    # 顶部标题和时间显示
                    ft.Row(
                        controls=[
                            Text("陀螺仪仿真系统", size=28, weight="bold").build(),
                            ft.Container(
                                content=self.simulation_time.build(),
                                expand=True,
                                alignment=ft.alignment.center_right
                            )
                        ]
                    ),
                    
                    # 选项卡控件
                    ft.Tabs(
                        expand=True,
                        tabs=[
                            # 仿真控制选项卡
                            ft.Tab(
                                text="仿真控制",
                                content=ft.Column(
                                    expand=True,
                                    spacing=20,
                                    controls=[
                                        Card(title="陀螺仪选择", content=self.gyro_dropdown).build(),
                                        self.simulation_controls.build(),
                                        self.status_bar.build(),
                                        self.real_time_chart.build(),
                                        Card(title="仿真日志", content=self.log_container).build()
                                    ]
                                )
                            ),
                            # 故障注入选项卡
                            ft.Tab(
                                text="故障注入",
                                content=ft.Column(
                                    spacing=20,
                                    controls=[
                                        Card(
                                            title="故障注入配置",
                                            content=self.fault_injection_panel
                                        ).build()
                                    ]
                                )
                            ),
                            # 仿真配置选项卡
                            ft.Tab(
                                text="仿真配置",
                                content=ft.Column(
                                    spacing=20,
                                    controls=[
                                        Card(
                                            title="仿真参数设置",
                                            content=self.simulation_config_panel
                                        ).build()
                                    ]
                                )
                            ),
                            # 仿真回放选项卡
                            ft.Tab(
                                text="仿真回放",
                                content=ft.Column(
                                    spacing=20,
                                    controls=[
                                        Card(
                                            title="仿真数据回放",
                                            content=self.replay_panel
                                        ).build()
                                    ]
                                )
                            )
                        ]
                    )
                ]
            )
        )
        
        # 添加布局到页面
        self.page.add(main_container, self.file_picker)
    
    def bind_events(self):
        """绑定事件处理函数"""
        # 订阅仿真数据更新事件
        subscribe("simulation_data_update", self.update_simulation_chart)
        # 订阅仿真状态更新事件
        subscribe("simulation_status_update", self.update_simulation_status)
        # 订阅日志更新事件
        subscribe("log_update", self.update_log)
    
    def start_simulation(self, e):
        """启动仿真"""
        print("启动仿真按钮被点击")
        self.is_simulation_running = True
        self.is_simulation_paused = False
        self.start_time = time.time()  # 记录开始时间
        self.simulation_id = datetime.now().strftime("%Y%m%d_%H%M%S")  # 生成仿真ID
        self.log("仿真已启动")
        
        # 重置仿真数据
        self.simulation_data = []
        
        # 更新按钮状态
        self.start_button._properties["disabled"] = True
        self.pause_button._properties["disabled"] = False
        self.abort_button._properties["disabled"] = False
        
        # 启动仿真线程
        self.simulation_thread = threading.Thread(target=self.simulation_loop)
        self.simulation_thread.daemon = True
        self.simulation_thread.start()
        
        # 启动时间更新线程
        self.time_thread = threading.Thread(target=self.update_simulation_time)
        self.time_thread.daemon = True
        self.time_thread.start()
    
    def pause_simulation(self, e):
        """暂停仿真"""
        print("暂停/继续仿真按钮被点击")
        self.is_simulation_paused = not self.is_simulation_paused
        status = "暂停" if self.is_simulation_paused else "继续"
        self.log(f"仿真已{status}")
        
        # 更新按钮文本
        new_text = "继续仿真" if self.is_simulation_paused else "暂停仿真"
        self.pause_button._properties["text"] = new_text
        
        # 直接更新按钮控件的text属性（如果控件已构建）
        if hasattr(self.pause_button, '_built_control') and self.pause_button._built_control:
            self.pause_button._built_control.text = new_text
            try:
                self.pause_button._built_control.update()
            except AssertionError:
                # 控件尚未添加到页面，跳过update调用
                pass
        
        # 调用组件的update方法
        self.pause_button.update()
        # 调用页面的update方法，确保界面更新
        self.page.update()
    
    def update_simulation_time(self):
        """更新仿真时间显示"""
        while self.is_simulation_running:
            if self.start_time is not None and not self.is_simulation_paused:
                # 计算经过的时间
                elapsed = time.time() - self.start_time
                # 格式化时间为 HH:MM:SS.FFF 格式
                hours, remainder = divmod(elapsed, 3600)
                minutes, seconds = divmod(remainder, 60)
                milliseconds = int((seconds - int(seconds)) * 1000)
                time_str = f"{int(hours):02d}:{int(minutes):02d}:{int(seconds):02d}.{milliseconds:03d}"
                
                # 直接更新Text控件的value属性
                if hasattr(self.simulation_time, '_built_control') and self.simulation_time._built_control:
                    self.simulation_time._built_control.value = time_str
                    # 调用Flet控件的update方法
                    try:
                        self.simulation_time._built_control.update()
                    except AssertionError:
                        # 控件尚未添加到页面，跳过update调用
                        pass
                
                # 同时更新_properties字典
                self.simulation_time._properties["value"] = time_str
                
                # 调用组件的update方法
                self.simulation_time.update()
                # 调用页面的update方法，确保界面更新
                self.page.update()
            time.sleep(0.05)  # 更新频率为20Hz
        
        # 仿真结束时重置时间显示
        if hasattr(self.simulation_time, '_built_control') and self.simulation_time._built_control:
            self.simulation_time._built_control.value = "00:00:00.000"
            try:
                self.simulation_time._built_control.update()
            except AssertionError:
                # 控件尚未添加到页面，跳过update调用
                pass
        self.simulation_time._properties["value"] = "00:00:00.000"
        self.simulation_time.update()
        self.page.update()
    
    def abort_simulation(self, e):
        """中止仿真"""
        print("中止仿真按钮被点击")
        self.is_simulation_running = False
        self.log("仿真已中止")
        
        # 更新按钮状态
        self.start_button._properties["disabled"] = False
        self.pause_button._properties["disabled"] = True
        self.abort_button._properties["disabled"] = True
    
    def simulation_loop(self):
        """仿真循环"""
        start_time = time.time()
        current_time = 0
        simulation_duration = 60  # 秒
        sample_rate = 100  # Hz
        sample_interval = 1 / sample_rate
        
        x_data = []
        y_data = []
        
        while self.is_simulation_running and current_time < simulation_duration:
            if not self.is_simulation_paused:
                # 模拟陀螺仪数据
                current_time = time.time() - start_time
                gyro_output = self.generate_gyro_data(current_time)
                
                # 更新数据
                x_data.append(current_time)
                y_data.append(gyro_output)
                
                # 保存仿真数据
                self.simulation_data.append({
                    "time": current_time,
                    "output": gyro_output,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
                })
                
                # 保留最近100个数据点用于图表显示
                if len(x_data) > 100:
                    x_data = x_data[-100:]
                    y_data = y_data[-100:]
                
                # 发布数据更新事件
                publish("simulation_data_update", x_data, y_data)
                
                # 发布状态更新事件
                progress = current_time / simulation_duration
                publish("simulation_status_update", progress)
            
            # 等待下一个采样周期
            time.sleep(sample_interval)
        
        # 仿真结束
        self.is_simulation_running = False
        publish("simulation_status_update", 1.0)
        self.log("仿真已完成")
        
        # 保存仿真数据到文件
        self.save_simulation_data()
        
        # 更新按钮状态
        self.start_button._properties["disabled"] = False
        self.pause_button._properties["disabled"] = True
        self.abort_button._properties["disabled"] = True
        
    def save_simulation_data(self):
        """保存仿真数据到结果目录"""
        if not self.simulation_data:
            return
        
        import os
        import json
        import csv
        
        # 确保结果目录存在
        os.makedirs(self.RESULTS_DIR, exist_ok=True)
        
        # 保存为JSON格式
        json_file = os.path.join(self.RESULTS_DIR, f"simulation_{self.simulation_id}.json")
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump({
                "simulation_id": self.simulation_id,
                "gyro_type": self.gyro_dropdown._properties["value"],
                "config": {
                    "sample_rate": 100,
                    "duration": 60,
                    "temperature": 25,
                    "voltage": 5.0
                },
                "data": self.simulation_data
            }, f, ensure_ascii=False, indent=2)
        
        # 保存为CSV格式
        csv_file = os.path.join(self.RESULTS_DIR, f"simulation_{self.simulation_id}.csv")
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["time", "output", "timestamp"])
            writer.writeheader()
            for row in self.simulation_data:
                writer.writerow(row)
        
        self.log(f"仿真数据已保存到 {self.RESULTS_DIR}")
    
    def generate_gyro_data(self, time: float) -> float:
        """生成模拟陀螺仪数据
        
        Args:
            time: 当前时间
            
        Returns:
            float: 模拟的陀螺仪输出
        """
        # 生成简单的正弦波数据，模拟陀螺仪输出
        import math
        import numpy as np
        
        # 基础信号
        gyro_output = math.sin(time) + 0.1 * math.sin(10 * time)  # 主信号 + 高频噪声
        
        # 应用故障配置
        if hasattr(self, 'faults'):
            # 应用漂移故障
            if 'drift' in self.faults:
                gyro_output += self.faults['drift'] * time
            
            # 应用偏差故障
            if 'bias' in self.faults:
                gyro_output += self.faults['bias']
            
            # 应用噪声故障
            if 'noise' in self.faults:
                gyro_output += np.random.normal(0, self.faults['noise'])
        
        return gyro_output
    
    def update_simulation_chart(self, x_data: List[float], y_data: List[float]):
        """更新仿真图表"""
        self.real_time_chart.update_chart(x_data, y_data)
        self.real_time_chart.update()
        self.page.update()
    
    def update_simulation_status(self, progress: float):
        """更新仿真状态"""
        # 直接更新ProgressBar控件的value属性
        if hasattr(self.status_bar, '_built_control') and self.status_bar._built_control:
            self.status_bar._built_control.value = progress
            # 调用Flet控件的update方法
            try:
                self.status_bar._built_control.update()
            except AssertionError:
                # 控件尚未添加到页面，跳过update调用
                pass
        
        # 同时更新_properties字典
        self.status_bar._properties["value"] = progress
        
        # 调用组件的update方法
        self.status_bar.update()
        # 调用页面的update方法，确保界面更新
        self.page.update()
    
    def apply_faults(self, e):
        """应用故障配置"""
        print("应用故障按钮被点击")
        # 初始化故障配置字典
        faults = {}
        
        # 获取各故障组件的值
        if self.drift_checkbox._properties["value"]:
            try:
                drift_value = float(self.drift_input._properties["value"])
                faults["drift"] = drift_value
            except ValueError:
                self.log("漂移量输入值无效，已忽略")
        
        if self.bias_checkbox._properties["value"]:
            try:
                bias_value = float(self.bias_input._properties["value"])
                faults["bias"] = bias_value
            except ValueError:
                self.log("偏差值输入值无效，已忽略")
        
        if self.noise_checkbox._properties["value"]:
            try:
                noise_value = float(self.noise_input._properties["value"])
                faults["noise"] = noise_value
            except ValueError:
                self.log("噪声强度输入值无效，已忽略")
        
        # 保存故障配置
        self.faults = faults
        
        # 记录日志
        if faults:
            self.log(f"已应用故障配置: {faults}")
        else:
            self.log("未应用任何故障配置")
    
    def save_config(self, e):
        """保存仿真配置"""
        print("保存配置按钮被点击")
        import os
        # 配置文件保存路径
        CONFIG_DIR = "d:/Project/py/Gyro/config"
        
        # 确保配置目录存在
        os.makedirs(CONFIG_DIR, exist_ok=True)
        
        # 获取当前仿真参数值
        duration = int(self.duration_input._properties.get("value", "60"))
        sample_rate = int(self.sample_rate_input._properties.get("value", "100"))
        temperature = float(self.temperature_input._properties.get("value", "25"))
        voltage = float(self.voltage_input._properties.get("value", "5.0"))
        
        config = {
            "gyro_type": self.gyro_dropdown._properties["value"],
            "simulation": {
                "duration": duration,
                "sample_rate": sample_rate,
                "temperature": temperature,
                "voltage": voltage
            }
        }
        
        # 保存配置到指定路径
        config_file = os.path.join(CONFIG_DIR, "simulation_config.json")
        config_manager.set_all(config)
        config_manager.save(config_file)
        self.log(f"配置已保存到 {CONFIG_DIR}")
    
    def load_config(self, e):
        """加载仿真配置"""
        print("加载配置按钮被点击")
        import os
        # 配置文件加载路径
        CONFIG_DIR = "d:/Project/py/Gyro/config"
        
        try:
            config_file = os.path.join(CONFIG_DIR, "simulation_config.json")
            print(f"正在从 {config_file} 加载配置")
            config = config_manager.load(config_file)
            print(f"加载到的配置: {config}")
            
            # 更新下拉控件的值
            gyro_type = config.get("gyro_type", "gyro1")
            self.gyro_dropdown._properties["value"] = gyro_type
            
            # 直接更新下拉控件的value属性（如果控件已构建）
            if hasattr(self.gyro_dropdown, '_built_control') and self.gyro_dropdown._built_control:
                self.gyro_dropdown._built_control.value = gyro_type
                try:
                    self.gyro_dropdown._built_control.update()
                except AssertionError:
                    # 控件尚未添加到页面，跳过update调用
                    pass
            
            # 更新仿真参数输入组件
            simulation_config = config.get("simulation", {})
            
            # 更新仿真时长
            duration = str(simulation_config.get("duration", 60))
            self.duration_input._properties["value"] = duration
            if hasattr(self.duration_input, '_built_control') and self.duration_input._built_control:
                self.duration_input._built_control.value = duration
                try:
                    self.duration_input._built_control.update()
                except AssertionError:
                    pass
            self.duration_input.update()
            
            # 更新采样率
            sample_rate = str(simulation_config.get("sample_rate", 100))
            self.sample_rate_input._properties["value"] = sample_rate
            if hasattr(self.sample_rate_input, '_built_control') and self.sample_rate_input._built_control:
                self.sample_rate_input._built_control.value = sample_rate
                try:
                    self.sample_rate_input._built_control.update()
                except AssertionError:
                    pass
            self.sample_rate_input.update()
            
            # 更新温度
            temperature = str(simulation_config.get("temperature", 25))
            self.temperature_input._properties["value"] = temperature
            if hasattr(self.temperature_input, '_built_control') and self.temperature_input._built_control:
                self.temperature_input._built_control.value = temperature
                try:
                    self.temperature_input._built_control.update()
                except AssertionError:
                    pass
            self.temperature_input.update()
            
            # 更新电压
            voltage = str(simulation_config.get("voltage", 5.0))
            self.voltage_input._properties["value"] = voltage
            if hasattr(self.voltage_input, '_built_control') and self.voltage_input._built_control:
                self.voltage_input._built_control.value = voltage
                try:
                    self.voltage_input._built_control.update()
                except AssertionError:
                    pass
            self.voltage_input.update()
            
            # 更新页面
            self.gyro_dropdown.update()
            self.page.update()
            
            self.log(f"配置已从 {CONFIG_DIR} 加载")
        except Exception as ex:
            print(f"加载配置失败: {ex}")
            self.log(f"加载配置失败: {ex}")
    
    def browse_replay_file(self, e):
        """浏览回放文件"""
        print("浏览回放文件按钮被点击")
        # 显示文件选择对话框
        self.file_picker.pick_files(
            allow_multiple=False,
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=["json", "csv"],
            dialog_title="选择回放文件"
        )
        
    def load_replay_data(self, e):
        """加载回放数据"""
        print("加载回放数据按钮被点击")
        file_path = self.replay_file_input._properties.get("value", "")
        if file_path:
            self.log(f"正在加载回放数据: {file_path}")
        else:
            self.log("请先选择回放文件")
    
    def start_replay(self, e):
        """开始回放"""
        print("开始回放按钮被点击")
        self.log("开始回放")
    
    def stop_replay(self, e):
        """停止回放"""
        print("停止回放按钮被点击")
        self.log("停止回放")
    
    def log(self, message: str):
        """记录日志"""
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        publish("log_update", log_entry)
    
    def update_log(self, log_entry: str):
        """更新日志显示"""
        # 添加日志条目到列表
        self.logs.append(log_entry)
        
        # 保留最近100条日志
        if len(self.logs) > 100:
            self.logs = self.logs[-100:]
        
        # 更新日志容器
        log_list = [Text(log) for log in self.logs]
        self.log_container.content.controls = log_list
        self.log_container.update()
        self.page.update()

def main(page: Page):
    """主函数"""
    # 创建并启动应用
    app = GyroSimulationApp(page)

if __name__ == "__main__":
    # 创建应用实例
    app = App(title="陀螺仪仿真系统", width=1200, height=800)
    # 启动应用
    app.run(main)