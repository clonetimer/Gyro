#!/usr/bin/env python3
"""
控制环路基础演示
本脚本演示激光陀螺中常用的控制环路，包括PID控制器、频率锁定环和抖动控制。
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
    from src.system_level.control_loops import (
        LoopParameters, ControlLoop, FrequencyLockLoop, 
        DitherControl, ControlSystem
    )
    print("✅ 成功导入控制环路模块")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)


def control_loops_basics_demo():
    """
    控制环路基础演示函数
    """
    print("\n=== 控制环路基础演示 ===")
    print("控制环路是激光陀螺的核心组件，用于稳定激光频率和抑制零偏误差。")
    
    # 1. 基本PID控制器
    print("\n1. 基本PID控制器")
    
    # 创建PID参数
    pid_params = LoopParameters(
        name="basic_pid",
        type="pid",
        bandwidth=100,
        phase_margin=60,
        gain_margin=10,
        proportional_gain=1.0,
        integral_gain=0.1,
        derivative_gain=0.01
    )
    
    # 创建PID控制器
    pid_controller = ControlLoop(pid_params)
    
    # 频率响应
    frequencies = np.logspace(0, 5, 1000)  # 1 Hz 到 100 kHz
    mag, phase = pid_controller.frequency_response(frequencies)
    
    # 阶跃响应
    time = np.linspace(0, 1, 1000)  # 1秒
    t, y = pid_controller.step_response(time)
    
    # 绘制结果
    plt.figure(figsize=(12, 10))
    
    # 频率响应
    plt.subplot(2, 2, 1)
    plt.semilogx(frequencies, mag)
    plt.title("PID控制器幅频响应")
    plt.xlabel("频率 (Hz)")
    plt.ylabel("增益 (dB)")
    plt.grid(True, which="both", alpha=0.3)
    
    plt.subplot(2, 2, 2)
    plt.semilogx(frequencies, phase)
    plt.title("PID控制器相频响应")
    plt.xlabel("频率 (Hz)")
    plt.ylabel("相位 (°)")
    plt.grid(True, which="both", alpha=0.3)
    
    # 阶跃响应
    plt.subplot(2, 2, 3)
    plt.plot(t, y)
    plt.title("PID控制器阶跃响应")
    plt.xlabel("时间 (s)")
    plt.ylabel("输出")
    plt.grid(True, alpha=0.3)
    
    # 稳定性裕度
    stability = pid_controller.stability_margins()
    plt.subplot(2, 2, 4)
    plt.bar(
        ['增益裕度 (dB)', '相位裕度 (°)', '增益交叉频率 (rad/s)', '相位交叉频率 (rad/s)'],
        [stability['gain_margin'], stability['phase_margin'], 
         stability['gain_crossover_freq'], stability['phase_crossover_freq']]
    )
    plt.title("PID控制器稳定性裕度")
    plt.ylabel("值")
    plt.grid(True, alpha=0.3)
    plt.xticks(rotation=45)
    
    plt.tight_layout()
    
    # 保存图像
    output_dir = os.path.join(project_root, 'results')
    os.makedirs(output_dir, exist_ok=True)
    pid_image_path = os.path.join(output_dir, 'control_loops_pid.png')
    plt.savefig(pid_image_path, dpi=300, bbox_inches='tight')
    print(f"   PID控制器图像保存到: {pid_image_path}")
    
    plt.show()
    
    # 2. 频率锁定环 (FLL)
    print("\n2. 频率锁定环 (FLL)")
    
    # 创建频率锁定环参数
    fll_params = LoopParameters(
        name="frequency_lock",
        type="frequency_lock",
        bandwidth=10,
        phase_margin=60,
        gain_margin=10,
        proportional_gain=1e6,
        integral_gain=1e3
    )
    
    # 创建频率锁定环
    fll = FrequencyLockLoop(fll_params)
    
    # 模拟锁定过程
    freq_perturbation = 1000  # 1 kHz 频率扰动
    lock_result = fll.simulate_lock_transient(freq_perturbation, duration=0.1)
    
    # 绘制锁定过程
    plt.figure(figsize=(12, 8))
    
    plt.subplot(2, 1, 1)
    plt.plot(lock_result['time'] * 1000, lock_result['freq_error'])
    plt.title("频率锁定环 - 频率误差")
    plt.ylabel("频率误差 (Hz)")
    plt.grid(True, alpha=0.3)
    
    plt.subplot(2, 1, 2)
    plt.plot(lock_result['time'] * 1000, lock_result['control_signal'])
    plt.title("频率锁定环 - 控制信号")
    plt.xlabel("时间 (ms)")
    plt.ylabel("控制信号")
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    # 保存图像
    fll_image_path = os.path.join(output_dir, 'control_loops_fll.png')
    plt.savefig(fll_image_path, dpi=300, bbox_inches='tight')
    print(f"   频率锁定环图像保存到: {fll_image_path}")
    
    plt.show()
    
    # 3. 抖动控制
    print("\n3. 抖动控制")
    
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
    dither = DitherControl(dither_params, dither_freq=500)  # 500 Hz 抖动频率
    
    # 设置抖动幅度
    dither.dither_amplitude = 0.5
    
    # 生成输入信号
    duration = 1.0  # 1秒
    sample_rate = 10000  # 10 kHz
    time = np.linspace(0, duration, int(duration * sample_rate))
    
    # 输入信号：包含抖动的信号
    input_signal = 0.1 * np.sin(2 * np.pi * 10 * time) + 0.05 * np.random.randn(len(time))
    
    # 模拟抖动控制
    dither_result = dither.simulate_dither_control(input_signal, time)
    
    # 绘制结果
    plt.figure(figsize=(12, 12))
    
    plt.subplot(4, 1, 1)
    plt.plot(time, input_signal)
    plt.title("抖动控制 - 输入信号")
    plt.ylabel("幅度")
    plt.grid(True, alpha=0.3)
    
    plt.subplot(4, 1, 2)
    plt.plot(time, dither_result['dither_signal'])
    plt.title("抖动控制 - 抖动信号")
    plt.ylabel("幅度")
    plt.grid(True, alpha=0.3)
    
    plt.subplot(4, 1, 3)
    plt.plot(time, dither_result['demodulated'])
    plt.title("抖动控制 - 解调信号")
    plt.ylabel("幅度")
    plt.grid(True, alpha=0.3)
    
    plt.subplot(4, 1, 4)
    plt.plot(time, dither_result['control_signal'])
    plt.title("抖动控制 - 控制信号")
    plt.xlabel("时间 (s)")
    plt.ylabel("控制信号")
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    # 保存图像
    dither_image_path = os.path.join(output_dir, 'control_loops_dither.png')
    plt.savefig(dither_image_path, dpi=300, bbox_inches='tight')
    print(f"   抖动控制图像保存到: {dither_image_path}")
    
    plt.show()
    
    # 4. 完整控制系统
    print("\n4. 完整控制系统")
    
    # 创建控制系统
    control_system = ControlSystem()
    
    # 添加频率锁定环
    control_system.add_loop("frequency_lock", fll)
    
    # 添加抖动控制环
    control_system.add_loop("dither_control", dither)
    
    # 设置环间耦合
    control_system.set_interaction("frequency_lock", "dither_control", 0.1)
    control_system.set_interaction("dither_control", "frequency_lock", 0.05)
    
    # 生成扰动信号
    disturbances = {
        "frequency_lock": 500,  # 500 Hz 频率扰动
        "dither_control": input_signal  # 使用之前的输入信号
    }
    
    # 仿真控制系统
    system_result = control_system.simulate(disturbances, time[:100])
    
    print(f"   控制系统包含 {len(control_system.loops)} 个控制环")
    print(f"   环间耦合数量: {len(control_system.interactions)}")
    print(f"   仿真结果包含 {len(system_result)} 个环的结果")
    
    # 5. 不同PID参数的影响
    print("\n5. 不同PID参数的影响")
    
    # 创建不同PID参数
    pid_configs = [
        {"name": "Kp主导", "Kp": 10.0, "Ki": 0.1, "Kd": 0.01},
        {"name": "Ki主导", "Kp": 1.0, "Ki": 1.0, "Kd": 0.01},
        {"name": "Kd主导", "Kp": 1.0, "Ki": 0.1, "Kd": 1.0},
        {"name": "平衡PID", "Kp": 1.0, "Ki": 0.1, "Kd": 0.01}  # 默认
    ]
    
    # 绘制不同PID参数的阶跃响应
    plt.figure(figsize=(12, 8))
    
    for config in pid_configs:
        # 创建PID控制器
        temp_pid_params = LoopParameters(
            name=config["name"],
            type="pid",
            bandwidth=100,
            phase_margin=60,
            gain_margin=10,
            proportional_gain=config["Kp"],
            integral_gain=config["Ki"],
            derivative_gain=config["Kd"]
        )
        
        temp_pid = ControlLoop(temp_pid_params)
        t, y = temp_pid.step_response(time)
        plt.plot(t, y, label=f"{config['name']} (Kp={config['Kp']}, Ki={config['Ki']}, Kd={config['Kd']})")
    
    plt.title("不同PID参数的阶跃响应")
    plt.xlabel("时间 (s)")
    plt.ylabel("输出")
    plt.grid(True, alpha=0.3)
    plt.legend()
    
    # 保存图像
    pid_compare_path = os.path.join(output_dir, 'control_loops_pid_compare.png')
    plt.savefig(pid_compare_path, dpi=300, bbox_inches='tight')
    print(f"   PID参数比较图像保存到: {pid_compare_path}")
    
    plt.show()
    
    print("\n=== 控制环路基础演示完成 ===")
    print("\n💡 关键结论:")
    print("   1. PID控制器的性能取决于Kp、Ki、Kd三个参数的合理配置")
    print("   2. 频率锁定环用于稳定激光频率，抑制频率扰动")
    print("   3. 抖动控制用于抑制激光陀螺的零偏误差")
    print("   4. 完整控制系统包含多个相互作用的控制环路")
    print("   5. 不同PID参数配置会产生不同的控制效果")


if __name__ == "__main__":
    control_loops_basics_demo()
    
    print("\n🎉 演示完成！你可以通过修改以下参数来观察不同结果：")
    print("   - LoopParameters: 控制环路基本参数")
    print("   - Kp, Ki, Kd: PID控制器增益")
    print("   - freq_perturbation: 频率锁定环扰动")
    print("   - dither_freq: 抖动频率")
    print("   - dither_amplitude: 抖动幅度")
    
    print("\n下一步建议：")
    print("   - 学习 07_system_simulation_basic.py 了解完整系统仿真")
    print("   - 学习 08_noise_analysis.py 了解噪声分析")
    print("   - 学习 09_monte_carlo_simulation.py 了解蒙特卡洛分析")
