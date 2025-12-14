#!/usr/bin/env python3
"""
激光陀螺仿真入门演示
这是一个最基本的激光陀螺仿真示例，展示了核心模块的导入和使用方法。
"""

import numpy as np
import sys
import os
import matplotlib.pyplot as plt

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.append(project_root)

# 导入激光陀螺仿真框架核心模块
try:
    from src.system_level import CavityParameters, SagnacEffect
    print("✅ 成功导入激光陀螺仿真框架核心模块")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)


def hello_gyro():
    """
    激光陀螺入门演示函数
    """
    print("\n=== 激光陀螺仿真入门演示 ===")
    
    # 1. 创建谐振腔参数
    print("\n1. 创建谐振腔参数")
    cavity_params = CavityParameters(
        length=0.15,          # 腔长, m
        perimeter=0.6,        # 周长, m
        area=0.028,           # 面积, m²
        wavelength=632.8e-9,  # 波长, m
        finesse=1000          # 精细度
    )
    
    print(f"   腔长: {cavity_params.length} m")
    print(f"   周长: {cavity_params.perimeter} m")
    print(f"   面积: {cavity_params.area} m²")
    print(f"   波长: {cavity_params.wavelength} m")
    print(f"   精细度: {cavity_params.finesse}")
    
    # 2. 创建萨格纳克效应计算器
    print("\n2. 创建萨格纳克效应计算器")
    sagnac = SagnacEffect(cavity_params)
    
    # 3. 计算标度因数
    scale_factor = sagnac.scale_factor()
    print(f"   标度因数: {scale_factor:.2f} Hz/(rad/s)")
    print(f"   物理意义: 每弧度每秒的旋转会产生 {scale_factor:.2f} Hz 的频移")
    
    # 4. 模拟不同旋转速率下的频移
    print("\n3. 模拟不同旋转速率下的频移")
    
    # 旋转速率列表 (rad/s)
    rotation_rates = [0, 1, 10, 100, 1000]
    
    print("   旋转速率 (rad/s) | 萨格纳克频移 (Hz) | 拍频 (Hz)")
    print("   " + "-" * 65)
    
    for rate in rotation_rates:
        # 计算萨格纳克频移
        freq_shift = sagnac.frequency_shift(rate)
        
        # 计算拍频（添加偏置频率）
        bias_freq = 1000  # 1 kHz 偏置频率
        beat_freq = sagnac.beat_frequency(rate, bias_freq)
        
        print(f"   {rate:^20} | {freq_shift:^23.4f} | {beat_freq:^10.4f}")
    
    # 5. 计算相位差
    print("\n4. 计算相位差")
    
    # 采样时间
    sample_time = 1e-6  # 1 μs
    
    for rate in rotation_rates:
        phase_shift = sagnac.phase_shift(rate, sample_time)
        print(f"   旋转速率 {rate} rad/s 时，{sample_time} s 内的相位差: {phase_shift:.6f} rad")
    
    # 6. 简单的旋转曲线
    print("\n5. 生成简单的旋转曲线")
    
    # 生成时间向量
    duration = 1.0  # 1秒
    sample_rate = 1000  # 1kHz采样率
    time = np.linspace(0, duration, int(duration * sample_rate))
    
    # 生成旋转速率曲线（正弦波）
    rotation_curve = 10 * np.sin(2 * np.pi * 2 * time)  # 2Hz正弦波，幅度10 rad/s
    
    # 计算对应的频移
    freq_shifts = sagnac.frequency_shift(rotation_curve)
    
    print(f"   生成了 {len(time)} 个时间点的旋转曲线")
    print(f"   旋转速率范围: {np.min(rotation_curve):.2f} 到 {np.max(rotation_curve):.2f} rad/s")
    print(f"   频移范围: {np.min(freq_shifts):.2f} 到 {np.max(freq_shifts):.2f} Hz")
    
    # 7. 可视化结果
    print("\n6. 可视化结果")
    visualize_results(cavity_params, sagnac, rotation_curve, freq_shifts, time)
    
    print("\n=== 演示完成 ===")
    print("\n🎉 恭喜！你已经成功运行了第一个激光陀螺仿真演示。")
    print("\n后续学习建议:")
    print("   1. 尝试修改谐振腔参数，观察结果变化")
    print("   2. 查看02_cavity_basics.py了解更多谐振腔知识")
    print("   3. 学习03_sagnac_effect_demo.py掌握萨格纳克效应")


def visualize_results(cavity_params, sagnac, rotation_curve, freq_shifts, time):
    """
    可视化萨格纳克效应结果
    
    参数:
    cavity_params: 谐振腔参数对象
    sagnac: 萨格纳克效应计算器
    rotation_curve: 旋转速率曲线
    freq_shifts: 频移结果
    time: 时间向量
    """
    # 创建结果目录
    results_dir = os.path.join(project_root, 'results')
    os.makedirs(results_dir, exist_ok=True)
    
    print("   正在生成可视化结果...")
    
    # 使用更简洁的图形设置
    fig, axes = plt.subplots(3, 1, figsize=(10, 12))
    
    # 为每个子图应用统一的美化设置
    for ax in axes:
        # 添加完整的四周图框
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color('black')
            spine.set_linewidth(1)
        
        # 设置纯白色背景
        ax.set_facecolor('white')
        
    # 子图1: 旋转速率曲线
    axes[0].plot(time, rotation_curve)
    axes[0].set_title('旋转速率曲线')
    axes[0].set_xlabel('时间 (s)')
    axes[0].set_ylabel('旋转速率 (rad/s)')
    axes[0].grid(True, color='black')
    
    # 子图2: 萨格纳克频移曲线
    axes[1].plot(time, freq_shifts, 'r')
    axes[1].set_title('萨格纳克频移曲线')
    axes[1].set_xlabel('时间 (s)')
    axes[1].set_ylabel('频移 (Hz)')
    axes[1].grid(True, color='black')
    
    # 子图3: 旋转速率与频移关系
    axes[2].scatter(rotation_curve, freq_shifts, s=10, alpha=0.6)
    axes[2].set_title('旋转速率与频移关系')
    axes[2].set_xlabel('旋转速率 (rad/s)')
    axes[2].set_ylabel('频移 (Hz)')
    axes[2].grid(True, color='black')
    
    # 自动调整布局
    plt.tight_layout()
    
    # 保存图像
    image_path = os.path.join(results_dir, '01_hello_gyro_visualization.png')
    plt.savefig(image_path, dpi=300, bbox_inches='tight')
    print(f"   可视化结果已保存到: {image_path}")
    
    # 显示图像
    plt.show()

if __name__ == "__main__":
    # 运行演示
    hello_gyro()
