#!/usr/bin/env python3
"""
激光陀螺数据生成示例
本脚本展示如何使用激光陀螺仿真模型生成正常运行的数据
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
from src.system_level import CavityParameters, SagnacEffect
from src.circuit_level import PhotodiodeModel, TransimpedanceAmplifier, TransimpedanceAmpParameters
from src.circuit_level import LowNoiseOpAmp, OpAmpParameters

def generate_gyro_data():
    """
    生成激光陀螺正常运行的数据
    """
    print("=== 激光陀螺数据生成示例 ===")
    
    # =========================================
    # 1. 配置系统参数
    # =========================================
    print("\n1. 配置系统参数")
    
    # 时间参数
    duration = 10.0  # 仿真时长 (s)
    sample_rate = 100e3  # 采样率 (Hz)
    
    # 旋转速率参数（模拟正常运行时的旋转）
    # 创建包含多种旋转模式的信号：恒定旋转 + 正弦波动
    time = np.arange(0, duration, 1/sample_rate)
    constant_rate = 10.0  # 恒定旋转速率 (rad/s)
    sinusoidal_rate = 5.0 * np.sin(2 * np.pi * 0.5 * time)  # 正弦波动 (rad/s)
    rotation_rate = constant_rate + sinusoidal_rate
    
    print(f"  仿真时长: {duration} s")
    print(f"  采样率: {sample_rate/1e3} kHz")
    print(f"  总采样点数: {len(time)}")
    print(f"  旋转速率范围: {rotation_rate.min():.2f} 到 {rotation_rate.max():.2f} rad/s")
    
    # =========================================
    # 2. 萨格纳克效应模拟
    # =========================================
    print("\n2. 萨格纳克效应模拟")
    
    # 创建腔参数
    cavity_params = CavityParameters(
        length=0.5,  # 腔长, m
        perimeter=1.57,  # 周长, m
        area=0.196,  # 面积, m²
        wavelength=632.8e-9,  # 波长, m
        finesse=1000  # 精细度
    )
    
    # 创建萨格纳克效应计算器
    sagnac = SagnacEffect(cavity_params)
    
    # 计算萨格纳克频移
    freq_shift = sagnac.frequency_shift(rotation_rate)
    
    # 计算拍频信号（添加偏置频率）
    bias_frequency = 100e3  # 偏置频率 (Hz)
    beat_frequency = sagnac.beat_frequency(rotation_rate, bias_frequency)
    
    # 计算相位差
    phase = sagnac.phase_shift(rotation_rate, 1/sample_rate)
    integrated_phase = np.cumsum(phase)
    
    print(f"  腔长: {cavity_params.length} m")
    print(f"  精细度: {cavity_params.finesse}")
    print(f"  标度因数: {sagnac.scale_factor():.2f} Hz/(rad/s)")
    print(f"  频移范围: {freq_shift.min():.2f} 到 {freq_shift.max():.2f} Hz")
    print(f"  拍频范围: {beat_frequency.min():.2f} 到 {beat_frequency.max():.2f} Hz")
    
    # =========================================
    # 3. 光电二极管响应
    # =========================================
    print("\n3. 光电二极管响应")
    
    # 创建光电二极管模型
    photodiode = PhotodiodeModel(
        responsivity=0.5,  # 响应度, A/W
        dark_current=1e-9,  # 暗电流, A
        capacitance=10e-12,  # 电容, F
        bandwidth=100e6  # 带宽, Hz
    )
    
    # 模拟光功率（基于拍频信号的强度调制）
    # 假设光功率与拍频信号的余弦成正比
    optical_power = 100e-6 * (1 + 0.5 * np.cos(2 * np.pi * beat_frequency * time))
    
    # 计算光电流
    photocurrent = photodiode.current_from_power(optical_power)
    
    # 添加噪声
    frequencies = np.fft.fftfreq(len(time), 1/sample_rate)
    noise_psd = photodiode.noise_spectrum(np.abs(frequencies))
    noise = np.random.normal(0, np.sqrt(np.mean(noise_psd))/100, len(time))
    photocurrent_with_noise = photocurrent + noise
    
    print(f"  光功率范围: {optical_power.min()*1e6:.2f} 到 {optical_power.max()*1e6:.2f} μW")
    print(f"  光电流范围: {photocurrent.min()*1e6:.2f} 到 {photocurrent.max()*1e6:.2f} μA")
    print(f"  暗电流: {photodiode.dark_current*1e9:.2f} nA")
    
    # =========================================
    # 4. 跨阻放大器输出
    # =========================================
    print("\n4. 跨阻放大器输出")
    
    # 创建运放参数
    opamp_params = OpAmpParameters(
        GBW=20e6,  # 增益带宽积, Hz
        en=1e-9,  # 输入噪声电压, V/√Hz
        Aol=100e3,  # 开环增益
        SR=5e6  # 压摆率, V/s
    )
    
    # 创建跨阻放大器参数
    tia_params = TransimpedanceAmpParameters(
        Rf=1e6,  # 反馈电阻, Ω
        Cf=10e-12,  # 反馈电容, F
        Cin=10e-12,  # 输入电容, F
        Rin=1e12,  # 输入电阻, Ω
        opamp_params=opamp_params
    )
    
    # 创建跨阻放大器
    tia = TransimpedanceAmplifier(tia_params)
    
    # 模拟跨阻放大器输出（简化模型）
    # 实际应用中应该使用tia.transfer_function和tia.noise_spectrum进行更精确的模拟
    tia_output = photocurrent_with_noise * tia_params.Rf
    
    # 添加跨阻放大器噪声
    tia_noise = np.random.normal(0, 1e-6, len(time))  # 假设1μV噪声
    tia_output_with_noise = tia_output + tia_noise
    
    print(f"  反馈电阻: {tia_params.Rf/1e6} MΩ")
    print(f"  增益带宽积: {opamp_params.GBW/1e6} MHz")
    print(f"  跨阻放大器输出范围: {tia_output_with_noise.min()*1e3:.2f} 到 {tia_output_with_noise.max()*1e3:.2f} mV")
    
    # =========================================
    # 5. 可视化结果
    # =========================================
    print("\n5. 可视化结果")
    
    # 创建一个4x1的绘图布局
    fig, axes = plt.subplots(4, 1, figsize=(12, 15), sharex=True)
    
    # 绘制旋转速率
    axes[0].plot(time, rotation_rate)
    axes[0].set_ylabel('旋转速率 (rad/s)')
    axes[0].set_title('激光陀螺正常运行数据')
    axes[0].grid(True)
    
    # 绘制拍频信号
    axes[1].plot(time, beat_frequency)
    axes[1].set_ylabel('拍频 (Hz)')
    axes[1].grid(True)
    
    # 绘制光电流
    axes[2].plot(time, photocurrent_with_noise * 1e6)
    axes[2].set_ylabel('光电流 (μA)')
    axes[2].grid(True)
    
    # 绘制跨阻放大器输出
    axes[3].plot(time, tia_output_with_noise * 1e3)
    axes[3].set_xlabel('时间 (s)')
    axes[3].set_ylabel('TIA输出 (mV)')
    axes[3].grid(True)
    
    plt.tight_layout()
    
    # 保存图像
    output_dir = os.path.join(project_root, 'results')
    os.makedirs(output_dir, exist_ok=True)
    image_path = os.path.join(output_dir, 'gyro_normal_operation.png')
    plt.savefig(image_path, dpi=300, bbox_inches='tight')
    print(f"  图像保存到: {image_path}")
    
    # 显示图像
    plt.show()
    
    # =========================================
    # 6. 数据保存
    # =========================================
    print("\n6. 数据保存")
    
    # 创建数据字典
    gyro_data = {
        'time': time,                    # 时间序列，单位：秒
        'rotation_rate': rotation_rate,  # 旋转速率，单位：rad/s
        'freq_shift': freq_shift,        # 萨格纳克频移，单位：Hz
        'beat_frequency': beat_frequency,# 拍频信号频率，单位：Hz
        'phase': phase,                  # 瞬时相位差，单位：rad
        'integrated_phase': integrated_phase,  # 累积相位，单位：rad
        'optical_power': optical_power,  # 光功率，单位：W
        'photocurrent': photocurrent_with_noise,  # 含噪声的光电流，单位：A
        'tia_output': tia_output_with_noise     # 含噪声的跨阻放大器输出，单位：V
    }
    
    # 保存为numpy文件
    data_path = os.path.join(output_dir, 'gyro_data.npy')
    np.save(data_path, gyro_data)
    print(f"  数据保存到: {data_path}")
    
    # 保存为CSV文件（可选，便于查看）
    csv_path = os.path.join(output_dir, 'gyro_data.csv')
    # 只保存前10000个点，避免文件过大
    save_points = min(10000, len(time))
    np.savetxt(csv_path, 
               np.column_stack([time[:save_points], rotation_rate[:save_points], 
                               beat_frequency[:save_points], tia_output_with_noise[:save_points]]),
               delimiter=',',
               header='time (s),rotation_rate (rad/s),beat_frequency (Hz),tia_output (V)')
    print(f"  CSV数据保存到: {csv_path} (前{save_points}个点)")
    
    print("\n=== 激光陀螺数据生成完成 ===")
    
    return gyro_data

def analyze_gyro_data(gyro_data):
    """
    分析生成的陀螺数据
    """
    print("\n=== 陀螺数据分析 ===")
    
    time = gyro_data['time']
    rotation_rate = gyro_data['rotation_rate']
    tia_output = gyro_data['tia_output']
    
    # 计算频谱
    sample_rate = 1 / (time[1] - time[0])
    freq = np.fft.fftfreq(len(time), 1/sample_rate)
    tia_fft = np.fft.fft(tia_output)
    tia_fft_mag = np.abs(tia_fft) / len(time)
    
    # 绘制频谱
    plt.figure(figsize=(12, 6))
    plt.semilogx(freq[:len(freq)//2], 20 * np.log10(tia_fft_mag[:len(freq)//2]))
    plt.xlabel('频率 (Hz)')
    plt.ylabel('幅度 (dB)')
    plt.title('跨阻放大器输出频谱')
    plt.grid(True)
    
    # 保存频谱图
    output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results')
    spectrum_path = os.path.join(output_dir, 'gyro_spectrum.png')
    plt.savefig(spectrum_path, dpi=300, bbox_inches='tight')
    print(f"  频谱图保存到: {spectrum_path}")
    plt.show()
    
    # 计算统计信息
    print(f"\n数据统计信息:")
    print(f"  旋转速率:")
    print(f"    均值: {np.mean(rotation_rate):.2f} rad/s")
    print(f"    标准差: {np.std(rotation_rate):.2f} rad/s")
    print(f"  TIA输出:")
    print(f"    均值: {np.mean(tia_output)*1e3:.2f} mV")
    print(f"    标准差: {np.std(tia_output)*1e3:.2f} mV")
    print(f"    峰峰值: {(np.max(tia_output) - np.min(tia_output))*1e3:.2f} mV")
    
    print("\n=== 数据分析完成 ===")

if __name__ == "__main__":
    gyro_data = generate_gyro_data()
    analyze_gyro_data(gyro_data)