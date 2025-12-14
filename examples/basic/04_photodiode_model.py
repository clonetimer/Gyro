#!/usr/bin/env python3
"""
光电二极管模型演示
本脚本详细介绍光电二极管模型，包括光功率到电流的转换，以及暗电流、电容等参数的影响。
"""

import numpy as np
import matplotlib.pyplot as plt
import sys
import os

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.append(project_root)

# 导入激光陀螺仿真框架模块
try:
    from src.circuit_level import PhotodiodeModel
    print("✅ 成功导入光电二极管模型")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)


def photodiode_model_demo():
    """
    光电二极管模型演示函数
    """
    print("\n=== 光电二极管模型演示 ===")
    print("光电二极管是激光陀螺中的关键组件，用于将光信号转换为电信号。")
    
    # 1. 光电二极管基本参数
    print("\n1. 光电二极管基本参数")
    
    # 创建默认光电二极管模型
    default_pd = PhotodiodeModel()
    
    print(f"   默认响应度: {default_pd.responsivity} A/W")
    print(f"   默认暗电流: {default_pd.dark_current} A")
    print(f"   默认电容: {default_pd.capacitance} F")
    print(f"   默认带宽: {default_pd.bandwidth} Hz")
    print(f"   默认负载电阻: {default_pd.load_resistance} Ω")
    
    # 2. 光功率到电流的转换
    print("\n2. 光功率到电流的转换")
    
    # 不同光功率值
    optical_powers = np.linspace(0, 200e-6, 1000)  # 0 到 200 μW
    
    # 使用不同响应度的光电二极管
    pd_low_resp = PhotodiodeModel(responsivity=0.3)  # 低响应度
    pd_default_resp = PhotodiodeModel()              # 默认响应度
    pd_high_resp = PhotodiodeModel(responsivity=0.8)  # 高响应度
    
    # 计算电流
    currents_low = pd_low_resp.current_from_power(optical_powers)
    currents_default = pd_default_resp.current_from_power(optical_powers)
    currents_high = pd_high_resp.current_from_power(optical_powers)
    
    # 绘制结果
    plt.figure(figsize=(12, 8))
    
    plt.plot(optical_powers * 1e6, currents_low * 1e6, label="响应度 = 0.3 A/W", linewidth=2)
    plt.plot(optical_powers * 1e6, currents_default * 1e6, label="响应度 = 0.5 A/W (默认)", linewidth=2)
    plt.plot(optical_powers * 1e6, currents_high * 1e6, label="响应度 = 0.8 A/W", linewidth=2)
    
    plt.title("光功率到电流的转换")
    plt.xlabel("光功率 (μW)")
    plt.ylabel("光电流 (μA)")
    plt.grid(True, alpha=0.3)
    plt.legend()
    
    # 保存图像
    output_dir = os.path.join(project_root, 'results')
    os.makedirs(output_dir, exist_ok=True)
    image_path = os.path.join(output_dir, 'photodiode_power_to_current.png')
    plt.savefig(image_path, dpi=300, bbox_inches='tight')
    print(f"   光功率-电流转换图像保存到: {image_path}")
    
    plt.show()
    
    # 3. 暗电流的影响
    print("\n3. 暗电流的影响")
    
    # 不同暗电流值的光电二极管
    pd_no_dark = PhotodiodeModel(dark_current=0)           # 无暗电流
    pd_low_dark = PhotodiodeModel(dark_current=1e-9)        # 低暗电流
    pd_high_dark = PhotodiodeModel(dark_current=100e-9)     # 高暗电流
    
    # 计算电流（包含暗电流）
    currents_no_dark = pd_no_dark.current_from_power(optical_powers)
    currents_low_dark = pd_low_dark.current_from_power(optical_powers)
    currents_high_dark = pd_high_dark.current_from_power(optical_powers)
    
    # 绘制结果
    plt.figure(figsize=(12, 8))
    
    plt.plot(optical_powers * 1e6, currents_no_dark * 1e6, label="暗电流 = 0 A", linewidth=2)
    plt.plot(optical_powers * 1e6, currents_low_dark * 1e6, label="暗电流 = 1 nA", linewidth=2)
    plt.plot(optical_powers * 1e6, currents_high_dark * 1e6, label="暗电流 = 100 nA", linewidth=2)
    
    plt.title("暗电流对光电二极管输出的影响")
    plt.xlabel("光功率 (μW)")
    plt.ylabel("光电流 (μA)")
    plt.grid(True, alpha=0.3)
    plt.legend()
    
    # 保存图像
    dark_image_path = os.path.join(output_dir, 'photodiode_dark_current.png')
    plt.savefig(dark_image_path, dpi=300, bbox_inches='tight')
    print(f"   暗电流影响图像保存到: {dark_image_path}")
    
    plt.show()
    
    # 4. 光电二极管的频率响应
    print("\n4. 光电二极管的频率响应")
    
    # 频率范围
    frequencies = np.logspace(0, 8, 1000)  # 1 Hz 到 100 MHz
    
    # 不同带宽的光电二极管
    pd_low_bw = PhotodiodeModel(bandwidth=1e6)    # 低带宽 (1 MHz)
    pd_default_bw = PhotodiodeModel()             # 默认带宽 (100 MHz)
    pd_high_bw = PhotodiodeModel(bandwidth=500e6)  # 高带宽 (500 MHz)
    
    # 计算频率响应
    response_low = pd_low_bw.frequency_response(frequencies)
    response_default = pd_default_bw.frequency_response(frequencies)
    response_high = pd_high_bw.frequency_response(frequencies)
    
    # 绘制幅频响应
    plt.figure(figsize=(12, 8))
    
    plt.semilogx(frequencies, 20 * np.log10(response_low), label="带宽 = 1 MHz", linewidth=2)
    plt.semilogx(frequencies, 20 * np.log10(response_default), label="带宽 = 100 MHz (默认)", linewidth=2)
    plt.semilogx(frequencies, 20 * np.log10(response_high), label="带宽 = 500 MHz", linewidth=2)
    
    plt.title("光电二极管的频率响应")
    plt.xlabel("频率 (Hz)")
    plt.ylabel("增益 (dB)")
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    
    # 保存图像
    freq_response_path = os.path.join(output_dir, 'photodiode_frequency_response.png')
    plt.savefig(freq_response_path, dpi=300, bbox_inches='tight')
    print(f"   频率响应图像保存到: {freq_response_path}")
    
    plt.show()
    
    # 5. 噪声特性
    print("\n5. 噪声特性")
    
    # 不同频率下的噪声功率谱密度
    noise_frequencies = np.logspace(0, 8, 1000)  # 1 Hz 到 100 MHz
    
    # 不同暗电流的光电二极管
    pd_low_noise = PhotodiodeModel(dark_current=0.1e-9)  # 低噪声
    pd_default_noise = PhotodiodeModel()                 # 默认噪声
    pd_high_noise = PhotodiodeModel(dark_current=10e-9)   # 高噪声
    
    # 计算噪声谱
    noise_low = pd_low_noise.noise_spectrum(noise_frequencies)
    noise_default = pd_default_noise.noise_spectrum(noise_frequencies)
    noise_high = pd_high_noise.noise_spectrum(noise_frequencies)
    
    # 绘制噪声谱
    plt.figure(figsize=(12, 8))
    
    plt.loglog(noise_frequencies, noise_low, label="暗电流 = 0.1 nA", linewidth=2)
    plt.loglog(noise_frequencies, noise_default, label="暗电流 = 1 nA (默认)", linewidth=2)
    plt.loglog(noise_frequencies, noise_high, label="暗电流 = 10 nA", linewidth=2)
    
    plt.title("光电二极管的噪声功率谱密度")
    plt.xlabel("频率 (Hz)")
    plt.ylabel("噪声功率谱密度 (A²/Hz)")
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    
    # 保存图像
    noise_path = os.path.join(output_dir, 'photodiode_noise_spectrum.png')
    plt.savefig(noise_path, dpi=300, bbox_inches='tight')
    print(f"   噪声谱图像保存到: {noise_path}")
    
    plt.show()
    
    # 6. 动态光信号响应
    print("\n6. 动态光信号响应")
    
    # 时间向量
    duration = 1e-3  # 1 ms
    sample_rate = 100e6  # 100 MHz
    time = np.linspace(0, duration, int(duration * sample_rate))
    
    # 创建动态光信号（调制光）
    carrier_freq = 10e6  # 10 MHz 载波频率
    modulation_freq = 1e6  # 1 MHz 调制频率
    modulation_depth = 0.5  # 50% 调制深度
    
    optical_power_dynamic = 100e-6 * (1 + modulation_depth * np.sin(2 * np.pi * modulation_freq * time)) * np.sin(2 * np.pi * carrier_freq * time)
    
    # 使用不同带宽的光电二极管
    pd_slow = PhotodiodeModel(bandwidth=5e6)    # 5 MHz 带宽
    pd_fast = PhotodiodeModel(bandwidth=50e6)   # 50 MHz 带宽
    
    # 计算电流响应
    current_slow = pd_slow.current_from_power(optical_power_dynamic)
    current_fast = pd_fast.current_from_power(optical_power_dynamic)
    
    # 绘制结果
    plt.figure(figsize=(12, 10))
    
    # 光功率信号
    plt.subplot(3, 1, 1)
    plt.plot(time * 1e6, optical_power_dynamic * 1e6)
    plt.title("动态光功率信号")
    plt.ylabel("光功率 (μW)")
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 0.1)  # 只显示前0.1 ms
    
    # 低带宽响应
    plt.subplot(3, 1, 2)
    plt.plot(time * 1e6, current_slow * 1e6)
    plt.title("5 MHz 带宽光电二极管响应")
    plt.ylabel("光电流 (μA)")
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 0.1)  # 只显示前0.1 ms
    
    # 高带宽响应
    plt.subplot(3, 1, 3)
    plt.plot(time * 1e6, current_fast * 1e6)
    plt.title("50 MHz 带宽光电二极管响应")
    plt.xlabel("时间 (μs)")
    plt.ylabel("光电流 (μA)")
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 0.1)  # 只显示前0.1 ms
    
    plt.tight_layout()
    
    # 保存图像
    dynamic_path = os.path.join(output_dir, 'photodiode_dynamic_response.png')
    plt.savefig(dynamic_path, dpi=300, bbox_inches='tight')
    print(f"   动态响应图像保存到: {dynamic_path}")
    
    plt.show()
    
    print("\n=== 光电二极管模型演示完成 ===")
    print("\n💡 关键结论:")
    print("   1. 光电流与光功率成正比，比例系数为响应度")
    print("   2. 暗电流是光电二极管的固有噪声源，会影响微弱光信号的检测")
    print("   3. 光电二极管的带宽限制了其对高频光信号的响应能力")
    print("   4. 噪声功率谱密度随频率变化，通常在低频段有1/f噪声")
    print("   5. 对于动态光信号，需要选择合适带宽的光电二极管")


if __name__ == "__main__":
    photodiode_model_demo()
    
    print("\n🎉 演示完成！你可以通过修改以下参数来观察不同结果：")
    print("   - responsivity: 光电二极管响应度")
    print("   - dark_current: 暗电流值")
    print("   - bandwidth: 带宽限制")
    print("   - optical_powers: 光功率范围")
    print("   - carrier_freq 和 modulation_freq: 动态光信号参数")
    
    print("\n下一步建议：")
    print("   - 学习 05_transimpedance_amplifier.py 了解跨阻放大器")
    print("   - 学习 06_control_loops_basics.py 了解控制环路基础")
    print("   - 学习 07_system_simulation_basic.py 了解完整系统仿真")
