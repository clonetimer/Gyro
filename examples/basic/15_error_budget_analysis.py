#!/usr/bin/env python3
"""
激光陀螺误差预算分析
本脚本介绍激光陀螺系统中的误差预算分析，包括误差源识别、量化、分配和验证。
"""

import numpy as np
import sys
import os
from dataclasses import dataclass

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

@dataclass
class ErrorSource:
    """
    误差源数据类
    """
    name: str
    value: float
    unit: str
    description: str

class ErrorBudgetAnalyzer:
    """
    误差预算分析器
    """
    
    def __init__(self):
        """
        初始化误差预算分析器
        """
        self.error_sources = []
        
    def add_error_source(self, error_source):
        """
        添加误差源
        """
        self.error_sources.append(error_source)
        
    def calculate_total_budget(self):
        """
        计算总误差预算
        """
        return np.sum([es.value for es in self.error_sources])
    
    def generate_report(self):
        """
        生成误差预算报告
        """
        report = "\n=== 误差预算报告 ===\n"
        report += f"总误差预算: {self.calculate_total_budget():.4f}\n"
        report += "\n各误差源明细:\n"
        report += "-" * 50 + "\n"
        for es in self.error_sources:
            report += f"{es.name}: {es.value:.4f} {es.unit} - {es.description}\n"
        return report

def error_budget_analysis_demo():
    """
    误差预算分析演示
    """
    print("\n=== 激光陀螺误差预算分析 ===")
    
    # 1. 误差源识别与量化
    print("\n1. 误差源识别与量化")
    
    # 创建误差预算分析器
    error_budget_analyzer = ErrorBudgetAnalyzer()
    
    # 定义主要误差源
    error_sources = [
        ErrorSource(name='光学噪声', value=0.10, unit='%', description='激光相位和强度噪声'),
        ErrorSource(name='机械噪声', value=0.05, unit='%', description='振动和温度变化噪声'),
        ErrorSource(name='电子噪声', value=0.02, unit='%', description='电路和放大器噪声'),
        ErrorSource(name='控制噪声', value=0.01, unit='%', description='控制回路噪声'),
        ErrorSource(name='校准误差', value=0.03, unit='%', description='系统校准误差')
    ]
    
    # 添加误差源到分析器
    for es in error_sources:
        error_budget_analyzer.add_error_source(es)
    
    # 2. 误差预算计算
    print("\n2. 误差预算计算")
    total_budget = error_budget_analyzer.calculate_total_budget()
    print(f"   总误差预算: {total_budget:.4f}%")
    
    # 生成误差预算报告
    report = error_budget_analyzer.generate_report()
    print(report)
    
    # 3. 误差预算分配
    print("\n3. 误差预算分配")
    
    # 定义系统总误差预算目标
    total_error_target = 0.25  # %
    
    # 误差分配比例
    error_allocation = {
        '光学系统': 0.30,    # 30%
        '机械系统': 0.25,   # 25%
        '电子系统': 0.20,    # 20%
        '控制回路': 0.15,   # 15%
        '校准系统': 0.10     # 10%
    }
    
    # 计算各子系统误差预算
    print("\n各子系统误差预算分配:\n")
    print(f"{'子系统':<15} {'分配比例':<10} {'分配值':<12} {'单位':<5}")
    print("-" * 42)
    
    for subsystem, ratio in error_allocation.items():
        allocation_value = total_error_target * ratio
        print(f"{subsystem:<15} {ratio:<10.1%} {allocation_value:<12.4f} {'%':<5}")
    
    # 4. 误差预算验证
    print("\n4. 误差预算验证")
    
    # 创建仿真参数
    sim_params = SimulationParameters(
        duration=3.0,
        sample_rate=10000,
        rotation_profile='sine',
        rotation_amplitude=1.5,
        noise_enabled=True,
        disturbances_enabled=True
    )
    
    # 创建系统仿真器
    gyro_system = LaserGyroSystemSimulator(sim_params)
    
    # 运行仿真
    results = gyro_system.simulate()
    
    # 计算实际误差
    beat_frequency = results['beat_frequency']
    actual_beat_noise = np.std(beat_frequency)
    actual_beat_mean = np.abs(np.mean(beat_frequency))
    
    # 计算相对误差
    relative_error = (actual_beat_noise / actual_beat_mean) * 100 if actual_beat_mean > 1e-10 else 0
    
    print(f"   仿真结果相对误差: {relative_error:.4f}%")
    print(f"   误差预算目标: {total_error_target:.4f}%")
    print(f"   误差预算是否满足: {'✅ 满足' if relative_error <= total_error_target else '❌ 不满足'}")
    
    # 5. 优化建议
    print("\n5. 优化建议")
    print("   1. 优化光学设计，降低激光相位噪声")
    print("   2. 增强机械结构，提高温度稳定性")
    print("   3. 使用低噪声电子元件，优化放大器设计")
    print("   4. 改进控制算法，提高控制精度")
    print("   5. 定期校准系统，降低校准误差")
    
    print("\n=== 误差预算分析完成 ===")

def main():
    """
    主函数
    """
    error_budget_analysis_demo()

if __name__ == "__main__":
    main()
