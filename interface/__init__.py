"""Gyro 交互界面工具集 - 基于Flet框架的交互仿真界面生成工具

该工具集提供了一套简洁易用的API，用于快速创建基于Flet框架的交互仿真界面。
支持各种界面组件的创建、配置和事件绑定，具有良好的可扩展性和易用性。

主要功能：
- 封装Flet核心组件，提供简洁易用的API
- 支持组件属性的链式配置
- 实现统一的布局管理系统
- 提供便捷的事件处理机制
- 支持组件间的事件通信
- 提供丰富的使用示例和API文档

使用示例：
```python
from gyro.interface import App, Page
from gyro.interface.components import Button, Input
from gyro.interface.layout import Column

app = App(title="仿真界面")

def main(page: Page):
    layout = Column(
        children=[
            Button("点击我", on_click=lambda e: print("按钮被点击")),
            Input(label="输入框", placeholder="请输入内容")
        ]
    )
    page.add(layout.build())

app.run(main)
```
"""

# 导入核心组件
from .base import App, Page, BaseComponent
from .components import *
from .layout import *
from .events import *
from .utils import *

# 版本信息
__version__ = "1.0.0"
__author__ = "Gyro Development Team"
__description__ = "基于Flet框架的交互仿真界面生成工具"
