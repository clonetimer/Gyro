# src 文件夹说明

## 1. 文件夹概述

`src` 是激光陀螺设计与仿真项目的核心源代码目录，包含了从电路级到系统级的完整模型实现。该目录采用模块化设计，将不同层次的功能组织成独立的子模块，便于维护和扩展。

## 2. 模块结构

`src` 目录包含以下子模块：

| 子模块 | 主要功能 |
|--------|----------|
| circuit_level | 电路级设计与仿真，包括运放模型、跨阻放大器设计、噪声分析等 |
| device_level | 器件级模型与接口，包括组件库和Spice接口 |
| simulation | 仿真工具集，包括蒙特卡洛分析、参数扫描和优化器 |
| system_level | 系统级建模，包括Sagnac效应、控制环路和误差预算 |
| utils | 通用工具函数，包括数据处理、数学工具和信号处理 |
| visualization | 可视化与报告生成工具 |

## 3. 各子模块详细说明

### 3.1 circuit_level

**功能描述**：实现激光陀螺电路系统的设计与仿真，包括运放模型、跨阻放大器设计、噪声分析和滤波设计等。

**主要文件**：
- `__init__.py`：模块初始化，定义导出接口
- `circuit_simulator.py`：电路仿真器
- `filter_design.py`：滤波器设计工具
- `noise_analysis.py`：噪声分析工具
- `opamp_models.py`：运放模型定义
- `pll.py`：锁相环设计
- `transimpedance.py`：跨阻放大器设计

**核心功能**：
- 运放噪声模型与比较
- 跨阻放大器设计与优化
- 电路稳定性分析
- 噪声预算计算
- 滤波器设计与实现

### 3.2 device_level

**功能描述**：提供器件级模型和接口，包括组件库和Spice仿真接口。

**主要文件**：
- `__init__.py`：模块初始化
- `component_library.py`：组件库管理
- `datasheet_parser.py`：数据手册解析工具
- `spice_interface.py`：Spice仿真接口

**核心功能**：
- 器件参数管理
- 数据手册自动解析
- Spice仿真集成
- 器件模型库维护

### 3.3 simulation

**功能描述**：实现各种仿真算法和工具，包括蒙特卡洛分析、参数扫描和优化器。

**主要文件**：
- `__init__.py`：模块初始化
- `monte_carlo.py`：蒙特卡洛分析工具
- `optimizer.py`：优化器实现
- `parameter_sweep.py`：参数扫描工具
- `sensitivity.py`：灵敏度分析工具
- `simulator.py`：通用仿真框架

**核心功能**：
- 蒙特卡洛统计分析
- 多参数优化
- 参数敏感性分析
- 设计空间探索

### 3.4 system_level

**功能描述**：实现激光陀螺系统级建模，包括Sagnac效应、控制环路和误差预算分析。

**主要文件**：
- `__init__.py`：模块初始化
- `control_loops.py`：控制环路设计
- `error_budget.py`：误差预算分析
- `sagnac.py`：Sagnac效应模型
- `system_simulator.py`：系统级仿真器

**核心功能**：
- Sagnac效应建模
- 激光陀螺工作原理仿真
- 控制环路设计与分析
- 系统误差预算管理

### 3.5 utils

**功能描述**：提供通用工具函数和辅助模块，支持整个项目的开发。

**主要文件**：
- `__init__.py`：模块初始化
- `data_handling.py`：数据处理工具
- `math_utils.py`：数学工具函数
- `signal_processing.py`：信号处理工具

**核心功能**：
- 数据读写与转换
- 数学计算辅助
- 信号处理算法
- 通用工具函数

### 3.6 visualization

**功能描述**：实现数据可视化和报告生成功能。

**主要文件**：
- `__init__.py`：模块初始化
- `dashboard.py`：可视化仪表盘
- `plot_utils.py`：绘图工具函数
- `report_generator.py`：报告生成器

**核心功能**：
- 数据可视化图表
- 交互式仪表盘
- HTML/PDF报告生成
- 设计结果展示

## 4. 使用示例

### 4.1 基本导入示例

```python
# 导入系统级模块
from src.system_level.sagnac import calculate_sagnac_frequency_shift
from src.system_level.error_budget import ErrorBudgetAnalyzer

# 导入电路级模块
from src.circuit_level.transimpedance import TransimpedanceAmplifier, PhotodiodeModel
from src.circuit_level.opamp_models import OpAmpParameters

# 导入仿真模块
from src.simulation.monte_carlo import MonteCarloAnalyzer
```

### 4.2 跨阻放大器设计示例

```python
# 创建光电二极管模型
photodiode = PhotodiodeModel(
    responsivity=0.5,        # A/W
    dark_current=1e-9,       # A
    capacitance=10e-12       # F
)

# 创建运放参数
opamp_params = OpAmpParameters(
    name="ADA4625",
    Vn=0.9e-9,               # V/√Hz
    GBW=18e6,                # Hz
    Vos=25e-6                # V
)

# 设计跨阻放大器
tia = TransimpedanceAmplifier(
    Rf=100e3,                # 100kΩ
    Cf=10e-12,               # 10pF
    opamp_params=opamp_params,
    photodiode=photodiode
)

# 分析性能
noise = tia.calculate_total_noise(bandwidth=1e6)
stability = tia.analyze_stability()
```

## 5. 模块依赖关系

```
src/
├── circuit_level/          # 电路级设计
│   └── 依赖: utils/
├── device_level/           # 器件级模型
├── simulation/             # 仿真工具
│   └── 依赖: circuit_level/, system_level/
├── system_level/           # 系统级建模
│   └── 依赖: utils/
├── utils/                  # 通用工具
└── visualization/          # 可视化与报告
    └── 依赖: circuit_level/, system_level/, simulation/
```

## 6. 注意事项

1. **模块导入顺序**：建议按照从底层到高层的顺序导入模块，即先导入utils，再导入device_level，最后导入system_level。

2. **配置文件**：某些模块依赖于`config`文件夹中的配置文件，确保这些文件存在且格式正确。

3. **性能考虑**：蒙特卡洛仿真等计算密集型任务可能需要较长时间，建议根据实际需求调整仿真参数。

4. **扩展性**：模块设计考虑了扩展性，可以通过继承现有类或实现接口来添加新功能。

5. **文档**：每个模块和关键函数都有详细的文档字符串，使用`help()`函数可以查看详细说明。

## 7. 扩展建议

- 增加更多电路拓扑的支持
- 集成更多器件模型库
- 实现与硬件测试平台的接口
- 扩展可视化功能，支持更多图表类型
- 添加机器学习辅助设计功能

---

`src`目录是整个激光陀螺设计与仿真项目的核心，提供了从电路级到系统级的完整模型实现。通过合理使用各个模块，可以实现激光陀螺的设计、仿真、优化和分析，显著提高设计效率和准确性。