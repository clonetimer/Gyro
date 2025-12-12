# 布局系统

Gyro 交互界面工具集的布局系统，提供灵活的布局管理，用于组织和排列UI组件，构建复杂的交互仿真界面。

## 布局组件列表

| 组件名称 | 描述 |
|---------|------|
| Column | 列布局组件，用于垂直排列子组件 |
| Row | 行布局组件，用于水平排列子组件 |
| Grid | 网格布局组件，用于网格排列子组件 |
| Stack | 堆叠布局组件，用于重叠排列子组件 |
| Expanded | 扩展组件，用于扩展子组件的空间 |
| Spacer | 间隔组件，用于在布局中添加间隔 |
| Padding | 内边距组件，用于为子组件添加内边距 |
| Margin | 外边距组件，用于为子组件添加外边距 |
| Align | 对齐组件，用于对齐子组件 |

## 核心组件

### Column类

列布局组件，用于垂直排列子组件。

```python
from interface.layout import Column

# 创建列布局
column = Column(
    controls=[],  # 子组件列表
    spacing=10,  # 子组件间距
    alignment="center",  # 垂直对齐方式
    horizontal_alignment="center"  # 水平对齐方式
)
```

### Row类

行布局组件，用于水平排列子组件。

```python
from interface.layout import Row

# 创建行布局
row = Row(
    controls=[],  # 子组件列表
    spacing=10,  # 子组件间距
    alignment="center",  # 水平对齐方式
    vertical_alignment="center"  # 垂直对齐方式
)
```

### Grid类

网格布局组件，用于网格排列子组件。

```python
from interface.layout import Grid

# 创建网格布局
grid = Grid(
    controls=[],  # 子组件列表
    columns=3,  # 列数
    spacing=10,  # 子组件间距
    alignment="center"  # 对齐方式
)
```

### Stack类

堆叠布局组件，用于重叠排列子组件。

```python
from interface.layout import Stack

# 创建堆叠布局
stack = Stack(
    controls=[],  # 子组件列表
    alignment="center"  # 对齐方式
)
```

## 基本使用

### 1. 创建布局

使用布局组件创建布局，指定子组件和布局属性。

```python
from interface.layout import Column, Row

# 创建列布局
column = Column(
    spacing=15,
    padding=20,
    alignment="center",
    horizontal_alignment="center"
)

# 创建行布局
row = Row(
    spacing=10,
    alignment="center",
    vertical_alignment="center"
)
```

### 2. 添加子组件

使用`add_child`方法向布局中添加子组件。

```python
from interface.components import Button, Input
from interface.layout import Column

# 创建布局
layout = Column(spacing=10)

# 添加子组件
layout.add_child(Button("按钮1"))
layout.add_child(Input(label="输入框"))
layout.add_child(Button("按钮2"))
```

### 3. 嵌套布局

布局组件可以嵌套使用，构建复杂的界面结构。

```python
from interface.components import Button, Input, Text
from interface.layout import Column, Row

# 创建嵌套布局
main_layout = Column(
    spacing=20,
    padding=20,
    controls=[
        Text("嵌套布局示例", size=24, weight="bold"),
        Row(
            spacing=10,
            controls=[
                Button("左侧按钮"),
                Button("右侧按钮")
            ]
        ),
        Column(
            spacing=10,
            controls=[
                Input(label="输入框1"),
                Input(label="输入框2"),
                Input(label="输入框3")
            ]
        )
    ]
)
```

### 4. 扩展组件

使用`Expanded`组件扩展子组件的空间。

```python
from interface.components import Button
from interface.layout import Row, Expanded

# 创建行布局
layout = Row(
    controls=[
        Button("左侧按钮"),
        Expanded(
            Button("扩展按钮")  # 该按钮将扩展占据剩余空间
        ),
        Button("右侧按钮")
    ]
)
```

### 5. 间隔组件

使用`Spacer`组件在布局中添加间隔。

```python
from interface.components import Button
from interface.layout import Row, Spacer

# 创建行布局
layout = Row(
    controls=[
        Button("左侧按钮"),
        Spacer(),  # 该间隔将占据剩余空间，将右侧按钮推到最右侧
        Button("右侧按钮")
    ]
)
```

### 6. 内边距和外边距

使用`Padding`和`Margin`组件为子组件添加内边距和外边距。

```python
from interface.components import Button
from interface.layout import Padding, Margin

# 添加内边距
padded_button = Padding(
    content=Button("带内边距的按钮"),
    padding=20
)

# 添加外边距
margin_button = Margin(
    content=Button("带外边距的按钮"),
    margin=10
)
```

### 7. 对齐组件

使用`Align`组件对齐子组件。

```python
from interface.components import Button
from interface.layout import Align

# 对齐组件
aligned_button = Align(
    content=Button("对齐按钮"),
    alignment="top_right"  # 对齐方式
)
```

## 布局属性

### 1. 间距

使用`spacing`属性设置子组件之间的间距。

```python
from interface.layout import Column

# 设置间距
layout = Column(spacing=15)
```

### 2. 对齐方式

使用`alignment`和`horizontal_alignment`/`vertical_alignment`属性设置子组件的对齐方式。

```python
from interface.layout import Column, Row

# 列布局对齐方式
column = Column(
    alignment="center",  # 垂直对齐方式
    horizontal_alignment="center"  # 水平对齐方式
)

# 行布局对齐方式
row = Row(
    alignment="center",  # 水平对齐方式
    vertical_alignment="center"  # 垂直对齐方式
)
```

### 3. 内边距

使用`padding`属性设置布局的内边距。

```python
from interface.layout import Column

# 设置内边距
layout = Column(padding=20)

# 设置不同方向的内边距
layout = Column(padding=(10, 20, 10, 20))  # 上、右、下、左
```

### 4. 外边距

使用`margin`属性设置布局的外边距。

```python
from interface.layout import Column

# 设置外边距
layout = Column(margin=10)

# 设置不同方向的外边距
layout = Column(margin=(5, 10, 5, 10))  # 上、右、下、左
```

### 5. 宽度和高度

使用`width`和`height`属性设置布局的宽度和高度。

```python
from interface.layout import Column

# 设置宽度和高度
layout = Column(
    width=300,
    height=400
)
```

### 6. 可见性

使用`visible`属性设置布局的可见性。

```python
from interface.layout import Column

# 设置可见性
layout = Column(visible=True)
```

### 7. 可滚动

使用`scroll`属性设置布局是否可滚动。

```python
from interface.layout import Column

# 设置可滚动
layout = Column(scroll="vertical")
```

## 布局管理器

布局管理器用于管理布局的创建和更新，提供更高级的布局管理功能。

### 1. 创建布局

使用布局管理器创建布局。

```python
from interface.layout import LayoutManager

# 创建布局管理器
layout_manager = LayoutManager()

# 创建布局
layout = layout_manager.create_layout(
    type="column",
    properties={
        "spacing": 10,
        "alignment": "center"
    }
)
```

### 2. 更新布局

使用布局管理器更新布局。

```python
from interface.layout import LayoutManager

# 创建布局管理器
layout_manager = LayoutManager()

# 更新布局
layout_manager.update_layout(
    layout,
    properties={
        "spacing": 15,
        "alignment": "start"
    }
)
```

### 3. 布局验证

使用布局管理器验证布局。

```python
from interface.layout import LayoutManager

# 创建布局管理器
layout_manager = LayoutManager()

# 验证布局
is_valid = layout_manager.validate_layout(layout)
```

## 最佳实践

### 1. 布局设计原则

- **保持简洁**：布局应该简洁清晰，避免过于复杂的嵌套
- **使用语义化命名**：使用语义化的布局名称，便于理解和维护
- **考虑响应式设计**：设计响应式布局，适应不同屏幕尺寸
- **使用网格系统**：使用网格系统确保布局的一致性和对齐
- **避免硬编码尺寸**：避免使用硬编码的尺寸，使用相对尺寸和扩展组件

### 2. 嵌套层级

- **控制嵌套深度**：控制布局的嵌套深度，避免超过3-4层
- **使用模块化设计**：将复杂布局拆分为模块化组件，便于管理和维护
- **使用布局组件组合**：使用布局组件的组合，而不是嵌套

### 3. 响应式布局

- **使用百分比尺寸**：使用百分比尺寸，适应不同屏幕宽度
- **使用媒体查询**：使用媒体查询，根据屏幕尺寸调整布局
- **使用弹性布局**：使用弹性布局，让组件自动适应可用空间
- **考虑不同设备**：考虑不同设备的屏幕尺寸和方向

### 4. 性能优化

- **避免过度渲染**：避免过度渲染，只渲染可见的组件
- **使用延迟加载**：对于大型布局，使用延迟加载，只加载可见区域的组件
- **避免频繁更新**：避免频繁更新布局，使用批量更新
- **使用虚拟列表**：对于长列表，使用虚拟列表，只渲染可见项

## 示例

### 基本布局示例

```python
from interface import App, Page
from interface.components import Button, Input, Text
from interface.layout import Column, Row

app = App(title="布局系统示例")

def main(page: Page):
    # 创建主布局
    main_layout = Column(
        spacing=20,
        padding=20,
        controls=[
            Text("布局系统示例", size=24, weight="bold"),
            
            # 行布局示例
            Text("行布局示例", size=18, weight="bold"),
            Row(
                spacing=10,
                controls=[
                    Button("按钮1"),
                    Button("按钮2"),
                    Button("按钮3")
                ]
            ),
            
            # 列布局示例
            Text("列布局示例", size=18, weight="bold"),
            Column(
                spacing=10,
                controls=[
                    Input(label="输入框1"),
                    Input(label="输入框2"),
                    Input(label="输入框3")
                ]
            ),
            
            # 嵌套布局示例
            Text("嵌套布局示例", size=18, weight="bold"),
            Column(
                spacing=10,
                controls=[
                    Row(
                        spacing=10,
                        controls=[
                            Button("左侧按钮"),
                            Button("右侧按钮")
                        ]
                    ),
                    Input(label="中间输入框"),
                    Row(
                        spacing=10,
                        controls=[
                            Button("底部按钮1"),
                            Button("底部按钮2"),
                            Button("底部按钮3")
                        ]
                    )
                ]
            )
        ]
    )
    
    # 添加布局到页面
    page.add(main_layout.build())

app.run(main)
```

### 响应式布局示例

```python
from interface import App, Page
from interface.components import Button, Text
from interface.layout import Column, Row, Expanded, Spacer

app = App(title="响应式布局示例")

def main(page: Page):
    # 创建响应式布局
    main_layout = Column(
        spacing=20,
        padding=20,
        controls=[
            Text("响应式布局示例", size=24, weight="bold"),
            
            # 扩展组件示例
            Text("扩展组件示例", size=18, weight="bold"),
            Row(
                spacing=10,
                controls=[
                    Button("左侧按钮"),
                    Expanded(
                        Button("扩展按钮")
                    ),
                    Button("右侧按钮")
                ]
            ),
            
            # 间隔组件示例
            Text("间隔组件示例", size=18, weight="bold"),
            Row(
                spacing=10,
                controls=[
                    Button("左侧按钮"),
                    Spacer(),
                    Button("右侧按钮")
                ]
            )
        ]
    )
    
    # 添加布局到页面
    page.add(main_layout.build())

app.run(main)
```

## 性能优化

### 1. 使用Key

为布局组件添加Key，提高布局更新性能。

```python
from interface.layout import Column

# 添加Key
layout = Column(key="main_column")
```

### 2. 使用ShouldRebuild

重写ShouldRebuild方法，控制布局是否需要重新构建。

```python
from interface.layout import Column

class CustomColumn(Column):
    def should_rebuild(self, old_properties):
        # 只有当spacing或alignment变化时，才重新构建
        return self._properties["spacing"] != old_properties["spacing"] or \
               self._properties["alignment"] != old_properties["alignment"]
```

### 3. 使用批量更新

使用批量更新，减少布局更新次数。

```python
from interface.layout import Column

# 批量更新属性
layout = Column()
with layout.batch_update():
    layout.spacing(15)
    layout.alignment("center")
    layout.horizontal_alignment("center")
```

## 兼容性

布局系统兼容Flet框架的最新版本，支持以下平台：
- Web浏览器
- 桌面应用（Windows, macOS, Linux）
- 移动应用（iOS, Android）

## 版本历史

- v1.0.0 (2025-12-11): 初始版本，包含基本布局组件

## 许可证

MIT License
