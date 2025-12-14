#!/usr/bin/env python3
"""
抖动控制分析演示
本脚本演示激光陀螺中抖动控制技术的工作原理、参数影响和性能评估，包括抖动信号生成、解调过程和控制效果分析。
"""

import numpy as np
import matplotlib.pyplot as plt
import sys
import os
from scipy import signal

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.append(project_root)

# 导入激光陀螺仿真框架模块
try:
    from src.system_level.control_loops import LoopParameters, DitherControl
    print("✅ 成功导入抖动控制模块")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)


def dither_control_analysis_demo():
    """
    抖动控制分析演示函数
    """
    print("\n=== 抖动控制分析演示 ===")
    print("抖动控制是激光陀螺中的关键技术，用于抑制零偏误差和死区效应。")
    
    # 1. 抖动控制基本原理
    print("\n1. 抖动控制基本原理")
    print("""   - 向激光陀螺施加机械抖动
   - 使陀螺工作在非零偏区
   - 抑制零偏误差和死区效应
   - 通过解调恢复真实旋转信号""")
    
    # 2. 抖动信号生成
    print("\n2. 抖动信号生成")
    
    # 创建抖动控制参数
    dither_params = LoopParameters(
        name="dither_control",
        type="dither",
        bandwidth=100,
        phase_margin=45,
        gain_margin=12,
        proportional_gain=0.1,
        integral_gain=0.01
    )
    
    # 创建抖动控制器
    dither_control = DitherControl(dither_params, dither_freq=500)  # 500 Hz 抖动频率
    
    # 设置抖动幅度
    dither_amplitude = 0.5
    
    # 生成时间向量
    duration = 0.02  # 20 ms
    sample_rate = 100000  # 100 kHz
    time = np.linspace(0, duration, int(duration * sample_rate))
    
    # 生成不同类型的抖动信号
    dither_types = ['sinusoidal', 'square', 'triangle']
    
    dither_signals = {}
    for dither_type in dither_types:
        dither_control.modulation_type = dither_type
        dither_signals[dither_type] = dither_control.generate_dither_signal(time, dither_amplitude)
    
    # 绘制抖动信号
    plt.figure(figsize=(12, 8))
    
    for i, (dither_type, sig) in enumerate(dither_signals.items()):
        plt.subplot(3, 1, i+1)
        plt.plot(time * 1000, sig)
        plt.title(f"{dither_type} 抖动信号")
        plt.ylabel("幅度")
        plt.grid(True, alpha=0.3)
        plt.xlim(0, 20)  # 显示前20 ms
    
    plt.xlabel("时间 (ms)")
    plt.tight_layout()
    
    # 保存图像
    output_dir = os.path.join(project_root, 'results')
    os.makedirs(output_dir, exist_ok=True)
    dither_image_path = os.path.join(output_dir, 'dither_control_signals.png')
    plt.savefig(dither_image_path, dpi=300, bbox_inches='tight')
    print(f"   抖动信号图像保存到: {dither_image_path}")
    
    plt.show()
    
    # 3. 抖动解调过程
    print("\n3. 抖动解调过程")
    
    # 生成带有抖动的输入信号
    # 假设输入信号包含真实旋转信号和抖动信号
    true_rotation = 0.1 * np.sin(2 * np.pi * 10 * time)  # 10 Hz 真实旋转信号
    dither_signal = dither_signals['sinusoidal']  # 使用正弦抖动信号
    
    # 输入信号 = 真实信号 + 抖动信号 + 噪声
    input_signal = true_rotation + dither_signal + 0.05 * np.random.randn(len(time))
    
    # 执行解调
    demodulated = dither_control.demodulate(input_signal, dither_signal)
    
    # 绘制解调过程
    plt.figure(figsize=(12, 12))
    
    # 输入信号
    plt.subplot(4, 1, 1)
    plt.plot(time * 1000, input_signal)
    plt.title("输入信号（真实信号 + 抖动信号 + 噪声）")
    plt.ylabel("幅度")
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 20)
    
    # 抖动信号
    plt.subplot(4, 1, 2)
    plt.plot(time * 1000, dither_signal)
    plt.title("抖动信号")
    plt.ylabel("幅度")
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 20)
    
    # 解调后的信号
    plt.subplot(4, 1, 3)
    plt.plot(time * 1000, input_signal * dither_signal)
    plt.title("相乘后的信号")
    plt.ylabel("幅度")
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 20)
    
    # 低通滤波后的信号
    plt.subplot(4, 1, 4)
    plt.plot(time * 1000, demodulated, 'r-', label='解调后的信号')
    plt.plot(time * 1000, true_rotation, 'b--', label='真实旋转信号')
    plt.title("低通滤波后的解调信号")
    plt.xlabel("时间 (ms)")
    plt.ylabel("幅度")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 20)
    
    plt.tight_layout()
    
    # 保存图像
    demod_image_path = os.path.join(output_dir, 'dither_demodulation.png')
    plt.savefig(demod_image_path, dpi=300, bbox_inches='tight')
    print(f"   抖动解调图像保存到: {demod_image_path}")
    
    plt.show()
    
    # 4. 不同抖动频率的影响
    print("\n4. 不同抖动频率的影响")
    
    # 测试不同抖动频率
    dither_freqs = [200, 500, 1000, 2000]  # 200 Hz 到 2000 Hz
    
    plt.figure(figsize=(12, 10))
    
    for i, freq in enumerate(dither_freqs):
        # 创建新的抖动控制器
        temp_dither = DitherControl(dither_params, dither_freq=freq)
        
        # 生成抖动信号
        temp_dither.modulation_type = 'sinusoidal'
        dither_sig = temp_dither.generate_dither_signal(time, dither_amplitude)
        
        # 生成输入信号
        input_sig = true_rotation + dither_sig + 0.05 * np.random.randn(len(time))
        
        # 解调
        demod_sig = temp_dither.demodulate(input_sig, dither_sig)
        
        # 绘制结果
        plt.subplot(4, 1, i+1)
        plt.plot(time * 1000, demod_sig, 'r-', label='解调信号')
        plt.plot(time * 1000, true_rotation, 'b--', label='真实信号')
        plt.title(f"抖动频率: {freq} Hz")
        plt.ylabel("幅度")
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.xlim(0, 20)
    
    plt.xlabel("时间 (ms)")
    plt.tight_layout()
    
    # 保存图像
    freq_image_path = os.path.join(output_dir, 'dither_frequency_effect.png')
    plt.savefig(freq_image_path, dpi=300, bbox_inches='tight')
    print(f"   抖动频率影响图像保存到: {freq_image_path}")
    
    plt.show()
    
    # 5. 不同抖动幅度的影响
    print("\n5. 不同抖动幅度的影响")
    
    # 测试不同抖动幅度
    amplitudes = [0.1, 0.3, 0.5, 0.8]
    
    plt.figure(figsize=(12, 10))
    
    for i, amp in enumerate(amplitudes):
        # 生成抖动信号
        dither_sig = dither_control.generate_dither_signal(time, amp)
        
        # 生成输入信号
        input_sig = true_rotation + dither_sig + 0.05 * np.random.randn(len(time))
        
        # 解调
        demod_sig = dither_control.demodulate(input_sig, dither_sig)
        
        # 绘制结果
        plt.subplot(4, 1, i+1)
        plt.plot(time * 1000, demod_sig, 'r-', label='解调信号')
        plt.plot(time * 1000, true_rotation, 'b--', label='真实信号')
        plt.title(f"抖动幅度: {amp}")
        plt.ylabel("幅度")
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.xlim(0, 20)
    
    plt.xlabel("时间 (ms)")
    plt.tight_layout()
    
    # 保存图像
    amp_image_path = os.path.join(output_dir, 'dither_amplitude_effect.png')
    plt.savefig(amp_image_path, dpi=300, bbox_inches='tight')
    print(f"   抖动幅度影响图像保存到: {amp_image_path}")
    
    plt.show()
    
    # 6. 抖动控制效果评估
    print("\n6. 抖动控制效果评估")
    
    # 模拟有抖动和无抖动时的陀螺输出
    no_dither_output = true_rotation + 0.2 * np.random.randn(len(time)) + 0.5  # 带有零偏误差
    
    # 有抖动的输出
    dither_sig = dither_control.generate_dither_signal(time, dither_amplitude)
    with_dither_output = true_rotation + dither_sig + 0.05 * np.random.randn(len(time))
    demodulated_output = dither_control.demodulate(with_dither_output, dither_sig)
    
    # 计算性能指标
    def calculate_rms_error(signal, reference):
        """计算均方根误差"""
        return np.sqrt(np.mean((signal - reference)**2))
    
    rms_no_dither = calculate_rms_error(no_dither_output, true_rotation)
    rms_with_dither = calculate_rms_error(demodulated_output, true_rotation)
    
    print(f"   无抖动时的RMS误差: {rms_no_dither:.6f}")
    print(f"   有抖动时的RMS误差: {rms_with_dither:.6f}")
    print(f"   误差改善比例: {(1 - rms_with_dither / rms_no_dither) * 100:.2f}%")
    
    # 绘制对比结果
    plt.figure(figsize=(12, 8))
    
    plt.subplot(2, 1, 1)
    plt.plot(time * 1000, no_dither_output, label='无抖动输出')
    plt.plot(time * 1000, true_rotation, 'r--', label='真实信号')
    plt.title("无抖动时的陀螺输出")
    plt.ylabel("幅度")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 20)
    
    plt.subplot(2, 1, 2)
    plt.plot(time * 1000, demodulated_output, label='有抖动解调输出')
    plt.plot(time * 1000, true_rotation, 'r--', label='真实信号')
    plt.title("有抖动时的陀螺输出（解调后）")
    plt.xlabel("时间 (ms)")
    plt.ylabel("幅度")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 20)
    
    plt.tight_layout()
    
    # 保存图像
    effect_image_path = os.path.join(output_dir, 'dither_control_effect.png')
    plt.savefig(effect_image_path, dpi=300, bbox_inches='tight')
    print(f"   抖动控制效果图像保存到: {effect_image_path}")
    
    plt.show()
    
    # 7. 抖动控制参数优化
    print("\n7. 抖动控制参数优化")
    print("""   - 抖动频率：通常选择在几百Hz到几千Hz之间
   - 抖动幅度：足够大以抑制零偏，但不宜过大影响系统带宽
   - 解调滤波器：带宽应匹配真实信号频率范围
   - 调制类型：正弦波最常用，方波和三角波各有优缺点""")
    
    # 8. 抖动控制的挑战
    print("\n8. 抖动控制的挑战")
    print("""   - 机械抖动的实现和控制
   - 解调过程中的噪声放大
   - 抖动频率与系统带宽的匹配
   - 温度变化对抖动效果的影响
   - 功耗和体积限制""")
    
    print("\n=== 抖动控制分析演示完成 ===")
    print("\n💡 关键结论:")
    print("   1. 抖动控制能有效抑制激光陀螺的零偏误差和死区效应")
    print("   2. 抖动频率和幅度是关键参数，需要根据系统特性优化")
    print("   3. 不同调制类型的抖动信号各有优缺点")
    print("   4. 抖动控制需要平衡抑制零偏和引入噪声的矛盾")
    print("   5. 解调过程对抖动控制效果至关重要")


if __name__ == "__main__":
    dither_control_analysis_demo()
    
    print("\n🎉 演示完成！你可以通过修改以下参数来观察不同结果：")
    print("""   - dither_freq: 抖动频率
   - dither_amplitude: 抖动幅度
   - modulation_type: 调制类型（sinusoidal, square, triangle）
   - dither_params: 抖动控制参数（包含抖动频率、幅度、解调滤波器带宽等）
   - sample_rate: 采样率
   - duration: 仿真时长""")
    
    print("\n下一步建议：")
    print("   - 学习 14_frequency_lock_loops.py 了解频率锁定环分析")
    print("   - 学习 15_error_budget_analysis.py 了解误差预算分析")
    print("   - 学习 16_advanced_circuit_modeling.py 了解高级电路建模")
    print("   - 学习 tools_data_generator.py 了解数据生成工具")
