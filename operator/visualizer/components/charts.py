"""图表组件

该模块实现了基于Matplotlib的图表组件，用于可视化展示仿真数据，
支持多种图表类型，提供简洁易用的API，支持属性配置和事件绑定。
"""

import flet as ft
from typing import Callable, Optional, Any, List, Dict, Tuple
from ..core.base import BaseComponent

# 使用非GUI后端，避免在主线程外创建图表时出错
import matplotlib
matplotlib.use('Agg')

# 设置中文字体支持
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

from matplotlib.backends.backend_agg import FigureCanvasAgg
import io
import base64

class MatplotlibChart(BaseComponent):
    """Matplotlib图表组件
    
    封装了Matplotlib图表，提供简洁的API和链式配置支持。
    
    Args:
        figure: Matplotlib Figure对象
        width: 图表宽度
        height: 图表高度
        dpi: 图表分辨率
    """
    
    def __init__(
        self,
        figure: Optional[plt.Figure] = None,
        width: Optional[int] = 600,
        height: Optional[int] = 400,
        dpi: int = 100,
        **kwargs
    ):
        super().__init__()
        
        # 创建默认图表
        if figure is None:
            self._figure, self._ax = plt.subplots(dpi=dpi, figsize=(width/dpi, height/dpi))
        else:
            self._figure = figure
            self._ax = self._figure.gca()
        
        # 设置初始属性
        self._properties.update({
            "width": width,
            "height": height,
            "dpi": dpi,
            **kwargs
        })
        
        # 初始化图像控件
        self._image = ft.Image(
            fit=ft.ImageFit.CONTAIN,
            width=width,
            height=height
        )
    
    def update_chart(self, x_data: List[float], y_data: List[float], **kwargs) -> None:
        """更新图表数据
        
        Args:
            x_data: x轴数据
            y_data: y轴数据
            **kwargs: 图表配置参数
        """
        # 清空当前图表
        self._ax.clear()
        
        # 绘制图表
        self._ax.plot(x_data, y_data, **kwargs)
        
        # 更新图表标题和标签
        if "title" in kwargs:
            self._ax.set_title(kwargs["title"])
        if "xlabel" in kwargs:
            self._ax.set_xlabel(kwargs["xlabel"])
        if "ylabel" in kwargs:
            self._ax.set_ylabel(kwargs["ylabel"])
        if "grid" in kwargs:
            self._ax.grid(kwargs["grid"])
        
        # 重新绘制图表
        self._figure.tight_layout()
        
    def add_series(self, x_data: List[float], y_data: List[float], **kwargs) -> None:
        """添加数据系列
        
        Args:
            x_data: x轴数据
            y_data: y轴数据
            **kwargs: 图表配置参数
        """
        self._ax.plot(x_data, y_data, **kwargs)
        self._figure.tight_layout()
    
    def clear(self) -> None:
        """清空图表"""
        self._ax.clear()
        self._figure.tight_layout()
    
    def _render_chart(self) -> str:
        """渲染图表为Base64编码的图像
        
        Returns:
            str: Base64编码的图像数据
        """
        # 创建画布并渲染图表
        canvas = FigureCanvasAgg(self._figure)
        buf = io.BytesIO()
        canvas.print_png(buf)  # print_png方法不接受dpi参数，dpi已在创建Figure时设置
        buf.seek(0)
        
        # 转换为Base64编码
        img_base64 = base64.b64encode(buf.read()).decode("utf-8")
        return f"data:image/png;base64,{img_base64}"
    
    def build(self) -> ft.Image:
        """构建Flet Image对象
        
        Returns:
            ft.Image: Flet Image对象
        """
        # 渲染图表
        self._image.src = self._render_chart()
        
        # 应用属性
        for key, value in self._properties.items():
            if key in ["width", "height", "fit"]:
                setattr(self._image, key, value)
        
        # 保存已构建的控件引用
        self._built_control = self._image
        
        return self._image
    
    def update(self) -> None:
        """更新图表
        
        重新渲染图表并更新图像控件
        """
        if hasattr(self, "_image"):
            self._image.src = self._render_chart()
            # 如果控件已构建，尝试调用Flet控件的update方法
            # 捕获AssertionError，避免控件未添加到页面时导致线程崩溃
            if hasattr(self, "_built_control") and self._built_control:
                try:
                    self._built_control.update()
                except AssertionError:
                    # 控件尚未添加到页面，跳过update调用
                    pass

class LineChart(MatplotlibChart):
    """折线图组件
    
    封装了Matplotlib的折线图，提供简洁的API和链式配置支持。
    
    Args:
        width: 图表宽度
        height: 图表高度
        dpi: 图表分辨率
        title: 图表标题
        xlabel: x轴标签
        ylabel: y轴标签
        grid: 是否显示网格
        line_color: 线条颜色
        line_width: 线条宽度
        marker: 数据点标记
        auto_scale: 是否自动缩放坐标轴
    """
    
    def __init__(
        self,
        width: Optional[int] = 600,
        height: Optional[int] = 400,
        dpi: int = 100,
        title: Optional[str] = None,
        xlabel: Optional[str] = None,
        ylabel: Optional[str] = None,
        grid: bool = True,
        line_color: str = "blue",
        line_width: float = 2.0,
        marker: str = "",
        auto_scale: bool = True,
        **kwargs
    ):
        super().__init__(width=width, height=height, dpi=dpi, **kwargs)
        
        # 设置图表属性
        if title:
            self._ax.set_title(title, fontsize=14, fontweight='bold')
        if xlabel:
            self._ax.set_xlabel(xlabel, fontsize=12)
        if ylabel:
            self._ax.set_ylabel(ylabel, fontsize=12)
        
        # 设置网格样式
        self._ax.grid(grid, linestyle='--', alpha=0.7)
        
        # 设置坐标轴样式
        self._ax.tick_params(axis='both', which='major', labelsize=10)
        
        # 设置图表边距
        self._figure.subplots_adjust(left=0.1, right=0.95, top=0.9, bottom=0.1)
        
        # 存储额外的图表配置
        self.line_color = line_color
        self.line_width = line_width
        self.marker = marker
        self.auto_scale = auto_scale
        
        # 存储当前数据系列
        self._lines = []
        self._x_data = []
        self._y_data = []
    
    def update_chart(self, x_data: List[float], y_data: List[float], **kwargs) -> None:
        """更新折线图数据
        
        Args:
            x_data: x轴数据
            y_data: y轴数据
            **kwargs: 图表配置参数
        """
        # 清空当前图表
        self._ax.clear()
        
        # 存储数据
        self._x_data = x_data
        self._y_data = y_data
        
        # 绘制折线图
        line_color = kwargs.get('color', self.line_color)
        line_width = kwargs.get('linewidth', self.line_width)
        marker = kwargs.get('marker', self.marker)
        
        line, = self._ax.plot(
            x_data, 
            y_data, 
            color=line_color, 
            linewidth=line_width, 
            marker=marker,
            **kwargs
        )
        self._lines = [line]
        
        # 更新图表标题和标签
        if "title" in kwargs:
            self._ax.set_title(kwargs["title"], fontsize=14, fontweight='bold')
        if "xlabel" in kwargs:
            self._ax.set_xlabel(kwargs["xlabel"], fontsize=12)
        if "ylabel" in kwargs:
            self._ax.set_ylabel(kwargs["ylabel"], fontsize=12)
        if "grid" in kwargs:
            self._ax.grid(kwargs["grid"], linestyle='--', alpha=0.7)
        
        # 设置坐标轴样式
        self._ax.tick_params(axis='both', which='major', labelsize=10)
        
        # 自动缩放坐标轴
        if self.auto_scale:
            self._ax.relim()
            self._ax.autoscale_view()
        
        # 设置图表边距
        self._figure.subplots_adjust(left=0.1, right=0.95, top=0.9, bottom=0.1)
        
        # 重新渲染图表图像
        if hasattr(self, "_image"):
            self._image.src = self._render_chart()

class BarChart(MatplotlibChart):
    """柱状图组件
    
    封装了Matplotlib的柱状图，提供简洁的API和链式配置支持。
    
    Args:
        width: 图表宽度
        height: 图表高度
        dpi: 图表分辨率
        title: 图表标题
        xlabel: x轴标签
        ylabel: y轴标签
        grid: 是否显示网格
    """
    
    def __init__(
        self,
        width: Optional[int] = 600,
        height: Optional[int] = 400,
        dpi: int = 100,
        title: Optional[str] = None,
        xlabel: Optional[str] = None,
        ylabel: Optional[str] = None,
        grid: bool = True,
        **kwargs
    ):
        super().__init__(width=width, height=height, dpi=dpi, **kwargs)
        
        # 设置图表属性
        if title:
            self._ax.set_title(title)
        if xlabel:
            self._ax.set_xlabel(xlabel)
        if ylabel:
            self._ax.set_ylabel(ylabel)
        self._ax.grid(grid)
        # 暂时注释掉tight_layout，避免numpy版本兼容性问题
        # self._figure.tight_layout()
    
    def update_chart(self, x_data: List[str], y_data: List[float], **kwargs) -> None:
        """更新柱状图数据
        
        Args:
            x_data: x轴数据（字符串标签）
            y_data: y轴数据
            **kwargs: 图表配置参数
        """
        # 清空当前图表
        self._ax.clear()
        
        # 绘制柱状图
        self._ax.bar(x_data, y_data, **kwargs)
        
        # 更新图表标题和标签
        if "title" in kwargs:
            self._ax.set_title(kwargs["title"])
        if "xlabel" in kwargs:
            self._ax.set_xlabel(kwargs["xlabel"])
        if "ylabel" in kwargs:
            self._ax.set_ylabel(kwargs["ylabel"])
        if "grid" in kwargs:
            self._ax.grid(kwargs["grid"])
        
        # 重新绘制图表
        self._figure.tight_layout()
    
    def add_series(self, x_data: List[str], y_data: List[float], **kwargs) -> None:
        """添加数据系列
        
        Args:
            x_data: x轴数据（字符串标签）
            y_data: y轴数据
            **kwargs: 图表配置参数
        """
        self._ax.bar(x_data, y_data, **kwargs)
        self._figure.tight_layout()