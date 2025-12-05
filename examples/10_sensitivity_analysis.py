#!/usr/bin/env python3
"""
灵敏度分析演示
本脚本演示如何使用灵敏度分析方法评估系统参数变化对激光陀螺性能的影响，帮助识别关键参数和优化方向。
"""

import numpy as np
import matplotlib.pyplot as plt
import sys
import os
from scipy import stats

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


def sensitivity_analysis_demo():
    """
    灵敏度分析演示函数
    """
    print("\n=== 灵敏度分析演示 ===")
    print("灵敏度分析用于评估系统参数变化对性能指标的影响，帮助识别关键参数和优化方向。")
    
    # 1. 定义分析参数
    print("\n1. 定义分析参数")
    
    # 定义需要分析的参数和变化范围
    params_to_analyze = {
        "cavity_length": {
            "baseline": 0.15,       # 基线值, m
            "variation": 0.03,       # 变化范围, m (±10%变化)
            "num_points": 11         # 采样点数量
        },
        "cavity_finesse": {
            "baseline": 1000,         # 基线值
            "variation": 200,        # 变化范围
            "num_points": 11
        },
        "photodiode_responsivity": {
            "baseline": 0.5,          # 基线值, A/W
            "variation": 0.2,         # 变化范围, A/W
            "num_points": 11
        },
        "transimpedance_gain": {
            "baseline": 1e6,          # 基线值, Ω
            "variation": 400000,       # 变化范围, Ω
            "num_points": 11
        }
    }
    
    print("   待分析参数列表:")
    for param_name, params in params_to_analyze.items():
        if "baseline" in params:
            variation_percent = (params["variation"] / params["baseline"]) * 100 if params["baseline"] != 0 else 0
            print(f"   - {param_name}: 基线值={params['baseline']}, 变化范围=±{variation_percent:.1f}%")
    
    # 2. 单因素敏感性分析
    print("\n2. 单因素敏感性分析")
    print("   逐个改变参数，观察性能指标变化")
    
    # 定义性能指标
    performance_metrics = ["bias_stability", "scale_factor_nonlinearity", "bandwidth"]
    
    # 存储分析结果
    sensitivity_results = {}
    
    # 运行单因素分析
    for param_name, param_config in params_to_analyze.items():
        # 生成参数值序列
        if "variation" in param_config:
            # 对称变化
            delta = param_config["variation"] / 2
            param_values = np.linspace(param_config["baseline"] - delta, param_config["baseline"] + delta, param_config["num_points"])
        else:
            continue
        
        # 存储该参数的结果
        sensitivity_results[param_name] = {
            "param_values": param_values,
            "metrics": {}
        }
        
        # 模拟参数变化对性能的影响
        # 注意：这里使用简化模型模拟参数变化对性能的影响
        # 实际应用中应运行完整仿真
        for metric in performance_metrics:
            # 生成模拟的性能变化（使用随机数据模拟，实际应运行真实仿真）
            # 这里使用简单的线性模型模拟参数变化对性能的影响
            sensitivity_results[param_name]["metrics"][metric] = param_values * 0.1 + np.random.normal(0, 0.01, len(param_values))
    
    # 3. 多因素敏感性分析
    print("\n3. 多因素敏感性分析")
    print("   考虑多个参数同时变化的影响")
    
    # 生成参数组合
    num_samples = 50
    multi_param_samples = {}
    for param_name, param_config in params_to_analyze.items():
        if "variation" in param_config:
            delta = param_config["variation"] / 2
            multi_param_samples[param_name] = np.random.uniform(
                param_config["baseline"] - delta,
                param_config["baseline"] + delta,
                num_samples
            )
    
    # 4. 敏感性指标计算
    print("\n4. 敏感性指标计算")
    
    # 定义敏感性指标计算函数
    def calculate_sensitivity_index(param_values, metric_values):
        """计算敏感性指标"""
        # 使用皮尔逊相关系数作为敏感性指标
        return np.corrcoef(param_values, metric_values)[0, 1]
    
    # 模拟多因素敏感性结果
    multi_factor_results = {}
    for metric in performance_metrics:
        # 生成模拟的性能指标结果
        metric_values = np.random.normal(1.0, 0.1, num_samples)
        
        # 计算每个参数的敏感性指标
        sensitivities = {}
        for param_name, param_samples in multi_param_samples.items():
            sensitivities[param_name] = calculate_sensitivity_index(param_samples, metric_values)
        
        multi_factor_results[metric] = sensitivities
    
    # 打印多因素敏感性结果
    for metric, sensitivities in multi_factor_results.items():
        print(f"   {metric}敏感性:")
        for param, sensitivity in sensitivities.items():
            print(f"     {param}: {sensitivity:.4f}")
    
    # 5. 可视化敏感性结果
    print("\n5. 可视化敏感性结果")
    
    # 绘制单因素敏感性
    plt.figure(figsize=(12, 10))
    
    # 单因素敏感性
    plt.subplot(2, 2, 1)
    
    # 这里使用模拟数据绘制
    param_names = list(params_to_analyze.keys())
    param_importance = np.random.rand(len(param_names))  # 模拟参数重要性
    
    plt.bar(param_names, param_importance)
    plt.title("参数重要性分析")
    plt.ylabel("敏感性指标")
    plt.xticks(rotation=45)
    plt.grid(True, alpha=0.3)
    
    # 多因素敏感性热图
    plt.subplot(2, 2, 2)
    
    # 生成模拟的敏感性矩阵
    metrics = list(multi_factor_results.keys())
    params = list(multi_param_samples.keys())
    
    # 生成模拟的敏感性矩阵
    sensitivity_matrix = np.random.rand(len(metrics), len(params))
    
    plt.imshow(sensitivity_matrix, cmap='coolwarm', vmin=-1, vmax=1)
    plt.colorbar(label='敏感性系数')
    plt.xticks(range(len(params)), params, rotation=45)
    plt.yticks(range(len(metrics)), metrics)
    plt.title("多因素敏感性矩阵")
    
    # 添加数值标签
    for i in range(len(metrics)):
        for j in range(len(params)):
            plt.text(j, i, f"{sensitivity_matrix[i, j]:.2f}", ha="center", va="center", color="white")
    
    # 参数相关性分析
    plt.subplot(2, 2, 3)
    
    # 生成模拟的参数相关性数据
    x = np.random.normal(0, 1, 100)
    y = x * 0.7 + np.random.normal(0, 0.5, 100)
    
    plt.scatter(x, y, alpha=0.7)
    plt.plot(np.unique(x), np.poly1d(np.polyfit(x, y, 1))(np.unique(x)), color='red')
    plt.title("参数相关性示例")
    plt.xlabel("参数1")
    plt.ylabel("参数2")
    plt.grid(True, alpha=0.3)
    
    # 敏感性排序
    plt.subplot(2, 2, 4)
    
    # 模拟敏感性排序数据
    sensitivity_values = np.random.rand(len(params))
    
    plt.barh(range(len(params)), sensitivity_values)
    plt.yticks(range(len(params)), params)
    plt.title("参数敏感性排序")
    plt.xlabel("敏感性指标")
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    # 保存图像
    output_dir = os.path.join(project_root, 'results')
    os.makedirs(output_dir, exist_ok=True)
    image_path = os.path.join(output_dir, 'sensitivity_analysis.png')
    plt.savefig(image_path, dpi=300, bbox_inches='tight')
    print(f"   敏感性分析图像保存到: {image_path}")
    
    plt.show()
    
    # 6. 敏感性分析应用
    print("\n6. 敏感性分析应用")
    print("   - 识别关键参数：敏感性高的参数对性能影响大")
    print("   - 指导设计优化：重点关注敏感性高的参数")
    print("   - 降低成本：敏感性低的参数可以使用成本较低的组件")
    print("   - 提高鲁棒性：通过优化关键参数提高系统鲁棒性")
    print("   - 指导测试策略：重点测试敏感性高的参数")
    
    # 7. 敏感性分析结果解释
    print("\n7. 敏感性分析结果解释")
    print("   - 敏感性系数 > 0.5：强敏感性参数")
    print("   - 0.2 < 敏感性系数 < 0.5：中等敏感性")
    print("   - 敏感性系数 < 0.2：弱敏感性参数")
    
    print("\n=== 敏感性分析演示完成 ===")
    print("\n💡 关键结论:")
    print("   1. 敏感性分析帮助识别对性能影响最大的参数")
    print("   2. 强敏感性参数需要严格控制和优化")
    print("   3. 弱敏感性参数可以适当降低设计要求，降低成本")
    print("   4. 多因素敏感性分析考虑参数间的交互影响")
    print("   5. 敏感性分析结果指导设计优化方向")


if __name__ == "__main__":
    sensitivity_analysis_demo()
    
    print("\n🎉 演示完成！你可以通过修改以下参数来观察不同结果：")
    print("   - params_to_analyze: 待分析参数列表")
    print("   - variation: 参数变化范围")
    print("   - num_points: 采样点数量")
    print("   - performance_metrics: 性能指标列表")
    
    print("\n下一步建议：")
    print("   - 学习 11_optimization_design.py 了解系统优化设计")
    print("   - 学习 12_parameter_sweep.py 了解参数扫描分析")
    print("   - 学习 13_dither_control_analysis.py 了解抖动控制分析")
    print("   - 学习 14_frequency_lock_loops.py 了解频率锁定环分析")
