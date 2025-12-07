# simulation 模块说明

## 1. 模块概述

`simulation` 模块是激光陀螺设计与仿真项目的仿真核心，实现了从参数扫描到蒙特卡洛分析的多种仿真算法和工具。该模块为激光陀螺的设计优化、性能评估和可靠性分析提供了强大的仿真支持，帮助工程师在实际制造前评估设计方案的优劣。

## 2. 文件清单及说明

### 2.1 __init__.py

**功能描述**：模块初始化文件，定义了模块的导出接口和版本信息。

**核心内容**：
- 定义 `__all__` 列表，指定可导出的类和函数
- 导入并暴露主要类，如 `MonteCarloAnalyzer`、`Optimizer` 等
- 定义模块版本和元数据

**导出接口**：
```python
__all__ = [
    'MonteCarloAnalyzer',
    'Optimizer',
    'ParameterSweep',
    'SensitivityAnalyzer',
    'run_monte_carlo_simulation',
    'run_parameter_sweep'
]
```

### 2.2 monte_carlo.py

**功能描述**：蒙特卡洛分析工具，用于评估设计方案在各种参数变化下的性能分布和可靠性。

**核心类**：
- `MonteCarloAnalyzer`：蒙特卡洛分析器主类

**核心功能**：
- 随机参数生成（支持多种概率分布）
- 批量仿真执行
- 统计结果分析
- 可靠性评估
- 最坏情况分析

**关键技术点**：
- 随机数生成和概率分布
- 并行计算优化
- 统计数据分析
- 可靠性指标计算

**依赖关系**：
- `numpy`：数值计算
- `scipy.stats`：统计分析
- `concurrent.futures`：并行计算

### 2.3 optimizer.py

**功能描述**：优化器实现，用于优化激光陀螺设计的关键参数。

**核心类**：
- `Optimizer`：优化器基类
- `GradientDescentOptimizer`：梯度下降优化器
- `GeneticAlgorithmOptimizer`：遗传算法优化器
- `DifferentialEvolutionOptimizer`：差分进化优化器

**核心功能**：
- 单目标和多目标优化
- 约束条件处理
- 优化结果可视化
- 优化历史记录

**关键技术点**：
- 优化算法实现
- 目标函数设计
- 约束条件处理
- 并行计算支持

**依赖关系**：
- `numpy`：数值计算
- `scipy.optimize`：优化算法
- `matplotlib`：结果可视化

### 2.4 parameter_sweep.py

**功能描述**：参数扫描工具，用于分析设计参数变化对系统性能的影响。

**核心类**：
- `ParameterSweep`：参数扫描器主类

**核心功能**：
- 单参数和多参数扫描
- 扫描结果可视化
- 敏感度分析
- 扫描范围自动调整

**关键技术点**：
- 参数空间采样
- 高效扫描算法
- 结果可视化
- 并行计算支持

**依赖关系**：
- `numpy`：数值计算
- `matplotlib`：结果可视化
- `concurrent.futures`：并行计算

### 2.5 sensitivity.py

**功能描述**：灵敏度分析工具，用于评估设计参数对系统性能的影响程度。

**核心类**：
- `SensitivityAnalyzer`：灵敏度分析器主类

**核心功能**：
- 局部灵敏度分析
- 全局灵敏度分析
- 灵敏度指标计算
- 灵敏度排序

**关键技术点**：
- 偏导数计算
- 方差分解
- 灵敏度指标设计
- 并行计算支持

**依赖关系**：
- `numpy`：数值计算
- `scipy.optimize`：优化算法
- `scipy.stats`：统计分析

### 2.6 simulator.py

**功能描述**：通用仿真框架，为其他仿真工具提供基础支持。

**核心类**：
- `Simulator`：仿真器基类
- `CircuitSimulator`：电路仿真器
- `SystemSimulator`：系统仿真器

**核心功能**：
- 仿真任务管理
- 结果数据管理
- 仿真日志记录
- 仿真结果验证

**关键技术点**：
- 面向对象的仿真框架设计
- 任务队列管理
- 结果数据标准化
- 日志记录系统

**依赖关系**：
- `numpy`：数值计算
- `logging`：日志记录
- `json`：结果数据处理

## 3. 核心类与函数说明

### 3.1 MonteCarloAnalyzer 类

**功能**：蒙特卡洛分析器，用于评估设计方案在各种参数变化下的性能分布和可靠性。

**关键方法**：
- `run_simulation()`：运行蒙特卡洛仿真
- `analyze_results()`：分析仿真结果
- `calculate_reliability()`：计算可靠性指标
- `get_worst_case()`：获取最坏情况

**使用示例**：
```python
from src.simulation.monte_carlo import MonteCarloAnalyzer
from src.circuit_level.transimpedance import TransimpedanceAmplifier

# 创建蒙特卡洛分析器
mc_analyzer = MonteCarloAnalyzer()

# 定义仿真参数范围
parameter_ranges = {
    'Rf': (90e3, 110e3),      # 反馈电阻范围
    'Cf': (9e-12, 11e-12),     # 反馈电容范围
    'opamp_noise': (0.8e-9, 1.0e-9)  # 运放噪声范围
}

# 定义目标函数
def objective_function(params):
    # 创建跨阻放大器
    tia = TransimpedanceAmplifier(
        Rf=params['Rf'],
        Cf=params['Cf'],
        # 其他参数...
    )
    # 计算性能指标
    noise = tia.calculate_total_noise(bandwidth=1e6)
    bandwidth = tia.calculate_bandwidth()
    return {'noise': noise, 'bandwidth': bandwidth}

# 运行蒙特卡洛仿真
results = mc_analyzer.run_simulation(
    objective_function=objective_function,
    parameter_ranges=parameter_ranges,
    num_samples=1000,
    parallel=True
)

# 分析结果
stats = mc_analyzer.analyze_results(results)
reliability = mc_analyzer.calculate_reliability(results, thresholds={'noise': 10e-9})
```

### 3.2 Optimizer 类

**功能**：优化器，用于优化激光陀螺设计的关键参数。

**关键方法**：
- `optimize()`：执行优化
- `get_best_result()`：获取最佳结果
- `plot_optimization_history()`：绘制优化历史

**使用示例**：
```python
from src.simulation.optimizer import DifferentialEvolutionOptimizer

# 创建差分进化优化器
optimizer = DifferentialEvolutionOptimizer()

# 定义目标函数
def objective_function(params):
    Rf, Cf, opamp_index = params
    # 计算性能指标
    # ...
    return score  # 越小越好

# 定义参数范围
bounds = [
    (10e3, 1e6),      # Rf范围
    (1e-12, 100e-12), # Cf范围
    (0, 2),           # 运放选择
]

# 执行优化
result = optimizer.optimize(
    objective_function=objective_function,
    bounds=bounds,
    max_iter=100,
    pop_size=15
)

# 获取最佳结果
best_params = optimizer.get_best_result()
```

### 3.3 ParameterSweep 类

**功能**：参数扫描器，用于分析设计参数变化对系统性能的影响。

**关键方法**：
- `run_sweep()`：执行参数扫描
- `plot_results()`：绘制扫描结果
- `analyze_sensitivity()`：分析参数敏感度

**使用示例**：
```python
from src.simulation.parameter_sweep import ParameterSweep

# 创建参数扫描器
sweep = ParameterSweep()

# 定义扫描参数
scan_params = {
    'Rf': {'start': 10e3, 'stop': 1e6, 'num': 20},  # 反馈电阻扫描
    'Cf': {'start': 1e-12, 'stop': 100e-12, 'num': 15}  # 反馈电容扫描
}

# 定义目标函数
def objective_function(params):
    # 计算性能指标
    # ...
    return {'noise': noise, 'bandwidth': bandwidth}

# 执行参数扫描
results = sweep.run_sweep(
    objective_function=objective_function,
    scan_params=scan_params,
    parallel=True
)

# 绘制结果
sweep.plot_results(results, x_param='Rf', y_param='noise')

# 分析敏感度
sensitivity = sweep.analyze_sensitivity(results)
```

## 4. 模块使用流程

### 4.1 蒙特卡洛分析流程

1. **定义仿真参数范围**：确定需要变化的参数及其范围
2. **创建目标函数**：定义性能评估指标
3. **初始化分析器**：创建 `MonteCarloAnalyzer` 实例
4. **运行仿真**：调用 `run_simulation()` 方法
5. **分析结果**：使用 `analyze_results()` 进行统计分析
6. **评估可靠性**：使用 `calculate_reliability()` 计算可靠性指标
7. **生成报告**：输出分析结果和可视化图表

### 4.2 优化流程

1. **定义目标函数**：确定优化目标和约束条件
2. **设置参数范围**：定义待优化参数的上下限
3. **选择优化算法**：根据问题特点选择合适的优化器
4. **执行优化**：调用 `optimize()` 方法
5. **分析结果**：查看优化历史和最佳结果
6. **验证优化结果**：使用蒙特卡洛分析验证优化方案的鲁棒性

### 4.3 参数扫描流程

1. **确定扫描参数**：选择需要分析的关键参数
2. **设置扫描范围**：定义每个参数的扫描范围和步长
3. **创建目标函数**：定义性能评估指标
4. **执行扫描**：调用 `run_sweep()` 方法
5. **可视化结果**：使用 `plot_results()` 绘制扫描结果
6. **分析敏感度**：使用 `analyze_sensitivity()` 确定关键参数

## 5. 依赖关系

```
simulation/
├── __init__.py              # 模块初始化
├── monte_carlo.py          # 蒙特卡洛分析
├── optimizer.py            # 优化器
├── parameter_sweep.py      # 参数扫描
├── sensitivity.py          # 灵敏度分析
└── simulator.py            # 通用仿真框架
    └── 依赖: numpy, scipy, matplotlib
```

## 6. 注意事项

1. **仿真时间**：复杂仿真可能需要较长时间，建议合理设置仿真参数数量和样本数量

2. **并行计算**：对于大规模仿真，建议开启并行计算以提高效率

3. **随机种子**：为了结果可复现，建议在蒙特卡洛分析中设置固定的随机种子

4. **目标函数设计**：合理设计目标函数对仿真结果至关重要，应考虑所有关键性能指标

5. **参数范围设置**：参数范围应基于实际器件的公差范围，避免不切实际的设置

6. **版本兼容性**：该模块与 Python 3.8+ 兼容，依赖库版本请参考项目根目录下的 `requirements.txt`

## 7. 扩展建议

- 添加更多优化算法支持
- 实现多目标优化的 Pareto 前沿分析
- 增加与机器学习算法的结合
- 实现自适应仿真参数调整
- 添加仿真结果的数据库存储和管理

## 8. 使用示例

### 8.1 蒙特卡洛分析示例

```python
#!/usr/bin/env python3
"""
蒙特卡洛分析示例
"""

from src.simulation.monte_carlo import MonteCarloAnalyzer
from src.circuit_level.transimpedance import TransimpedanceAmplifier, PhotodiodeModel
from src.circuit_level.opamp_models import OpAmpParameters

# 创建蒙特卡洛分析器
mc_analyzer = MonteCarloAnalyzer()

# 定义基础参数
photodiode = PhotodiodeModel(
    responsivity=0.5,
    dark_current=1e-9,
    capacitance=10e-12
)

opamp_params = OpAmpParameters(
    name="ADA4625",
    Vn=0.9e-9,
    GBW=18e6,
    Vos=25e-6
)

# 定义目标函数
def tia_performance(params):
    """跨阻放大器性能评估函数"""
    # 从参数中提取值
    Rf = params['Rf']
    Cf = params['Cf']
    opamp_noise = params['opamp_noise']
    pd_capacitance = params['pd_capacitance']
    
    # 更新参数
    opamp_params.Vn = opamp_noise
    photodiode.capacitance = pd_capacitance
    
    # 创建跨阻放大器
    tia = TransimpedanceAmplifier(
        Rf=Rf,
        Cf=Cf,
        opamp_params=opamp_params,
        photodiode=photodiode
    )
    
    # 计算性能指标
    noise = tia.calculate_total_noise(bandwidth=1e6)
    bandwidth = tia.calculate_bandwidth()
    stability = tia.analyze_stability()
    
    return {
        'noise': noise,
        'bandwidth': bandwidth,
        'phase_margin': stability['phase_margin'],
        'gain_margin': stability['gain_margin']
    }

# 定义参数范围
parameter_ranges = {
    'Rf': (90e3, 110e3),            # 反馈电阻：90kΩ - 110kΩ
    'Cf': (9e-12, 11e-12),           # 反馈电容：9pF - 11pF
    'opamp_noise': (0.8e-9, 1.0e-9), # 运放噪声：0.8nV/√Hz - 1.0nV/√Hz
    'pd_capacitance': (9e-12, 11e-12) # 光电二极管电容：9pF - 11pF
}

# 运行蒙特卡洛仿真
print("运行蒙特卡洛仿真...")
print(f"- 参数范围: {parameter_ranges}")
print("- 样本数量: 1000")
print("- 并行计算: 开启")

results = mc_analyzer.run_simulation(
    objective_function=tia_performance,
    parameter_ranges=parameter_ranges,
    num_samples=1000,
    parallel=True,
    random_seed=42
)

# 分析结果
print("\n分析仿真结果...")
stats = mc_analyzer.analyze_results(results)

# 打印统计信息
print("\n=== 蒙特卡洛分析结果 ===")
for metric, stat in stats.items():
    print(f"\n{metric}:")
    print(f"  - 平均值: {stat['mean']:.2e}")
    print(f"  - 标准差: {stat['std']:.2e}")
    print(f"  - 最小值: {stat['min']:.2e}")
    print(f"  - 最大值: {stat['max']:.2e}")
    print(f"  - 中位数: {stat['median']:.2e}")

# 计算可靠性
print("\n=== 可靠性评估 ===")
thresholds = {
    'noise': 20e-9,          # 噪声阈值：20nV/√Hz
    'bandwidth': 50e6,        # 带宽阈值：50MHz
    'phase_margin': 45        # 相位裕度阈值：45度
}

reliability = mc_analyzer.calculate_reliability(results, thresholds)
print(f"满足所有阈值的概率: {reliability * 100:.2f}%")

# 计算各参数的影响
print("\n=== 参数影响分析 ===")
for param in parameter_ranges.keys():
    correlation = mc_analyzer.calculate_correlation(results, param, 'noise')
    print(f"{param} 与噪声的相关性: {correlation:.3f}")

print("\n蒙特卡洛分析完成!")
```

---

通过 `simulation` 模块，可以高效地进行激光陀螺设计的各种仿真分析，包括蒙特卡洛分析、参数扫描和优化设计。该模块提供了强大的仿真工具，帮助工程师评估设计方案的性能、可靠性和鲁棒性，从而优化设计参数，提高产品质量。