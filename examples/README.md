# Examples 文件夹说明

## 1. 文件夹概述

examples文件夹包含激光陀螺建模框架的各种示例脚本，展示了系统的基本使用方法、功能演示和应用场景。这些示例按照从入门到专业的顺序排列，帮助用户循序渐进地学习激光陀螺仿真技术。

### 1.1 功能描述
- 提供系统基本使用示例
- 展示核心功能和模块
- 演示系统仿真流程
- 提供应用场景示例
- 帮助用户快速入门
- 支持从基础到专业的渐进学习

### 1.2 在项目中的作用
- 新用户学习系统的入口
- 功能演示和验证
- 提供可复用的代码模板
- 展示系统的应用场景
- 辅助文档说明

## 2. 示例分类及结构

### 2.1 分类原则

示例按照学习难度和应用深度分为四个级别：

| 级别 | 名称 | 目标用户 | 特点 |
|------|------|----------|------|
| 1 | 入门级 | 完全新手 | 简单易懂，展示基本概念 |
| 2 | 基础级 | 有一定基础的用户 | 详细介绍核心功能和模块 |
| 3 | 进阶级 | 中级用户 | 展示高级功能和分析方法 |
| 4 | 专业级 | 高级用户和研究人员 | 深入研究和优化设计 |
| 5 | 工具类 | 所有用户 | 提供辅助功能和工具 |

### 2.2 文件结构

```
examples/
├── 入门级（级别1）
│   ├── 01_hello_gyro.py             # 激光陀螺仿真入门演示
│   ├── 02_cavity_basics.py           # 谐振腔参数分析
│   └── 03_sagnac_effect_demo.py      # 萨格纳克效应可视化
│
├── 基础级（级别2）
│   ├── 04_photodiode_model.py        # 光电二极管噪声和响应分析
│   ├── 05_transimpedance_amplifier.py # 跨阻放大器设计和优化
│   ├── 06_control_loops_basics.py    # PID、频率锁、抖动控制
│   └── 07_system_simulation_basic.py # 完整系统仿真
│
├── 进阶级（级别3）
│   ├── 08_noise_analysis.py          # 噪声源和分析
│   ├── 09_monte_carlo_simulation.py  # 统计性能评估
│   ├── 10_sensitivity_analysis.py    # 参数影响评估
│   ├── 11_optimization_design.py     # 系统优化技术
│   └── 12_parameter_sweep.py         # 参数变化分析
│
├── 专业级（级别4）
│   ├── 13_dither_control_analysis.py # 抖动控制技术
│   ├── 14_frequency_lock_loops.py    # 频率稳定技术
│   ├── 15_error_budget_analysis.py   # 误差源量化
│   └── 16_advanced_circuit_modeling.py # 复杂电路仿真
│
└── 工具类（级别5）
    ├── tools_data_generator.py       # 数据生成工具
    ├── tools_result_analyzer.py      # 结果分析工具
    ├── tools_visualizer.py           # 可视化工具
    └── tools_model_comparator.py     # 模型比较工具
```

## 3. 示例详细说明

### 3.1 入门级示例

#### 01_hello_gyro.py

**主要功能**：激光陀螺仿真入门演示，介绍系统的核心概念和基本使用方法。

**内容结构**：
- 系统介绍
- 谐振腔参数创建
- 萨格纳克效应计算器创建
- 标度因数计算
- 不同旋转速率下的频移模拟
- 相位差计算
- 简单旋转曲线生成

**关键技术点**：
- 系统初始化和配置
- 萨格纳克效应计算
- 频率和相位转换
- 基本结果展示

**使用场景**：
- 新用户入门
- 了解激光陀螺基本原理
- 学习系统核心模块使用

#### 02_cavity_basics.py

**主要功能**：谐振腔参数分析，展示谐振腔参数对激光陀螺性能的影响。

**内容结构**：
- 谐振腔基本概念
- 关键参数分析
- 参数调整
- 性能影响评估

**关键技术点**：
- 谐振腔参数化建模
- 数据分析
- 可视化展示

**使用场景**：
- 学习谐振腔设计
- 理解参数对性能的影响
- 参数优化

#### 03_sagnac_effect_demo.py

**主要功能**：萨格纳克效应可视化，直观展示旋转对光信号的影响。

**内容结构**：
- 萨格纳克效应原理
- 频移计算
- 可视化演示
- 不同参数影响

**关键技术点**：
- 萨格纳克效应建模
- 动态可视化
- 参数敏感性分析

**使用场景**：
- 理解萨格纳克效应
- 可视化旋转对光信号的影响
- 学习频移计算方法

### 3.2 基础级示例

#### 04_photodiode_model.py

**主要功能**：光电二极管噪声和响应分析，详细介绍光电二极管模型及其在激光陀螺中的应用。

**内容结构**：
- 光电二极管基本参数
- 光功率到电流的转换
- 暗电流和噪声分析
- 频率响应分析

**关键技术点**：
- 光电二极管建模
- 噪声分析
- 频率响应计算

**使用场景**：
- 学习光电二极管设计
- 分析噪声对系统的影响
- 优化光电转换性能

#### 05_transimpedance_amplifier.py

**主要功能**：跨阻放大器设计和优化，展示跨阻放大器的设计方法和性能优化。

**内容结构**：
- 跨阻放大器基本原理
- 噪声分析和优化
- 带宽计算
- 性能评估

**关键技术点**：
- 跨阻放大器建模
- 噪声优化
- 带宽计算

**使用场景**：
- 学习跨阻放大器设计
- 优化电路性能
- 分析噪声影响

#### 06_control_loops_basics.py

**主要功能**：控制回路基础，介绍PID控制、频率锁定和抖动控制等基本控制技术。

**内容结构**：
- PID控制原理
- 频率锁定技术
- 抖动控制方法
- 控制性能评估

**关键技术点**：
- PID控制器设计
- 频率锁定算法
- 抖动控制实现

**使用场景**：
- 学习控制回路设计
- 理解激光陀螺控制技术
- 优化系统稳定性

#### 07_system_simulation_basic.py

**主要功能**：完整系统仿真，展示激光陀螺系统的端到端仿真流程。

**内容结构**：
- 系统参数配置
- 模块集成
- 仿真运行
- 结果分析

**关键技术点**：
- 系统级建模
- 模块集成
- 仿真结果分析

**使用场景**：
- 学习系统级仿真
- 理解激光陀螺工作流程
- 测试完整系统性能

### 3.3 进阶级示例

#### 08_noise_analysis.py

**主要功能**：噪声源和分析，详细介绍激光陀螺系统中的各种噪声源及其影响。

**内容结构**：
- 噪声源分类
- 噪声特性分析
- 噪声传递函数
- 噪声抑制方法

**关键技术点**：
- 噪声源建模
- 频谱分析
- 噪声传递分析

**使用场景**：
- 深入分析噪声影响
- 优化系统噪声性能
- 学习噪声抑制技术

#### 09_monte_carlo_simulation.py

**主要功能**：蒙特卡洛仿真，用于统计性能评估和不确定性分析。

**内容结构**：
- 蒙特卡洛方法原理
- 随机参数生成
- 大量仿真运行
- 统计结果分析

**关键技术点**：
- 随机数生成
- 批量仿真
- 统计分析

**使用场景**：
- 评估系统统计性能
- 分析参数不确定性影响
- 优化系统鲁棒性

#### 10_sensitivity_analysis.py

**主要功能**：参数灵敏度分析，评估各个参数对系统性能的影响程度。

**内容结构**：
- 灵敏度分析原理
- 参数变化范围设置
- 性能影响评估
- 关键参数识别

**关键技术点**：
- 灵敏度计算方法
- 参数扫描技术
- 影响程度量化

**使用场景**：
- 识别关键设计参数
- 优化参数配置
- 提高系统性能

#### 11_optimization_design.py

**主要功能**：系统优化设计，展示激光陀螺系统的优化方法和技术。

**内容结构**：
- 优化目标设定
- 优化算法选择
- 多目标优化
- 优化结果评估

**关键技术点**：
- 优化算法实现
- 多目标优化
- 结果评估方法

**使用场景**：
- 系统性能优化
- 多目标设计权衡
- 提高系统整体性能

#### 12_parameter_sweep.py

**主要功能**：参数扫描分析，用于研究参数变化对系统性能的影响。

**内容结构**：
- 参数扫描设置
- 批量仿真运行
- 结果可视化
- 趋势分析

**关键技术点**：
- 参数扫描技术
- 批量数据处理
- 可视化分析

**使用场景**：
- 研究参数影响趋势
- 寻找最优参数组合
- 理解系统行为特性

### 3.4 专业级示例

#### 13_dither_control_analysis.py

**主要功能**：抖动控制技术分析，深入研究抖动控制对激光陀螺性能的影响。

**内容结构**：
- 抖动控制原理
- 抖动参数设计
- 性能影响评估
- 优化方法

**关键技术点**：
- 抖动控制算法
- 频谱特性分析
- 性能优化

**使用场景**：
- 深入研究抖动控制
- 优化抖动参数
- 提高系统性能

#### 14_frequency_lock_loops.py

**主要功能**：频率锁定回路，详细介绍各种频率锁定技术及其实现。

**内容结构**：
- 频率锁定原理
- 锁定回路设计
- 锁定性能评估
- 优化方法

**关键技术点**：
- 频率锁定算法
- 锁定精度分析
- 环路稳定性设计

**使用场景**：
- 设计高精度频率锁定系统
- 提高系统稳定性
- 优化锁定性能

#### 15_error_budget_analysis.py

**主要功能**：误差预算分析，量化系统中的各种误差源及其对整体性能的影响。

**内容结构**：
- 误差源识别
- 误差量化
- 误差传递分析
- 误差预算分配

**关键技术点**：
- 误差源建模
- 误差传递计算
- 预算分配方法

**使用场景**：
- 系统误差分析
- 合理分配误差预算
- 优化系统设计

#### 16_advanced_circuit_modeling.py

**主要功能**：高级电路建模，展示复杂电路的建模和仿真方法。

**内容结构**：
- 复杂电路建模
- 噪声分析
- 频率响应
- 性能优化

**关键技术点**：
- 高级电路建模技术
- 复杂系统仿真
- 性能优化方法

**使用场景**：
- 设计复杂电路系统
- 分析电路性能
- 优化电路设计

### 3.5 工具类示例

#### tools_data_generator.py

**主要功能**：激光陀螺数据生成工具，用于生成各种旋转剖面下的激光陀螺仿真数据。

**核心功能**：
- 支持多种旋转剖面类型（正弦、阶跃、斜坡、随机等）
- 可配置仿真参数
- 支持多种输出格式（npz、csv、json）
- 内置可视化功能

**使用示例**：
```python
python tools_data_generator.py --rotation-profile sine --rotation-amplitude 5.0
python tools_data_generator.py --rotation-profile step --duration 5.0
python tools_data_generator.py --output-format csv --save-path gyro_data_test
```

#### tools_result_analyzer.py

**主要功能**：激光陀螺结果分析工具，用于分析仿真结果并计算性能指标。

**核心功能**：
- 加载多种格式的仿真数据
- 计算多种性能指标（零偏稳定性、角度随机游走、标度因数等）
- 结果可视化
- 生成分析报告

**使用示例**：
```python
python tools_result_analyzer.py
python tools_result_analyzer.py --input results/gyro_data_custom.npz
python tools_result_analyzer.py --metrics bias_stability bandwidth noise_floor
```

#### tools_visualizer.py

**主要功能**：激光陀螺可视化工具，用于对仿真结果进行多种类型的可视化展示。

**核心功能**：
- 支持多种可视化类型（时域波形、频率响应、直方图、散点图、相空间图等）
- 交互式操作
- 自定义绘制变量
- 结果保存

**使用示例**：
```python
python tools_visualizer.py --plot-type time_series
python tools_visualizer.py --plot-type frequency
python tools_visualizer.py --plot-type all_in_one
python tools_visualizer.py --variables rotation_rate beat_frequency
```

#### tools_model_comparator.py

**主要功能**：激光陀螺模型比较工具，用于比较不同模型或参数配置的性能差异。

**核心功能**：
- 支持多个模型配置的并行比较
- 自动计算性能指标
- 可视化比较结果
- 生成比较报告

**使用示例**：
```python
python tools_model_comparator.py
python tools_model_comparator.py --duration 5.0
python tools_model_comparator.py --rotation-profile step
```

## 4. 使用示例

### 4.1 快速开始

对于第一次使用激光陀螺仿真框架的用户，可以按照以下步骤快速开始：

1. **安装依赖**：
   ```bash
   cd d:/Project/py/Gyro
   pip install -r requirements.txt
   ```

2. **创建结果目录**：
   ```bash
   mkdir -p results
   ```

3. **运行第一个示例**：
   ```bash
   python examples/01_hello_gyro.py
   ```

4. **查看结果**：
   - 控制台将显示仿真结果
   - 生成的图像将保存在`results/`目录下

5. **尝试其他示例**：
   - 按照学习路径推荐继续学习其他示例
   - 修改示例中的参数，观察系统行为变化

### 4.2 学习路径推荐

对于新用户，建议按照以下顺序学习示例：

1. **入门阶段**：
   - 运行 `01_hello_gyro.py` 了解基本概念
   - 学习 `02_cavity_basics.py` 掌握谐振腔参数
   - 运行 `03_sagnac_effect_demo.py` 理解萨格纳克效应

2. **基础阶段**：
   - 学习 `04_photodiode_model.py` 了解光电转换
   - 研究 `05_transimpedance_amplifier.py` 掌握电路设计
   - 学习 `06_control_loops_basics.py` 理解控制技术
   - 运行 `07_system_simulation_basic.py` 体验完整系统

3. **进阶阶段**：
   - 学习 `08_noise_analysis.py` 掌握噪声分析
   - 运行 `09_monte_carlo_simulation.py` 了解统计分析
   - 学习 `10_sensitivity_analysis.py` 掌握参数分析
   - 运行 `11_optimization_design.py` 学习优化技术
   - 研究 `12_parameter_sweep.py` 掌握参数扫描

4. **专业阶段**：
   - 学习 `13_dither_control_analysis.py` 深入抖动控制
   - 研究 `14_frequency_lock_loops.py` 掌握频率锁定
   - 学习 `15_error_budget_analysis.py` 理解误差分析
   - 运行 `16_advanced_circuit_modeling.py` 掌握高级电路设计

5. **工具使用**：
   - 使用 `tools_data_generator.py` 生成仿真数据
   - 使用 `tools_result_analyzer.py` 分析结果
   - 使用 `tools_visualizer.py` 可视化数据
   - 使用 `tools_model_comparator.py` 比较不同模型

### 4.2 基本使用命令

#### 运行Python脚本

```python
# 运行入门级示例
python examples/01_hello_gyro.py
python examples/02_cavity_basics.py
python examples/03_sagnac_effect_demo.py

# 运行基础级示例
python examples/07_system_simulation_basic.py

# 运行进阶级示例
python examples/08_noise_analysis.py

# 运行专业级示例
python examples/15_error_budget_analysis.py

# 运行高级示例
python examples/11_optimization_design.py

# 使用工具
python examples/tools_data_generator.py
```

## 5. 注意事项

1. **运行环境**：
   - 示例需要Python 3.10+环境
   - 确保安装所有依赖库

2. **依赖安装**：
   - 从项目根目录运行 `pip install -r requirements.txt` 安装所有依赖
   - 或使用 `pip install numpy matplotlib scipy` 手动安装核心依赖

3. **依赖关系**：
   - 所有示例依赖激光陀螺建模框架的核心模块
   - 部分示例依赖外部库，如numpy、matplotlib、scipy等

4. **结果目录**：
   - 运行示例前，请确保 `results/` 目录存在
   - 可通过 `mkdir -p results` 或 `python -c "import os; os.makedirs('results', exist_ok=True)"` 创建目录

5. **执行权限**：
   - 所有示例脚本已添加执行权限
   - 可通过 `chmod +x examples/*.py` 手动设置执行权限

6. **使用顺序**：
   - 建议按照从入门到专业的顺序学习示例
   - 先理解基本概念，再深入高级功能
   - 工具类示例可以根据需要随时使用

7. **结果输出**：
   - 生成的数据和图像保存在`results/`目录
   - 示例的结果输出到控制台和结果文件

8. **自定义修改**：
   - 可以修改示例中的参数，观察系统行为变化
   - 可以基于示例开发自己的应用
   - 建议复制示例后再进行修改，保留原始示例

9. **性能考虑**：
   - 部分高级示例（如蒙特卡洛仿真）可能需要较长的运行时间
   - 可以通过调整参数减少仿真时长
   - 对于大规模仿真，建议使用高性能计算资源

## 6. 扩展建议

1. **添加新示例**：
   - 根据用户需求添加新的应用场景示例
   - 展示系统的高级功能
   - 提供特定领域的应用示例

2. **示例优化**：
   - 优化示例代码的可读性和注释
   - 添加更多的说明和解释
   - 完善示例的结果分析

3. **示例文档**：
   - 为每个示例添加详细的文档
   - 解释示例的用途和使用方法
   - 提供示例的预期结果

4. **示例测试**：
   - 定期运行示例，确保其与最新版本的系统兼容
   - 修复示例中的错误和问题
   - 更新示例以反映系统的变化

5. **示例分类**：
   - 根据功能和难度对示例进行分类
   - 提供示例的搜索和筛选功能
   - 建立示例的索引和目录

## 7. 总结

examples文件夹提供了从入门到专业的完整激光陀螺仿真学习资源，涵盖了激光陀螺的基本原理、核心技术、高级功能和应用场景。通过按照推荐的学习路径循序渐进地学习这些示例，用户可以全面掌握激光陀螺仿真技术，为实际应用和研究打下坚实的基础。

同时，提供的工具类示例可以帮助用户更高效地进行仿真数据生成、结果分析、可视化展示和模型比较，提高工作效率和研究质量。

建议用户在学习过程中结合理论知识和实践操作，通过修改示例参数、扩展示例功能等方式深入理解激光陀螺的工作原理和性能特性，逐步提高自己的仿真和分析能力。