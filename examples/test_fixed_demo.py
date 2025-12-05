#!/usr/bin/env python3
# coding: utf-8

"""
激光陀螺仿真基础演示（修复版）
本演示展示了激光陀螺仿真框架的基本功能，包括萨格纳克效应计算、跨阻放大器建模和噪声分析等。
"""

# 导入必要的库
import numpy as np
import matplotlib.pyplot as plt
import sys
import os

# 添加项目根目录到Python路径
# 脚本位于examples目录，所以项目根目录是上一级目录
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.append(project_root)
print(f"添加项目根目录到Python路径: {project_root}")

# 导入激光陀螺仿真框架模块
from src.system_level import CavityParameters, SagnacEffect
from src.circuit_level import PhotodiodeModel, TransimpedanceAmplifier, TransimpedanceAmpParameters
from src.circuit_level import LowNoiseOpAmp, OpAmpParameters, OpAmpType

print("开始激光陀螺仿真基础演示...")

# =========================================
# 1. 萨格纳克效应演示
# =========================================
print("\n1. 萨格纳克效应演示")

# 创建腔参数
cavity_params = CavityParameters(
    length=1.0,  # 腔长, m
    perimeter=3.14,  # 周长, m
    area=0.785,  # 面积, m²
    wavelength=632.8e-9,  # 波长, m
    refractive_index=1.0  # 折射率
)

# 创建萨格纳克效应计算器
sagnac = SagnacEffect(cavity_params)

# 计算不同旋转速率下的相位差
rotation_rates = np.linspace(0, 100, 1000)  # rad/s

# 模拟相位差计算（根据萨格纳克公式）
c = 3e8  # 光速, m/s
phase_diffs = (8 * np.pi * cavity_params.area * rotation_rates) / (cavity_params.wavelength * c)

print(f"  旋转速率范围: {rotation_rates.min()} 到 {rotation_rates.max()} rad/s")
print(f"  相位差范围: {phase_diffs.min():.4f} 到 {phase_diffs.max():.4f} rad")

# =========================================
# 2. 跨阻放大器建模
# =========================================
print("\n2. 跨阻放大器建模")

# 创建运放参数
opamp_params = OpAmpParameters(
    GBW=10e6,  # 增益带宽积, Hz
    Vos=100e-6,  # 输入失调电压, V
    Ib=1e-9,  # 输入偏置电流, A
    SR=1e6,  # 压摆率, V/s
    name="Low Noise OpAmp",
    type=OpAmpType.LOW_NOISE
)

# 创建低噪声运放模型
opamp = LowNoiseOpAmp(opamp_params)

# 创建跨阻放大器参数
tia_params = TransimpedanceAmpParameters(
    Rf=1e6,  # 反馈电阻, Ω
    Cf=10e-12,  # 反馈电容, F
    Rin=1e9,  # 输入电阻, Ω
    Cin=10e-12,  # 输入电容, F
    Vcc=15.0  # 电源电压, V
)

# 创建跨阻放大器
tia = TransimpedanceAmplifier(tia_params)

# 绘制简单的频率响应
frequencies = np.logspace(1, 8, 1000)  # 10Hz to 100MHz

# 简化的频率响应模型
Rf = tia_params.Rf
Cf = tia_params.Cf

# 跨阻增益：Z(f) = Rf / (1 + j2πfRfCf)
z_t = Rf / (1 + 1j * 2 * np.pi * frequencies * Rf * Cf)

# 转换为分贝
z_t_db = 20 * np.log10(np.abs(z_t))

print(f"  频率范围: {frequencies.min()} 到 {frequencies.max()} Hz")
print(f"  跨阻增益范围: {z_t_db.min():.2f} 到 {z_t_db.max():.2f} dBΩ")

# =========================================
# 3. 光电二极管建模
# =========================================
print("\n3. 光电二极管建模")

# 创建光电二极管模型
photodiode = PhotodiodeModel(
    responsivity=0.5,  # 响应度, A/W
    dark_current=1e-9,  # 暗电流, A
    capacitance=10e-12,  # 电容, F
    bandwidth=100e6  # 带宽, Hz
)

# 计算不同光功率下的光电流
optical_powers = np.linspace(0, 100e-6, 1000)  # 0到100μW
currents = photodiode.current_from_power(optical_powers)

print(f"  光功率范围: {optical_powers.min()*1e6:.2f} 到 {optical_powers.max()*1e6:.2f} μW")
print(f"  光电流范围: {currents.min()*1e6:.4f} 到 {currents.max()*1e6:.4f} μA")
print(f"  暗电流: {photodiode.dark_current*1e9:.2f} nA")

print("\n激光陀螺仿真基础演示完成！")
