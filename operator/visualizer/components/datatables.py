"""数据表格组件

该模块实现了数据表格组件，支持列定义、行数据、选择模式等功能，
提供简洁易用的API，支持属性配置和事件绑定。
"""

import flet as ft
from typing import Callable, List, Optional, Tuple, Dict, Any
from ..core.base import BaseComponent

class DataTable(BaseComponent):
    """数据表格组件
    
    封装了Flet的数据表格组件，提供简洁的API和链式配置支持。
    
    Args:
        columns: 列定义列表，格式为[(列名, 字段名, 宽度), ...]
        rows: 行数据列表，格式为[{字段名1: 值1, 字段名2: 值2, ...}, ...]
        on_select: 行选择事件处理函数
        width: 表格宽度
        height: 表格高度
        show_header: 是否显示表头
        show_checkbox_column: 是否显示复选框列
        border: 是否显示边框
    """
    
    def __init__(
        self,
        columns: List[Tuple[str, str, int]] = None,
        rows: List[Dict[str, Any]] = None,
        on_select: Optional[Callable] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        show_header: bool = True,
        show_checkbox_column: bool = True,
        border: bool = True,
        **kwargs
    ):
        super().__init__()
        
        # 转换列格式
        table_columns = []
        if columns:
            table_columns = [
                ft.DataColumn(ft.Text(label)) for label, _, _ in columns
            ]
        
        # 转换行格式
        table_rows = []
        if rows and columns:
            field_names = [field for _, field, _ in columns]
            table_rows = [
                ft.DataRow(
                    cells=[ft.DataCell(ft.Text(str(row.get(field, "")))) for field in field_names]
                )
                for row in rows
            ]
        
        # 设置初始属性
        self._properties.update({
            "columns": table_columns,
            "rows": table_rows,
            "width": width,
            "height": height,
            "show_header": show_header,
            "show_checkbox_column": show_checkbox_column,
            "border": ft.border.all(1, "#e0e0e0") if border else None,
            **kwargs
        })
        
        # 绑定事件
        if on_select:
            self.on("row_select", on_select)
    
    def build(self) -> ft.DataTable:
        """构建Flet DataTable对象
        
        Returns:
            ft.DataTable: Flet DataTable对象
        """
        table = ft.DataTable()
        self._apply_properties(table)
        self._bind_events(table)
        return table