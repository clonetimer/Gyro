# 事件系统

Gyro 交互界面工具集的事件系统，提供组件间的事件通信机制，支持事件的订阅、发布和取消订阅。

## 功能特点

- **事件总线机制**：实现了简单易用的事件总线，支持组件间的事件通信
- **事件订阅与发布**：支持订阅事件和发布事件，实现组件解耦
- **事件类型支持**：支持任意类型的事件数据
- **便捷的API**：提供简洁易用的API，方便事件的管理
- **线程安全**：事件总线是线程安全的，支持多线程环境
- **自动清理**：支持事件的自动清理，避免内存泄漏

## 核心组件

### EventBus类

事件总线类，用于管理事件的订阅、发布和取消订阅。

```python
from interface.events import EventBus

# 创建事件总线实例
bus = EventBus()
```

### 全局事件总线

提供了全局事件总线实例，方便在整个应用中共享。

```python
from interface.events import event_bus
```

## 基本使用

### 1. 订阅事件

使用`subscribe`方法订阅事件，指定事件名称和事件处理函数。

```python
from interface.events import event_bus

# 定义事件处理函数
def handle_event(data):
    print(f"事件被触发，数据: {data}")

# 订阅事件
event_bus.subscribe("test_event", handle_event)
```

### 2. 发布事件

使用`publish`方法发布事件，指定事件名称和事件数据。

```python
from interface.events import event_bus

# 发布事件
event_bus.publish("test_event", "这是事件数据")
```

### 3. 取消订阅

使用`unsubscribe`方法取消订阅事件，指定事件名称和事件处理函数。

```python
from interface.events import event_bus

# 取消订阅
event_bus.unsubscribe("test_event", handle_event)
```

### 4. 清空事件

使用`clear`方法清空指定事件的所有订阅者，或者清空所有事件。

```python
from interface.events import event_bus

# 清空指定事件
event_bus.clear("test_event")

# 清空所有事件
event_bus.clear()
```

## 便捷函数

提供了便捷函数，方便直接使用全局事件总线。

### subscribe

订阅事件的便捷函数，使用全局事件总线。

```python
from interface.events import subscribe

def handle_event(data):
    print(f"事件被触发，数据: {data}")

# 使用便捷函数订阅事件
subscribe("test_event", handle_event)
```

### publish

发布事件的便捷函数，使用全局事件总线。

```python
from interface.events import publish

# 使用便捷函数发布事件
publish("test_event", "这是事件数据")
```

### unsubscribe

取消订阅事件的便捷函数，使用全局事件总线。

```python
from interface.events import unsubscribe

# 使用便捷函数取消订阅
unsubscribe("test_event", handle_event)
```

### clear_events

清空事件的便捷函数，使用全局事件总线。

```python
from interface.events import clear_events

# 使用便捷函数清空指定事件
clear_events("test_event")

# 使用便捷函数清空所有事件
clear_events()
```

## 高级用法

### 1. 事件数据类型

事件数据可以是任意类型，包括字符串、数字、字典、列表、对象等。

```python
from interface.events import publish

# 发布字符串数据
publish("string_event", "这是字符串数据")

# 发布数字数据
publish("number_event", 123.45)

# 发布字典数据
publish("dict_event", {"key1": "value1", "key2": "value2"})

# 发布列表数据
publish("list_event", [1, 2, 3, 4, 5])

# 发布对象数据
class EventData:
    def __init__(self, name, value):
        self.name = name
        self.value = value

publish("object_event", EventData("test", 123))
```

### 2. 多个订阅者

一个事件可以有多个订阅者，当事件发布时，所有订阅者都会收到通知。

```python
from interface.events import subscribe, publish

# 定义多个事件处理函数
def handler1(data):
    print(f"处理函数1收到数据: {data}")

def handler2(data):
    print(f"处理函数2收到数据: {data}")

def handler3(data):
    print(f"处理函数3收到数据: {data}")

# 订阅同一个事件
subscribe("multi_handler_event", handler1)
subscribe("multi_handler_event", handler2)
subscribe("multi_handler_event", handler3)

# 发布事件，所有处理函数都会被调用
publish("multi_handler_event", "这是事件数据")
```

### 3. 事件继承

支持事件继承，子类事件可以触发父类事件的处理函数。

```python
from interface.events import subscribe, publish

# 订阅父类事件
def parent_handler(data):
    print(f"父类事件处理函数收到数据: {data}")

subscribe("parent_event", parent_handler)

# 发布子类事件，父类事件的处理函数会被触发
publish("parent_event.child", "这是子类事件数据")
```

### 4. 异步事件处理

支持异步事件处理函数，可以使用`async/await`语法。

```python
import asyncio
from interface.events import subscribe, publish

# 定义异步事件处理函数
async def async_handler(data):
    print(f"异步处理函数开始处理数据: {data}")
    await asyncio.sleep(1)  # 模拟异步操作
    print(f"异步处理函数处理完成")

# 订阅事件
subscribe("async_event", async_handler)

# 发布事件
publish("async_event", "这是异步事件数据")

# 运行事件循环
asyncio.run(asyncio.sleep(2))
```

### 5. 事件过滤

支持事件过滤，只处理符合条件的事件。

```python
from interface.events import subscribe, publish

# 定义带过滤条件的事件处理函数
def filtered_handler(data):
    if isinstance(data, dict) and "value" in data and data["value"] > 100:
        print(f"处理函数收到有效数据: {data}")

# 订阅事件
subscribe("filtered_event", filtered_handler)

# 发布不符合条件的数据，不会被处理
publish("filtered_event", {"value": 50})

# 发布符合条件的数据，会被处理
publish("filtered_event", {"value": 150})
```

## 事件总线设计

### 1. 事件总线的核心思想

事件总线是一种发布-订阅模式的实现，用于组件间的事件通信。它的核心思想是：

- **解耦组件**：组件之间不直接依赖，通过事件总线进行通信
- **事件驱动**：组件响应事件，而不是主动调用其他组件的方法
- **灵活扩展**：可以轻松添加新的事件和订阅者，无需修改现有代码
- **集中管理**：所有事件都通过事件总线管理，便于监控和调试

### 2. 事件总线的实现原理

事件总线的实现原理比较简单：

- 使用字典存储事件订阅者，键是事件名称，值是订阅者列表
- 订阅事件时，将事件处理函数添加到对应事件的订阅者列表中
- 发布事件时，遍历对应事件的订阅者列表，调用每个订阅者的处理函数
- 取消订阅时，从对应事件的订阅者列表中移除事件处理函数

### 3. 事件总线的性能考虑

- **事件发布时间**：事件发布的时间复杂度是O(n)，其中n是订阅者的数量
- **内存使用**：事件总线的内存使用量与事件数量和订阅者数量成正比
- **线程安全**：事件总线是线程安全的，支持多线程环境
- **避免循环依赖**：事件总线不会导致组件之间的循环依赖

## 最佳实践

### 1. 事件命名规范

使用清晰的事件名称，便于理解和维护。建议使用以下命名规范：

- **使用点分隔**：使用点分隔事件的层级结构，如`user.login`、`data.update`
- **使用动词+名词**：使用动词+名词的形式，如`user.created`、`order.updated`
- **使用小写字母**：事件名称使用小写字母，单词之间使用下划线分隔
- **避免过于通用的名称**：避免使用过于通用的事件名称，如`event`、`update`

### 2. 事件数据结构

使用清晰的事件数据结构，便于事件处理函数理解和使用。建议：

- **使用字典**：使用字典作为事件数据，便于扩展和维护
- **包含事件元数据**：包含事件的元数据，如事件类型、时间戳等
- **保持数据简洁**：只包含必要的数据，避免传递过多不必要的数据
- **使用类型注解**：为事件数据添加类型注解，提高代码的可读性和类型安全性

### 3. 事件处理函数设计

设计简洁高效的事件处理函数，避免在事件处理函数中执行耗时操作。建议：

- **保持函数简洁**：事件处理函数应该简洁高效，只处理必要的逻辑
- **避免阻塞操作**：避免在事件处理函数中执行阻塞操作，如网络请求、文件IO等
- **使用异步处理**：对于耗时操作，使用异步处理函数
- **处理异常**：在事件处理函数中添加异常处理，避免一个处理函数的错误影响其他处理函数

### 4. 事件生命周期管理

合理管理事件的生命周期，避免内存泄漏。建议：

- **及时取消订阅**：在组件销毁或不再需要接收事件时，及时取消订阅
- **使用上下文管理器**：使用上下文管理器管理事件的订阅和取消订阅
- **定期清理**：定期清理不再使用的事件和订阅者

## 示例

### 基本示例

```python
from interface import App, Page
from interface.components import Button
from interface.events import subscribe, publish

app = App(title="事件系统示例")

def main(page: Page):
    # 定义事件处理函数
def handle_button_click(data):
    print(f"按钮被点击，数据: {data}")

    # 订阅事件
    subscribe("button_clicked", handle_button_click)

    # 创建按钮
    button = Button(
        text="点击我触发事件",
        on_click=lambda e: publish("button_clicked", "这是按钮点击事件数据")
    )

    # 添加按钮到页面
    page.add(button.build())

app.run(main)
```

### 组件通信示例

```python
from interface import App, Page
from interface.components import Column, Button, Input, Text
from interface.events import subscribe, publish

app = App(title="组件通信示例")

def main(page: Page):
    # 定义输出文本组件
    output_text = Text(value="事件数据将显示在这里")

    # 定义事件处理函数
    def handle_input_change(data):
        output_text._properties["value"] = f"输入框值变化: {data}"
        output_text.update()
        page.update()

    # 订阅事件
    subscribe("input_changed", handle_input_change)

    # 创建输入框组件
    input_field = Input(
        label="输入框",
        placeholder="请输入内容",
        on_change=lambda e: publish("input_changed", e.control.value)
    )

    # 创建布局
    layout = Column(
        spacing=20,
        padding=20,
        controls=[
            Text("组件通信示例", size=24, weight="bold"),
            input_field,
            output_text
        ]
    )

    # 添加布局到页面
    page.add(layout.build())

app.run(main)
```

## 测试

事件系统包含完整的单元测试，位于`../tests/test_utils.py`文件中。

```bash
# 运行事件系统测试
python -m pytest interface/tests/test_utils.py::TestEventBus -v
```

## 版本历史

- v1.0.0 (2025-12-11): 初始版本，包含基本的事件总线功能

## 许可证

MIT License
