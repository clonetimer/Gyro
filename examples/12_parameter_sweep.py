#!/usr/bin/env python3
"""
参数扫描分析演示
本脚本演示如何通过系统地改变一个或多个参数，观察系统性能的变化，帮助理解参数对系统性能的影响。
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
    from src.system_level import LaserGyroSystemSimulator, SimulationParameters
    from src.system_level import CavityParameters, SagnacEffect
    print("✅ 成功导入激光陀螺仿真框架模块")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)


def parameter_sweep_analysis_demo():
    """
    参数扫描分析演示函数
    """
    print("\n=== 参数扫描分析演示 ===")
    print("参数扫描分析用于系统地改变一个或多个参数，观察系统性能的变化。")
    
    # 1. 定义扫描参数
    print("\n1. 定义扫描参数")
    
    # 定义需要扫描的参数
    scan_params = {
        "cavity_length": {
            "start": 0.1,       # 起始值, m
            "end": 0.2,         # 结束值, m
            "num_points": 21    # 采样点数量
        },
        "cavity_finesse": {
            "start": 500,        # 起始值
            "end": 1500,         # 结束值
            "num_points": 21
        },
        "rotation_amplitude": {
            "start": 0,          # 起始值, rad/s
            "end": 20,           # 结束值, rad/s
            "num_points": 21
        }
    }
    
    print("   待扫描参数列表:")
    for param_name, params in scan_params.items():
        print(f"   - {param_name}: 从 {params['start']} 到 {params['end']}, 共 {params['num_points']} 个点")
    
    # 2. 单参数扫描
    print("\n2. 单参数扫描")
    
    # 选择谐振腔长度作为单参数扫描对象
    param_name = "cavity_length"
    param_config = scan_params[param_name]
    
    # 生成参数值序列
    param_values = np.linspace(param_config["start"], param_config["end"], param_config["num_points"])
    
    # 模拟性能指标结果
    # 实际应用中应运行完整仿真
    
    # 零偏稳定性（假设与腔长的关系）
    bias_stability = 1e-6 * (1 + (param_values - 0.15)**2 * 1000)
    
    # 系统带宽（假设与腔长的关系）
    bandwidth = 500 / (1 + (param_values - 0.15)**2 * 500)
    
    # 标度因数非线性度（假设与腔长的关系）
    scale_factor_nonlinearity = 0.5 + (param_values - 0.15) * 10
    
    # 3. 双参数扫描
    print("\n3. 双参数扫描")
    
    # 选择谐振腔长度和精细度作为双参数扫描对象
    param1_name = "cavity_length"
    param2_name = "cavity_finesse"
    
    # 生成参数网格
    param1_values = np.linspace(scan_params[param1_name]["start"], scan_params[param1_name]["end"], 11)
    param2_values = np.linspace(scan_params[param2_name]["start"], scan_params[param2_name]["end"], 11)
    
    # 创建网格
    param1_grid, param2_grid = np.meshgrid(param1_values, param2_values)
    
    # 模拟性能指标结果（零偏稳定性）
    # 实际应用中应运行完整仿真
    performance_grid = 1e-6 * (1 + 
                              (param1_grid - 0.15)**2 * 1000 + 
                              (param2_grid - 1000)**2 * 1e-6)
    
    # 4. 可视化扫描结果
    print("\n4. 可视化扫描结果")
    
    plt.figure(figsize=(15, 12))
    
    # 单参数扫描结果 - 零偏稳定性
    plt.subplot(2, 3, 1)
    plt.plot(param_values, bias_stability)
    plt.title(f"{param_name} 对零偏稳定性的影响")
    plt.xlabel(param_name)
    plt.ylabel("零偏稳定性 (rad/s)")
    plt.grid(True, alpha=0.3)
    
    # 单参数扫描结果 - 系统带宽
    plt.subplot(2, 3, 2)
    plt.plot(param_values, bandwidth)
    plt.title(f"{param_name} 对系统带宽的影响")
    plt.xlabel(param_name)
    plt.ylabel("系统带宽 (Hz)")
    plt.grid(True, alpha=0.3)
    
    # 单参数扫描结果 - 标度因数非线性度
    plt.subplot(2, 3, 3)
    plt.plot(param_values, scale_factor_nonlinearity)
    plt.title(f"{param_name} 对标度因数非线性度的影响")
    plt.xlabel(param_name)
    plt.ylabel("标度因数非线性度 (%)")
    plt.grid(True, alpha=0.3)
    
    # 双参数扫描结果 - 三维表面图
    plt.subplot(2, 3, 4, projection='3d')
    surf = plt.plot_surface(param1_grid, param2_grid, performance_grid, cmap='viridis')
    plt.title(f"{param1_name} 和 {param2_name} 对零偏稳定性的影响")
    plt.xlabel(param1_name)
    plt.ylabel(param2_name)
    plt.zlabel("零偏稳定性 (rad/s)")
    plt.colorbar(surf, shrink=0.5, aspect=5)
    
    # 双参数扫描结果 - 等高线图
    plt.subplot(2, 3, 5)
    contour = plt.contourf(param1_grid, param2_grid, performance_grid, 20, cmap='viridis')
    plt.title(f"{param1_name} 和 {param2_name} 对零偏稳定性的影响")
    plt.xlabel(param1_name)
    plt.ylabel(param2_name)
    plt.colorbar(contour)
    plt.grid(True, alpha=0.3)
    
    # 双参数扫描结果 - 热图
    plt.subplot(2, 3, 6)
    heatmap = plt.imshow(performance_grid, cmap='viridis', 
                       extent=[param1_values[0], param1_values[-1], 
                               param2_values[-1], param2_values[0]])
    plt.title(f"{param1_name} 和 {param2_name} 对零偏稳定性的影响")
    plt.xlabel(param1_name)
    plt.ylabel(param2_name)
    plt.colorbar(heatmap)
    
    plt.tight_layout()
    
    # 保存图像
    output_dir = os.path.join(project_root, 'results')
    os.makedirs(output_dir, exist_ok=True)
    image_path = os.path.join(output_dir, 'parameter_sweep_analysis.png')
    plt.savefig(image_path, dpi=300, bbox_inches='tight')
    print(f"   参数扫描图像保存到: {image_path}")
    
    plt.show()
    
    # 5. 扫描结果分析
    print("\n5. 扫描结果分析")
    
    # 分析单参数扫描结果
    # 找到最佳参数值
    best_param_index = np.argmin(bias_stability)
    best_param_value = param_values[best_param_index]
    best_bias_stability = bias_stability[best_param_index]
    
    print(f"   最佳参数值: {param_name} = {best_param_value}")
    print(f"   对应的零偏稳定性: {best_bias_stability:.6f} rad/s")
    
    # 6. 多参数扫描策略
    print("\n6. 多参数扫描策略")
    print("   - 全因子扫描：遍历所有参数组合，适用于参数数量少的情况")
    print("   - 拉丁超立方采样：适用于参数数量多的情况")
    print("   - 响应面方法：通过拟合多项式模型来近似参数与性能的关系")
    print("   - 正交试验设计：通过正交表减少试验次数")
    
    # 7. 参数扫描应用
    print("\n7. 参数扫描应用")
    print("   - 参数敏感性分析：识别对性能影响大的参数")
    print("   - 优化设计：寻找最优参数组合")
    print("   - 系统特性研究：了解系统在不同参数下的表现")
    print("   - 故障诊断：分析参数变化对系统故障的影响")
    print("   - 设计验证：验证设计在参数变化范围内的鲁棒性")
    
    # 8. 响应面建模
    print("\n8. 响应面建模")
    
    # 使用多项式拟合建立响应面模型
    # 以零偏稳定性与腔长的关系为例
    
    # 生成更多的模拟数据
    x_data = np.linspace(0.1, 0.2, 100)
    y_data = 1e-6 * (1 + (x_data - 0.15)**2 * 1000) + np.random.normal(0, 1e-8, len(x_data))
    
    # 多项式拟合
    poly_order = 2  # 二次多项式
    coeffs = np.polyfit(x_data, y_data, poly_order)
    poly_model = np.poly1d(coeffs)
    
    # 预测结果
    y_pred = poly_model(x_data)
    
    # 绘制结果
    plt.figure(figsize=(12, 6))
    
    plt.scatter(x_data, y_data, label='模拟数据')
    plt.plot(x_data, y_pred, 'r-', label=f'{poly_order}阶多项式拟合', linewidth=2)
    plt.title('响应面建模（零偏稳定性 vs 腔长）')
    plt.xlabel('腔长 (m)')
    plt.ylabel('零偏稳定性 (rad/s)')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # 保存图像
    response_surface_path = os.path.join(output_dir, 'response_surface_modeling.png')
    plt.savefig(response_surface_path, dpi=300, bbox_inches='tight')
    print(f"   响应面模型图像保存到: {response_surface_path}")
    
    plt.show()
    
    print("\n=== 参数扫描分析演示完成 ===")
    print("\n💡 关键结论:")
    print("   1. 参数扫描有助于理解参数对系统性能的影响")
    print("   2. 单参数扫描适用于初步了解参数影响")
    print("   3. 双参数扫描可观察参数间的交互作用")
    print("   4. 响应面建模可以近似参数与性能的关系")
    print("   5. 不同扫描策略适用于不同的应用场景")


if __name__ == "__main__":
    parameter_sweep_analysis_demo()
    
    print("\n🎉 演示完成！你可以通过修改以下参数来观察不同结果：")
    print("   - scan_params: 扫描参数配置")
    print("   - param_name: 单参数扫描对象")
    print("   - poly_order: 响应面多项式阶数")
    
    print("\n下一步建议：")
    print("   - 学习 13_dither_control_analysis.py 了解抖动控制分析")
    print("   - 学习 14_frequency_lock_loops.py 了解频率锁定环分析")
    print("   - 学习 15_error_budget_analysis.py 了解误差预算分析")
    print("   - 学习 16_advanced_circuit_modeling.py 了解高级电路建模")
