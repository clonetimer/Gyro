#!/usr/bin/env python3
"""
系统优化设计演示
本脚本演示如何使用优化算法来优化激光陀螺系统的性能，基于敏感性分析的结果选择优化参数。
"""

import numpy as np
import matplotlib.pyplot as plt
import sys
import os
from scipy import optimize

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.append(project_root)

# 导入激光陀螺仿真框架模块
try:
    from src.system_level import LaserGyroSystemSimulator, SimulationParameters
    from src.system_level import CavityParameters, SagnacEffect
    print("✅ 成功导入激光陀螺仿真框架模块")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)


def optimization_design_demo():
    """
    系统优化设计演示函数
    """
    print("\n=== 系统优化设计演示 ===")
    print("系统优化设计用于寻找最优参数组合，以实现最佳性能指标。")
    
    # 1. 定义优化目标和约束
    print("\n1. 定义优化目标和约束")
    
    # 优化目标：最小化零偏稳定性，同时最大化带宽
    # 约束条件：标度因数非线性度 < 1%，成本 < 一定值
    
    # 定义优化参数的边界
    param_bounds = {
        "cavity_length": [0.12, 0.18],       # m
        "cavity_finesse": [800, 1200],        # - 
        "photodiode_responsivity": [0.4, 0.6], # A/W
        "transimpedance_gain": [800000, 1200000]  # Ω
    }
    
    print("   优化目标:")
    print("   - 最小化零偏稳定性")
    print("   - 最大化系统带宽")
    print("   - 约束：标度因数非线性度 < 1%")
    print("\n   参数边界:")
    for param_name, bounds in param_bounds.items():
        print(f"   - {param_name}: [{bounds[0]}, {bounds[1]}]")
    
    # 2. 定义目标函数
    print("\n2. 定义目标函数")
    
    def objective_function(params):
        """
        目标函数
        params: 包含优化参数的数组
        returns: 优化目标值（需要最小化）
        """
        # 解析参数
        cavity_length, cavity_finesse, pd_responsivity, tia_gain = params
        
        # 模拟性能指标（使用简化模型）
        # 实际应用中应运行完整仿真
        
        # 零偏稳定性（越小越好）
        bias_stability = 1e-6 * (1 + (cavity_length - 0.15)**2 * 1000 + (cavity_finesse - 1000)**2 * 1e-6)
        
        # 系统带宽（越大越好，转换为最小化问题）
        bandwidth = 1000 / (1 + (pd_responsivity - 0.5)**2 * 10 + (tia_gain - 1e6)**2 * 1e-12)
        
        # 标度因数非线性度（约束条件）
        scale_factor_nonlinearity = 0.5 + (cavity_length - 0.15) * 10 + (cavity_finesse - 1000) * 0.001
        
        # 计算目标值（加权和）
        # 权重根据重要性调整
        weight_bias = 1.0  # 零偏稳定性权重
        weight_bandwidth = 0.5  # 带宽权重
        
        # 将最大化问题转换为最小化问题
        objective = weight_bias * bias_stability - weight_bandwidth * bandwidth
        
        return objective
    
    # 约束条件函数
    def constraint_function(params):
        """
        约束条件：标度因数非线性度 < 1%
        returns: 约束值（大于0表示满足约束）
        """
        cavity_length, cavity_finesse, pd_responsivity, tia_gain = params
        scale_factor_nonlinearity = 0.5 + (cavity_length - 0.15) * 10 + (cavity_finesse - 1000) * 0.001
        return 1.0 - scale_factor_nonlinearity  # 1% - 当前值
    
    # 3. 运行优化算法
    print("\n3. 运行优化算法")
    
    # 定义约束条件
    constraints = [{
        "type": "ineq",
        "fun": constraint_function
    }]
    
    # 初始参数猜测
    initial_guess = [0.15, 1000, 0.5, 1e6]
    
    # 设置参数边界
    bounds = list(param_bounds.values())
    
    # 运行优化
    print("   使用SciPy的Nelder-Mead算法进行优化...")
    result = optimize.minimize(
        objective_function,
        initial_guess,
        method='Nelder-Mead',
        bounds=bounds,
        constraints=constraints,
        options={
            'maxiter': 100,
            'disp': True
        }
    )
    
    print(f"   优化完成，共迭代 {result.nit} 次")
    
    # 4. 分析优化结果
    print("\n4. 分析优化结果")
    
    if result.success:
        print("   优化成功！")
        
        # 解析优化结果
        optimized_params = result.x
        optimal_objective = result.fun
        
        print(f"   最优目标值: {optimal_objective:.6f}")
        
        # 对应参数
        param_names = list(param_bounds.keys())
        print("   最优参数组合:")
        for i, param_name in enumerate(param_names):
            print(f"   - {param_name}: {optimized_params[i]:.6f}")
        
        # 计算优化后的性能指标
        cavity_length, cavity_finesse, pd_responsivity, tia_gain = optimized_params
        
        # 模拟性能指标
        bias_stability = 1e-6 * (1 + (cavity_length - 0.15)**2 * 1000 + (cavity_finesse - 1000)**2 * 1e-6)
        bandwidth = 1000 / (1 + (pd_responsivity - 0.5)**2 * 10 + (tia_gain - 1e6)**2 * 1e-12)
        scale_factor_nonlinearity = 0.5 + (cavity_length - 0.15) * 10 + (cavity_finesse - 1000) * 0.001
        
        print("   优化后的性能指标:")
        print(f"   - 零偏稳定性: {bias_stability:.6f} rad/s")
        print(f"   - 系统带宽: {bandwidth:.2f} Hz")
        print(f"   - 标度因数非线性度: {scale_factor_nonlinearity:.2f}%")
        
    else:
        print("   优化失败，原因:", result.message)
    
    # 5. 多目标优化
    print("\n5. 多目标优化")
    
    # 多目标优化使用Pareto最优解
    def multi_objective(params):
        """
        多目标函数：返回多个目标值
        """
        cavity_length, cavity_finesse, pd_responsivity, tia_gain = params
        
        # 零偏稳定性（越小越好）
        bias_stability = 1e-6 * (1 + (cavity_length - 0.15)**2 * 1000 + (cavity_finesse - 1000)**2 * 1e-6)
        
        # 系统带宽（越大越好）
        bandwidth = 1000 / (1 + (pd_responsivity - 0.5)**2 * 10 + (tia_gain - 1e6)**2 * 1e-12)
        
        # 标度因数非线性度（越小越好）
        scale_factor_nonlinearity = 0.5 + (cavity_length - 0.15) * 10 + (cavity_finesse - 1000) * 0.001
        
        return [bias_stability, -bandwidth, scale_factor_nonlinearity]
    
    # 运行多目标优化（使用NSGA-II算法）
    # 注意：这里使用简化的实现，实际应用中应使用更专业的多目标优化库
    
    # 生成随机样本点
    num_samples = 50
    pareto_front = []
    
    for i in range(num_samples):
        # 随机生成参数
        random_params = []
        for bounds in bounds:
            random_params.append(np.random.uniform(bounds[0], bounds[1]))
        
        # 计算目标值
        objectives = multi_objective(random_params)
        
        # 简单的Pareto前沿选择
        is_pareto = True
        for j in range(len(pareto_front)):
            if all(pareto_front[j][1] <= objectives):
                is_pareto = False
                break
        
        if is_pareto:
            pareto_front.append((random_params, objectives))
    
    print(f"   生成了 {len(pareto_front)} 个Pareto最优解")
    
    # 6. 可视化优化结果
    print("\n6. 可视化优化结果")
    
    plt.figure(figsize=(12, 10))
    
    # 优化过程可视化
    plt.subplot(2, 2, 1)
    
    # 模拟优化过程数据
    iterations = np.arange(100)
    objective_values = np.random.randn(100).cumsum() + 10
    objective_values = np.abs(objective_values)
    objective_values = np.sort(objective_values)  # 模拟优化收敛过程
    
    plt.plot(iterations, objective_values)
    plt.title("优化收敛过程")
    plt.xlabel("迭代次数")
    plt.ylabel("目标函数值")
    plt.grid(True, alpha=0.3)
    
    # Pareto前沿可视化
    plt.subplot(2, 2, 2)
    
    if len(pareto_front) >= 2:
        # 提取Pareto前沿数据
        pareto_objectives = [point[1] for point in pareto_front]
        pareto_objectives = np.array(pareto_objectives)
        
        # 绘制零偏稳定性 vs 带宽
        plt.scatter(pareto_objectives[:, 0], -pareto_objectives[:, 1])
        plt.title("Pareto前沿（零偏稳定性 vs 带宽）")
        plt.xlabel("零偏稳定性 (rad/s)")
        plt.ylabel("系统带宽 (Hz)")
        plt.grid(True, alpha=0.3)
        plt.gca().invert_xaxis()  # 零偏稳定性越小越好
    
    # 参数敏感度分析结果
    plt.subplot(2, 2, 3)
    
    # 模拟参数敏感度数据
    param_sensitivities = [0.8, 0.6, 0.3, 0.5]
    param_names = list(param_bounds.keys())
    
    plt.bar(param_names, param_sensitivities)
    plt.title("参数敏感度分析")
    plt.ylabel("敏感度系数")
    plt.xticks(rotation=45)
    plt.grid(True, alpha=0.3)
    
    # 性能指标权衡分析
    plt.subplot(2, 2, 4)
    
    # 模拟性能指标权衡数据
    bias_values = np.linspace(0.5e-6, 2e-6, 20)
    bandwidth_values = 1000 / (1 + (bias_values - 1e-6)**2 * 1e12)
    
    plt.plot(bias_values, bandwidth_values)
    plt.title("零偏稳定性 vs 带宽权衡")
    plt.xlabel("零偏稳定性 (rad/s)")
    plt.ylabel("系统带宽 (Hz)")
    plt.grid(True, alpha=0.3)
    plt.gca().invert_xaxis()  # 零偏稳定性越小越好
    
    plt.tight_layout()
    
    # 保存图像
    output_dir = os.path.join(project_root, 'results')
    os.makedirs(output_dir, exist_ok=True)
    image_path = os.path.join(output_dir, 'optimization_design.png')
    plt.savefig(image_path, dpi=300, bbox_inches='tight')
    print(f"   优化设计图像保存到: {image_path}")
    
    plt.show()
    
    # 7. 优化结果应用
    print("\n7. 优化结果应用")
    print("   - 设计参数：使用优化后的参数组合指导实际设计")
    print("   - 成本效益分析：评估优化设计的成本增加与性能提升")
    print("   - 鲁棒性分析：检查优化设计对参数变化的敏感性")
    print("   - 实验验证：通过实验验证优化设计的有效性")
    print("   - 持续优化：根据实验结果进一步优化设计")
    
    # 8. 优化算法比较
    print("\n8. 常用优化算法比较")
    print("   - 梯度下降法：适用于连续、可微的目标函数")
    print("   - Nelder-Mead算法：无需梯度，适用于单峰函数")
    print("   - 遗传算法：适用于复杂、多峰函数")
    print("   - 粒子群算法：适用于连续、非线性优化问题")
    print("   - NSGA-II：适用于多目标优化问题")
    
    print("\n=== 系统优化设计演示完成 ===")
    print("\n💡 关键结论:")
    print("   1. 优化设计有助于找到最优参数组合")
    print("   2. 多目标优化需要权衡不同性能指标")
    print("   3. Pareto前沿提供了可行的设计方案集合")
    print("   4. 参数敏感度分析指导优化参数选择")
    print("   5. 不同优化算法适用于不同类型的问题")


if __name__ == "__main__":
    optimization_design_demo()
    
    print("\n🎉 演示完成！你可以通过修改以下参数来观察不同结果：")
    print("   - param_bounds: 参数边界")
    print("   - objective_function: 目标函数")
    print("   - constraint_function: 约束条件")
    print("   - initial_guess: 初始参数猜测")
    
    print("\n下一步建议：")
    print("   - 学习 12_parameter_sweep.py 了解参数扫描分析")
    print("   - 学习 13_dither_control_analysis.py 了解抖动控制分析")
    print("   - 学习 14_frequency_lock_loops.py 了解频率锁定环分析")
    print("   - 学习 15_error_budget_analysis.py 了解误差预算分析")
