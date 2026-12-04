#!/usr/bin/env python3
"""
频率锁定环分析演示
本脚本演示激光陀螺中频率锁定环的工作原理、参数影响和性能评估，包括锁定过程、稳定性分析和优化设计。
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
    from src.system_level.control_loops import LoopParameters, FrequencyLockLoop
    print("✅ 成功导入频率锁定环模块")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)


def frequency_lock_loops_demo(output_dir=None):
    """
    频率锁定环分析演示函数
    """
    print("\n=== 频率锁定环分析演示 ===")
    print("频率锁定环是激光陀螺中的关键组件，用于稳定激光频率，确保两束激光的频率差精确反映旋转速率。")
    
    # 1. 频率锁定环基本原理
    print("\n1. 频率锁定环基本原理")
    print("""   - 比较激光频率与参考频率
   - 生成误差信号
   - 通过PID控制器调整激光频率
   - 实现频率稳定锁定""")
    
    # 2. 创建频率锁定环
    print("\n2. 创建频率锁定环")
    
    # 创建频率锁定环参数
    fll_params = LoopParameters(
        name="frequency_lock",
        type="frequency_lock",
        bandwidth=10,        # Hz
        phase_margin=60,     # degrees
        gain_margin=10,      # dB
        proportional_gain=1e6,  # 比例增益
        integral_gain=1e3,     # 积分增益
        derivative_gain=0.1     # 微分增益
    )
    
    # 创建频率锁定环
    fll = FrequencyLockLoop(fll_params)
    freq_perturbation = 1000.0
    duration = 0.1
    sample_rate = 5000
    
    print(f"   采样率: {sample_rate} Hz")
    print("   执行器模型: 单位积分环节")
    print(f"   比例增益: {fll_params.proportional_gain}")
    print(f"   积分增益: {fll_params.integral_gain}")
    print(f"   微分增益: {fll_params.derivative_gain}")
    
    # 3. 频率响应分析
    print("\n3. 频率响应分析")
    
    # 频率范围
    frequencies = np.logspace(1, 7, 1000)
    
    # 计算频率响应
    mag, phase = fll.frequency_response(frequencies)
    
    # 绘制频率响应
    plt.figure(figsize=(12, 8))
    
    # 幅频响应
    plt.subplot(2, 1, 1)
    plt.semilogx(frequencies, mag)
    plt.title("参考频率到测量频率的闭环幅频响应")
    plt.ylabel("增益 (dB)")
    plt.grid(True, which="both", alpha=0.3)
    
    # 相频响应
    plt.subplot(2, 1, 2)
    plt.semilogx(frequencies, phase)
    plt.title("参考频率到测量频率的闭环相频响应")
    plt.xlabel("频率 (Hz)")
    plt.ylabel("相位 (°)")
    plt.grid(True, which="both", alpha=0.3)
    
    plt.tight_layout()
    
    # 保存图像
    if output_dir is None:
        output_dir = os.path.join(project_root, 'results')
    os.makedirs(output_dir, exist_ok=True)
    freq_resp_path = os.path.join(output_dir, 'fll_frequency_response.png')
    plt.savefig(freq_resp_path, dpi=300, bbox_inches='tight')
    print(f"   频率响应图像保存到: {freq_resp_path}")
    
    plt.show()
    
    # 4. 阶跃响应分析
    print("\n4. 阶跃响应分析")
    
    # 时间范围
    time = np.linspace(0, 100e-6, 1000)
    
    # 计算阶跃响应
    t, y = fll.step_response(time)
    
    # 绘制阶跃响应
    plt.figure(figsize=(12, 6))
    
    plt.plot(t * 1e6, y)
    plt.title("参考频率单位阶跃的闭环响应")
    plt.xlabel("时间 (µs)")
    plt.ylabel("测量频率变化 (Hz)")
    plt.grid(True, alpha=0.3)
    
    # 保存图像
    step_resp_path = os.path.join(output_dir, 'fll_step_response.png')
    plt.savefig(step_resp_path, dpi=300, bbox_inches='tight')
    print(f"   阶跃响应图像保存到: {step_resp_path}")
    
    plt.show()
    
    # 5. 锁定过程模拟
    print("\n5. 锁定过程模拟")
    
    # 模拟锁定瞬态过程
    lock_result = fll.simulate_lock_transient(freq_perturbation, duration, sample_rate=sample_rate)
    
    # 绘制锁定过程
    plt.figure(figsize=(12, 8))
    
    plt.subplot(2, 1, 1)
    plt.plot(lock_result['time'] * 1000, lock_result['freq_error'], marker=".", markersize=3)
    limit = lock_result["lock_threshold_hz"]
    plt.axhspan(-limit, limit, alpha=0.15, label="锁定门限")
    plt.legend()
    plt.title("频率锁定过程 - 频率误差")
    plt.ylabel("频率误差 (Hz)")
    plt.grid(True, alpha=0.3)
    
    plt.subplot(2, 1, 2)
    plt.plot(lock_result['time'] * 1000, lock_result['control_signal'])
    plt.title("频率锁定过程 - 控制信号")
    plt.xlabel("时间 (ms)")
    plt.ylabel("调频速率 (Hz/s)")
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    # 保存图像
    lock_path = os.path.join(output_dir, 'fll_lock_transient.png')
    plt.savefig(lock_path, dpi=300, bbox_inches='tight')
    print(f"   锁定过程图像保存到: {lock_path}")
    
    plt.show()
    
    # 6. 稳定性裕度分析
    print("\n6. 稳定性裕度分析")
    
    # 计算稳定性裕度
    stability_margins = fll.stability_margins()
    
    gain_margin_db = 20 * np.log10(stability_margins['gain_margin'])
    print(f"   增益裕度: {gain_margin_db:.2f} dB")
    print(f"   相位裕度: {stability_margins['phase_margin']:.2f} 度")
    print(f"   增益交叉频率: {stability_margins['gain_crossover_freq']:.2f} rad/s")
    print(f"   相位交叉频率: {stability_margins['phase_crossover_freq']:.2f} rad/s")
    
    # 7. 不同PID参数的影响
    print("\n7. 不同PID参数的影响")
    
    # 定义不同的PID参数组合
    pid_configs = [
        {"name": "默认", "Kp": 1e6, "Ki": 1e3, "Kd": 0.1},
        {"name": "高Kp", "Kp": 2e6, "Ki": 1e3, "Kd": 0.1},
        {"name": "高Ki", "Kp": 1e6, "Ki": 2e3, "Kd": 0.1},
        {"name": "高Kd", "Kp": 1e6, "Ki": 1e3, "Kd": 1.0}
    ]
    
    # 模拟不同PID参数下的锁定过程
    plt.figure(figsize=(12, 10))
    
    for i, config in enumerate(pid_configs):
        # 创建新的频率锁定环
        temp_params = LoopParameters(**fll_params.__dict__)
        temp_params.proportional_gain = config["Kp"]
        temp_params.integral_gain = config["Ki"]
        temp_params.derivative_gain = config["Kd"]
        
        temp_fll = FrequencyLockLoop(temp_params)
        
        # 模拟锁定过程
        temp_result = temp_fll.simulate_lock_transient(freq_perturbation, duration, sample_rate=sample_rate)
        
        # 绘制结果
        plt.subplot(4, 1, i+1)
        plt.plot(temp_result['time'] * 1000, temp_result['freq_error'])
        plt.title(f"锁定过程 - {config['name']} (Kp={config['Kp']}, Ki={config['Ki']}, Kd={config['Kd']})")
        plt.ylabel("频率误差 (Hz)")
        plt.grid(True, alpha=0.3)
    
    plt.xlabel("时间 (ms)")
    plt.tight_layout()
    
    # 保存图像
    pid_path = os.path.join(output_dir, 'fll_pid_parameters.png')
    plt.savefig(pid_path, dpi=300, bbox_inches='tight')
    print(f"   PID参数影响图像保存到: {pid_path}")
    
    plt.show()
    
    # 8. 采样率对锁定时刻读数的影响
    print("\n8. 采样率对锁定时刻读数的影响")
    plt.figure(figsize=(12, 9))
    for index, rate in enumerate((100, 5000, 20000)):
        result = fll.simulate_lock_transient(freq_perturbation, duration, sample_rate=rate)
        plt.subplot(3, 1, index + 1)
        plt.plot(result["time"] * 1000, result["freq_error"], marker=".", markersize=3)
        plt.xlim(0, 20)
        plt.title(f"同一闭环模型 · 采样率 {rate:g} Hz")
        plt.ylabel("频率误差 (Hz)")
        plt.grid(True, alpha=0.3)

    plt.xlabel("时间 (ms)")
    plt.tight_layout()
    sampling_path = os.path.join(output_dir, 'fll_sampling_effect.png')
    plt.savefig(sampling_path, dpi=300, bbox_inches='tight')
    print(f"   采样率影响图像保存到: {sampling_path}")
    plt.show()
    # 9. 频率锁定环设计考虑
    print("\n9. 频率锁定环设计考虑")
    print("""   - 带宽选择：平衡锁定速度和稳定性
   - 相位裕度：确保系统稳定性，通常要求45°-60°
   - 增益裕度：确保系统对增益变化的鲁棒性，通常要求>6dB
   - PID参数调整：根据系统特性优化
   - 噪声抑制：减少噪声对锁定性能的影响""")
    
    # 10. 锁定性能评估
    print("\n10. 锁定性能评估")
    
    if lock_result["lock_time_s"] is not None:
        print(f"   稳定区间首帧: {lock_result['lock_time_s'] * 1000:.3f} ms")
        print(f"   确认锁定: {lock_result['lock_confirmed_time_s'] * 1000:.3f} ms")
    print(f"   末值误差: {lock_result['final_error_hz']:.6g} Hz")
    print(f"   仿真结束时保持锁定: {lock_result['settled']}")
    # 11. 频率锁定环的应用
    print("\n11. 频率锁定环的应用")
    print("""   - 激光陀螺频率稳定
   - 光通信系统中的激光锁定
   - 光谱分析设备
   - 原子钟系统
   - 光学传感器
   - 激光雷达系统""")
    
    print("\n=== 频率锁定环分析演示完成 ===")
    print("\n💡 关键结论:")
    print("   1. 频率锁定环是激光陀螺稳定工作的关键组件")
    print("   2. PID参数调整对锁定性能影响显著")
    print("   3. 带宽选择需要平衡锁定速度和稳定性")
    print("   4. 稳定性裕度是评估锁定环性能的重要指标")
    print("   5. 不同应用场景对频率锁定环的要求不同")


if __name__ == "__main__":
    frequency_lock_loops_demo()
    
    print("\n🎉 演示完成！你可以通过修改以下参数来观察不同结果：")
    print("   - sample_rate: 频率误差记录采样率")
    print("   - fll_params.proportional_gain: 比例增益")
    print("   - fll_params.integral_gain: 积分增益")
    print("   - fll_params.derivative_gain: 微分增益")
    print("   - freq_perturbation: 频率扰动大小")
    print("   - duration: 仿真时长")
    
    print("\n下一步建议：")
    print("   - 学习 15_error_budget_analysis.py 了解误差预算分析")
    print("   - 学习 16_advanced_circuit_modeling.py 了解高级电路建模")
    print("   - 学习 tools_data_generator.py 了解数据生成工具")
    print("   - 学习 tools_result_analyzer.py 了解结果分析工具")
