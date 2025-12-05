# utils 模块说明

## 1. 模块概述

`utils` 模块是激光陀螺设计与仿真项目的通用工具库，提供了数据处理、数学工具、信号处理等基础功能。该模块为项目中的其他模块提供了必要的工具支持，确保了代码的复用性和一致性。

## 2. 文件清单及说明

### 2.1 __init__.py

**功能描述**：模块初始化文件，定义了模块的导出接口和版本信息。

**核心内容**：
- 定义 `__all__` 列表，指定可导出的类和函数
- 导入并暴露主要工具函数
- 定义模块版本和元数据

**导出接口**：
```python
__all__ = [
    'load_data',
    'save_data',
    'calculate_snr',
    'apply_filter',
    'generate_sine_wave',
    'calculate_rms',
    'calculate_power_spectral_density',
    'interpolate_data',
    'normalize_data',
    'detrend_data'
]
```

### 2.2 data_handling.py

**功能描述**：数据处理工具，用于处理和管理仿真数据。

**核心功能**：
- 数据文件的读写（CSV、JSON、NPY等格式）
- 数据格式转换
- 数据清洗和预处理
- 数据插值和重采样
- 数据归一化和标准化

**关键技术点**：
- 多种文件格式支持
- 高效数据处理算法
- 数据质量评估
- 批量数据处理

**依赖关系**：
- `numpy`：数值计算
- `pandas`：数据处理
- `json`：JSON文件处理
- `os`：文件系统操作

### 2.3 math_utils.py

**功能描述**：数学工具函数，提供各种数学计算支持。

**核心功能**：
- 基础数学运算
- 向量和矩阵运算
- 复杂数运算
- 统计函数
- 曲线拟合

**关键技术点**：
- 高效数学算法
- 数值稳定性考虑
- 精度控制
- 特殊函数实现

**依赖关系**：
- `numpy`：数值计算
- `scipy.optimize`：优化算法
- `scipy.stats`：统计分析

### 2.4 signal_processing.py

**功能描述**：信号处理工具，用于处理和分析各种信号。

**核心功能**：
- 信号生成
- 滤波处理
- 频谱分析
- 时域分析
- 信号特征提取

**关键技术点**：
- 数字信号处理算法
- 快速傅里叶变换（FFT）
- 滤波器设计和实现
- 频谱分析技术

**依赖关系**：
- `numpy`：数值计算
- `scipy.signal`：信号处理
- `matplotlib`：图表绘制

## 3. 核心函数说明

### 3.1 数据处理函数

#### load_data(file_path, format=None)
**功能**：加载数据文件
**参数**：
- `file_path`：文件路径
- `format`：文件格式（自动检测或指定：'csv', 'json', 'npy'）
**返回值**：加载的数据（numpy数组或字典）

#### save_data(data, file_path, format=None)
**功能**：保存数据到文件
**参数**：
- `data`：要保存的数据
- `file_path`：文件路径
- `format`：文件格式（自动检测或指定：'csv', 'json', 'npy'）
**返回值**：None

#### normalize_data(data, method='min-max')
**功能**：数据归一化
**参数**：
- `data`：输入数据
- `method`：归一化方法（'min-max', 'z-score', 'max-abs'）
**返回值**：归一化后的数据

#### interpolate_data(x, y, new_x, method='linear')
**功能**：数据插值
**参数**：
- `x`：原始x坐标
- `y`：原始y坐标
- `new_x`：新的x坐标
- `method`：插值方法
**返回值**：插值后的y坐标

### 3.2 数学工具函数

#### calculate_rms(data)
**功能**：计算均方根值
**参数**：
- `data`：输入数据
**返回值**：均方根值

#### calculate_snr(signal, noise)
**功能**：计算信噪比
**参数**：
- `signal`：信号数据
- `noise`：噪声数据
**返回值**：信噪比（dB）

#### fit_curve(x, y, model='polynomial', degree=2)
**功能**：曲线拟合
**参数**：
- `x`：x坐标
- `y`：y坐标
- `model`：拟合模型
- `degree`：多项式次数
**返回值**：拟合参数

#### calculate_derivative(x, y, method='central')
**功能**：计算导数
**参数**：
- `x`：x坐标
- `y`：y坐标
- `method`：求导方法
**返回值**：导数

### 3.3 信号处理函数

#### generate_sine_wave(frequency, amplitude, duration, sampling_rate, phase=0)
**功能**：生成正弦波信号
**参数**：
- `frequency`：频率（Hz）
- `amplitude`：振幅
- `duration`：持续时间（s）
- `sampling_rate`：采样率（Hz）
- `phase`：初始相位（弧度）
**返回值**：时间数组和正弦波信号

#### apply_filter(data, cutoff, sampling_rate, filter_type='lowpass', order=4)
**功能**：应用滤波器
**参数**：
- `data`：输入数据
- `cutoff`：截止频率（Hz）
- `sampling_rate`：采样率（Hz）
- `filter_type`：滤波器类型
- `order`：滤波器阶数
**返回值**：滤波后的数据

#### calculate_power_spectral_density(data, sampling_rate, window='hann')
**功能**：计算功率谱密度
**参数**：
- `data`：输入数据
- `sampling_rate`：采样率（Hz）
- `window`：窗函数
**返回值**：频率数组和功率谱密度

#### detect_edges(signal, threshold=0.5, direction='both')
**功能**：边缘检测
**参数**：
- `signal`：输入信号
- `threshold`：阈值
- `direction`：边缘方向
**返回值**：边缘位置索引

## 4. 模块使用流程

### 4.1 数据处理流程

1. **加载数据**：使用 `load_data()` 函数加载数据文件
2. **数据预处理**：使用 `normalize_data()`、`detrend_data()` 等函数进行预处理
3. **数据分析**：使用各种分析函数处理数据
4. **保存结果**：使用 `save_data()` 函数保存处理结果

### 4.2 信号处理流程

1. **生成信号**：使用 `generate_sine_wave()` 等函数生成测试信号
2. **信号处理**：使用 `apply_filter()` 等函数处理信号
3. **频谱分析**：使用 `calculate_power_spectral_density()` 进行频谱分析
4. **结果可视化**：使用 matplotlib 绘制结果

## 5. 依赖关系

```
utils/
├── __init__.py              # 模块初始化
├── data_handling.py        # 数据处理工具
├── math_utils.py           # 数学工具函数
└── signal_processing.py    # 信号处理工具
    └── 依赖: numpy, scipy, pandas, matplotlib
```

## 6. 注意事项

1. **数据格式**：确保输入数据格式正确，特别是在使用 `load_data()` 和 `save_data()` 函数时

2. **数值稳定性**：在进行数值计算时，注意数值稳定性问题，特别是对于大数据集或高次运算

3. **性能考虑**：对于大规模数据处理，建议使用高效的算法和数据结构，必要时可以使用并行计算

4. **参数选择**：在使用滤波、拟合等函数时，注意选择合适的参数，以获得最佳结果

5. **版本兼容性**：该模块与 Python 3.8+ 兼容，依赖库版本请参考项目根目录下的 `requirements.txt`

## 7. 扩展建议

- 添加更多数据格式支持
- 实现更高效的算法
- 添加并行计算支持
- 实现更多高级信号处理功能
- 添加机器学习数据预处理工具

## 8. 使用示例

### 8.1 数据处理示例

```python
#!/usr/bin/env python3
"""
数据处理示例
"""

from src.utils.data_handling import load_data, save_data, normalize_data
from src.utils.signal_processing import apply_filter, calculate_power_spectral_density
import matplotlib.pyplot as plt
import numpy as np

# 生成示例数据
def generate_test_data():
    """生成测试数据"""
    sampling_rate = 1e6
    duration = 0.1
    t = np.linspace(0, duration, int(sampling_rate * duration))
    
    # 生成信号
    signal = 0.5 * np.sin(2 * np.pi * 100e3 * t)  # 100kHz正弦波
    noise = 0.1 * np.random.randn(len(t))         # 白噪声
    
    return t, signal + noise, sampling_rate

# 主函数
def main():
    print("=== 数据处理示例 ===")
    
    # 生成测试数据
    print("1. 生成测试数据...")
    t, data, sampling_rate = generate_test_data()
    
    # 保存数据
    print("2. 保存数据到文件...")
    save_data(data, "test_data.npy")
    
    # 加载数据
    print("3. 从文件加载数据...")
    loaded_data = load_data("test_data.npy")
    
    # 归一化数据
    print("4. 归一化数据...")
    normalized_data = normalize_data(loaded_data)
    
    # 应用低通滤波器
    print("5. 应用低通滤波器...")
    filtered_data = apply_filter(
        data=normalized_data,
        cutoff=150e3,          # 150kHz截止频率
        sampling_rate=sampling_rate,
        filter_type='lowpass',
        order=4
    )
    
    # 计算功率谱密度
    print("6. 计算功率谱密度...")
    freq, psd = calculate_power_spectral_density(
        data=filtered_data,
        sampling_rate=sampling_rate,
        window='hann'
    )
    
    # 可视化结果
    print("7. 可视化结果...")
    plt.figure(figsize=(12, 8))
    
    # 时域信号
    plt.subplot(2, 1, 1)
    plt.plot(t[:1000], normalized_data[:1000], 'b-', label='原始数据')
    plt.plot(t[:1000], filtered_data[:1000], 'r-', label='滤波后数据')
    plt.xlabel('时间 (s)')
    plt.ylabel('振幅')
    plt.title('时域信号')
    plt.legend()
    plt.grid(True)
    
    # 频域信号
    plt.subplot(2, 1, 2)
    plt.semilogx(freq, 10 * np.log10(psd))
    plt.xlabel('频率 (Hz)')
    plt.ylabel('功率谱密度 (dB/Hz)')
    plt.title('功率谱密度')
    plt.grid(True, which='both')
    
    plt.tight_layout()
    plt.show()
    
    print("\n数据处理示例完成!")

if __name__ == "__main__":
    main()
```

### 8.2 信号处理示例

```python
#!/usr/bin/env python3
"""
信号处理示例
"""

from src.utils.signal_processing import (
    generate_sine_wave, apply_filter, calculate_power_spectral_density,
    detect_edges
)
from src.utils.math_utils import calculate_snr
import numpy as np
import matplotlib.pyplot as plt

# 主函数
def main():
    print("=== 信号处理示例 ===")
    
    # 参数设置
    sampling_rate = 1e6  # 1MHz采样率
    duration = 0.1       # 100ms信号
    
    # 1. 生成正弦波信号
    print("1. 生成正弦波信号...")
    t, signal = generate_sine_wave(
        frequency=100e3,   # 100kHz
        amplitude=1.0,
        duration=duration,
        sampling_rate=sampling_rate
    )
    
    # 2. 添加噪声
    print("2. 添加噪声...")
    noise = 0.2 * np.random.randn(len(signal))  # 噪声
    noisy_signal = signal + noise
    
    # 计算信噪比
    snr = calculate_snr(signal, noise)
    print(f"   信噪比: {snr:.2f} dB")
    
    # 3. 应用带通滤波器
    print("3. 应用带通滤波器...")
    filtered_signal = apply_filter(
        data=noisy_signal,
        cutoff=[80e3, 120e3],  # 80-120kHz带通
        sampling_rate=sampling_rate,
        filter_type='bandpass',
        order=4
    )
    
    # 4. 检测边缘
    print("4. 检测信号边缘...")
    edges = detect_edges(
        signal=np.abs(filtered_signal),
        threshold=0.5,
        direction='rising'
    )
    print(f"   检测到 {len(edges)} 个上升边缘")
    
    # 5. 计算功率谱密度
    print("5. 计算功率谱密度...")
    freq, psd_original = calculate_power_spectral_density(
        data=noisy_signal,
        sampling_rate=sampling_rate
    )
    
    freq, psd_filtered = calculate_power_spectral_density(
        data=filtered_signal,
        sampling_rate=sampling_rate
    )
    
    # 6. 可视化结果
    print("6. 可视化结果...")
    plt.figure(figsize=(12, 12))
    
    # 原始信号和噪声
    plt.subplot(3, 1, 1)
    plt.plot(t[:1000], signal[:1000], 'b-', label='纯信号')
    plt.plot(t[:1000], noisy_signal[:1000], 'r-', alpha=0.7, label='带噪声信号')
    plt.xlabel('时间 (s)')
    plt.ylabel('振幅')
    plt.title(f'原始信号和噪声 (SNR: {snr:.2f} dB)')
    plt.legend()
    plt.grid(True)
    
    # 滤波后信号
    plt.subplot(3, 1, 2)
    plt.plot(t[:1000], filtered_signal[:1000], 'g-', label='滤波后信号')
    # 标记检测到的边缘
    for edge in edges[:10]:  # 只显示前10个边缘
        if edge < 1000:
            plt.axvline(x=t[edge], color='k', linestyle='--', alpha=0.5)
    plt.xlabel('时间 (s)')
    plt.ylabel('振幅')
    plt.title('滤波后信号和检测到的边缘')
    plt.legend()
    plt.grid(True)
    
    # 功率谱密度比较
    plt.subplot(3, 1, 3)
    plt.semilogx(freq, 10 * np.log10(psd_original), 'r-', label='原始信号')
    plt.semilogx(freq, 10 * np.log10(psd_filtered), 'g-', label='滤波后信号')
    plt.xlabel('频率 (Hz)')
    plt.ylabel('功率谱密度 (dB/Hz)')
    plt.title('功率谱密度比较')
    plt.legend()
    plt.grid(True, which='both')
    
    plt.tight_layout()
    plt.show()
    
    print("\n信号处理示例完成!")

if __name__ == "__main__":
    main()
```

---

通过 `utils` 模块，可以高效地进行数据处理、数学计算和信号处理，为激光陀螺设计与仿真项目提供了坚实的工具支持。该模块的设计考虑了易用性和性能，便于其他模块调用和扩展。