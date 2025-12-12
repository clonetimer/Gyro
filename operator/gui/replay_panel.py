#!/usr/bin/env python3
"""
激光陀螺仿真平台回放面板

该模块负责创建激光陀螺仿真平台的回放面板，用于读取本地npz文件并显示仿真数据。
"""

import os
import sys
import logging
import flet as ft
import numpy as np
from typing import Dict, Any, List
import matplotlib
# 设置matplotlib使用非GUI后端，避免tkinter问题
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_agg import FigureCanvasAgg
import io

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(script_dir))
sys.path.append(project_root)

class ReplayPanel:
    """
    激光陀螺仿真平台回放面板
    
    该类负责创建和管理回放面板，包括文件选择、数据加载和图形显示。
    """
    
    def __init__(self, page: ft.Page, config: Dict[str, Any], simulation_controller):
        """
        初始化回放面板
        
        Args:
            page: Flet页面对象
            config: 仿真配置字典
            simulation_controller: 仿真控制器对象
        """
        self.page = page
        self.config = config
        self.simulation_controller = simulation_controller
        
        # 初始化状态
        self.loaded_data = None
        self.selected_file = ""
        self.figure = None
        self.canvas = None
        
        # 初始化UI组件
        self.file_picker = None
        self.file_path_text = None
        self.load_button = None
        self.replay_button = None
        self.data_list = None
        self.graph_image = None
        
        # 日志记录
        self.logger = logging.getLogger(__name__)
        self.logger.info("[SUCCESS] 回放面板初始化完成")
    
    def build(self):
        """
        构建回放面板界面
        """
        # 创建文件选择器
        self._create_file_picker()
        
        # 创建控制面板
        control_panel = self._create_control_panel()
        
        # 创建数据列表
        self._create_data_list()
        
        # 创建图形显示区域
        graph_area = self._create_graph_area()
        
        # 创建主布局
        main_layout = ft.Column(
            [
                control_panel,
                ft.Divider(height=1),
                ft.Row(
                    [
                        self.data_list,
                        graph_area
                    ],
                    expand=True,
                    spacing=10
                )
            ],
            expand=True,
            spacing=10
        )
        
        return main_layout
    
    def _create_file_picker(self):
        """
        创建文件选择器
        """
        def on_result(e: ft.FilePickerResultEvent):
            if e.files:
                self.selected_file = e.files[0].path
                self.file_path_text.value = f"选中文件: {self.selected_file}"
                self.file_path_text.update()
                self.logger.info(f"[INFO] 选择文件: {self.selected_file}")
        
        self.file_picker = ft.FilePicker(on_result=on_result)
        self.page.overlay.append(self.file_picker)
    
    def _create_control_panel(self):
        """
        创建控制面板
        """
        # 文件路径显示
        self.file_path_text = ft.Text(
            value="未选择文件",
            size=12,
            color=ft.Colors.GREY_600
        )
        
        # 选择文件按钮
        select_button = ft.ElevatedButton(
            text="选择NPZ文件",
            icon=ft.Icons.FILE_OPEN,
            on_click=lambda _: self.file_picker.pick_files(
                allow_multiple=False,
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["npz"]
            )
        )
        
        # 加载文件按钮
        self.load_button = ft.ElevatedButton(
            text="加载数据",
            icon=ft.Icons.UPLOAD_FILE,
            on_click=self._on_load_data,
            disabled=True
        )
        
        # 回放按钮
        self.replay_button = ft.ElevatedButton(
            text="开始回放",
            icon=ft.Icons.PLAY_ARROW,
            on_click=self._on_replay,
            disabled=True
        )
        
        # 更新按钮状态
        self.file_picker.on_result = lambda e: self._update_button_states(e)
        
        # 控制面板布局
        control_panel = ft.Row(
            [
                select_button,
                self.load_button,
                self.replay_button,
                ft.Column(
                    [
                        self.file_path_text
                    ],
                    expand=True
                )
            ],
            alignment=ft.MainAxisAlignment.START,
            spacing=10
        )
        
        return control_panel
    
    def _update_button_states(self, e: ft.FilePickerResultEvent):
        """
        更新按钮状态
        """
        if e.files:
            self.selected_file = e.files[0].path
            self.file_path_text.value = f"选中文件: {self.selected_file}"
            self.load_button.disabled = False
            # 记录文件选择日志
            self.logger.info(f"[INFO] 选择文件: {self.selected_file}")
        else:
            self.selected_file = ""
            self.file_path_text.value = "未选择文件"
            self.load_button.disabled = True
            self.replay_button.disabled = True
            # 记录取消选择日志
            self.logger.info("[INFO] 取消选择文件")
        
        self.file_path_text.update()
        self.load_button.update()
        self.replay_button.update()
    
    def _create_data_list(self):
        """
        创建数据列表
        """
        self.data_list = ft.Container(
            content=ft.ListView(
                controls=[
                    ft.Text("数据列表", size=14, weight=ft.FontWeight.BOLD),
                    ft.Divider(height=1),
                    ft.Text("加载数据后显示可用通道", size=12, color=ft.Colors.GREY_500)
                ],
                expand=True,
                spacing=5
            ),
            width=200,
            padding=10,
            border=ft.border.all(1, ft.Colors.GREY_200),
            border_radius=5
        )
    
    def _create_graph_area(self):
        """
        创建图形显示区域
        """
        # 使用默认空白图像（白色1x1像素的纯base64编码，不含前缀）
        default_base64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
        
        self.graph_image = ft.Image(
            src_base64=default_base64,
            fit=ft.ImageFit.CONTAIN,
            expand=True
        )
        
        graph_container = ft.Container(
            content=self.graph_image,
            expand=True,
            padding=10,
            border=ft.border.all(1, ft.Colors.GREY_200),
            border_radius=5,
            alignment=ft.alignment.center
        )
        
        return graph_container
    
    def _on_load_data(self, e):
        """
        加载数据按钮点击事件
        """
        try:
            # 验证文件路径
            if not self.selected_file:
                raise ValueError("未选择文件")
            
            if not os.path.exists(self.selected_file):
                raise FileNotFoundError(f"文件不存在: {self.selected_file}")
            
            if not self.selected_file.endswith('.npz'):
                raise ValueError(f"文件不是NPZ格式: {self.selected_file}")
            
            # 加载NPZ文件
            self.logger.info(f"[INFO] 开始加载文件: {self.selected_file}")
            # 先以只读方式加载，不解析pickle对象
            with np.load(self.selected_file, allow_pickle=False) as npz_file:
                # 复制数据到字典中，避免直接引用pickle对象
                self.loaded_data = {}
                for key in npz_file:
                    try:
                        # 尝试直接加载数据
                        self.loaded_data[key] = npz_file[key]
                        self.logger.info(f"[INFO] 加载数据通道: {key}, 形状: {self.loaded_data[key].shape}")
                    except Exception as data_ex:
                        self.logger.warning(f"[WARNING] 跳过数据通道 {key}: {data_ex}")
            
            # 更新数据列表
            self._update_data_list()
            
            # 启用回放按钮
            self.replay_button.disabled = False
            self.replay_button.update()
            
            # 记录成功日志
            self.logger.info(f"[INFO] 成功加载文件: {self.selected_file}")
            self.logger.info(f"[INFO] 数据包含键: {list(self.loaded_data.keys())}")
            
            # 显示成功提示
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text(f"成功加载文件: {os.path.basename(self.selected_file)}"),
                action="关闭",
                bgcolor=ft.Colors.GREEN
            )
            self.page.snack_bar.open = True
            self.page.update()
            
        except Exception as ex:
            self.logger.error(f"[ERROR] 加载文件失败: {type(ex).__name__}: {ex}")
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text(f"加载文件失败: {type(ex).__name__}: {ex}"),
                action="关闭",
                bgcolor=ft.Colors.RED
            )
            self.page.snack_bar.open = True
            self.page.update()
    
    def _update_data_list(self):
        """
        更新数据列表
        """
        # 清空现有控件
        self.data_list.content.controls.clear()
        
        # 添加标题
        self.data_list.content.controls.append(ft.Text("可用数据通道", size=14, weight=ft.FontWeight.BOLD))
        self.data_list.content.controls.append(ft.Divider(height=1))
        
        # 添加数据通道
        for key in self.loaded_data.keys():
            data_info = self.loaded_data[key]
            if isinstance(data_info, np.ndarray):
                info_text = f"{key}: 形状 {data_info.shape}, 类型 {data_info.dtype}"
            else:
                info_text = f"{key}: {type(data_info).__name__}"
            
            # 创建通道项
            channel_item = ft.ListTile(
                title=ft.Text(key, size=12),
                subtitle=ft.Text(info_text, size=10, color=ft.Colors.GREY_600),
                on_click=lambda e, k=key: self._plot_data(k)
            )
            
            self.data_list.content.controls.append(channel_item)
        
        # 更新数据列表
        self.data_list.update()
    
    def _on_replay(self, e):
        """
        回放按钮点击事件
        """
        if self.loaded_data:
            # 简单回放：显示第一个数据通道
            first_key = next(iter(self.loaded_data.keys()))
            self._plot_data(first_key)
            self.logger.info(f"[INFO] 开始回放数据: {first_key}")
    
    def _plot_data(self, key):
        """
        绘制数据
        
        Args:
            key: 数据键名
        """
        try:
            # 获取数据
            data = self.loaded_data[key]
            
            # 记录日志
            self.logger.info(f"[INFO] 开始绘制数据: {key}, 数据形状: {data.shape}, 数据类型: {data.dtype}")
            
            # 创建图形，使用局部变量避免线程问题
            fig, ax = plt.subplots(figsize=(8, 6))
            
            # 绘制数据
            if isinstance(data, np.ndarray):
                if data.ndim == 1:
                    ax.plot(data)
                    ax.set_title(f"数据: {key}")
                    ax.set_xlabel("样本")
                    ax.set_ylabel("值")
                elif data.ndim == 2:
                    for i in range(min(data.shape[1], 5)):  # 最多显示5个通道
                        ax.plot(data[:, i], label=f"通道 {i+1}")
                    ax.set_title(f"数据: {key}")
                    ax.set_xlabel("样本")
                    ax.set_ylabel("值")
                    ax.legend()
                else:
                    ax.text(0.5, 0.5, f"不支持的维度: {data.ndim}", ha='center', va='center', transform=ax.transAxes)
            else:
                ax.text(0.5, 0.5, f"非数组数据: {type(data).__name__}", ha='center', va='center', transform=ax.transAxes)
            
            # 设置图形样式
            ax.grid(True, alpha=0.3)
            plt.tight_layout()
            
            # 将图形转换为图像流
            buf = io.BytesIO()
            fig.savefig(buf, format='png', bbox_inches='tight')
            buf.seek(0)
            
            # 将图像转换为base64
            import base64
            img_base64 = base64.b64encode(buf.getvalue()).decode('utf-8')
            
            # 更新图像显示
            self.graph_image.src_base64 = img_base64
            self.graph_image.update()
            
            # 关闭图形，释放资源
            plt.close(fig)
            plt.close('all')  # 关闭所有未关闭的图形
            
            # 记录日志
            self.logger.info(f"[INFO] 绘制数据完成: {key}")
            
        except Exception as ex:
            self.logger.error(f"[ERROR] 绘制数据失败: {type(ex).__name__}: {ex}")
            # 确保关闭所有图形，避免资源泄漏
            plt.close('all')
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text(f"绘制数据失败: {type(ex).__name__}: {ex}"),
                action="关闭",
                bgcolor=ft.Colors.RED
            )
            self.page.snack_bar.open = True
            self.page.update()
    
    def update_config(self, new_config: Dict[str, Any]):
        """
        更新配置
        
        Args:
            new_config: 新的仿真配置
        """
        self.config.update(new_config)
    
    def refresh_ui(self):
        """
        刷新用户界面
        """
        self.page.update()
        self.logger.info("[INFO] 回放面板已刷新")
