# system_level 模块说明

## 1. 模块概述

`system_level` 模块是激光陀螺设计与仿真项目的系统级建模核心，实现了从Sagnac效应到完整系统仿真的功能。该模块提供了系统级建模、控制环路设计、误差预算分析等关键功能，为激光陀螺的系统设计和性能评估提供了完整的工具链。

## 2. 文件清单及说明

### 2.1 __init__.py

**功能描述**：模块初始化文件，定义了模块的导出接口和版本信息。

**核心内容**：
- 定义 `__all__` 列表，指定可导出的类和函数
- 导入并暴露主要类，如 `SagnacSimulator`、`ErrorBudgetAnalyzer` 等
- 定义模块版本和元数据

**导出接口**：
```python
__all__ = [
    'SagnacSimulator',
    'ControlLoop',
    'ErrorBudgetAnalyzer',
    'SystemSimulator',
    'calculate_sagnac_frequency_shift',
    'calculate_phase_shift',
    'run_system_simulation'
]
```

### 2.2 control_loops.py

**功能描述**：控制环路设计工具，用于设计和分析激光陀螺的控制环路。

**核心类**：
- `ControlLoop`：控制环路基类
- `PhaseLockLoop`：锁相环控制
- `FrequencyLockLoop`：锁频环控制
- `DigitalControlLoop`：数字控制环路

**核心功能**：
- 控制环路建模和仿真
- 传递函数分析
- 稳定性分析
- 动态响应分析
- 环路滤波器设计

**关键技术点**：
- 控制系统理论应用
- 传递函数建模
- 稳定性分析（奈奎斯特判据、波特图）
- 数字控制算法实现

**依赖关系**：
- `numpy`：数值计算
- `scipy.signal`：信号处理
- `utils.math_utils`：数学工具

### 2.3 error_budget.py

**功能描述**：误差预算分析工具，用于分析激光陀螺系统的各种误差源。

**核心类**：
- `ErrorBudgetAnalyzer`：误差预算分析器主类
- `ErrorSource`：误差源基类
- `SystematicError`：系统误差
- `RandomError`：随机误差

**核心功能**：
- 误差源建模和分类
- 误差传播分析
- 误差预算计算
- 误差优化建议
- 误差可视化

**关键技术点**：
- 误差传播理论
- 随机误差分析
- 系统误差建模
- 误差预算可视化

**依赖关系**：
- `numpy`：数值计算
- `scipy.stats`：统计分析
- `matplotlib`：图表绘制

### 2.4 sagnac.py

**功能描述**：Sagnac效应建模，是激光陀螺的物理基础。

**核心类**：
- `SagnacSimulator`：Sagnac效应模拟器

**核心功能**：
- Sagnac频率偏移计算
- Sagnac相位偏移计算
- 环形谐振腔建模
- 激光特性建模
- 旋转速率与频率/相位关系

**关键技术点**：
- Sagnac效应物理模型
- 环形谐振腔理论
- 激光频率和相位特性
- 旋转速率测量原理

**依赖关系**：
- `numpy`：数值计算
- `utils.math_utils`：数学工具

### 2.5 system_simulator.py

**功能描述**：系统级仿真器，用于集成各子系统并进行完整的激光陀螺仿真。

**核心类**：
- `SystemSimulator`：系统级仿真器主类
- `GyroSystem`：激光陀螺系统模型
- `SimulationResult`：仿真结果类

**核心功能**：
- 多物理域系统建模
- 子系统集成和接口管理
- 时域和频域仿真
- 仿真结果分析和可视化
- 仿真参数配置

**关键技术点**：
- 多域系统集成
- 仿真时间管理
- 结果数据管理
- 并行仿真支持

**依赖关系**：
- `numpy`：数值计算
- `matplotlib`：图表绘制
- `circuit_level`：电路级模型
- `simulation`：仿真工具

## 3. 核心类与函数说明

### 3.1 SagnacSimulator 类

**功能**：Sagnac效应模拟器，用于计算旋转引起的频率和相位偏移。

**关键方法**：
- `calculate_frequency_shift()`：计算Sagnac频率偏移
- `calculate_phase_shift()`：计算Sagnac相位偏移
- `simulate_rotation_response()`：模拟旋转响应
- `plot_response()`：绘制响应曲线

**使用示例**：
```python
from src.system_level.sagnac import SagnacSimulator

# 创建Sagnac模拟器
sagnac = SagnacSimulator(
    loop_area=0.1,      # 环形面积 (m²)
    wavelength=1064e-9, # 激光波长 (m)
    num_modes=2         # 模式数量
)

# 计算频率偏移
rotation_rate = 100   # 旋转速率 (deg/s)
frequency_shift = sagnac.calculate_frequency_shift(rotation_rate)

# 计算相位偏移
phase_shift = sagnac.calculate_phase_shift(rotation_rate, integration_time=1e-3)

# 模拟旋转响应
response = sagnac.simulate_rotation_response(rotation_rates=[0, 50, 100, 150, 200])
```

### 3.2 ErrorBudgetAnalyzer 类

**功能**：误差预算分析器，用于分析激光陀螺系统的各种误差源。

**关键方法**：
- `add_error_source()`：添加误差源
- `calculate_total_error()`：计算总误差
- `analyze_error_contribution()`：分析误差贡献
- `generate_error_budget_report()`：生成误差预算报告
- `plot_error_contribution()`：绘制误差贡献图

**使用示例**：
```python
from src.system_level.error_budget import ErrorBudgetAnalyzer, ErrorSource

# 创建误差预算分析器
error_analyzer = ErrorBudgetAnalyzer()

# 添加误差源
error_analyzer.add_error_source(
    name="量子噪声",
    error_type="random",
    value=0.001,       # 误差值
    unit="deg/h",
    description="激光量子噪声引起的误差"
)

# 添加系统误差
error_analyzer.add_error_source(
    name="温度漂移",
    error_type="systematic",
    value=0.01,        # 误差值
    unit="deg/h",
    description="温度变化引起的系统误差"
)

# 计算总误差
total_error = error_analyzer.calculate_total_error()

# 分析误差贡献
contributions = error_analyzer.analyze_error_contribution()

# 生成报告
report = error_analyzer.generate_error_budget_report()
```

### 3.3 SystemSimulator 类

**功能**：系统级仿真器，用于集成各子系统并进行完整的激光陀螺仿真。

**关键方法**：
- `setup_system()`：设置系统参数
- `run_simulation()`：运行系统仿真
- `analyze_results()`：分析仿真结果
- `generate_report()`：生成仿真报告

**使用示例**：
```python
from src.system_level.system_simulator import SystemSimulator

# 创建系统仿真器
simulator = SystemSimulator()

# 设置系统参数
simulator.setup_system(
    gyro_type="ring_laser_gyro",
    parameters={
        "loop_area": 0.1,
        "wavelength": 1064e-9,
        "opamp_model": "ADA4625",
        "photodiode_responsivity": 0.5
    }
)

# 运行仿真
simulation_results = simulator.run_simulation(
    simulation_time=1.0,     # 仿真时间 (s)
    sampling_rate=1e6,       # 采样率 (Hz)
    rotation_profile=[0, 100, 200, 100, 0]  # 旋转速率轮廓 (deg/s)
)

# 分析结果
analysis = simulator.analyze_results(simulation_results)

# 生成报告
report = simulator.generate_report(analysis)
```

## 4. 模块使用流程

### 4.1 Sagnac效应分析流程

1. **创建Sagnac模拟器**：初始化 `SagnacSimulator` 实例
2. **设置参数**：配置环形面积、激光波长等参数
3. **计算频率/相位偏移**：调用相应的计算方法
4. **模拟响应**：模拟不同旋转速率下的响应
5. **分析结果**：分析计算结果并可视化

### 4.2 误差预算分析流程

1. **创建误差预算分析器**：初始化 `ErrorBudgetAnalyzer` 实例
2. **添加误差源**：添加各种系统误差和随机误差
3. **计算总误差**：调用 `calculate_total_error()` 方法
4. **分析误差贡献**：分析各误差源的贡献比例
5. **生成报告**：生成误差预算报告

### 4.3 系统仿真流程

1. **创建系统仿真器**：初始化 `SystemSimulator` 实例
2. **设置系统参数**：配置系统的各种参数
3. **运行仿真**：调用 `run_simulation()` 方法
4. **分析结果**：分析仿真结果，提取关键性能指标
5. **生成报告**：生成系统仿真报告

## 5. 依赖关系

```
system_level/
├── __init__.py              # 模块初始化
├── control_loops.py         # 控制环路设计
├── error_budget.py          # 误差预算分析
├── sagnac.py               # Sagnac效应建模
└── system_simulator.py      # 系统级仿真器
    └── 依赖: numpy, scipy, matplotlib, circuit_level/, simulation/
```

## 6. 注意事项

1. **物理参数单位**：确保所有物理参数使用正确的单位，如长度使用米 (m)，时间使用秒 (s)，频率使用赫兹 (Hz)。

2. **仿真时间步长**：合理设置仿真时间步长，太小会导致仿真时间过长，太大会影响仿真精度。

3. **数值稳定性**：对于长时间仿真，注意数值稳定性问题，必要时调整算法或参数。

4. **误差源覆盖**：在误差预算分析中，尽量覆盖所有可能的误差源，以获得准确的误差预算。

5. **版本兼容性**：该模块与 Python 3.8+ 兼容，依赖库版本请参考项目根目录下的 `requirements.txt`。

## 7. 扩展建议

- 添加更多控制算法支持
- 实现更详细的物理模型
- 增加与硬件在环仿真的接口
- 实现多传感器融合功能
- 添加故障检测和诊断功能

## 8. 使用示例

### 8.1 Sagnac效应分析示例

```python
#!/usr/bin/env python3
"""
Sagnac效应分析示例
"""

from src.system_level.sagnac import SagnacSimulator
import numpy as np
import matplotlib.pyplot as plt

# 创建Sagnac模拟器
sagnac = SagnacSimulator(
    loop_area=0.1,      # 环形面积 (m²)
    wavelength=1064e-9, # 激光波长 (m)
    num_modes=2,        # 模式数量
    laser_power=10e-3   # 激光功率 (W)
)

print("=== Sagnac效应分析 ===")
print(f"环形面积: {sagnac.loop_area} m²")
print(f"激光波长: {sagnac.wavelength*1e9} nm")
print(f"光速: {sagnac.c} m/s")

# 计算不同旋转速率下的频率偏移
rotation_rates = np.linspace(0, 300, 100)  # 旋转速率 (deg/s)
frequency_shifts = []
phase_shifts = []

for rate in rotation_rates:
    # 计算频率偏移
    freq_shift = sagnac.calculate_frequency_shift(rate)
    frequency_shifts.append(freq_shift)
    
    # 计算相位偏移 (积分时间1ms)
    phase_shift = sagnac.calculate_phase_shift(rate, integration_time=1e-3)
    phase_shifts.append(phase_shift)

# 转换为numpy数组
frequency_shifts = np.array(frequency_shifts)
phase_shifts = np.array(phase_shifts)

# 打印典型值
print(f"\n典型值计算:")
print(f"- 旋转速率100 deg/s时的频率偏移: {frequency_shifts[33]*1e3:.2f} Hz")
print(f"- 旋转速率100 deg/s时的相位偏移: {phase_shifts[33]*180/np.pi:.2f} 度")

# 可视化结果
plt.figure(figsize=(12, 6))

# 频率偏移图
plt.subplot(1, 2, 1)
plt.plot(rotation_rates, frequency_shifts*1e3, 'b-', linewidth=2)
plt.xlabel('旋转速率 (deg/s)')
plt.ylabel('频率偏移 (Hz)')
plt.title('Sagnac频率偏移 vs 旋转速率')
plt.grid(True)

# 相位偏移图
plt.subplot(1, 2, 2)
plt.plot(rotation_rates, phase_shifts*180/np.pi, 'r-', linewidth=2)
plt.xlabel('旋转速率 (deg/s)')
plt.ylabel('相位偏移 (度)')
plt.title('Sagnac相位偏移 vs 旋转速率')
plt.grid(True)

plt.tight_layout()
plt.show()

print("\nSagnac效应分析完成!")
```

### 8.2 误差预算分析示例

```python
#!/usr/bin/env python3
"""
误差预算分析示例
"""

from src.system_level.error_budget import ErrorBudgetAnalyzer

# 创建误差预算分析器
error_analyzer = ErrorBudgetAnalyzer()

print("=== 激光陀螺误差预算分析 ===")

# 添加误差源
print("\n1. 添加误差源...")

# 随机误差
error_analyzer.add_error_source(
    name="量子噪声",
    error_type="random",
    value=0.001,
    unit="deg/h",
    description="激光量子噪声引起的误差"
)

error_analyzer.add_error_source(
    name="散粒噪声",
    error_type="random",
    value=0.002,
    unit="deg/h",
    description="光电二极管散粒噪声"
)

error_analyzer.add_error_source(
    name="热噪声",
    error_type="random",
    value=0.003,
    unit="deg/h",
    description="电路热噪声"
)

# 系统误差
error_analyzer.add_error_source(
    name="温度漂移",
    error_type="systematic",
    value=0.01,
    unit="deg/h",
    description="温度变化引起的系统误差"
)

error_analyzer.add_error_source(
    name="机械应力",
    error_type="systematic",
    value=0.005,
    unit="deg/h",
    description="机械应力引起的误差"
)

error_analyzer.add_error_source(
    name="磁场干扰",
    error_type="systematic",
    value=0.008,
    unit="deg/h",
    description="外部磁场干扰"
)

# 计算总误差
print("\n2. 计算总误差...")
total_error = error_analyzer.calculate_total_error()
print(f"总误差: {total_error:.4f} deg/h")

# 分析误差贡献
print("\n3. 分析误差贡献...")
contributions = error_analyzer.analyze_error_contribution()

print("\n误差贡献分析:")
for error_name, contribution in contributions.items():
    print(f"- {error_name}: {contribution*100:.2f}%")

# 生成误差预算报告
print("\n4. 生成误差预算报告...")
report = error_analyzer.generate_error_budget_report()

print("\n=== 误差预算报告摘要 ===")
print(f"系统名称: {report['system_name']}")
print(f"分析时间: {report['analysis_time']}")
print(f"总误差: {report['total_error']:.4f} deg/h")

print("\n主要误差源:")
for source in report['error_sources'][:3]:
    print(f"- {source['name']}: {source['value']} {source['unit']} ({source['type']})")

print("\n误差预算分析完成!")
```

---

通过 `system_level` 模块，可以实现激光陀螺从物理效应到完整系统的建模和仿真。该模块提供了强大的系统级设计工具，帮助工程师理解激光陀螺的工作原理，分析各种误差源，并优化系统设计，提高激光陀螺的性能和可靠性。