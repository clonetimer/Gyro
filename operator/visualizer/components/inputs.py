"""输入组件

该模块实现了各种输入组件，包括文本输入框、数值输入框、滑块、
复选框和开关等，提供简洁易用的API，支持属性配置和事件绑定。
"""

import flet as ft
from typing import Callable, Optional, Union
from ..core.base import BaseComponent

class Input(BaseComponent):
    """输入框组件
    
    封装了Flet的TextField，提供简洁的API和链式配置支持。
    
    Args:
        label: 输入框标签
        value: 初始值
        placeholder: 占位文本
        on_change: 内容变化事件处理函数
        width: 输入框宽度
        height: 输入框高度
        disabled: 是否禁用
        password: 是否为密码框
        multiline: 是否为多行输入
        max_lines: 最大行数
        min_lines: 最小行数
    """
    
    def __init__(
        self,
        label: str = "",
        value: str = "",
        placeholder: str = "",
        on_change: Optional[Callable] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        disabled: bool = False,
        password: bool = False,
        multiline: bool = False,
        max_lines: int = 1,
        min_lines: int = 1,
        **kwargs
    ):
        super().__init__()
        
        # 设置初始属性
        self._properties.update({
            "label": label,
            "value": value,
            "placeholder_text": placeholder,
            "width": width,
            "height": height,
            "disabled": disabled,
            "password": password,
            "multiline": multiline,
            "max_lines": max_lines,
            "min_lines": min_lines,
            **kwargs
        })
        
        # 绑定事件
        if on_change:
            self.on("change", on_change)
    
    def build(self) -> ft.TextField:
        """构建Flet TextField对象
        
        Returns:
            ft.TextField: Flet TextField对象
        """
        text_field = ft.TextField()
        self._apply_properties(text_field)
        self._bind_events(text_field)
        # 保存已构建的控件引用
        self._built_control = text_field
        return text_field

class TextField(BaseComponent):
    """文本输入框组件（Input的别名）
    
    与Input组件功能完全相同，提供更直观的命名。
    """
    
    def __init__(
        self,
        label: str = "",
        value: str = "",
        placeholder: str = "",
        on_change: Optional[Callable] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        disabled: bool = False,
        password: bool = False,
        multiline: bool = False,
        max_lines: int = 1,
        min_lines: int = 1,
        **kwargs
    ):
        super().__init__()
        
        # 设置初始属性
        self._properties.update({
            "label": label,
            "value": value,
            "placeholder_text": placeholder,
            "width": width,
            "height": height,
            "disabled": disabled,
            "password": password,
            "multiline": multiline,
            "max_lines": max_lines,
            "min_lines": min_lines,
            **kwargs
        })
        
        # 绑定事件
        if on_change:
            self.on("change", on_change)
    
    def build(self) -> ft.TextField:
        """构建Flet TextField对象
        
        Returns:
            ft.TextField: Flet TextField对象
        """
        text_field = ft.TextField()
        self._apply_properties(text_field)
        self._bind_events(text_field)
        # 保存已构建的控件引用
        self._built_control = text_field
        return text_field

class NumericInput(BaseComponent):
    """数值输入框组件
    
    封装了Flet的TextField，限制输入为数值类型，提供数值验证。
    
    Args:
        label: 输入框标签
        value: 初始值
        placeholder: 占位文本
        on_change: 内容变化事件处理函数
        width: 输入框宽度
        height: 输入框高度
        disabled: 是否禁用
        min_value: 最小值
        max_value: 最大值
        step: 步长
    """
    
    def __init__(
        self,
        label: str = "",
        value: Union[int, float, str] = "",
        placeholder: str = "",
        on_change: Optional[Callable] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        disabled: bool = False,
        min_value: Optional[Union[int, float]] = None,
        max_value: Optional[Union[int, float]] = None,
        step: Optional[Union[int, float]] = None,
        **kwargs
    ):
        super().__init__()
        
        # 设置初始属性
        self._properties.update({
            "label": label,
            "value": str(value),
            "placeholder_text": placeholder,
            "width": width,
            "height": height,
            "disabled": disabled,
            "input_filter": ft.NumbersOnlyInputFilter(allow_decimal=True),
            **kwargs
        })
        
        # 绑定事件
        if on_change:
            self.on("change", on_change)
    
    def build(self) -> ft.TextField:
        """构建Flet TextField对象
        
        Returns:
            ft.TextField: Flet TextField对象
        """
        text_field = ft.TextField()
        self._apply_properties(text_field)
        self._bind_events(text_field)
        # 保存已构建的控件引用
        self._built_control = text_field
        return text_field

class Slider(BaseComponent):
    """滑块组件
    
    封装了Flet的Slider，提供简洁的API和链式配置支持。
    
    Args:
        value: 初始值
        on_change: 滑块位置变化事件处理函数
        min: 最小值
        max: 最大值
        divisions: 刻度数
        label: 标签
        width: 滑块宽度
        height: 滑块高度
        disabled: 是否禁用
    """
    
    def __init__(
        self,
        value: float = 0.0,
        on_change: Optional[Callable] = None,
        min: float = 0.0,
        max: float = 100.0,
        divisions: Optional[int] = None,
        label: str = "",
        width: Optional[int] = None,
        height: Optional[int] = None,
        disabled: bool = False,
        **kwargs
    ):
        super().__init__()
        
        # 设置初始属性
        self._properties.update({
            "value": value,
            "min": min,
            "max": max,
            "divisions": divisions,
            "label": label,
            "width": width,
            "height": height,
            "disabled": disabled,
            **kwargs
        })
        
        # 绑定事件
        if on_change:
            self.on("change", on_change)
    
    def build(self) -> ft.Slider:
        """构建Flet Slider对象
        
        Returns:
            ft.Slider: Flet Slider对象
        """
        slider = ft.Slider()
        self._apply_properties(slider)
        self._bind_events(slider)
        # 保存已构建的控件引用
        self._built_control = slider
        return slider

class Checkbox(BaseComponent):
    """复选框组件
    
    封装了Flet的Checkbox，提供简洁的API和链式配置支持。
    
    Args:
        label: 复选框标签
        value: 初始值
        on_change: 状态变化事件处理函数
        width: 复选框宽度
        height: 复选框高度
        disabled: 是否禁用
    """
    
    def __init__(
        self,
        label: str = "",
        value: bool = False,
        on_change: Optional[Callable] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        disabled: bool = False,
        **kwargs
    ):
        super().__init__()
        
        # 设置初始属性
        self._properties.update({
            "label": label,
            "value": value,
            "width": width,
            "height": height,
            "disabled": disabled,
            **kwargs
        })
        
        # 绑定事件
        if on_change:
            self.on("change", on_change)
    
    def build(self) -> ft.Checkbox:
        """构建Flet Checkbox对象
        
        Returns:
            ft.Checkbox: Flet Checkbox对象
        """
        checkbox = ft.Checkbox()
        self._apply_properties(checkbox)
        self._bind_events(checkbox)
        # 保存已构建的控件引用
        self._built_control = checkbox
        return checkbox

class Switch(BaseComponent):
    """开关组件
    
    封装了Flet的Switch，提供简洁的API和链式配置支持。
    
    Args:
        label: 开关标签
        value: 初始值
        on_change: 状态变化事件处理函数
        width: 开关宽度
        height: 开关高度
        disabled: 是否禁用
    """
    
    def __init__(
        self,
        label: str = "",
        value: bool = False,
        on_change: Optional[Callable] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        disabled: bool = False,
        **kwargs
    ):
        super().__init__()
        
        # 设置初始属性
        self._properties.update({
            "label": label,
            "value": value,
            "width": width,
            "height": height,
            "disabled": disabled,
            **kwargs
        })
        
        # 绑定事件
        if on_change:
            self.on("change", on_change)
    
    def build(self) -> ft.Switch:
        """构建Flet Switch对象
        
        Returns:
            ft.Switch: Flet Switch对象
        """
        switch = ft.Switch()
        self._apply_properties(switch)
        self._bind_events(switch)
        # 保存已构建的控件引用
        self._built_control = switch
        return switch
