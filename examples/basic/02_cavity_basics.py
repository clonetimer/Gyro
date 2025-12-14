#!/usr/bin/env python3
"""
激光陀螺谐振腔基础知识
本脚本介绍激光陀螺谐振腔的基本参数、计算方法和性能分析。
"""

import numpy as np
import sys
import os

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.append(project_root)

# 导入激光陀螺仿真框架核心模块
try:
    from src.system_level import LaserGyroSystemSimulator
    from src.system_level.system_simulator import SimulationParameters
    print("✅ 成功导入激光陀螺仿真框架模块")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)

def cavity_basics_demo():
    """
    谐振腔基础知识演示
    """
    print("\n=== 激光陀螺谐振腔基础知识演示 ===")
    
    # 1. 谐振腔参数配置
    print("\n1. 谐振腔参数配置")
    
    # 定义谐振腔参数
    cavity_params = {
        'length': 0.15,          # 腔长, m
        'perimeter': 0.6,        # 周长, m
        'area': 0.028,           # 面积, m²
        'wavelength': 632.8e-9,  # 波长, m
        'finesse': 1000          # 精细度
    }
    
    for param_name, value in cavity_params.items():
        print(f"   {param_name}: {value}")
    
    # 2. 萨格纳克效应计算
    print("\n2. 萨格纳克效应计算")
    
    # 计算标度因数 (K = 4A/(λP)) - 与SagnacEffect类一致
    A = cavity_params['area']
    λ = cavity_params['wavelength']
    P = cavity_params['perimeter']
    
    scale_factor = (4 * A) / (λ * P)
    print(f"   标度因数: {scale_factor:.2f} Hz/(rad/s)")
    
    # 3. 旋转速率与频移关系
    print("\n3. 旋转速率与频移关系")
    
    # 生成模拟数据
    duration = 2.0           # 仿真时长, s
    sample_rate = 5000       # 采样率, Hz
    
    time = np.linspace(0, duration, int(duration * sample_rate))
    rotation_rates = [0, 1, 5, 10, 20]  # rad/s
    
    print("   旋转速率 (rad/s) | 萨格纳克频移 (Hz)")
    print("   " + "-" * 40)
    
    for rate in rotation_rates:
        freq_shift = scale_factor * rate
        print(f"   {rate:^20} | {freq_shift:^20.4f}")
    
    # 4. 模拟正弦旋转
    print("\n4. 模拟正弦旋转")
    
    rotation_amplitude = 2.0  # rad/s
    rotation = rotation_amplitude * np.sin(2 * np.pi * 1.0 * time)  # 1Hz正弦旋转
    freq_shift = scale_factor * rotation
    
    # 添加偏置频率
    bias_freq = 1000  # 1kHz偏置
    beat_frequency = bias_freq + freq_shift
    
    print(f"   正弦旋转频率: 1.0 Hz")
    print(f"   旋转幅度: {rotation_amplitude} rad/s")
    print(f"   偏置频率: {bias_freq} Hz")
    print(f"   生成样本数: {len(time)}")
    
    # 5. 结果分析
    print("\n5. 结果分析")
    
    # 计算基本统计量
    mean_rotation = np.mean(rotation)
    std_rotation = np.std(rotation)
    mean_beat = np.mean(beat_frequency)
    std_beat = np.std(beat_frequency)
    
    print(f"   旋转速率均值: {mean_rotation:.4f} rad/s")
    print(f"   旋转速率标准差: {std_rotation:.4f} rad/s")
    print(f"   拍频均值: {mean_beat:.4f} Hz")
    print(f"   拍频标准差: {std_beat:.4f} Hz")
    print(f"   最大频移: {np.max(np.abs(freq_shift)):.4f} Hz")
    
    print("\n=== 演示完成 ===")

def main():
    """
    主函数
    """
    cavity_basics_demo()

if __name__ == "__main__":
    main()
