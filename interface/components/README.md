# UI组件库

Gyro 交互界面工具集的UI组件库，包含各种常用的UI组件，用于构建基于Flet框架的交互仿真界面。

## 组件列表

| 组件名称 | 模块文件 | 描述 |
|---------|---------|------|
| Button | buttons.py | 普通按钮组件 |
| IconButton | buttons.py | 图标按钮组件 |
| FloatingActionButton | buttons.py | 浮动按钮组件 |
| Input | inputs.py | 输入框组件 |
| TextField | inputs.py | 文本字段组件 |
| NumericInput | inputs.py | 数值输入框组件 |
| Slider | inputs.py | 滑块组件 |
| Checkbox | inputs.py | 复选框组件 |
| Switch | inputs.py | 开关组件 |
| Dropdown | dropdowns.py | 下拉菜单组件 |
| RadioGroup | dropdowns.py | 单选组组件 |
| DataTable | datatables.py | 数据表格组件 |
| Container | containers.py | 容器组件 |
| Card | containers.py | 卡片容器组件 |
| Column | containers.py | 列布局组件 |
| Row | containers.py | 行布局组件 |
| Text | text.py | 文本组件 |
| ProgressBar | progress.py | 进度条组件 |
| CircularProgress | progress.py | 圆形进度条组件 |
| MatplotlibChart | charts.py | Matplotlib图表组件 |
| LineChart | charts.py | 折线图组件 |
| BarChart | charts.py | 柱状图组件 |

## 组件特点

- **统一的API**：所有组件继承自BaseComponent，提供一致的使用方式
- **链式配置**：支持属性的链式调用，代码更简洁易读
- **事件绑定**：支持绑定各种事件处理函数
- **样式定制**：支持自定义组件样式
- **响应式设计**：支持响应式布局和自适应
- **类型安全**：提供完整的类型注解

## 基本使用

### 导入组件

```python
from interface.components import Button, Input, Column
```

### 创建组件

```python
# 创建按钮组件
button = Button(
    text="点击我",
    on_click=lambda e: print("按钮被点击"),
    color="white",
    bgcolor="blue",
    width=150
)

# 创建输入框组件
input_field = Input(
    label="输入框",
    placeholder="请输入内容",
    value="初始值",
    on_change=lambda e: print("值变化")
)

# 创建列布局组件
column = Column(
    spacing=10,
    alignment="center",
    controls=[button, input_field]
)
```

### 添加到页面

```python
from interface.base import App, Page

app = App(title="组件示例")

def main(page: Page):
    # 将组件添加到页面
    page.add(column.build())
    
app.run(main)
```

## 组件分类

### 1. 按钮组件

提供各种类型的按钮组件，用于触发交互操作。

```python
# 普通按钮
button = Button("点击我", on_click=lambda e: print("点击事件"))

# 图标按钮
icon_button = IconButton(icon="add", on_click=lambda e: print("添加"))

# 浮动按钮
fab = FloatingActionButton(icon="edit", on_click=lambda e: print("编辑"))
```

### 2. 输入组件

提供各种类型的输入组件，用于用户输入数据。

```python
# 文本输入框
input_field = Input(label="文本输入", placeholder="请输入文本")

# 数值输入框
numeric_input = NumericInput(label="数值输入", min_value=0, max_value=100, value=50)

# 滑块
slider = Slider(min=0, max=100, value=50, on_change=lambda e: print(f"滑块值: {e.control.value}"))

# 复选框
checkbox = Checkbox(label="复选框", value=True, on_change=lambda e: print(f"复选框状态: {e.control.value}"))

# 开关
switch = Switch(label="开关", value=False, on_change=lambda e: print(f"开关状态: {e.control.value}"))
```

### 3. 选择组件

提供各种类型的选择组件，用于从多个选项中选择。

```python
# 下拉菜单
dropdown = Dropdown(
    label="下拉菜单",
    options=[("option1", "选项1"), ("option2", "选项2")],
    value="option1",
    on_change=lambda e: print(f"选择值: {e.control.value}")
)

# 单选组
radio_group = RadioGroup(
    options=[("option1", "选项1"), ("option2", "选项2")],
    value="option1",
    on_change=lambda e: print(f"单选组值: {e.control.value}")
)
```

### 4. 数据展示组件

提供数据展示组件，用于展示结构化数据。

```python
# 数据表格
columns = [
    ("列1", "field1", 100),
    ("列2", "field2", 150),
    ("列3", "field3", 200)
]
rows = [
    {"field1": "值1", "field2": "值2", "field3": "值3"},
    {"field1": "值4", "field2": "值5", "field3": "值6"}
]
data_table = DataTable(columns=columns, rows=rows)
```

### 5. 容器组件

提供各种容器组件，用于组织和布局其他组件。

```python
# 普通容器
container = Container(
    content=button,
    padding=10,
    margin=5,
    width=200,
    height=100,
    bgcolor="lightgray",
    border_radius=5
)

# 卡片容器
card = Card(
    content=column,
    padding=16,
    margin=8,
    width=300,
    elevation=2
)
```

### 6. 布局组件

提供布局组件，用于组织和排列其他组件。

```python
# 列布局
column = Column(
    controls=[button, input_field],
    spacing=10,
    alignment="center",
    horizontal_alignment="center"
)

# 行布局
row = Row(
    controls=[button, input_field],
    spacing=10,
    alignment="center",
    vertical_alignment="center"
)
```

### 7. 文本组件

提供文本展示组件，用于显示文本内容。

```python
text = Text(
    value="这是一段文本",
    size=16,
    color="blue",
    weight="bold",
    italic=True,
    underline=True
)
```

### 8. 进度组件

提供进度指示组件，用于显示操作进度。

```python
# 线性进度条
progress_bar = ProgressBar(
    value=0.5,
    color="green",
    bgcolor="lightgray",
    width=300
)

# 圆形进度条
circular_progress = CircularProgress(
    value=0.7,
    color="blue",
    width=50,
    height=50
)
```

### 9. 图表组件

提供基于Matplotlib的图表组件，用于数据可视化。

```python
# 折线图
line_chart = LineChart(
    width=600,
    height=400,
    title="折线图",
    xlabel="X轴",
    ylabel="Y轴"
)
line_chart.update_chart(x_data, y_data)

# 柱状图
bar_chart = BarChart(
    width=600,
    height=400,
    title="柱状图",
    xlabel="X轴",
    ylabel="Y轴"
)
bar_chart.update_chart(x_data, y_data)
```

## 组件使用模式

### 1. 基础使用

```python
from interface.components import Button

# 创建组件
button = Button(
    text="点击我",
    on_click=lambda e: print("按钮被点击")
)

# 构建并添加到页面
page.add(button.build())
```

### 2. 链式配置

```python
from interface.components import Button

# 链式配置组件属性
button = Button()
    .text("点击我")
    .on_click(lambda e: print("按钮被点击"))
    .color("white")
    .bgcolor("blue")
    .width(150)

# 构建并添加到页面
page.add(button.build())
```

### 3. 布局嵌套

```python
from interface.components import Column, Button, Input

# 创建嵌套布局
layout = Column()
    .spacing(10)
    .alignment("center")
    .add_child(
        Button("按钮1", on_click=lambda e: print("按钮1被点击"))
    )
    .add_child(
        Input(label="输入框", placeholder="请输入内容")
    )
    .add_child(
        Button("按钮2", on_click=lambda e: print("按钮2被点击"))
    )

# 构建并添加到页面
page.add(layout.build())
```

## 组件API设计

### 1. 初始化参数

所有组件都支持通过初始化参数设置基本属性：

```python
component = ComponentName(
    property1=value1,
    property2=value2,
    on_event=handler
)
```

### 2. 链式配置方法

所有组件都支持通过链式方法设置属性：

```python
component = ComponentName()
    .property1(value1)
    .property2(value2)
    .on_event(handler)
```

### 3. 事件绑定

所有组件都支持通过`on`方法绑定事件：

```python
component = ComponentName()
    .on("click", lambda e: print("点击事件"))
    .on("change", lambda e: print("值变化事件"))
```

### 4. 子组件管理

布局组件支持添加和移除子组件：

```python
layout = Column()
    .add_child(component1)
    .add_child(component2)
    .remove_child(component1)
```

## 自定义组件

可以通过继承BaseComponent类创建自定义组件：

```python
from interface.base import BaseComponent
import flet as ft

class CustomComponent(BaseComponent):
    def __init__(self, custom_property=""):
        super().__init__()
        self._properties["custom_property"] = custom_property
        
    def build(self):
        # 创建Flet控件
        control = ft.Control()
        # 应用属性
        self._apply_properties(control)
        # 绑定事件
        self._bind_events(control)
        return control
```

## 样式定制

组件支持通过CSS样式进行定制：

```python
button = Button(
    text="样式按钮",
    style={
        "background-color": "blue",
        "color": "white",
        "padding": "10px 20px",
        "border-radius": "5px",
        "font-size": "16px"
    }
)
```

## 性能优化

- **延迟构建**：组件仅在调用`build()`方法时才会创建Flet控件
- **属性缓存**：组件属性仅在调用`build()`或`update()`方法时才会应用到Flet控件
- **事件防抖**：频繁触发的事件会自动防抖，减少性能开销
- **批量更新**：支持批量更新组件属性，减少页面刷新次数

## 兼容性

所有组件都兼容Flet框架的最新版本，支持以下平台：
- Web浏览器
- 桌面应用（Windows, macOS, Linux）
- 移动应用（iOS, Android）

## 示例

### 基本组件示例

```python
from interface import App, Page
from interface.components import (
    Column, Button, Input, Checkbox, Switch, Slider,
    Dropdown, RadioGroup, Text, ProgressBar
)

app = App(title="组件示例")

def main(page: Page):
    layout = Column(
        spacing=15,
        padding=20,
        controls=[
            Text("组件示例", size=24, weight="bold"),
            Button("普通按钮", on_click=lambda e: print("按钮被点击")),
            Input(label="输入框", placeholder="请输入内容"),
            Checkbox(label="复选框", value=True),
            Switch(label="开关", value=False),
            Slider(min=0, max=100, value=50),
            Dropdown(
                label="下拉菜单",
                options=[("option1", "选项1"), ("option2", "选项2")]
            ),
            RadioGroup(
                options=[("option1", "选项1"), ("option2", "选项2")],
                value="option1"
            ),
            ProgressBar(value=0.5)
        ]
    )
    page.add(layout.build())

app.run(main)
```

## 开发指南

### 添加新组件

1. 在components目录下创建新的模块文件
2. 定义继承自BaseComponent的新组件类
3. 实现build()方法，创建并配置Flet控件
4. 导出新组件到__init__.py文件
5. 更新README.md文件

### 组件开发最佳实践

- 保持组件API简洁易用
- 提供合理的默认值
- 支持链式配置
- 实现完整的类型注解
- 添加充分的文档注释
- 编写单元测试
- 考虑组件的可扩展性

## 测试

组件库包含完整的单元测试，位于`../tests/test_components.py`文件中。

```bash
# 运行组件测试
python -m pytest interface/tests/test_components.py -v
```

## 版本历史

- v1.0.0 (2025-12-11): 初始版本，包含基本UI组件

## 许可证

MIT License
