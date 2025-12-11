# Gyro 交互界面工具集

基于Flet框架的交互仿真界面生成工具，提供简洁易用的API，用于快速创建基于Flet框架的交互仿真界面。

## 功能特点

- **简洁易用的API**：封装Flet核心组件，提供链式配置支持
- **丰富的UI组件**：包含按钮、输入框、下拉菜单、数据表格、图表等多种UI组件
- **统一的布局管理**：支持灵活的布局系统，方便构建复杂界面
- **事件驱动架构**：实现事件总线机制，支持组件间的事件通信
- **可扩展设计**：基于组件化设计，支持自定义组件扩展
- **完善的测试套件**：包含单元测试、集成测试和功能测试
- **丰富的示例代码**：提供多种使用示例，方便快速上手

## 安装方法

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 导入工具集

```python
from interface import App, Page
from interface.components import Button, Input
from interface.layout import Column
```

## 快速开始

### 基本示例

```python
from interface import App, Page
from interface.components import Button, Input
from interface.layout import Column

# 创建应用实例
app = App(title="陀螺仪仿真系统")

# 主函数
def main(page: Page):
    # 创建布局
    layout = Column(
        spacing=10,
        controls=[
            Button(
                text="点击我",
                on_click=lambda e: print("按钮被点击")
            ),
            Input(
                label="输入框",
                placeholder="请输入内容"
            )
        ]
    )
    
    # 添加布局到页面
    page.add(layout)
    
# 运行应用
app.run(main)
```

## 目录结构

```
interface/
├── base.py               # 核心基类（App, Page, BaseComponent）
├── components/           # UI组件库
│   ├── buttons.py        # 按钮组件
│   ├── charts.py         # 图表组件
│   ├── containers.py     # 容器组件
│   ├── datatables.py     # 数据表格组件
│   ├── dropdowns.py      # 下拉菜单组件
│   ├── inputs.py         # 输入框组件
│   ├── progress.py       # 进度条组件
│   ├── text.py           # 文本组件
│   └── __init__.py       # 组件导出
├── events/               # 事件系统
│   └── __init__.py       # 事件总线实现
├── examples/             # 使用示例
│   └── basic_example.py  # 基础示例
├── layout/               # 布局系统
│   └── __init__.py       # 布局组件导出
├── tests/                # 测试套件
│   ├── test_base.py      # 核心组件测试
│   ├── test_components.py # 组件测试
│   └── test_utils.py     # 工具类测试
├── utils/                # 工具类
│   ├── config.py         # 配置管理
│   └── __init__.py       # 工具类导出
├── __init__.py           # 包导出
└── README.md             # 本文档
```

## 核心组件

### 1. App类

应用程序类，用于创建和管理Flet应用。

```python
app = App(title="应用标题", width=800, height=600)
app.run(main_function)
```

### 2. Page类

页面类，封装Flet的Page对象，提供便捷的API。

```python
def main(page: Page):
    # 设置页面标题
    page.title = "页面标题"
    # 添加控件
    page.add(control)
    # 更新页面
    page.update()
```

### 3. BaseComponent类

所有组件的基类，提供统一的组件管理和配置接口。

```python
class CustomComponent(BaseComponent):
    def build(self):
        return ft.Control()
```

## 组件库

### 按钮组件

```python
button = Button(
    text="按钮文本",
    on_click=lambda e: print("点击事件"),
    color="white",
    bgcolor="blue"
)
```

### 输入框组件

```python
input_field = Input(
    label="输入框标签",
    placeholder="提示文本",
    value="初始值",
    on_change=lambda e: print("值变化")
)
```

### 图表组件

```python
line_chart = LineChart(
    width=600,
    height=400,
    title="折线图",
    xlabel="X轴",
    ylabel="Y轴"
)
line_chart.update_chart(x_data, y_data)
```

## 布局系统

### 列布局

```python
column = Column(
    spacing=10,
    alignment="center",
    horizontal_alignment="center",
    controls=[
        # 子组件
    ]
)
```

### 行布局

```python
row = Row(
    spacing=10,
    alignment="center",
    vertical_alignment="center",
    controls=[
        # 子组件
    ]
)
```

## 事件系统

### 事件订阅与发布

```python
# 订阅事件
def event_handler(data):
    print(f"事件被触发，数据: {data}")

subscribe("event_name", event_handler)

# 发布事件
publish("event_name", "事件数据")
```

## 配置管理

```python
from interface.utils import config_manager

# 加载配置
config_manager.load("config.json")

# 获取配置
value = config_manager.get("key.path", "default_value")

# 设置配置
config_manager.set("key.path", "new_value")

# 保存配置
config_manager.save("config.json")
```

## 开发指南

### 创建自定义组件

```python
from interface.base import BaseComponent
import flet as ft

class CustomComponent(BaseComponent):
    def __init__(self, custom_property=""):
        super().__init__()
        self._properties["custom_property"] = custom_property
    
    def build(self):
        # 创建并配置Flet控件
        control = ft.Control()
        # 应用属性
        self._apply_properties(control)
        # 绑定事件
        self._bind_events(control)
        return control
```

### 组件注册

自定义组件会自动注册到组件注册表中，可以通过名称获取组件类：

```python
from interface.base import BaseComponent

# 获取组件类
component_cls = BaseComponent.get_component("CustomComponent")
# 创建组件实例
component = component_cls()
```

## 测试

### 运行测试

```bash
# 运行所有测试
python -m pytest interface/tests/

# 运行特定测试文件
python -m pytest interface/tests/test_base.py

# 运行特定测试用例
python -m pytest interface/tests/test_base.py::TestBaseComponent::test_initialization
```

### 测试覆盖率

```bash
python -m pytest interface/tests/ --cov=interface --cov-report=term-missing
```

## 示例

### 基本示例

```bash
python interface/examples/basic_example.py
```

## 版本历史

- v1.0.0 (2025-12-11): 初始版本，包含核心组件和基本功能

## 许可证

MIT License

## 贡献

欢迎提交问题和改进建议！

## 联系方式

- 项目主页: https://github.com/gyro-project/interface
- 邮件: dev@gyro-project.com
