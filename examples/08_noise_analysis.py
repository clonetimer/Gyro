#!/usr/bin/env python3
"""
激光陀螺噪声分析
本脚本深入探讨激光陀螺系统中的噪声问题，包括噪声源识别、噪声传递分析和噪声优化策略。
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

def noise_analysis_demo():
    """
    噪声分析演示
    """
    print("\n=== 激光陀螺噪声分析演示 ===")
    
    # 1. 基础噪声分析
    print("\n1. 基础噪声分析")
    sim_params = SimulationParameters(
        duration=3.0,
        sample_rate=20000,
        rotation_profile='sine',
        rotation_amplitude=2.0,
        noise_enabled=True,
        disturbances_enabled=True
    )
    
    # 创建系统仿真器
    gyro_system = LaserGyroSystemSimulator(sim_params)
    
    # 运行仿真
    results = gyro_system.simulate()
    
    # 2. 噪声成分分析
    print("\n2. 噪声成分分析")
    time = results['time']
    beat_frequency = results['beat_frequency']
    tia_output = results['tia_output']
    
    # 计算基本噪声指标
    beat_noise_std = np.std(beat_frequency)
    tia_noise_std = np.std(tia_output)
    snr_beat = 20 * np.log10(np.abs(np.mean(beat_frequency)) / beat_noise_std)
    snr_tia = 20 * np.log10(np.abs(np.mean(tia_output)) / tia_noise_std)
    
    print(f"   拍频信号标准差: {beat_noise_std:.6f} Hz")
    print(f"   跨阻放大器输出标准差: {tia_noise_std:.6f} V")
    print(f"   拍频信噪比: {snr_beat:.2f} dB")
    print(f"   跨阻放大器信噪比: {snr_tia:.2f} dB")
    
    # 3. 不同噪声条件对比
    print("\n3. 不同噪声条件对比")
    
    # 无噪声仿真
    no_noise_params = SimulationParameters(
        duration=1.0,
        sample_rate=10000,
        rotation_profile='sine',
        rotation_amplitude=1.0,
        noise_enabled=False,
        disturbances_enabled=False
    )
    
    no_noise_system = LaserGyroSystemSimulator(no_noise_params)
    no_noise_results = no_noise_system.simulate()
    
    no_noise_beat_std = np.std(no_noise_results['beat_frequency'])
    
    print(f"   无噪声条件下拍频标准差: {no_noise_beat_std:.6f} Hz")
    print(f"   有噪声条件下拍频标准差: {beat_noise_std:.6f} Hz")
    print(f"   噪声影响: {beat_noise_std - no_noise_beat_std:.6f} Hz")
    
    # 4. 噪声优化建议
    print("\n4. 噪声优化建议")
    print("   1. 增加采样率可以提高噪声分辨率")
    print("   2. 优化光学设计可以降低光学噪声")
    print("   3. 使用低噪声电子元件可以降低电路噪声")
    print("   4. 增强机械稳定性可以降低环境噪声影响")
    
    print("\n=== 噪声分析演示完成 ===")

def main():
    """
    主函数
    """
    noise_analysis_demo()

if __name__ == "__main__":
    main()
