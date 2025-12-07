#!/usr/bin/env python
# coding: utf-8

# # 激光陀螺仿真基础演示
# 
# 本演示展示了激光陀螺仿真框架的基本功能，包括萨格纳克效应计算、跨阻放大器建模和噪声分析等。

# In[2]:


# 导入必要的库
import numpy as np
import matplotlib.pyplot as plt
import sys
import os


# 添加项目根目录到Python路径
# 获取脚本所在目录
script_dir = os.path.dirname(os.path.abspath(__file__))
# 项目根目录是脚本目录的上一级
project_root = os.path.abspath(os.path.join(script_dir, '..'))
sys.path.append(project_root)
print(f"Script directory: {script_dir}\n")
print(f"Added project root to path: {project_root}\n")
print(f"Current working directory: {os.getcwd()}\n")
# print(f"Python path: {sys.path}\n")

# 导入激光陀螺仿真框架模块
from src.system_level.sagnac import SagnacEffect, CavityParameters
from src.circuit_level.transimpedance import TransimpedanceAmplifier, TransimpedanceAmpParameters
from src.circuit_level.opamp_models import BehavioralOpAmp, OpAmpParameters
from src.utils.signal_processing import SignalGenerator, FFTAnalyzer
from src.utils.data_handling import DataSeries, DataVisualizer


# ## 1. 萨格纳克效应演示
# 
# 萨格纳克效应是激光陀螺的核心物理效应，当环形光路旋转时，两束相向传播的光会产生相位差。

# In[ ]:


# 创建谐振腔参数
ring_radius = 0.1  # 环形半径, m
wavelength = 1550e-9  # 波长, m

# 计算环形谐振腔的参数
perimeter = 2 * np.pi * ring_radius  # 周长, m
area = np.pi * ring_radius**2  # 面积, m²
length = perimeter  # 腔长等于周长, m

# 创建CavityParameters对象
cavity_params = CavityParameters(
    length=length,
    perimeter=perimeter,
    area=area,
    wavelength=wavelength
)

# 创建萨格纳克效应计算器
sagnac = SagnacEffect(cavity_params=cavity_params)

# 计算不同旋转速率下的相位差
rotation_rates = np.linspace(0, 100, 1000)  # rad/s
phase_diffs = sagnac.phase_shift(rotation_rates)

# 创建数据序列
sagnac_data = DataSeries(
    name='Sagnac Phase Difference',
    x=rotation_rates,
    y=phase_diffs,
    x_label='Rotation Rate (rad/s)',
    y_label='Phase Difference (rad)',
    description='萨格纳克效应相位差随旋转速率的变化',
    units={'x': 'rad/s', 'y': 'rad'}
)

# 绘制结果
fig, ax = DataVisualizer.plot_data_series(
    sagnac_data,
    title='萨格纳克效应相位差',
    figsize=(10, 6),
    grid=True,
    show=True
)


# ## 2. 跨阻放大器建模
# 
# 跨阻放大器用于将激光陀螺的光电流转换为电压信号。下面演示跨阻放大器的频率响应和噪声分析。

# In[ ]:


# 创建运放参数
opamp_params = OpAmpParameters(
    GBW=10e6,              # 增益带宽积
    Vos=100e-6,            # 输入失调电压
    Ib=1e-9,               # 输入偏置电流
    en=10e-9,              # 输入电压噪声密度
    in_current_noise=0.1e-12,  # 输入电流噪声密度
    SR=1e6,                # 压摆率
    Vcc=15                 # 电源电压
)

# 创建跨阻放大器参数
tia_params = TransimpedanceAmpParameters(
    Rf=1e6,               # 反馈电阻
    Cf=10e-12,            # 反馈电容
    Rin=1e9,              # 输入电阻
    Cin=10e-12,           # 输入电容
    opamp_params=opamp_params,  # 运放参数
    temperature=25.0      # 温度
)

# 创建跨阻放大器
tia = TransimpedanceAmplifier(params=tia_params)

# 计算频率响应
frequencies = np.logspace(1, 8, 1000)  # 10Hz to 100MHz
z_t = tia.transfer_function(frequencies)

# 转换为分贝
z_t_db = 20 * np.log10(np.abs(z_t))

# 创建数据序列
tia_data = DataSeries(
    name='Transimpedance Amplifier Frequency Response',
    x=frequencies,
    y=z_t_db,
    x_label='Frequency (Hz)',
    y_label='Transimpedance (dBΩ)',
    description='跨阻放大器频率响应',
    units={'x': 'Hz', 'y': 'dBΩ'}
)

# 绘制结果
fig, ax = DataVisualizer.plot_data_series(
    tia_data,
    title='跨阻放大器频率响应',
    figsize=(10, 6),
    grid=True,
    show=True
)


# ## 3. 噪声分析演示
# 
# 噪声分析是激光陀螺设计中的关键环节，下面演示跨阻放大器的噪声分析功能。

# In[ ]:


# 计算跨阻放大器噪声
noise_result = tia.noise_spectrum(frequencies)
noise_spectrum = noise_result['voltage_psd']

# 转换为分贝
noise_spectrum_db = 20 * np.log10(noise_spectrum)

# 创建数据序列
noise_data = DataSeries(
    name='TIA Noise Spectrum',
    x=frequencies,
    y=noise_spectrum_db,
    x_label='Frequency (Hz)',
    y_label='Noise Voltage (dBV/√Hz)',
    description='跨阻放大器噪声频谱',
    units={'x': 'Hz', 'y': 'dBV/√Hz'}
)

# 绘制结果
fig, ax = DataVisualizer.plot_data_series(
    noise_data,
    title='跨阻放大器噪声频谱',
    figsize=(10, 6),
    grid=True,
    show=True
)


# ## 4. 信号生成与处理
# 
# 演示信号生成和处理功能，包括正弦波生成、FFT分析和滤波。

# In[ ]:


from src.utils.signal_processing import SignalGenerator, FFTAnalyzer, TimeDomainSignal

# 生成测试信号
sample_rate = 100e3  # 100kHz
duration = 1.0  # 1秒

# 创建信号生成器
signal_gen = SignalGenerator()

# 生成正弦波信号
sine_signal = signal_gen.sine_wave(
    frequency=1e3,  # 1kHz
    amplitude=1.0,
    sample_rate=sample_rate,
    duration=duration
)

# 生成噪声
noise_signal = signal_gen.noise(
    amplitude=0.2,
    sample_rate=sample_rate,
    duration=duration,
    noise_type='white'
)

# 混合信号
mixed_amplitude = sine_signal.amplitude + noise_signal.amplitude

# 创建混合信号
mixed_signal = TimeDomainSignal(
    time=sine_signal.time,
    amplitude=mixed_amplitude,
    sample_rate=sample_rate,
    description='1kHz正弦波 + 白噪声'
)

# 创建数据序列
mixed_data = DataSeries(
    name='Mixed Signal',
    x=mixed_signal.time,
    y=mixed_signal.amplitude,
    x_label='Time (s)',
    y_label='Amplitude (V)',
    description='1kHz正弦波与白噪声的混合信号',
    units={'x': 's', 'y': 'V'}
)

# 绘制时域信号
fig, ax = DataVisualizer.plot_data_series(
    mixed_data,
    title='混合信号时域波形',
    figsize=(12, 6),
    grid=True,
    show=True
)


# In[ ]:


# 计算FFT
fft_analyzer = FFTAnalyzer()
fft_result = fft_analyzer.compute_fft(mixed_signal, n_fft=1024)

# 创建数据序列
fft_data = DataSeries(
    name='FFT Spectrum',
    x=fft_result.frequencies,
    y=20 * np.log10(fft_result.magnitude),
    x_label='Frequency (Hz)',
    y_label='Magnitude (dBV)',
    description='混合信号的FFT频谱',
    units={'x': 'Hz', 'y': 'dBV'}
)

# 绘制FFT结果
fig, ax = DataVisualizer.plot_data_series(
    fft_data,
    title='混合信号FFT频谱',
    figsize=(10, 6),
    grid=True,
    show=True
)


# ## 5. 总结
# 
# 本演示展示了激光陀螺仿真框架的核心功能：
# 
# 1. **萨格纳克效应计算**：相位差随旋转速率的线性关系
# 2. **跨阻放大器建模**：频率响应和噪声分析
# 3. **信号处理**：信号生成、噪声混合和FFT分析
# 
# 这些功能为激光陀螺的精细化仿真提供了基础支持。

# In[ ]:


print('激光陀螺仿真基础演示完成！')

