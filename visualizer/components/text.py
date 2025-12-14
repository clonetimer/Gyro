"""文本组件

该模块实现了文本组件，用于显示文本内容，
提供简洁易用的API，支持属性配置和事件绑定。
"""

import flet as ft
from typing import Callable, Optional, Any
from ..core.base import BaseComponent

class Text(BaseComponent):
    """文本组件
    
    封装了Flet的Text，提供简洁的API和链式配置支持。
    
    Args:
        value: 文本内容
        size: 文本大小
        color: 文本颜色
        weight: 文本粗细
        italic: 是否斜体
        underline: 是否下划线
        width: 文本宽度
        height: 文本高度
        alignment: 文本对齐方式
    """
    
    def __init__(
        self,
        value: str = "",
        size: Optional[int] = None,
        color: Optional[str] = None,
        weight: Optional[str] = None,
        italic: bool = False,
        underline: bool = False,
        width: Optional[int] = None,
        height: Optional[int] = None,
        alignment: Optional[str] = None,
        **kwargs
    ):
        super().__init__()
        
        # 设置文本粗细
        weight_value = None
        if weight:
            # 只使用Flet支持的基本FontWeight值
            weight_map = {
                "bold": ft.FontWeight.BOLD,
                "normal": ft.FontWeight.NORMAL,
            }
            weight_value = weight_map.get(weight, ft.FontWeight.NORMAL)
        
        # 设置对齐方式
        alignment_value = None
        if alignment:
            alignment_map = {
                "left": ft.TextAlign.LEFT,
                "center": ft.TextAlign.CENTER,
                "right": ft.TextAlign.RIGHT,
                "justify": ft.TextAlign.JUSTIFY,
            }
            alignment_value = alignment_map.get(alignment, ft.TextAlign.LEFT)
        
        # 设置初始属性
        self._properties.update({
            "value": value,
            "size": size,
            "color": color,
            "weight": weight_value,
            "italic": italic,
            "decoration": ft.TextDecoration.UNDERLINE if underline else None,
            "width": width,
            "height": height,
            "text_align": alignment_value,
            **kwargs
        })
    
    def build(self) -> ft.Text:
        """构建Flet Text对象
        
        Returns:
            ft.Text: Flet Text对象
        """
        text = ft.Text()
        self._apply_properties(text)
        self._bind_events(text)
        # 保存已构建的控件引用
        self._built_control = text
        return text