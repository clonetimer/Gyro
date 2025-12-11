# 工具类库

Gyro 交互界面工具集的工具类库，包含各种实用工具类，用于支持交互仿真界面的开发。

## 工具类列表

| 工具类名称 | 模块文件 | 描述 |
|---------|---------|------|
| ConfigManager | config.py | 配置管理类，支持JSON和YAML格式的配置保存和加载 |
| StyleManager | __init__.py | 样式管理类，用于管理组件样式 |
| color conversion | __init__.py | 颜色转换工具函数，支持十六进制和RGB颜色转换 |

## 核心组件

### ConfigManager类

配置管理类，用于管理应用程序的配置，支持JSON和YAML格式的配置保存和加载。

```python
from interface.utils import ConfigManager

# 创建配置管理器实例
config_manager = ConfigManager()
```

### 全局配置管理器

提供了全局配置管理器实例，方便在整个应用中共享。

```python
from interface.utils import config_manager
```

## 基本使用

### 1. 加载配置

使用`load`方法从文件加载配置，支持JSON和YAML格式。

```python
from interface.utils import config_manager

# 从JSON文件加载配置
config_manager.load("config.json")

# 从YAML文件加载配置
config_manager.load("config.yaml")
```

### 2. 保存配置

使用`save`方法将配置保存到文件，支持JSON和YAML格式。

```python
from interface.utils import config_manager

# 保存为JSON格式
config_manager.save("config.json", format="json")

# 保存为YAML格式
config_manager.save("config.yaml", format="yaml")
```

### 3. 获取配置

使用`get`方法获取配置值，支持点号分隔的路径。

```python
from interface.utils import config_manager

# 获取配置值
value = config_manager.get("section.key")

# 获取配置值，带默认值
value = config_manager.get("section.key", "default_value")

# 使用下标获取配置值
value = config_manager["section.key"]
```

### 4. 设置配置

使用`set`方法设置配置值，支持点号分隔的路径。

```python
from interface.utils import config_manager

# 设置配置值
config_manager.set("section.key", "value")

# 使用下标设置配置值
config_manager["section.key"] = "value"
```

### 5. 删除配置

使用`delete`方法删除配置值，支持点号分隔的路径。

```python
from interface.utils import config_manager

# 删除配置值
config_manager.delete("section.key")
```

### 6. 合并配置

使用`merge`方法合并配置字典，支持嵌套字典的合并。

```python
from interface.utils import config_manager

# 合并配置
config_manager.merge({"section": {"key": "new_value"}})
```

## StyleManager类

样式管理类，用于管理组件样式，支持样式的定义、获取和应用。

```python
from interface.utils import StyleManager

# 创建样式管理器实例
style_manager = StyleManager()
```

### 全局样式管理器

提供了全局样式管理器实例，方便在整个应用中共享。

```python
from interface.utils import style_manager
```

### 基本使用

#### 1. 定义样式

使用`define_style`方法定义样式，支持样式继承。

```python
from interface.utils import style_manager

# 定义基本样式
style_manager.define_style("button_base", {
    "color": "white",
    "bgcolor": "blue",
    "padding": 10,
    "border_radius": 5
})

# 定义继承样式
style_manager.define_style("button_primary", {
    "parent": "button_base",
    "bgcolor": "green"
})
```

#### 2. 获取样式

使用`get_style`方法获取样式，支持样式继承解析。

```python
from interface.utils import style_manager

# 获取样式
style = style_manager.get_style("button_primary")
```

#### 3. 应用样式

使用`apply_style`方法将样式应用到组件。

```python
from interface.utils import style_manager

# 应用样式到组件
style_manager.apply_style(component, "button_primary")
```

#### 4. 组合样式

使用`combine_styles`方法组合多个样式。

```python
from interface.utils import style_manager

# 组合样式
combined_style = style_manager.combine_styles("style1", "style2", "style3")
```

## 颜色转换工具

提供了颜色转换工具函数，支持十六进制和RGB颜色转换。

### hex_to_rgb

将十六进制颜色转换为RGB颜色。

```python
from interface.utils import hex_to_rgb

# 转换十六进制颜色
rgb = hex_to_rgb("#FF0000")  # 返回 (255, 0, 0)
```

### rgb_to_hex

将RGB颜色转换为十六进制颜色。

```python
from interface.utils import rgb_to_hex

# 转换RGB颜色
hex_color = rgb_to_hex((255, 0, 0))  # 返回 "#ff0000"
```

## 便捷函数

### load_config

加载配置的便捷函数，使用全局配置管理器。

```python
from interface.utils import load_config

# 加载配置
config = load_config("config.json")
```

### save_config

保存配置的便捷函数，使用全局配置管理器。

```python
from interface.utils import save_config

# 保存配置
save_config(config, "config.json", format="json")
```

### get_config

获取配置的便捷函数，使用全局配置管理器。

```python
from interface.utils import get_config

# 获取配置
value = get_config("section.key", "default_value")
```

### set_config

设置配置的便捷函数，使用全局配置管理器。

```python
from interface.utils import set_config

# 设置配置
set_config("section.key", "value")
```

### define_style

定义样式的便捷函数，使用全局样式管理器。

```python
from interface.utils import define_style

# 定义样式
define_style("button_style", color="white", bgcolor="blue")
```

### get_style

获取样式的便捷函数，使用全局样式管理器。

```python
from interface.utils import get_style

# 获取样式
style = get_style("button_style")
```

### apply_style

应用样式的便捷函数，使用全局样式管理器。

```python
from interface.utils import apply_style

# 应用样式
apply_style(component, "button_style")
```

## 高级用法

### 1. 配置路径

支持使用点号分隔的路径访问嵌套配置。

```python
from interface.utils import config_manager

# 设置嵌套配置
config_manager.set("database.host", "localhost")
config_manager.set("database.port", 5432)
config_manager.set("database.user", "admin")
config_manager.set("database.password", "password")

# 获取嵌套配置
host = config_manager.get("database.host")
port = config_manager.get("database.port")
```

### 2. 配置合并

支持深度合并配置字典，保留原始配置的嵌套结构。

```python
from interface.utils import config_manager

# 初始配置
config_manager.set_all({
    "database": {
        "host": "localhost",
        "port": 5432
    },
    "app": {
        "name": "MyApp",
        "version": "1.0.0"
    }
})

# 合并新配置
config_manager.merge({
    "database": {
        "port": 3306,  # 更新端口
        "user": "admin"  # 添加新配置
    },
    "app": {
        "debug": True  # 添加新配置
    }
})
```

### 3. 样式继承

支持样式继承，子类样式可以继承父类样式的属性。

```python
from interface.utils import style_manager

# 定义父样式
define_style("base_button", {
    "padding": 10,
    "border_radius": 5,
    "font_size": 16,
    "color": "white"
})

# 定义子样式，继承父样式
define_style("primary_button", {
    "parent": "base_button",
    "bgcolor": "blue"
})

# 定义另一个子样式
define_style("secondary_button", {
    "parent": "base_button",
    "bgcolor": "gray"
})
```

### 4. 样式组合

支持组合多个样式，后面的样式会覆盖前面的样式。

```python
from interface.utils import style_manager

# 定义基础样式
define_style("base_style", {
    "padding": 10,
    "border_radius": 5
})

# 定义颜色样式
define_style("color_style", {
    "color": "white",
    "bgcolor": "blue"
})

# 定义大小样式
define_style("size_style", {
    "font_size": 16,
    "width": 150
})

# 组合样式
button_style = style_manager.combine_styles("base_style", "color_style", "size_style")
```

## 最佳实践

### 1. 配置管理最佳实践

- **使用分层结构**：使用分层结构组织配置，便于管理和维护
- **使用默认值**：为配置项提供合理的默认值，提高应用的健壮性
- **分离配置环境**：为不同环境（开发、测试、生产）使用不同的配置文件
- **加密敏感配置**：对于敏感配置（如密码、API密钥），使用加密存储
- **定期备份配置**：定期备份配置文件，防止配置丢失

### 2. 样式管理最佳实践

- **使用命名规范**：使用清晰的命名规范，便于理解和维护
- **定义基础样式**：定义基础样式，然后继承或扩展，提高样式的一致性
- **使用语义化样式名称**：使用语义化的样式名称，如"button_primary"、"text_header"
- **避免内联样式**：避免使用内联样式，使用样式管理器统一管理
- **使用主题变量**：使用主题变量定义颜色、字体等，便于主题切换

### 3. 颜色管理最佳实践

- **使用一致的颜色方案**：在应用中使用一致的颜色方案，提高用户体验
- **使用颜色变量**：定义颜色变量，便于统一修改和主题切换
- **考虑可访问性**：确保颜色对比度符合可访问性标准
- **使用系统颜色**：优先使用系统颜色，提高应用与系统的一致性

## 示例

### 配置管理示例

```python
from interface.utils import ConfigManager

# 创建配置管理器实例
config_manager = ConfigManager("config.json")

# 加载配置
config_manager.load()

# 获取配置
database_config = {
    "host": config_manager.get("database.host", "localhost"),
    "port": config_manager.get("database.port", 5432),
    "user": config_manager.get("database.user", "admin"),
    "password": config_manager.get("database.password", "password")
}

# 更新配置
config_manager.set("app.version", "1.1.0")

# 保存配置
config_manager.save("updated_config.json")
```

### 样式管理示例

```python
from interface.utils import StyleManager, define_style, apply_style
from interface.components import Button

# 创建样式管理器实例
style_manager = StyleManager()

# 定义样式
define_style("button_style", {
    "padding": 12,
    "border_radius": 6,
    "font_size": 16,
    "color": "white",
    "bgcolor": "blue"
})

# 创建按钮组件
button = Button(text="样式按钮")

# 应用样式
apply_style(button, "button_style")
```

## 测试

工具类库包含完整的单元测试，位于`../tests/test_utils.py`文件中。

```bash
# 运行工具类测试
python -m pytest interface/tests/test_utils.py -v
```

## 版本历史

- v1.0.0 (2025-12-11): 初始版本，包含配置管理和样式管理功能

## 许可证

MIT License
