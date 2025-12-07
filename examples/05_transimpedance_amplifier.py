#!/usr/bin/env python3
"""
跨阻放大器模型演示
本脚本详细介绍跨阻放大器的建模与仿真，包括不同运放参数的影响、带宽和噪声分析。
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
    from src.circuit_level import (
        TransimpedanceAmplifier, TransimpedanceAmpParameters,
        LowNoiseOpAmp, OpAmpParameters, OpAmpType
    )
    print("✅ 成功导入跨阻放大器和运放模型")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)


def transimpedance_amplifier_demo():
    """
    跨阻放大器模型演示函数
    """
    print("\n=== 跨阻放大器模型演示 ===")
    print("跨阻放大器是激光陀螺接收电路的关键组件，用于将光电流转换为电压信号。")
    
    # 1. 跨阻放大器基本参数
    print("\n1. 跨阻放大器基本参数")
    
    # 创建默认运放参数
    default_opamp_params = OpAmpParameters()
    
    # 创建默认跨阻放大器参数
    default_tia_params = TransimpedanceAmpParameters(
        Rf=1e6,       # 反馈电阻, 1 MΩ
        Cf=10e-12,     # 反馈电容, 10 pF
        Cin=10e-12,    # 输入电容, 10 pF
        opamp_params=default_opamp_params
    )
    
    # 创建跨阻放大器
    default_tia = TransimpedanceAmplifier(default_tia_params)
    
    print(f"   默认反馈电阻: {default_tia_params.Rf} Ω")
    print(f"   默认反馈电容: {default_tia_params.Cf} F")
    print(f"   默认输入电容: {default_tia_params.Cin} F")
    print(f"   默认运放开环增益: {default_tia_params.opamp_params.Aol}")
    print(f"   默认运放增益带宽积: {default_tia_params.opamp_params.GBW} Hz")
    
    # 2. 不同反馈电阻的影响
    print("\n2. 不同反馈电阻的影响")
    
    # 反馈电阻列表
    feedback_resistors = [100e3, 500e3, 1e6, 5e6, 10e6]  # 100 kΩ 到 10 MΩ
    
    # 频率范围
    frequencies = np.logspace(0, 8, 1000)  # 1 Hz 到 100 MHz
    
    # 存储不同反馈电阻的频率响应
    responses = {}
    
    for Rf in feedback_resistors:
        # 创建跨阻放大器参数
        tia_params = TransimpedanceAmpParameters(
            Rf=Rf,
            Cf=10e-12,
            Cin=10e-12,
            opamp_params=default_opamp_params
        )
        
        # 创建跨阻放大器
        tia = TransimpedanceAmplifier(tia_params)
        
        # 计算频率响应
        responses[Rf] = tia.transfer_function(frequencies)
    
    # 绘制结果
    plt.figure(figsize=(12, 8))
    
    for Rf, response in responses.items():
        plt.loglog(frequencies, np.abs(response), label=f"Rf = {Rf/1e6:.1f} MΩ", linewidth=2)
    
    plt.title("不同反馈电阻的跨阻放大器频率响应")
    plt.xlabel("频率 (Hz)")
    plt.ylabel("跨阻增益 (Ω)")
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    
    # 保存图像
    output_dir = os.path.join(project_root, 'results')
    os.makedirs(output_dir, exist_ok=True)
    rf_image_path = os.path.join(output_dir, 'tia_feedback_resistor.png')
    plt.savefig(rf_image_path, dpi=300, bbox_inches='tight')
    print(f"   反馈电阻影响图像保存到: {rf_image_path}")
    
    plt.show()
    
    # 3. 不同运放增益带宽积的影响
    print("\n3. 不同运放增益带宽积的影响")
    
    # 增益带宽积列表
    gbws = [5e6, 20e6, 50e6, 100e6]  # 5 MHz 到 100 MHz
    
    # 存储不同GBW的频率响应
    gbw_responses = {}
    
    for gbw in gbws:
        # 创建运放参数
        opamp_params = OpAmpParameters(GBW=gbw)
        
        # 创建跨阻放大器参数
        tia_params = TransimpedanceAmpParameters(
            Rf=1e6,
            Cf=10e-12,
            Cin=10e-12,
            opamp_params=opamp_params
        )
        
        # 创建跨阻放大器
        tia = TransimpedanceAmplifier(tia_params)
        
        # 计算频率响应
        gbw_responses[gbw] = tia.transfer_function(frequencies)
    
    # 绘制结果
    plt.figure(figsize=(12, 8))
    
    for gbw, response in gbw_responses.items():
        plt.loglog(frequencies, np.abs(response), label=f"GBW = {gbw/1e6:.1f} MHz", linewidth=2)
    
    plt.title("不同运放增益带宽积的跨阻放大器频率响应")
    plt.xlabel("频率 (Hz)")
    plt.ylabel("跨阻增益 (Ω)")
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    
    # 保存图像
    gbw_image_path = os.path.join(output_dir, 'tia_opamp_gbw.png')
    plt.savefig(gbw_image_path, dpi=300, bbox_inches='tight')
    print(f"   运放GBW影响图像保存到: {gbw_image_path}")
    
    plt.show()
    
    # 4. 反馈电容对稳定性的影响
    print("\n4. 反馈电容对稳定性的影响")
    
    # 反馈电容列表
    feedback_capacitors = [1e-12, 5e-12, 10e-12, 20e-12, 50e-12]  # 1 pF 到 50 pF
    
    # 存储不同反馈电容的频率响应
    cf_responses = {}
    
    for Cf in feedback_capacitors:
        # 创建跨阻放大器参数
        tia_params = TransimpedanceAmpParameters(
            Rf=1e6,
            Cf=Cf,
            Cin=10e-12,
            opamp_params=default_opamp_params
        )
        
        # 创建跨阻放大器
        tia = TransimpedanceAmplifier(tia_params)
        
        # 计算频率响应
        cf_responses[Cf] = tia.transfer_function(frequencies)
    
    # 绘制结果
    plt.figure(figsize=(12, 8))
    
    for Cf, response in cf_responses.items():
        plt.loglog(frequencies, 20 * np.log10(np.abs(response)), label=f"Cf = {Cf*1e12:.1f} pF", linewidth=2)
    
    plt.title("不同反馈电容的跨阻放大器频率响应")
    plt.xlabel("频率 (Hz)")
    plt.ylabel("跨阻增益 (dBΩ)")
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    
    # 保存图像
    cf_image_path = os.path.join(output_dir, 'tia_feedback_capacitor.png')
    plt.savefig(cf_image_path, dpi=300, bbox_inches='tight')
    print(f"   反馈电容影响图像保存到: {cf_image_path}")
    
    plt.show()
    
    # 5. 跨阻放大器的噪声分析
    print("\n5. 跨阻放大器的噪声分析")
    
    # 噪声频率范围
    noise_frequencies = np.logspace(0, 8, 1000)  # 1 Hz 到 100 MHz
    
    # 不同输入电流噪声的运放
    low_noise_opamp = OpAmpParameters(en=5e-10)  # 低噪声
    default_noise_opamp = OpAmpParameters()      # 默认噪声
    high_noise_opamp = OpAmpParameters(en=5e-9)  # 高噪声
    
    # 创建跨阻放大器
    tia_low_noise = TransimpedanceAmplifier(TransimpedanceAmpParameters(
        Rf=1e6,
        Cf=10e-12,
        Cin=10e-12,
        opamp_params=low_noise_opamp
    ))
    
    tia_default_noise = TransimpedanceAmplifier(default_tia_params)
    
    tia_high_noise = TransimpedanceAmplifier(TransimpedanceAmpParameters(
        Rf=1e6,
        Cf=10e-12,
        Cin=10e-12,
        opamp_params=high_noise_opamp
    ))
    
    # 计算噪声谱
    noise_low = tia_low_noise.noise_spectrum(noise_frequencies)
    noise_default = tia_default_noise.noise_spectrum(noise_frequencies)
    noise_high = tia_high_noise.noise_spectrum(noise_frequencies)
    
    # 绘制噪声谱
    plt.figure(figsize=(12, 8))
    
    plt.loglog(noise_frequencies, noise_low, label="低噪声运放 (500 pV/√Hz)", linewidth=2)
    plt.loglog(noise_frequencies, noise_default, label="默认运放 (1 nV/√Hz)", linewidth=2)
    plt.loglog(noise_frequencies, noise_high, label="高噪声运放 (5 nV/√Hz)", linewidth=2)
    
    plt.title("跨阻放大器的噪声功率谱密度")
    plt.xlabel("频率 (Hz)")
    plt.ylabel("噪声功率谱密度 (V²/Hz)")
    plt.grid(True, which="both", alpha=0.3)
    plt.legend()
    
    # 保存图像
    noise_image_path = os.path.join(output_dir, 'tia_noise_spectrum.png')
    plt.savefig(noise_image_path, dpi=300, bbox_inches='tight')
    print(f"   噪声谱图像保存到: {noise_image_path}")
    
    plt.show()
    
    # 6. 跨阻放大器的时域响应
    print("\n6. 跨阻放大器的时域响应")
    
    # 时间向量
    duration = 5e-6  # 5 μs
    sample_rate = 1e9  # 1 GHz 采样率
    time = np.linspace(0, duration, int(duration * sample_rate))
    
    # 创建脉冲电流输入
    pulse_current = np.zeros_like(time)
    pulse_start = 1e-6  # 1 μs 开始
    pulse_width = 1e-6  # 1 μs 宽度
    pulse_amplitude = 1e-6  # 1 μA 幅度
    
    pulse_current[(time >= pulse_start) & (time <= pulse_start + pulse_width)] = pulse_amplitude
    
    # 使用不同带宽的跨阻放大器
    fast_tia = TransimpedanceAmplifier(TransimpedanceAmpParameters(
        Rf=1e6,
        Cf=1e-12,  # 小反馈电容，宽带宽
        Cin=10e-12,
        opamp_params=OpAmpParameters(GBW=200e6)  # 高GBW
    ))
    
    slow_tia = TransimpedanceAmplifier(TransimpedanceAmpParameters(
        Rf=1e6,
        Cf=50e-12,  # 大反馈电容，窄带宽
        Cin=10e-12,
        opamp_params=OpAmpParameters(GBW=10e6)  # 低GBW
    ))
    
    # 计算频率响应
    fast_resp = fast_tia.transfer_function(np.fft.fftfreq(len(time), 1/sample_rate))
    slow_resp = slow_tia.transfer_function(np.fft.fftfreq(len(time), 1/sample_rate))
    
    # 使用FFT进行时域响应计算
    pulse_fft = np.fft.fft(pulse_current)
    fast_output_fft = pulse_fft * fast_resp
    slow_output_fft = pulse_fft * slow_resp
    
    # 逆FFT回到时域
    fast_output = np.real(np.fft.ifft(fast_output_fft))
    slow_output = np.real(np.fft.ifft(slow_output_fft))
    
    # 绘制结果
    plt.figure(figsize=(12, 10))
    
    # 输入电流
    plt.subplot(3, 1, 1)
    plt.plot(time * 1e6, pulse_current * 1e6)
    plt.title("输入脉冲电流")
    plt.ylabel("电流 (μA)")
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 5)
    
    # 快速TIA输出
    plt.subplot(3, 1, 2)
    plt.plot(time * 1e6, fast_output)
    plt.title("宽带宽跨阻放大器输出")
    plt.ylabel("电压 (V)")
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 5)
    
    # 慢速TIA输出
    plt.subplot(3, 1, 3)
    plt.plot(time * 1e6, slow_output)
    plt.title("窄带宽跨阻放大器输出")
    plt.xlabel("时间 (μs)")
    plt.ylabel("电压 (V)")
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 5)
    
    plt.tight_layout()
    
    # 保存图像
    time_domain_path = os.path.join(output_dir, 'tia_time_domain_response.png')
    plt.savefig(time_domain_path, dpi=300, bbox_inches='tight')
    print(f"   时域响应图像保存到: {time_domain_path}")
    
    plt.show()
    
    # 7. 跨阻放大器设计考虑
    print("\n7. 跨阻放大器设计考虑")
    print("   - 反馈电阻Rf决定了跨阻增益，但增大Rf会降低带宽")
    print("   - 反馈电容Cf用于补偿稳定性，减小高频振荡")
    print("   - 输入电容Cin会影响带宽和相位裕度")
    print("   - 运放的GBW和Aol对带宽有重要影响")
    print("   - 噪声性能取决于运放噪声和反馈电阻热噪声")
    print("   - 带宽和增益需要权衡设计")
    
    print("\n=== 跨阻放大器模型演示完成 ===")
    print("\n💡 关键结论:")
    print("   1. 反馈电阻越大，跨阻增益越高，但带宽越低")
    print("   2. 反馈电容用于稳定电路，抑制高频振荡")
    print("   3. 运放的GBW直接影响跨阻放大器的带宽")
    print("   4. 噪声性能与运放噪声和反馈电阻热噪声有关")
    print("   5. 时域响应速度取决于跨阻放大器的带宽")


if __name__ == "__main__":
    transimpedance_amplifier_demo()
    
    print("\n🎉 演示完成！你可以通过修改以下参数来观察不同结果：")
    print("   - Rf: 反馈电阻值")
    print("   - Cf: 反馈电容值")
    print("   - Cin: 输入电容值")
    print("   - opamp_params.GBW: 运放增益带宽积")
    print("   - opamp_params.en: 运放噪声电压")
    print("   - frequencies: 频率范围")
    print("   - pulse_amplitude 和 pulse_width: 脉冲参数")
    
    print("\n下一步建议：")
    print("   - 学习 06_control_loops_basics.py 了解控制环路基础")
    print("   - 学习 07_system_simulation_basic.py 了解完整系统仿真")
    print("   - 学习 08_noise_analysis.py 了解噪声分析")
