"""进度条组件

该模块实现了各种进度条组件，包括线性进度条和环形进度条等，
提供简洁易用的API，支持属性配置和事件绑定。
"""

import flet as ft
from typing import Callable, Optional, Any, Union, Tuple
from ..core.base import BaseComponent

class ProgressBar(BaseComponent):
    """线性进度条组件
    
    封装了Flet的ProgressBar，提供简洁的API和链式配置支持。
    
    Args:
        value: 进度值，范围0.0-1.0
        color: 进度条颜色
        bgcolor: 进度条背景色
        width: 进度条宽度
        height: 进度条高度
        border_radius: 进度条圆角
    """
    
    def __init__(
        self,
        value: Optional[float] = None,
        color: Optional[str] = None,
        bgcolor: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        border_radius: Optional[Union[int, Tuple[int, int, int, int]]] = None,
        **kwargs
    ):
        super().__init__()
        
        # 设置初始属性
        self._properties.update({
            "value": value,
            "color": color,
            "bgcolor": bgcolor,
            "width": width,
            "height": height,
            "border_radius": border_radius,
            **kwargs
        })
    
    def build(self) -> ft.ProgressBar:
        """构建Flet ProgressBar对象
        
        Returns:
            ft.ProgressBar: Flet ProgressBar对象
        """
        progress_bar = ft.ProgressBar()
        self._apply_properties(progress_bar)
        self._bind_events(progress_bar)
        # 保存已构建的控件引用
        self._built_control = progress_bar
        return progress_bar

class CircularProgress(BaseComponent):
    """环形进度条组件
    
    封装了Flet的ProgressRing，提供简洁的API和链式配置支持。
    
    Args:
        value: 进度值，范围0.0-1.0
        color: 进度条颜色
        bgcolor: 进度条背景色
        width: 进度条宽度
        height: 进度条高度
        stroke_width: 进度条线宽
    """
    
    def __init__(
        self,
        value: Optional[float] = None,
        color: Optional[str] = None,
        bgcolor: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        stroke_width: Optional[int] = None,
        **kwargs
    ):
        super().__init__()
        
        # 设置初始属性
        self._properties.update({
            "value": value,
            "color": color,
            "bgcolor": bgcolor,
            "width": width,
            "height": height,
            "stroke_width": stroke_width,
            **kwargs
        })
    
    def build(self) -> ft.ProgressRing:
        """构建Flet ProgressRing对象
        
        Returns:
            ft.ProgressRing: Flet ProgressRing对象
        """
        progress_ring = ft.ProgressRing()
        self._apply_properties(progress_ring)
        self._bind_events(progress_ring)
        # 保存已构建的控件引用
        self._built_control = progress_ring
        return progress_ring