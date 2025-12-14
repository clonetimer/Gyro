#!/usr/bin/env python3
"""
萨格纳克效应演示
本脚本专注于演示激光陀螺的核心物理效应——萨格纳克效应，展示旋转速率与频移/相位差的关系。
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
    from src.system_level import CavityParameters, SagnacEffect
    print("✅ 成功导入激光陀螺仿真框架模块")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)


def sagnac_effect_demo():
    """
    萨格纳克效应演示函数
    """
    print("\n=== 萨格纳克效应演示 ===")
    print("萨格纳克效应是激光陀螺的核心物理效应，当环形光路旋转时，两束相向传播的光会产生相位差。")
    
    # 1. 创建谐振腔参数
    print("\n1. 创建谐振腔参数")
    cavity_params = CavityParameters(
        length=0.15,          # 腔长, m
        perimeter=0.6,        # 周长, m
        area=0.028,           # 面积, m²
        wavelength=632.8e-9,  # 波长, m
        finesse=1000          # 精细度
    )
    
    # 创建萨格纳克效应计算器
    sagnac = SagnacEffect(cavity_params)
    
    print(f"   腔长: {cavity_params.length} m")
    print(f"   面积: {cavity_params.area} m²")
    print(f"   波长: {cavity_params.wavelength} m")
    print(f"   标度因数: {sagnac.scale_factor():.2f} Hz/(rad/s)")
    
    # 2. 旋转速率与频移的关系
    print("\n2. 旋转速率与萨格纳克频移的关系")
    
    # 生成不同旋转速率
    rotation_rates = np.linspace(0, 200, 1000)  # 0 到 200 rad/s
    freq_shifts = np.zeros_like(rotation_rates)
    phase_diffs = np.zeros_like(rotation_rates)
    
    # 计算频移和相位差
    sample_time = 1e-6  # 1 μs
    for i, rate in enumerate(rotation_rates):
        freq_shifts[i] = sagnac.frequency_shift(rate)
        phase_diffs[i] = sagnac.phase_shift(rate, sample_time)
    
    print(f"   旋转速率范围: 0 到 {rotation_rates[-1]} rad/s")
    print(f"   频移范围: {freq_shifts.min():.2f} 到 {freq_shifts.max():.2f} Hz")
    print(f"   相位差范围: {phase_diffs.min():.6f} 到 {phase_diffs.max():.6f} rad")
    
    # 3. 绘制旋转速率与频移的关系
    print("\n3. 绘制旋转速率与频移的关系")
    
    plt.figure(figsize=(12, 8))
    
    # 创建子图并应用统一的美化设置
    axes = []
    
    # 子图1: 旋转速率 vs 频移
    ax1 = plt.subplot(2, 2, 1)
    axes.append(ax1)
    ax1.plot(rotation_rates, freq_shifts, linewidth=2, color='blue')
    ax1.set_title('旋转速率与萨格纳克频移的关系')
    ax1.set_xlabel('旋转速率 (rad/s)')
    ax1.set_ylabel('萨格纳克频移 (Hz)')
    ax1.grid(True, color='black')
    
    # 子图2: 旋转速率 vs 相位差
    ax2 = plt.subplot(2, 2, 2)
    axes.append(ax2)
    ax2.plot(rotation_rates, phase_diffs, linewidth=2, color='red')
    ax2.set_title('旋转速率与相位差的关系')
    ax2.set_xlabel('旋转速率 (rad/s)')
    ax2.set_ylabel('相位差 (rad)')
    ax2.grid(True, color='black')
    
    # 4. 不同旋转曲线下的频移
    print("\n4. 不同旋转曲线下的频移")
    
    # 生成时间向量
    duration = 1.0  # 1秒
    sample_rate = 1000  # 1kHz采样率
    time = np.linspace(0, duration, int(duration * sample_rate))
    
    # 生成不同的旋转曲线
    rotation_curves = {
        '恒定旋转': 50 * np.ones_like(time),  # 50 rad/s 恒定旋转
        '正弦波动': 50 * np.sin(2 * np.pi * 2 * time),  # 2Hz正弦波，幅度50 rad/s
        '三角波': 50 * (2 * np.abs(2 * (time - np.floor(time + 0.5))) - 1),  # 三角波，幅度50 rad/s
        '锯齿波': 50 * (2 * (time - np.floor(time)) - 1)  # 锯齿波，幅度50 rad/s
    }
    
    # 子图3: 不同旋转曲线
    ax3 = plt.subplot(2, 2, 3)
    axes.append(ax3)
    for name, curve in rotation_curves.items():
        ax3.plot(time, curve, label=name, linewidth=1.5)
    ax3.set_title('不同类型的旋转曲线')
    ax3.set_xlabel('时间 (s)')
    ax3.set_ylabel('旋转速率 (rad/s)')
    ax3.grid(True, color='black')
    ax3.legend()
    
    # 子图4: 对应的频移曲线
    ax4 = plt.subplot(2, 2, 4)
    axes.append(ax4)
    for name, curve in rotation_curves.items():
        # 计算频移
        curve_freq_shifts = np.zeros_like(curve)
        for i, rate in enumerate(curve):
            curve_freq_shifts[i] = sagnac.frequency_shift(rate)
        ax4.plot(time, curve_freq_shifts, label=name, linewidth=1.5)
    ax4.set_title('对应的萨格纳克频移曲线')
    ax4.set_xlabel('时间 (s)')
    ax4.set_ylabel('频移 (Hz)')
    ax4.grid(True, color='black')
    ax4.legend()
    
    # 为每个子图应用统一的美化设置
    for ax in axes:
        # 添加完整的四周图框
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color('black')
            spine.set_linewidth(1)
        
        # 设置纯白色背景
        ax.set_facecolor('white')
    
    plt.tight_layout()
    
    # 保存图像
    output_dir = os.path.join(project_root, 'results')
    os.makedirs(output_dir, exist_ok=True)
    image_path = os.path.join(output_dir, '03_sagnac_effect_demo.png')
    plt.savefig(image_path, dpi=300, bbox_inches='tight')
    print(f"   图像保存到: {image_path}")
    
    plt.show()
    
    # 5. 萨格纳克效应公式验证
    print("\n5. 萨格纳克效应公式验证")
    
    # 使用萨格纳克公式手动计算
    manual_freq_shifts = (4 * cavity_params.area * rotation_rates) / (cavity_params.wavelength * cavity_params.perimeter)
    
    # 比较计算结果
    max_diff = np.max(np.abs(freq_shifts - manual_freq_shifts))
    avg_diff = np.mean(np.abs(freq_shifts - manual_freq_shifts))
    
    print(f"   公式计算与框架计算的最大差异: {max_diff:.6f} Hz")
    print(f"   公式计算与框架计算的平均差异: {avg_diff:.6f} Hz")
    
    # 使用numpy的allclose进行更合理的浮点数比较
    is_consistent = np.allclose(freq_shifts, manual_freq_shifts)
    print(f"   验证结果: {'✅ 一致' if is_consistent else '❌ 不一致'}")
    
    # 6. 标度因数的影响因素
    print("\n6. 标度因数的影响因素")
    
    # 不同面积对萨格纳克效应的影响
    areas = np.linspace(0.01, 0.1, 10)  # 面积范围: 0.01 到 0.1 m²
    scale_factors_area = []
    
    for area in areas:
        # 创建新的腔参数
        area_cavity = CavityParameters(
            length=0.15,
            perimeter=0.6,
            area=area,
            wavelength=632.8e-9,
            finesse=1000
        )
        area_sagnac = SagnacEffect(area_cavity)
        scale_factors_area.append(area_sagnac.scale_factor())
    
    # 不同波长对萨格纳克效应的影响
    wavelengths = np.linspace(300e-9, 1000e-9, 10)  # 波长范围: 300 nm 到 1000 nm
    scale_factors_wavelength = []
    
    for wavelength in wavelengths:
        # 创建新的腔参数
        wavelength_cavity = CavityParameters(
            length=0.15,
            perimeter=0.6,
            area=0.028,
            wavelength=wavelength,
            finesse=1000
        )
        wavelength_sagnac = SagnacEffect(wavelength_cavity)
        scale_factors_wavelength.append(wavelength_sagnac.scale_factor())
    
    # 绘制影响因素
    plt.figure(figsize=(12, 5))
    
    # 创建子图并应用统一的美化设置
    axes2 = []
    
    # 子图1: 面积对标度因数的影响
    ax5 = plt.subplot(1, 2, 1)
    axes2.append(ax5)
    ax5.plot(areas, scale_factors_area, 'o-', linewidth=2, color='green')
    ax5.set_title('面积对标度因数的影响')
    ax5.set_xlabel('谐振腔面积 (m2)')
    ax5.set_ylabel('标度因数 (Hz/(rad/s))')
    ax5.grid(True, color='black')
    
    # 子图2: 波长对标度因数的影响
    ax6 = plt.subplot(1, 2, 2)
    axes2.append(ax6)
    ax6.plot(wavelengths * 1e9, scale_factors_wavelength, 'o-', linewidth=2, color='purple')
    ax6.set_title('波长对标度因数的影响')
    ax6.set_xlabel('激光波长 (nm)')
    ax6.set_ylabel('标度因数 (Hz/(rad/s))')
    ax6.grid(True, color='black')
    
    # 为每个子图应用统一的美化设置
    for ax in axes2:
        # 添加完整的四周图框
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color('black')
            spine.set_linewidth(1)
        
        # 设置纯白色背景
        ax.set_facecolor('white')
    
    plt.tight_layout()
    
    # 保存图像
    factors_image_path = os.path.join(output_dir, '03_sagnac_factors_demo.png')
    plt.savefig(factors_image_path, dpi=300, bbox_inches='tight')
    print(f"   影响因素图像保存到: {factors_image_path}")
    
    plt.show()
    
    print("\n=== 萨格纳克效应演示完成 ===")
    print("\n💡 关键结论:")
    print("   1. 萨格纳克频移与旋转速率成正比关系")
    print("   2. 标度因数与谐振腔面积成正比，与激光波长成反比")
    print("   3. 不同旋转曲线下的频移特性不同")
    print("   4. 萨格纳克效应是激光陀螺测量旋转的物理基础")


if __name__ == "__main__":
    sagnac_effect_demo()
    
    print("\n🎉 演示完成！你可以通过修改以下参数来观察不同结果：")
    print("   - cavity_params.area: 谐振腔面积")
    print("   - cavity_params.wavelength: 激光波长")
    print("   - rotation_rates: 旋转速率范围")
    print("   - duration 和 sample_rate: 时间参数")
    
    print("\n下一步建议：")
    print("   - 学习 04_photodiode_model.py 了解光电转换过程")
    print("   - 学习 05_transimpedance_amplifier.py 了解跨阻放大器")
    print("   - 学习 06_control_loops_basics.py 了解控制环路基础")
