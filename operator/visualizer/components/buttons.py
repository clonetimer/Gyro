"""按钮组件

该模块实现了各种按钮组件，包括普通按钮、图标按钮和浮动按钮等，
提供简洁易用的API，支持属性配置和事件绑定。
"""

import flet as ft
from typing import Callable, Optional, Any
from ..core.base import BaseComponent

class Button(BaseComponent):
    """普通按钮组件
    
    封装了Flet的ElevatedButton，提供简洁的API和链式配置支持。
    
    Args:
        text: 按钮文本
        on_click: 点击事件处理函数
        color: 按钮颜色
        bgcolor: 按钮背景色
        size: 文本大小
        width: 按钮宽度
        height: 按钮高度
        disabled: 是否禁用
    """
    
    def __init__(
        self,
        text: str = "",
        on_click: Optional[Callable] = None,
        color: Optional[str] = None,
        bgcolor: Optional[str] = None,
        size: Optional[int] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        disabled: bool = False,
        **kwargs
    ):
        super().__init__()
        
        # 设置初始属性
        self._properties.update({
            "text": text,
            "color": color,
            "bgcolor": bgcolor,
            "size": size,
            "width": width,
            "height": height,
            "disabled": disabled,
            **kwargs
        })
        
        # 绑定事件
        if on_click:
            self.on("click", on_click)
    
    def build(self) -> ft.ElevatedButton:
        """构建Flet ElevatedButton对象
        
        Returns:
            ft.ElevatedButton: Flet ElevatedButton对象
        """
        button = ft.ElevatedButton()
        self._apply_properties(button)
        self._bind_events(button)
        # 保存已构建的控件引用
        self._built_control = button
        return button

class IconButton(BaseComponent):
    """图标按钮组件
    
    封装了Flet的IconButton，提供简洁的API和链式配置支持。
    
    Args:
        icon: 图标名称
        on_click: 点击事件处理函数
        icon_size: 图标大小
        color: 图标颜色
        bgcolor: 按钮背景色
        width: 按钮宽度
        height: 按钮高度
        disabled: 是否禁用
    """
    
    def __init__(
        self,
        icon: str = "",
        on_click: Optional[Callable] = None,
        icon_size: Optional[int] = None,
        color: Optional[str] = None,
        bgcolor: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        disabled: bool = False,
        **kwargs
    ):
        super().__init__()
        
        # 设置初始属性
        self._properties.update({
            "icon": icon,
            "icon_size": icon_size,
            "color": color,
            "bgcolor": bgcolor,
            "width": width,
            "height": height,
            "disabled": disabled,
            **kwargs
        })
        
        # 绑定事件
        if on_click:
            self.on("click", on_click)
    
    def build(self) -> ft.IconButton:
        """构建Flet IconButton对象
        
        Returns:
            ft.IconButton: Flet IconButton对象
        """
        button = ft.IconButton()
        self._apply_properties(button)
        self._bind_events(button)
        # 保存已构建的控件引用
        self._built_control = button
        return button

class FloatingActionButton(BaseComponent):
    """浮动按钮组件
    
    封装了Flet的FloatingActionButton，提供简洁的API和链式配置支持。
    
    Args:
        icon: 图标名称
        on_click: 点击事件处理函数
        bgcolor: 按钮背景色
        shape: 按钮形状
        width: 按钮宽度
        height: 按钮高度
        disabled: 是否禁用
    """
    
    def __init__(
        self,
        icon: str = "",
        on_click: Optional[Callable] = None,
        bgcolor: Optional[str] = None,
        shape: Optional[Any] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        disabled: bool = False,
        **kwargs
    ):
        super().__init__()
        
        # 设置初始属性
        self._properties.update({
            "icon": icon,
            "bgcolor": bgcolor,
            "shape": shape,
            "width": width,
            "height": height,
            "disabled": disabled,
            **kwargs
        })
        
        # 绑定事件
        if on_click:
            self.on("click", on_click)
    
    def build(self) -> ft.FloatingActionButton:
        """构建Flet FloatingActionButton对象
        
        Returns:
            ft.FloatingActionButton: Flet FloatingActionButton对象
        """
        button = ft.FloatingActionButton()
        self._apply_properties(button)
        self._bind_events(button)
        # 保存已构建的控件引用
        self._built_control = button
        return button
