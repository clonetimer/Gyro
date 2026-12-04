#!/usr/bin/env python3
"""
抖动控制分析演示
本脚本演示激光陀螺中抖动控制技术的工作原理、参数影响和性能评估，包括抖动信号生成、解调过程和控制效果分析。
"""

import numpy as np
import matplotlib.pyplot as plt
import sys
import os

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(script_dir))
sys.path.append(project_root)

# 导入激光陀螺仿真框架模块
try:
    from src.system_level.control_loops import LoopParameters, DitherControl
    print("✅ 成功导入抖动控制模块")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)


def dither_control_analysis_demo(output_dir=None):
    """
    抖动控制分析演示函数
    """
    print("\n=== 抖动控制分析演示 ===")
    print("本例用静态死区和已知机械驱动演示锁区效应与读出处理。")
    
    # 1. 抖动控制基本原理
    print("\n1. 抖动控制基本原理")
    print("""   - 向激光陀螺施加机械抖动
   - 使陀螺工作在非零偏区
   - 同一死区和读出噪声用于有抖动和无抖动的两组计算
   - 扣除已知驱动后低通得到角速率，并单独显示同步相关量""")
    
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
    duration = 0.2  # s
    sample_rate = 100000  # 100 kHz
    time = np.arange(round(duration * sample_rate)) / sample_rate
    print(f"   {time.size} 帧，采样间隔 {1e6 / sample_rate:g} µs，低通截止频率 {dither_params.bandwidth:g} Hz")
    
    # 生成不同类型的抖动信号
    dither_types = {"sine": "正弦波", "square": "方波", "triangle": "三角波"}
    
    dither_signals = {}
    for dither_type in dither_types:
        dither_control.modulation_type = dither_type
        dither_signals[dither_type] = dither_control.generate_dither_signal(time, dither_amplitude)
    
    # 绘制抖动信号
    plt.figure(figsize=(12, 8))
    
    for i, (dither_type, sig) in enumerate(dither_signals.items()):
        plt.subplot(3, 1, i+1)
        plt.plot(time * 1000, sig)
        plt.title(f"{dither_types[dither_type]}抖动信号")
        plt.ylabel("角速率 (rad/s)")
        plt.grid(True, alpha=0.3)
        plt.xlim(0, 20)  # 显示前20 ms
    
    plt.xlabel("时间 (ms)")
    plt.tight_layout()
    
    # 保存图像
    output_dir = output_dir or os.path.join(project_root, 'results')
    os.makedirs(output_dir, exist_ok=True)
    dither_image_path = os.path.join(output_dir, 'dither_control_signals.png')
    plt.savefig(dither_image_path, dpi=300, bbox_inches='tight')
    print(f"   抖动信号图像保存到: {dither_image_path}")
    
    plt.show()
    
    # 3. 抖动解调过程
    print("\n3. 抖动解调过程")
    
    true_rotation = 0.1 * np.sin(2 * np.pi * 10 * time)  # 10 Hz 真实旋转信号
    noise = 0.02 * np.random.default_rng(42).standard_normal(time.size)
    lock_in_threshold = 0.12  # 示例静态模型的半宽，rad/s
    dither_control.modulation_type = "sine"

    def evaluate(control, amplitude):
        return control.simulate_lock_in_demo(
            true_rotation, time, amplitude=amplitude, lock_in_threshold=lock_in_threshold, noise=noise)

    nominal = evaluate(dither_control, dither_amplitude)
    dither_signal = nominal["dither_signal"]
    input_signal = nominal["raw_dithered"]
    
    # 绘制解调过程
    plt.figure(figsize=(12, 12))
    
    # 输入信号
    plt.subplot(4, 1, 1)
    plt.plot(time * 1000, input_signal)
    plt.title("原始读出")
    plt.ylabel("角速率 (rad/s)")
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 20)
    
    # 抖动信号
    plt.subplot(4, 1, 2)
    plt.plot(time * 1000, dither_signal)
    plt.title("抖动信号")
    plt.ylabel("角速率 (rad/s)")
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 20)
    
    # 解调后的信号
    plt.subplot(4, 1, 3)
    plt.plot(time * 1000, input_signal * dither_signal, label="读出与参考相乘")
    plt.plot(time * 1000, nominal["demodulated"], label="低通后的同步相关量")
    plt.title("同步解调")
    plt.ylabel(r"相关量 ($\mathrm{rad^2/s^2}$)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.xlim(0, 20)
    
    # 低通滤波后的信号
    plt.subplot(4, 1, 4)
    plt.plot(time * 1000, nominal["recovered"], 'r-', label='恢复角速率')
    plt.plot(time * 1000, true_rotation, 'b--', label='真实旋转信号')
    plt.title("扣除已知抖动后低通")
    plt.xlabel("时间 (ms)")
    plt.ylabel("角速率 (rad/s)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.xlim(0, duration * 1000)
    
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
        
        recovered = evaluate(temp_dither, dither_amplitude)["recovered"]
        
        # 绘制结果
        plt.subplot(4, 1, i+1)
        plt.plot(time * 1000, recovered, 'r-', label='恢复角速率')
        plt.plot(time * 1000, true_rotation, 'b--', label='真实信号')
        plt.title(f"抖动频率: {freq} Hz")
        plt.ylabel("角速率 (rad/s)")
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.xlim(0, duration * 1000)
    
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
        recovered = evaluate(dither_control, amp)["recovered"]
        
        # 绘制结果
        plt.subplot(4, 1, i+1)
        plt.plot(time * 1000, recovered, 'r-', label='恢复角速率')
        plt.plot(time * 1000, true_rotation, 'b--', label='真实信号')
        plt.title(f"抖动幅度: {amp}")
        plt.ylabel("角速率 (rad/s)")
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.xlim(0, duration * 1000)
    
    plt.xlabel("时间 (ms)")
    plt.tight_layout()
    
    # 保存图像
    amp_image_path = os.path.join(output_dir, 'dither_amplitude_effect.png')
    plt.savefig(amp_image_path, dpi=300, bbox_inches='tight')
    print(f"   抖动幅度影响图像保存到: {amp_image_path}")
    
    plt.show()
    
    # 6. 抖动控制效果评估
    print("\n6. 抖动控制效果评估")
    
    no_dither_output = nominal["no_dither"]
    interior = (time >= 0.02) & (time < duration - 0.02)

    def rms_error(values):
        return np.sqrt(np.mean((values[interior] - true_rotation[interior]) ** 2))

    print("   统计区间 20–180 ms，同一 0.12 rad/s 静态锁区和同一读出噪声")
    print(f"   无抖动角速率 RMS 误差 {rms_error(no_dither_output):.6f} rad/s")
    cases = {}
    for waveform, label in dither_types.items():
        dither_control.modulation_type = waveform
        cases[label] = evaluate(dither_control, dither_amplitude)["recovered"]
        print(f"   {label}角速率 RMS 误差 {rms_error(cases[label]):.6f} rad/s")
    
    # 绘制对比结果
    plt.figure(figsize=(12, 8))
    
    plt.subplot(2, 1, 1)
    plt.plot(time * 1000, no_dither_output, label='无抖动输出')
    plt.plot(time * 1000, true_rotation, 'r--', label='真实信号')
    plt.title("无抖动时的陀螺输出")
    plt.ylabel("角速率 (rad/s)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.xlim(0, duration * 1000)
    
    plt.subplot(2, 1, 2)
    for label, values in cases.items():
        plt.plot(time * 1000, values, label=label)
    plt.plot(time * 1000, true_rotation, 'r--', label='真实信号')
    plt.title("有抖动时的恢复角速率")
    plt.xlabel("时间 (ms)")
    plt.ylabel("角速率 (rad/s)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.xlim(0, duration * 1000)
    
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
    print("   1. 在本例静态死区模型中，可比较同一工况下三种抖动的恢复角速率")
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
