# 示例代码

Gyro 交互界面工具集的示例代码，展示了如何使用工具集创建各种交互仿真界面。

## 示例列表

| 示例名称 | 文件名 | 描述 |
|---------|--------|------|
| 基础示例 | basic_example.py | 展示了如何创建基本的交互界面 |
| 组件示例 | component_example.py | 展示了如何使用各种UI组件 |
| 布局示例 | layout_example.py | 展示了如何使用各种布局组件 |
| 事件示例 | event_example.py | 展示了如何使用事件系统 |
| 配置示例 | config_example.py | 展示了如何使用配置管理 |
| 样式示例 | style_example.py | 展示了如何使用样式管理 |
| 图表示例 | chart_example.py | 展示了如何使用图表组件 |
| 仿真界面示例 | simulation_example.py | 展示了如何创建完整的仿真界面 |

## 基本使用

### 1. 运行示例

使用Python命令运行示例文件。

```bash
# 运行基础示例
python interface/examples/basic_example.py

# 运行组件示例
python interface/examples/component_example.py

# 运行布局示例
python interface/examples/layout_example.py
```

### 2. 示例结构

所有示例都遵循以下基本结构：

```python
from interface import App, Page

# 创建应用实例
app = App(title="示例名称")

def main(page: Page):
    # 构建界面
    # ...

# 运行应用
app.run(main)
```

## 示例详细说明

### 1. 基础示例

**文件名**: basic_example.py

**描述**: 展示了如何创建基本的交互界面，包括应用初始化、页面布局和组件添加。

**功能点**:
- 应用初始化
- 页面配置
- 基本组件添加
- 简单事件处理

**使用方法**:
```bash
python interface/examples/basic_example.py
```

### 2. 组件示例

**文件名**: component_example.py

**描述**: 展示了如何使用各种UI组件，包括按钮、输入框、下拉菜单、复选框等。

**功能点**:
- 按钮组件
- 输入框组件
- 下拉菜单组件
- 复选框组件
- 开关组件
- 滑块组件

**使用方法**:
```bash
python interface/examples/component_example.py
```

### 3. 布局示例

**文件名**: layout_example.py

**描述**: 展示了如何使用各种布局组件，包括列布局、行布局、网格布局等。

**功能点**:
- 列布局
- 行布局
- 网格布局
- 嵌套布局
- 扩展组件
- 间隔组件

**使用方法**:
```bash
python interface/examples/layout_example.py
```

### 4. 事件示例

**文件名**: event_example.py

**描述**: 展示了如何使用事件系统，包括事件订阅、发布和取消订阅。

**功能点**:
- 事件订阅
- 事件发布
- 事件取消订阅
- 事件总线使用
- 组件间通信

**使用方法**:
```bash
python interface/examples/event_example.py
```

### 5. 配置示例

**文件名**: config_example.py

**描述**: 展示了如何使用配置管理，包括配置加载、保存和修改。

**功能点**:
- 配置加载
- 配置保存
- 配置获取
- 配置设置
- 配置合并
- JSON和YAML格式支持

**使用方法**:
```bash
python interface/examples/config_example.py
```

### 6. 样式示例

**文件名**: style_example.py

**描述**: 展示了如何使用样式管理，包括样式定义、继承和应用。

**功能点**:
- 样式定义
- 样式继承
- 样式应用
- 样式组合
- 主题切换

**使用方法**:
```bash
python interface/examples/style_example.py
```

### 7. 图表示例

**文件名**: chart_example.py

**描述**: 展示了如何使用图表组件，包括折线图、柱状图等。

**功能点**:
- 折线图
- 柱状图
- 实时数据更新
- 图表配置
- 数据可视化

**使用方法**:
```bash
python interface/examples/chart_example.py
```

### 8. 仿真界面示例

**文件名**: simulation_example.py

**描述**: 展示了如何创建完整的仿真界面，包括配置面板、控制按钮、实时图表和日志显示。

**功能点**:
- 完整的仿真界面布局
- 仿真配置面板
- 仿真控制按钮
- 实时数据可视化
- 仿真日志显示
- 多线程仿真执行

**使用方法**:
```bash
python interface/examples/simulation_example.py
```

## 示例开发指南

### 1. 创建新示例

创建新的示例文件，遵循以下步骤：

1. 在examples目录下创建新的Python文件
2. 导入必要的模块
3. 创建应用实例
4. 实现main函数，构建界面
5. 运行应用

### 2. 示例模板

```python
"""示例名称

简要描述示例的功能和用途。
"""

from interface import App, Page
from interface.components import *
from interface.layout import *
from interface.events import *
from interface.utils import *

# 创建应用实例
app = App(
    title="示例名称",
    width=800,
    height=600
)

def main(page: Page):
    """主函数，构建应用界面"""
    # 1. 初始化界面组件
    # ...
    
    # 2. 布局界面
    # ...
    
    # 3. 绑定事件
    # ...
    
    # 4. 添加到页面
    # ...

# 运行应用
app.run(main)
```

### 3. 示例最佳实践

- **保持示例简洁**：每个示例只展示一个功能点，便于理解和学习
- **添加详细注释**：为示例代码添加详细的注释，解释每个步骤的作用
- **使用清晰的命名**：使用清晰的变量名和函数名，提高代码的可读性
- **遵循代码规范**：遵循PEP 8代码规范，提高代码的一致性
- **添加示例说明**：在示例文件开头添加详细的说明，解释示例的功能和用途

## 示例扩展

### 1. 自定义示例

可以基于现有示例创建自定义示例，扩展功能或修改配置。

```python
# 基于基础示例创建自定义示例
from interface import App, Page
from interface.components import Button, Input

app = App(title="自定义示例")

def main(page: Page):
    # 添加自定义组件
    button = Button(
        text="自定义按钮",
        on_click=lambda e: print("自定义按钮被点击"),
        color="white",
        bgcolor="green"
    )
    
    input_field = Input(
        label="自定义输入框",
        placeholder="请输入内容"
    )
    
    # 布局组件
    layout = Column(
        spacing=10,
        controls=[button, input_field]
    )
    
    # 添加到页面
    page.add(layout.build())

app.run(main)
```

### 2. 组合示例

可以组合多个示例的功能，创建更复杂的应用。

```python
# 组合组件示例和事件示例
from interface import App, Page
from interface.components import Button, Input
from interface.layout import Column
from interface.events import subscribe, publish

app = App(title="组合示例")

def main(page: Page):
    # 定义事件处理函数
    def handle_button_click(data):
        print(f"按钮被点击，数据: {data}")
    
    def handle_input_change(data):
        print(f"输入框值变化: {data}")
    
    # 订阅事件
    subscribe("button_clicked", handle_button_click)
    subscribe("input_changed", handle_input_change)
    
    # 创建组件
    button = Button(
        text="点击我",
        on_click=lambda e: publish("button_clicked", "按钮点击事件")
    )
    
    input_field = Input(
        label="输入框",
        placeholder="请输入内容",
        on_change=lambda e: publish("input_changed", e.control.value)
    )
    
    # 布局组件
    layout = Column(
        spacing=10,
        controls=[button, input_field]
    )
    
    # 添加到页面
    page.add(layout.build())

app.run(main)
```

## 调试示例

### 1. 启用调试模式

在创建应用实例时，启用调试模式。

```python
app = App(
    title="示例名称",
    debug=True
)
```

### 2. 添加日志

在示例代码中添加日志，便于调试。

```python
import logging

# 配置日志
logging.basicConfig(level=logging.DEBUG)

# 在代码中添加日志
logging.debug("调试信息")
logging.info("信息")
logging.warning("警告")
logging.error("错误")
```

### 3. 使用断点

在示例代码中添加断点，使用调试器调试。

```python
def main(page: Page):
    # 添加断点
    import pdb; pdb.set_trace()
    # ...
```

## 性能优化

### 1. 避免频繁更新

避免在事件处理函数中频繁更新页面。

```python
# 不好的做法
def handle_input_change(e):
    for i in range(100):
        label.value = f"值: {i}"
        page.update()

# 好的做法
def handle_input_change(e):
    for i in range(100):
        label.value = f"值: {i}"
    page.update()  # 只更新一次
```

### 2. 使用批量更新

使用批量更新，减少页面刷新次数。

```python
# 使用批量更新
with page.batch_update():
    label1.value = "更新值1"
    label2.value = "更新值2"
    button.text = "更新按钮"
```

### 3. 使用延迟加载

对于大型页面，使用延迟加载，只加载可见区域的组件。

```python
# 使用延迟加载
from interface.components import LazyLoad

lazy_component = LazyLoad(
    load_function=lambda: create_heavy_component(),
    placeholder="加载中..."
)
```

## 兼容性

所有示例都兼容Flet框架的最新版本，支持以下平台：
- Web浏览器
- 桌面应用（Windows, macOS, Linux）
- 移动应用（iOS, Android）

## 版本历史

- v1.0.0 (2025-12-11): 初始版本，包含基本示例

## 许可证

MIT License
