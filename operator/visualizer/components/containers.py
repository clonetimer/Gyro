"""容器组件

该模块实现了各种容器组件，包括普通容器、卡片、扩展容器、列和行等，
提供简洁易用的API，支持属性配置和事件绑定。
"""

import flet as ft
from typing import Callable, List, Optional, Union, Tuple
from ..core.base import BaseComponent

class Container(BaseComponent):
    """普通容器组件
    
    封装了Flet的Container，提供简洁的API和链式配置支持。
    
    Args:
        content: 容器内容（BaseComponent或Flet Control）
        padding: 内边距
        margin: 外边距
        width: 容器宽度
        height: 容器高度
        bgcolor: 背景色
        border_radius: 边框圆角
        border: 边框样式
        alignment: 内容对齐方式
    """
    
    def __init__(
        self,
        content: Optional[Union[BaseComponent, ft.Control]] = None,
        padding: Union[int, Tuple[int, int, int, int]] = 0,
        margin: Union[int, Tuple[int, int, int, int]] = 0,
        width: Optional[int] = None,
        height: Optional[int] = None,
        bgcolor: Optional[str] = None,
        border_radius: Union[int, Tuple[int, int, int, int]] = 0,
        border: Union[bool, ft.Border] = False,
        alignment: Optional[str] = None,
        **kwargs
    ):
        super().__init__()
        
        # 存储内容
        self._content = content
        
        # 设置对齐方式
        alignment_value = None
        if alignment:
            # 如果已经是Alignment对象，直接使用
            if isinstance(alignment, ft.Alignment):
                alignment_value = alignment
            else:
                # 如果是字符串，映射到对应的Alignment对象
                alignment_map = {
                    "center": ft.alignment.center,
                    "top_left": ft.alignment.top_left,
                    "top_center": ft.alignment.top_center,
                    "top_right": ft.alignment.top_right,
                    "center_left": ft.alignment.center_left,
                    "center_right": ft.alignment.center_right,
                    "bottom_left": ft.alignment.bottom_left,
                    "bottom_center": ft.alignment.bottom_center,
                    "bottom_right": ft.alignment.bottom_right,
                }
                alignment_value = alignment_map.get(alignment, ft.alignment.center)
        
        # 设置边框
        border_value = None
        if isinstance(border, bool) and border:
            border_value = ft.border.all(1, "#e0e0e0")
        elif isinstance(border, ft.Border):
            border_value = border
        
        # 设置初始属性
        self._properties.update({
            "padding": padding,
            "margin": margin,
            "width": width,
            "height": height,
            "bgcolor": bgcolor,
            "border_radius": border_radius,
            "border": border_value,
            "alignment": alignment_value,
            **kwargs
        })
    
    def build(self) -> ft.Container:
        """构建Flet Container对象
        
        Returns:
            ft.Container: Flet Container对象
        """
        # 处理内容
        content = None
        if self._content:
            if isinstance(self._content, BaseComponent):
                content = self._content.build()
            else:
                content = self._content
        
        container = ft.Container(content=content)
        self._apply_properties(container)
        self._bind_events(container)
        # 保存已构建的控件引用
        self._built_control = container
        return container

class Card(BaseComponent):
    """卡片容器组件
    
    封装了Flet的Card，提供简洁的API和链式配置支持。
    
    Args:
        content: 卡片内容（BaseComponent或Flet Control）
        padding: 内边距
        margin: 外边距
        width: 卡片宽度
        height: 卡片高度
        elevation: 阴影高度
    """
    
    def __init__(
        self,
        content: Optional[Union[BaseComponent, ft.Control]] = None,
        padding: Union[int, Tuple[int, int, int, int]] = 16,
        margin: Union[int, Tuple[int, int, int, int]] = 8,
        width: Optional[int] = None,
        height: Optional[int] = None,
        elevation: int = 2,
        **kwargs
    ):
        super().__init__()
        
        # 存储内容
        self._content = content
        
        # 设置初始属性
        self._properties.update({
            "padding": padding,
            "margin": margin,
            "width": width,
            "height": height,
            "elevation": elevation,
            **kwargs
        })
    
    def build(self) -> ft.Card:
        """构建Flet Card对象
        
        Returns:
            ft.Card: Flet Card对象
        """
        # 处理内容
        content = None
        if self._content:
            if isinstance(self._content, BaseComponent):
                content = self._content.build()
            else:
                content = self._content
        
        card = ft.Card(content=content)
        self._apply_properties(card)
        self._bind_events(card)
        # 保存已构建的控件引用
        self._built_control = card
        return card



class Column(BaseComponent):
    """列布局组件
    
    封装了Flet的Column，用于垂直排列子组件。
    
    Args:
        controls: 子组件列表
        spacing: 子组件间距
        alignment: 对齐方式
        horizontal_alignment: 水平对齐方式
        width: 列宽度
        height: 列高度
        wrap: 是否换行
    """
    
    def __init__(
        self,
        controls: Optional[List[Union[BaseComponent, ft.Control]]] = None,
        children: Optional[List[Union[BaseComponent, ft.Control]]] = None,
        spacing: int = 10,
        alignment: Optional[str] = None,
        horizontal_alignment: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        wrap: bool = False,
        **kwargs
    ):
        super().__init__()
        
        # 存储子组件，同时支持controls和children参数
        self._children_list = controls or children or []
        
        # 设置对齐方式
        alignment_value = None
        if alignment:
            alignment_map = {
                "start": ft.MainAxisAlignment.START,
                "center": ft.MainAxisAlignment.CENTER,
                "end": ft.MainAxisAlignment.END,
                "space_between": ft.MainAxisAlignment.SPACE_BETWEEN,
                "space_around": ft.MainAxisAlignment.SPACE_AROUND,
                "space_evenly": ft.MainAxisAlignment.SPACE_EVENLY,
            }
            alignment_value = alignment_map.get(alignment, ft.MainAxisAlignment.START)
        
        # 设置水平对齐方式
        horizontal_alignment_value = None
        if horizontal_alignment:
            horizontal_alignment_map = {
                "start": ft.CrossAxisAlignment.START,
                "center": ft.CrossAxisAlignment.CENTER,
                "end": ft.CrossAxisAlignment.END,
                "stretch": ft.CrossAxisAlignment.STRETCH,
            }
            horizontal_alignment_value = horizontal_alignment_map.get(horizontal_alignment, ft.CrossAxisAlignment.START)
        
        # 设置初始属性
        self._properties.update({
            "spacing": spacing,
            "alignment": alignment_value,
            "horizontal_alignment": horizontal_alignment_value,
            "width": width,
            "height": height,
            "wrap": wrap,
            **kwargs
        })
    
    def build(self) -> ft.Column:
        """构建Flet Column对象
        
        Returns:
            ft.Column: Flet Column对象
        """
        # 处理子组件
        children = []
        for child in self._children_list:
            if isinstance(child, BaseComponent):
                children.append(child.build())
            else:
                children.append(child)
        
        column = ft.Column(controls=children)
        self._apply_properties(column)
        self._bind_events(column)
        # 保存已构建的控件引用
        self._built_control = column
        return column

class Row(BaseComponent):
    """行布局组件
    
    封装了Flet的Row，用于水平排列子组件。
    
    Args:
        controls: 子组件列表
        spacing: 子组件间距
        alignment: 对齐方式
        vertical_alignment: 垂直对齐方式
        width: 行宽度
        height: 行高度
        wrap: 是否换行
    """
    
    def __init__(
        self,
        controls: Optional[List[Union[BaseComponent, ft.Control]]] = None,
        children: Optional[List[Union[BaseComponent, ft.Control]]] = None,
        spacing: int = 10,
        alignment: Optional[str] = None,
        vertical_alignment: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        wrap: bool = False,
        **kwargs
    ):
        super().__init__()
        
        # 存储子组件，同时支持controls和children参数
        self._children_list = controls or children or []
        
        # 设置对齐方式
        alignment_value = None
        if alignment:
            alignment_map = {
                "start": ft.MainAxisAlignment.START,
                "center": ft.MainAxisAlignment.CENTER,
                "end": ft.MainAxisAlignment.END,
                "space_between": ft.MainAxisAlignment.SPACE_BETWEEN,
                "space_around": ft.MainAxisAlignment.SPACE_AROUND,
                "space_evenly": ft.MainAxisAlignment.SPACE_EVENLY,
            }
            alignment_value = alignment_map.get(alignment, ft.MainAxisAlignment.START)
        
        # 设置垂直对齐方式
        vertical_alignment_value = None
        if vertical_alignment:
            vertical_alignment_map = {
                "start": ft.CrossAxisAlignment.START,
                "center": ft.CrossAxisAlignment.CENTER,
                "end": ft.CrossAxisAlignment.END,
                "stretch": ft.CrossAxisAlignment.STRETCH,
            }
            vertical_alignment_value = vertical_alignment_map.get(vertical_alignment, ft.CrossAxisAlignment.START)
        
        # 设置初始属性
        self._properties.update({
            "spacing": spacing,
            "alignment": alignment_value,
            "vertical_alignment": vertical_alignment_value,
            "width": width,
            "height": height,
            "wrap": wrap,
            **kwargs
        })
    
    def build(self) -> ft.Row:
        """构建Flet Row对象
        
        Returns:
            ft.Row: Flet Row对象
        """
        # 处理子组件
        children = []
        for child in self._children_list:
            if isinstance(child, BaseComponent):
                children.append(child.build())
            else:
                children.append(child)
        
        row = ft.Row(controls=children)
        self._apply_properties(row)
        self._bind_events(row)
        # 保存已构建的控件引用
        self._built_control = row
        return row