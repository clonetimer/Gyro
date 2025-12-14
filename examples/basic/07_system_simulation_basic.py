#!/usr/bin/env python3
"""
完整系统仿真基础演示
本脚本演示如何使用激光陀螺仿真框架进行完整的系统仿真，包括从旋转输入到输出信号的全过程。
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
    from src.system_level.system_simulator import (
        LaserGyroSystemSimulator, SimulationParameters
    )
    print("✅ 成功导入系统级仿真器")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)


def system_simulation_basic_demo():
    """
    完整系统仿真基础演示函数
    """
    print("\n=== 完整系统仿真基础演示 ===")
    print("本演示展示了如何使用激光陀螺仿真框架进行完整的系统仿真，包括从旋转输入到输出信号的全过程。")
    
    # 1. 系统初始化
    print("\n1. 系统初始化")
    
    # 创建仿真参数
    sim_params = SimulationParameters(
        duration=1.0,          # 仿真时长, s
        sample_rate=1e6,        # 采样率, Hz
        temperature=25.0,       # 温度, °C
        rotation_profile="sine",  # 旋转剖面类型
        rotation_amplitude=5.0,  # 旋转幅度, rad/s
        noise_enabled=True,     # 启用噪声
        disturbances_enabled=True  # 启用扰动
    )
    
    # 创建系统仿真器
    gyro_system = LaserGyroSystemSimulator(sim_params)
    
    print(f"   仿真时长: {sim_params.duration} s")
    print(f"   采样率: {sim_params.sample_rate/1e6} MHz")
    print(f"   温度: {sim_params.temperature} °C")
    print(f"   旋转剖面: {sim_params.rotation_profile}")
    print(f"   旋转幅度: {sim_params.rotation_amplitude} rad/s")
    print(f"   噪声启用: {sim_params.noise_enabled}")
    print(f"   扰动启用: {sim_params.disturbances_enabled}")
    
    # 2. 生成旋转剖面
    print("\n2. 生成旋转剖面")
    
    # 生成不同类型的旋转剖面
    rotation_profiles = {
        "阶跃响应": "step",
        "正弦旋转": "sine",
        "斜坡响应": "ramp",
        "随机旋转": "random"
    }
    
    # 绘制不同旋转剖面
    plt.figure(figsize=(12, 10))
    
    for i, (name, profile_type) in enumerate(rotation_profiles.items()):
        # 生成旋转剖面
        rotation = gyro_system.generate_rotation_profile(profile_type)
        
        # 绘制
        plt.subplot(2, 2, i+1)
        plt.plot(gyro_system.time_vector, rotation)
        plt.title(f"旋转剖面: {name}")
        plt.xlabel("时间 (s)")
        plt.ylabel("旋转速率 (rad/s)")
        plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    # 保存图像
    output_dir = os.path.join(project_root, 'results')
    os.makedirs(output_dir, exist_ok=True)
    rotation_image_path = os.path.join(output_dir, 'system_simulation_rotation_profiles.png')
    plt.savefig(rotation_image_path, dpi=300, bbox_inches='tight')
    print(f"   旋转剖面图像保存到: {rotation_image_path}")
    
    plt.show()
    
    # 3. 执行系统仿真
    print("\n3. 执行系统仿真")
    
    # 重置旋转剖面为正弦波
    gyro_system.generate_rotation_profile("sine")
    
    # 执行仿真
    results = gyro_system.simulate()
    
    print(f"   仿真结果包含 {len(results)} 个结果项")
    print(f"   结果项: {list(results.keys())}")
    
    # 4. 仿真结果分析
    print("\n4. 仿真结果分析")
    
    # 绘制主要仿真结果
    plt.figure(figsize=(12, 15))
    
    # 旋转速率
    plt.subplot(5, 1, 1)
    plt.plot(results['time'], results['rotation_rate'])
    plt.title("系统仿真结果 - 旋转速率")
    plt.ylabel("旋转速率 (rad/s)")
    plt.grid(True, alpha=0.3)
    
    # 萨格纳克频移
    plt.subplot(5, 1, 2)
    plt.plot(results['time'], results['frequency_shift'])
    plt.title("系统仿真结果 - 萨格纳克频移")
    plt.ylabel("频移 (Hz)")
    plt.grid(True, alpha=0.3)
    
    # 拍频
    plt.subplot(5, 1, 3)
    plt.plot(results['time'], results['beat_frequency'])
    plt.title("系统仿真结果 - 拍频")
    plt.ylabel("拍频 (Hz)")
    plt.grid(True, alpha=0.3)
    
    # 相位输出
    plt.subplot(5, 1, 4)
    plt.plot(results['time'], results['phase_output'])
    plt.title("系统仿真结果 - 相位输出")
    plt.ylabel("相位 (rad)")
    plt.grid(True, alpha=0.3)
    
    # 累积相位
    plt.subplot(5, 1, 5)
    plt.plot(results['time'], results['accumulated_phase'])
    plt.title("系统仿真结果 - 累积相位")
    plt.xlabel("时间 (s)")
    plt.ylabel("累积相位 (rad)")
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    # 保存图像
    results_image_path = os.path.join(output_dir, 'system_simulation_results.png')
    plt.savefig(results_image_path, dpi=300, bbox_inches='tight')
    print(f"   仿真结果图像保存到: {results_image_path}")
    
    plt.show()
    
    # 5. 性能指标计算
    print("\n5. 性能指标计算")
    
    # 计算性能指标
    metrics = gyro_system.calculate_performance_metrics()
    
    print("   性能指标:")
    for metric_name, value in metrics.items():
        if metric_name == 'bias_stability':
            print(f"   零偏稳定性: {value:.6f} rad/s")
        elif metric_name == 'angle_random_walk':
            print(f"   角度随机游走: {value:.6f} rad/s^0.5")
        elif metric_name == 'scale_factor_nonlinearity':
            print(f"   标度因数非线性度: {value:.4f} %")
        elif metric_name == 'bandwidth':
            print(f"   带宽: {value:.2f} Hz")
        elif metric_name == 'noise_floor':
            print(f"   噪声基底: {value:.6f} rad/s")
        elif metric_name == 'dynamic_range':
            print(f"   动态范围: {value:.2f} rad/s")
        elif metric_name == 'linearity_error':
            print(f"   线性度误差: {value:.6f} rad/s")
        else:
            print(f"   {metric_name}: {value}")
    
    # 绘制性能指标
    plt.figure(figsize=(12, 8))
    
    metric_names = list(metrics.keys())
    metric_values = list(metrics.values())
    
    # 归一化处理（有些指标单位不同，无法直接比较）
    normalized_values = metric_values.copy()
    
    plt.bar(range(len(metrics)), normalized_values)
    plt.xticks(range(len(metrics)), metric_names, rotation=45)
    plt.title("激光陀螺性能指标")
    plt.ylabel("归一化值")
    plt.grid(True, alpha=0.3)
    
    # 保存图像
    metrics_image_path = os.path.join(output_dir, 'system_simulation_metrics.png')
    plt.savefig(metrics_image_path, dpi=300, bbox_inches='tight')
    print(f"   性能指标图像保存到: {metrics_image_path}")
    
    plt.show()
    
    # 6. 系统稳定性分析
    print("\n6. 系统稳定性分析")
    
    # 检查控制结果
    if 'control_results' in results:
        control_results = results['control_results']
        print(f"   控制环路数量: {len(control_results)}")
        
        # 绘制控制结果
        plt.figure(figsize=(12, 8))
        
        for i, (name, result) in enumerate(control_results.items()):
            plt.subplot(2, 1, i+1)
            
            if 'control_signal' in result and 'time' in result:
                plt.plot(result['time'] * 1000, result['control_signal'])
                plt.title(f"控制环路: {name}")
                plt.ylabel("控制信号")
                plt.grid(True, alpha=0.3)
        
        plt.xlabel("时间 (ms)")
        plt.tight_layout()
        
        # 保存图像
        control_image_path = os.path.join(output_dir, 'system_simulation_control.png')
        plt.savefig(control_image_path, dpi=300, bbox_inches='tight')
        print(f"   控制结果图像保存到: {control_image_path}")
        
        plt.show()
    
    # 7. 误差分析
    print("\n7. 误差分析")
    
    # 检查误差预算结果
    if 'error_budget' in results:
        error_budget = results['error_budget']
        print(f"   误差预算包含: {list(error_budget.keys())}")
        
        # 绘制灵敏度分析结果
        if 'sensitivities' in error_budget:
            sensitivities = error_budget['sensitivities']
            
            plt.figure(figsize=(12, 8))
            
            names = list(sensitivities.keys())
            values = list(sensitivities.values())
            
            plt.barh(names, values)
            plt.title("误差源灵敏度分析")
            plt.xlabel("贡献度 (%)")
            plt.grid(True, alpha=0.3)
            
            # 保存图像
            error_image_path = os.path.join(output_dir, 'system_simulation_error_analysis.png')
            plt.savefig(error_image_path, dpi=300, bbox_inches='tight')
            print(f"   误差分析图像保存到: {error_image_path}")
            
            plt.show()
    
    print("\n=== 完整系统仿真基础演示完成 ===")
    print("\n💡 关键结论:")
    print("   1. 系统级仿真整合了激光陀螺的各个子系统")
    print("   2. 不同旋转剖面下的系统响应不同")
    print("   3. 性能指标全面反映了激光陀螺的性能")
    print("   4. 控制环路对系统稳定性至关重要")
    print("   5. 误差分析有助于识别主要误差源")


if __name__ == "__main__":
    system_simulation_basic_demo()
    
    print("\n🎉 演示完成！你可以通过修改以下参数来观察不同结果：")
    print("   - duration: 仿真时长")
    print("   - sample_rate: 采样率")
    print("   - rotation_profile: 旋转剖面类型")
    print("   - rotation_amplitude: 旋转幅度")
    print("   - noise_enabled 和 disturbances_enabled: 噪声和扰动设置")
    
    print("\n下一步建议：")
    print("   - 学习 08_noise_analysis.py 了解噪声分析")
    print("   - 学习 09_monte_carlo_simulation.py 了解蒙特卡洛分析")
    print("   - 学习 10_sensitivity_analysis.py 了解灵敏度分析")
    print("   - 学习 11_optimization_design.py 了解系统优化设计")
