"""下拉菜单组件

该模块实现了各种下拉菜单组件，包括普通下拉菜单和单选组等，
提供简洁易用的API，支持属性配置和事件绑定。
"""

import flet as ft
from typing import Callable, List, Optional, Tuple
from ..core.base import BaseComponent

class Dropdown(BaseComponent):
    """下拉菜单组件
    
    封装了Flet的Dropdown，提供简洁的API和链式配置支持。
    
    Args:
        label: 下拉菜单标签
        value: 初始选中值
        options: 下拉选项列表，格式为[(value1, text1), (value2, text2), ...]
        on_change: 选择变化事件处理函数
        width: 下拉菜单宽度
        height: 下拉菜单高度
        disabled: 是否禁用
    """
    
    def __init__(
        self,
        label: str = "",
        value: str = "",
        options: List[Tuple[str, str]] = None,
        on_change: Optional[Callable] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        disabled: bool = False,
        **kwargs
    ):
        super().__init__()
        
        # 转换选项格式
        dropdown_options = []
        if options:
            dropdown_options = [ft.dropdown.Option(key, text=value) for key, value in options]
        
        # 设置初始属性
        self._properties.update({
            "label": label,
            "value": value,
            "options": dropdown_options,
            "width": width,
            "height": height,
            "disabled": disabled,
            **kwargs
        })
        
        # 绑定事件
        if on_change:
            self.on("change", on_change)
    
    def build(self) -> ft.Dropdown:
        """构建Flet Dropdown对象
        
        Returns:
            ft.Dropdown: Flet Dropdown对象
        """
        dropdown = ft.Dropdown()
        self._apply_properties(dropdown)
        self._bind_events(dropdown)
        # 保存已构建的控件引用
        self._built_control = dropdown
        return dropdown

class RadioGroup(BaseComponent):
    """单选组组件
    
    封装了Flet的RadioGroup，提供简洁的API和链式配置支持。
    
    Args:
        value: 初始选中值
        options: 单选选项列表，格式为[(value1, text1), (value2, text2), ...]
        on_change: 选择变化事件处理函数
        width: 单选组宽度
        height: 单选组高度
        disabled: 是否禁用
    """
    
    def __init__(
        self,
        value: str = "",
        options: List[Tuple[str, str]] = None,
        on_change: Optional[Callable] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        disabled: bool = False,
        **kwargs
    ):
        super().__init__()
        
        # 转换选项格式
        radio_options = []
        if options:
            radio_options = [ft.Radio(value=key, label=value) for key, value in options]
        
        # 设置初始属性
        self._properties.update({
            "value": value,
            "content": ft.Column(controls=radio_options),
            "width": width,
            "height": height,
            "disabled": disabled,
            **kwargs
        })
        
        # 绑定事件
        if on_change:
            self.on("change", on_change)
    
    def build(self) -> ft.RadioGroup:
        """构建Flet RadioGroup对象
        
        Returns:
            ft.RadioGroup: Flet RadioGroup对象
        """
        radio_group = ft.RadioGroup()
        self._apply_properties(radio_group)
        self._bind_events(radio_group)
        # 保存已构建的控件引用
        self._built_control = radio_group
        return radio_group