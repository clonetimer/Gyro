# 激光陀螺仿真框架用户指南

## 1. 项目概述

激光陀螺仿真框架是一个用于模拟和分析激光陀螺性能的Python工具包，支持从光学设计到电子电路再到系统级的完整仿真流程。

### 1.1 主要功能

- **光学仿真**：萨格纳克效应、环形腔模式分析
- **电子电路仿真**：跨阻放大器、锁相环、滤波器设计
- **控制系统仿真**：频率锁定环、抖动控制
- **噪声分析**：噪声源建模、噪声预算分析
- **系统级集成**：完整系统仿真和性能评估
- **优化设计**：参数优化和敏感性分析

### 1.2 适用范围

- 激光陀螺设计和优化
- 性能评估和误差分析
- 新算法验证和比较
- 教学和研究

## 2. 安装指南

### 2.1 环境要求

- Python 3.8+ 
- NumPy
- SciPy
- Matplotlib
- Control Systems Library
- YAML库
- Jupyter Notebook (可选，用于运行示例)

### 2.2 安装步骤

1. **克隆代码库**
   ```bash
   git clone <repository-url>
   cd laser_gyro_modeling_framework
   ```

2. **创建虚拟环境**
   ```bash
   python -m venv gyro
   source gyro/bin/activate  # Linux/Mac
   gyro\Scripts\activate  # Windows
   ```

3. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

4. **验证安装**
   ```bash
   python -c "import numpy, scipy, matplotlib, control; print('Dependencies installed successfully')"
   ```

## 3. 快速入门

### 3.1 基本概念

- **系统级建模**：从整体角度分析激光陀螺性能
- **电路级建模**：详细分析电子电路的行为
- **器件级建模**：研究单个元器件的特性
- **仿真类型**：DC、AC、瞬态、噪声

### 3.2 简单示例

#### 示例1：萨格纳克效应仿真

```python
from src.system_level.sagnac import SagnacEffect, CavityParameters
import numpy as np
import matplotlib.pyplot as plt

# 创建腔参数
cavity_params = CavityParameters(
    length=0.15,
    perimeter=0.6,
    area=0.028,
    wavelength=632.8e-9
)

# 创建萨格纳克效应计算器
sagnac = SagnacEffect(cavity_params)

# 生成旋转速率
rotation_rates = np.linspace(-10, 10, 100)  # -10到10 rad/s

# 计算频移
frequency_shifts = sagnac.frequency_shift(rotation_rates)

# 绘制结果
plt.figure()
plt.plot(rotation_rates, frequency_shifts)
plt.xlabel('旋转速率 (rad/s)')
plt.ylabel('萨格纳克频移 (Hz)')
plt.title('萨格纳克效应频移曲线')
plt.grid(True)
plt.show()
```

#### 示例2：跨阻放大器仿真

```python
from src.circuit_level.opamp_models import OpAmpParameters
from src.circuit_level.transimpedance import TransimpedanceAmplifier
import numpy as np
import matplotlib.pyplot as plt

# 创建运放参数
opamp_params = OpAmpParameters(
    name="ADA4625",
    Aol=100e3,
    GBW=18e6,
    en=0.9e-9
)

# 创建跨阻放大器
tia = TransimpedanceAmplifier(
    params=opamp_params,
    Rin=1e12,
    Rf=100e3,
    Cf=10e-12
)

# 频率范围
f = np.logspace(1, 8, 1000)

# 计算传递函数
transfer_func = tia.transfer_function(f)
gain = 20 * np.log10(np.abs(transfer_func))

# 绘制结果
plt.figure()
plt.semilogx(f, gain)
plt.xlabel('频率 (Hz)')
plt.ylabel('增益 (dBΩ)')
plt.title('跨阻放大器频率响应')
plt.grid(True, which='both')
plt.show()
```

## 4. 核心模块使用指南

### 4.1 系统级建模

#### 4.1.1 萨格纳克效应

**功能**：模拟环形激光腔中的萨格纳克效应

**主要类**：
- `CavityParameters`：定义环形腔参数
- `SagnacEffect`：计算萨格纳克频移和相位差

**示例**：
```python
from src.system_level.sagnac import SagnacEffect, CavityParameters

# 创建腔参数
cavity_params = CavityParameters(
    length=0.15,          # 腔长 (m)
    perimeter=0.6,        # 周长 (m)
    area=0.028,           # 面积 (m²)
    wavelength=632.8e-9,  # 波长 (m)
    finesse=1000          # 精细度
)

# 创建萨格纳克计算器
sagnac = SagnacEffect(cavity_params)

# 计算标度因数
scale_factor = sagnac.scale_factor()

# 计算给定旋转速率的频移
rotation = 1.0  # rad/s
frequency_shift = sagnac.frequency_shift(rotation)
```

#### 4.1.2 控制系统

**功能**：模拟激光陀螺的控制环路

**主要类**：
- `LoopParameters`：定义控制环路参数
- `ControlLoop`：通用控制环路
- `FrequencyLockLoop`：频率锁定环
- `DitherControl`：抖动控制
- `ControlSystem`：完整控制系统

**示例**：
```python
from src.system_level.control_loops import LoopParameters, FrequencyLockLoop

# 创建频率锁定环参数
freq_lock_params = LoopParameters(
    name="frequency_lock",
    type="frequency_lock",
    bandwidth=10,           # Hz
    phase_margin=60,        # 度
    gain_margin=10,         # dB
    proportional_gain=1e6,
    integral_gain=1e3
)

# 创建频率锁定环
freq_lock = FrequencyLockLoop(freq_lock_params)

# 执行锁定操作
control_signal = freq_lock.lock(measured_freq=4.74e14, reference_freq=4.74e14)
```

### 4.2 电路级建模

#### 4.2.1 运放模型

**功能**：模拟运算放大器的行为

**主要类**：
- `OpAmpParameters`：定义运放参数
- `BehavioralOpAmp`：行为级运放模型
- `PrecisionOpAmp`：精密运放
- `LowNoiseOpAmp`：低噪声运放

**示例**：
```python
from src.circuit_level.opamp_models import OpAmpParameters, BehavioralOpAmp

# 创建运放参数
opamp_params = OpAmpParameters(
    name="ADA4625",
    Vos=25e-6,        # 失调电压 (V)
    dVos_dT=0.1e-6,   # 失调电压温漂 (V/°C)
    en=0.9e-9,        # 电压噪声密度 (V/√Hz)
    GBW=18e6,         # 增益带宽积 (Hz)
    SR=22e6           # 压摆率 (V/s)
)

# 创建运放模型
opamp = BehavioralOpAmp(opamp_params)

# 计算频率响应
f = np.logspace(1, 9, 100)
transfer_func = opamp.transfer_function(f)
```

#### 4.2.2 跨阻放大器

**功能**：模拟跨阻放大器的行为和性能

**主要类**：
- `TransimpedanceAmplifier`：跨阻放大器模型

**示例**：
```python
from src.circuit_level.transimpedance import TransimpedanceAmplifier
from src.circuit_level.opamp_models import OpAmpParameters

# 创建运放参数
opamp_params = OpAmpParameters(name="ADA4625")

# 创建跨阻放大器
tia = TransimpedanceAmplifier(
    params=opamp_params,
    Rin=1e12,    # 输入电阻 (Ω)
    Rf=100e3,    # 反馈电阻 (Ω)
    Cf=10e-12,   # 反馈电容 (F)
    C_in=10e-12  # 输入电容 (F)
)

# 频率响应
f = np.logspace(1, 8, 1000)
transfer_func = tia.transfer_function(f)

# 噪声分析
noise_psd = tia.noise_analysis(f)
```

### 4.3 仿真引擎

#### 4.3.1 系统仿真器

**功能**：集成各子系统，进行完整系统仿真

**主要类**：
- `SimulationParameters`：定义仿真参数
- `LaserGyroSystemSimulator`：系统仿真器

**示例**：
```python
from src.system_level.system_simulator import LaserGyroSystemSimulator, SimulationParameters

# 创建仿真参数
params = SimulationParameters(
    duration=1.0,              # 仿真时长 (s)
    sample_rate=1e6,           # 采样率 (Hz)
    rotation_profile="sine",   # 旋转剖面类型
    rotation_amplitude=1.0     # 旋转幅度 (rad/s)
)

# 创建系统仿真器
simulator = LaserGyroSystemSimulator(params)

# 运行仿真
results = simulator.simulate()

# 计算性能指标
metrics = simulator.calculate_performance_metrics()

# 绘制结果
simulator.plot_results()
```

#### 4.3.2 蒙特卡洛分析

**功能**：评估系统性能的统计特性

**主要类**：
- `MonteCarloAnalyzer`：蒙特卡洛分析器

**示例**：
```python
from src.simulation.monte_carlo import MonteCarloAnalyzer

# 创建蒙特卡洛分析器
mc = MonteCarloAnalyzer()

# 定义参数分布
distributions = {
    'Rf': ('normal', 100e3, 0.01),  # (分布类型, 均值, 相对标准差)
    'Cf': ('uniform', 10e-12, 0.05),
    'Vos': ('gaussian', 100e-6, 20e-6)
}

# 定义性能评估函数
def evaluate_system(params):
    Rf, Cf, Vos = params
    # 计算性能指标
    return {
        'bandwidth': calculate_bandwidth(Rf, Cf),
        'noise': calculate_noise(Rf, Cf, Vos)
    }

# 运行蒙特卡洛分析
results = mc.analyze(
    system_func=evaluate_system,
    distributions=distributions,
    n_runs=1000
)

# 绘制结果
mc.plot_results(results)
```

## 5. 脚本使用

### 5.1 运行系统分析

**脚本**：`scripts/run_system_analysis.py`

**功能**：执行完整的系统级分析

**用法**：
```bash
python scripts/run_system_analysis.py
```

### 5.2 优化电路设计

**脚本**：`scripts/optimize_circuit.py`

**功能**：优化激光陀螺电路参数

**用法**：
```bash
python scripts/optimize_circuit.py
```

### 5.3 生成设计报告

**脚本**：`scripts/generate_report.py`

**功能**：生成激光陀螺设计报告

**用法**：
```bash
python scripts/generate_report.py
```

### 5.4 比较运放性能

**脚本**：`scripts/compare_opamps.py`

**功能**：比较不同运放在激光陀螺电路中的性能

**用法**：
```bash
python scripts/compare_opamps.py
```

## 6. 示例和演示

### 6.1 基础演示

**文件**：`examples/basic_demo.ipynb`

**内容**：
- 萨格纳克效应基础
- 跨阻放大器建模
- 噪声分析
- 简单系统仿真

### 6.2 高级分析

**文件**：`examples/advanced_analysis.ipynb`

**内容**：
- 系统级仿真
- 误差预算分析
- 蒙特卡洛模拟
- 优化设计

### 6.3 案例研究

**目录**：`examples/case_studies/`

**内容**：
- 不同类型激光陀螺的比较
- 特定应用场景的设计优化
- 新算法验证

## 7. 配置文件

### 7.1 系统规格

**文件**：`config/system_specs.yaml`

**内容**：定义系统级性能指标和设计约束

**示例**：
```yaml
name: "High-Performance Laser Gyro"
version: "1.0"
specifications:
  bias_stability: 0.01   # °/h
  angle_random_walk: 0.001  # °/√h
  bandwidth: 100  # Hz
  scale_factor_linearity: 0.01  # %
constraints:
  cost: 2000  # USD
  size: 0.2   # m³
  power: 5    # W
```

### 7.2 元器件参数

**文件**：`config/component_params.json`

**内容**：存储常用元器件的参数数据库

**示例**：
```json
{
  "opamps": {
    "ADA4625": {
      "manufacturer": "Analog Devices",
      "type": "precision",
      "Vos": 25e-6,
      "dVos_dT": 0.1e-6,
      "en": 0.9e-9,
      "GBW": 18e6,
      "price": 8.5
    }
  },
  "resistors": {
    "metal_film": {
      "tolerance": 0.01,
      "temperature_coefficient": 10
    }
  }
}
```

## 8. 结果输出

### 8.1 目录结构

```
results/
├── plots/              # 仿真结果图表
├── data/               # 原始数据文件
└── reports/            # 生成的报告
    ├── html/          # HTML格式报告
    └── pdf/           # PDF格式报告
```

### 8.2 结果格式

- **图表**：PNG或PDF格式
- **数据**：CSV或HDF5格式
- **报告**：HTML、PDF和JSON格式

## 9. 常见问题

### 9.1 仿真运行缓慢

**解决方案**：
- 减少仿真时长或采样率
- 降低蒙特卡洛分析的样本数
- 关闭不必要的噪声源

### 9.2 结果与预期不符

**解决方案**：
- 检查输入参数是否正确
- 验证模型假设
- 检查噪声源配置

### 9.3 依赖安装问题

**解决方案**：
- 确保Python版本符合要求
- 使用虚拟环境
- 从源代码安装依赖

## 10. 扩展开发

### 10.1 添加新模型

1. **创建新类**：继承现有基类或创建新基类
2. **实现接口**：确保新类实现必要的方法
3. **添加测试**：编写单元测试
4. **更新文档**：添加API文档和使用示例

### 10.2 贡献指南

1. 遵循现有代码风格
2. 编写完整的单元测试
3. 更新相关文档
4. 提交Pull Request

## 11. 技术支持

### 11.1 联系方式

- 项目主页：<repository-url>
- 问题跟踪：<issue-tracker-url>
- 邮件支持：<support-email>

### 11.2 资源

- 理论背景：`docs/theory_background.md`
- API参考：`docs/api_reference.md`
- 示例代码：`examples/`目录
- 测试用例：`tests/`目录

## 12. 更新日志

### v1.0.0 (2025-12-01)

- 初始版本发布
- 支持基本的萨格纳克效应仿真
- 实现跨阻放大器和锁相环模型
- 添加控制系统和误差分析功能

### v1.1.0 (计划)

- 增加光学设计模块
- 支持更多类型的激光陀螺
- 改进噪声模型
- 增强可视化功能
