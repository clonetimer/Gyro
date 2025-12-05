#!/usr/bin/env python3
"""
高级电路建模演示
本脚本演示激光陀螺中高级电路建模技术，包括非线性电路、温度效应和复杂电子系统建模。
"""

import numpy as np
import matplotlib.pyplot as plt
import sys
import os
from scipy import signal, sparse

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.append(project_root)

# 导入激光陀螺仿真框架模块
try:
    from src.circuit_level import CircuitSimulator, CircuitComponent, SimulationParameters, SimulationType
    print("✅ 成功导入高级电路建模模块")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)


def advanced_circuit_modeling_demo():
    """
    高级电路建模演示函数
    """
    print("\n=== 高级电路建模演示 ===")
    print("高级电路建模用于模拟激光陀螺中复杂的电子电路，包括非线性效应、温度影响和噪声特性。")
    
    # 1. 电路建模基本概念
    print("\n1. 电路建模基本概念")
    print("   - 使用电路元件构建电路模型
   - 应用基尔霍夫定律建立方程
   - 求解电路方程得到电压和电流
   - 考虑非线性效应和温度影响
   - 模拟噪声和干扰")
    
    # 2. 创建电路仿真器
    print("\n2. 创建电路仿真器")
    
    # 创建电路仿真器
    circuit_sim = CircuitSimulator()
    
    print("   电路仿真器创建成功")
    
    # 3. 构建RLC谐振电路
    print("\n3. 构建RLC谐振电路")
    
    # 创建RLC电路元件
    components = [
        CircuitComponent("V1", "voltage_source", [1, 0], {"DC": 5.0, "AC": 1.0}),  # 电压源
        CircuitComponent("R1", "resistor", [1, 2], {"R": 1000}),               # 电阻
        CircuitComponent("L1", "inductor", [2, 3], {"L": 100e-3}),             # 电感
        CircuitComponent("C1", "capacitor", [3, 0], {"C": 1e-6})                 # 电容
    ]
    
    # 添加元件到电路
    for component in components:
        circuit_sim.add_component(component)
    
    print(f"   添加了 {len(components)} 个电路元件")
    print(f"   节点数量: {circuit_sim.node_count}")
    
    # 4. 执行交流频域仿真
    print("\n4. 执行交流频域仿真")
    
    # 创建仿真参数
    ac_params = SimulationParameters(
        type=SimulationType.AC,
        start_freq=10,       # 起始频率, Hz
        stop_freq=10000,     # 终止频率, Hz
        num_points=100       # 采样点数量
    )
    
    # 运行AC仿真
    ac_result = circuit_sim.run_simulation(ac_params)
    
    # 绘制频率响应
    plt.figure(figsize=(12, 8))
    
    # 幅频响应
    plt.subplot(2, 1, 1)
    plt.semilogx(ac_result.frequency, 20 * np.log10(np.abs(ac_result.node_voltages[2])))
    plt.title("RLC串联谐振电路幅频响应")
    plt.ylabel("电压幅度 (dB)")
    plt.grid(True, which="both", alpha=0.3)
    
    # 相频响应
    plt.subplot(2, 1, 2)
    plt.semilogx(ac_result.frequency, np.angle(ac_result.node_voltages[2], deg=True))
    plt.title("RLC串联谐振电路相频响应")
    plt.xlabel("频率 (Hz)")
    plt.ylabel("相位 (°)")
    plt.grid(True, which="both", alpha=0.3)
    
    plt.tight_layout()
    
    # 保存图像
    output_dir = os.path.join(project_root, 'results')
    os.makedirs(output_dir, exist_ok=True)
    rlc_ac_path = os.path.join(output_dir, 'rlc_ac_response.png')
    plt.savefig(rlc_ac_path, dpi=300, bbox_inches='tight')
    print(f"   RLC交流响应图像保存到: {rlc_ac_path}")
    
    plt.show()
    
    # 5. 执行时域瞬态仿真
    print("\n5. 执行时域瞬态仿真")
    
    # 创建瞬态仿真参数
    transient_params = SimulationParameters(
        type=SimulationType.TRANSIENT,
        start_time=0.0,      # 起始时间, s
        stop_time=0.01,      # 终止时间, s
        time_step=1e-7       # 时间步长, s
    )
    
    # 运行瞬态仿真
    transient_result = circuit_sim.run_simulation(transient_params)
    
    # 绘制瞬态响应
    plt.figure(figsize=(12, 6))
    
    plt.plot(transient_result.time, transient_result.node_voltages[2])
    plt.title("RLC串联谐振电路瞬态响应")
    plt.xlabel("时间 (s)")
    plt.ylabel("节点2电压 (V)")
    plt.grid(True, alpha=0.3)
    
    # 保存图像
    rlc_transient_path = os.path.join(output_dir, 'rlc_transient_response.png')
    plt.savefig(rlc_transient_path, dpi=300, bbox_inches='tight')
    print(f"   RLC瞬态响应图像保存到: {rlc_transient_path}")
    
    plt.show()
    
    # 6. 构建跨阻放大器电路
    print("\n6. 构建跨阻放大器电路")
    
    # 清空电路
    circuit_sim.components.clear()
    circuit_sim.nodes.clear()
    circuit_sim.node_count = 0
    
    # 创建跨阻放大器电路元件
    tia_components = [
        CircuitComponent("I1", "current_source", [1, 0], {"DC": 1e-6}),          # 电流源（模拟光电二极管）
        CircuitComponent("Rf", "resistor", [1, 2], {"R": 1e6}),               # 反馈电阻
        CircuitComponent("Cf", "capacitor", [1, 2], {"C": 10e-12}),             # 反馈电容
        CircuitComponent("U1", "opamp", [1, 0, 2], {"Aol": 1e6})                # 运放
    ]
    
    # 添加元件到电路
    for component in tia_components:
        circuit_sim.add_component(component)
    
    print(f"   添加了 {len(tia_components)} 个跨阻放大器元件")
    print(f"   节点数量: {circuit_sim.node_count}")
    
    # 7. 跨阻放大器频率响应
    print("\n7. 跨阻放大器频率响应")
    
    # 运行AC仿真
    tia_ac_result = circuit_sim.run_simulation(ac_params)
    
    # 绘制频率响应
    plt.figure(figsize=(12, 8))
    
    # 幅频响应
    plt.subplot(2, 1, 1)
    plt.semilogx(tia_ac_result.frequency, 20 * np.log10(np.abs(tia_ac_result.node_voltages[2])))
    plt.title("跨阻放大器幅频响应")
    plt.ylabel("电压幅度 (dB)")
    plt.grid(True, which="both", alpha=0.3)
    
    # 相频响应
    plt.subplot(2, 1, 2)
    plt.semilogx(tia_ac_result.frequency, np.angle(tia_ac_result.node_voltages[2], deg=True))
    plt.title("跨阻放大器相频响应")
    plt.xlabel("频率 (Hz)")
    plt.ylabel("相位 (°)")
    plt.grid(True, which="both", alpha=0.3)
    
    plt.tight_layout()
    
    # 保存图像
    tia_ac_path = os.path.join(output_dir, 'tia_ac_response.png')
    plt.savefig(tia_ac_path, dpi=300, bbox_inches='tight')
    print(f"   跨阻放大器交流响应图像保存到: {tia_ac_path}")
    
    plt.show()
    
    # 8. 温度对电路的影响
    print("\n8. 温度对电路的影响")
    
    # 模拟不同温度下的电阻变化
    temperatures = [0, 25, 50, 75, 100]  # °C
    resistance_changes = []
    
    for temp in temperatures:
        # 电阻温度系数
        temp_coeff = 0.00393  # 铜的温度系数
        # 25°C时的基准电阻
        r_ref = 1000
        # 计算不同温度下的电阻值
        r_temp = r_ref * (1 + temp_coeff * (temp - 25))
        resistance_changes.append(r_temp)
    
    # 绘制电阻随温度变化
    plt.figure(figsize=(12, 6))
    
    plt.plot(temperatures, resistance_changes, 'o-')
    plt.title("电阻随温度变化")
    plt.xlabel("温度 (°C)")
    plt.ylabel("电阻值 (Ω)")
    plt.grid(True, alpha=0.3)
    
    # 保存图像
    temp_effect_path = os.path.join(output_dir, 'temperature_effect.png')
    plt.savefig(temp_effect_path, dpi=300, bbox_inches='tight')
    print(f"   温度影响图像保存到: {temp_effect_path}")
    
    plt.show()
    
    # 9. 电路噪声分析
    print("\n9. 电路噪声分析")
    
    # 定义噪声分析函数
    def analyze_circuit_noise(frequencies):
        """分析电路噪声"""
        # 电阻热噪声
        k = 1.38e-23  # 玻尔兹曼常数
        T = 298.15   # 温度, K
        R = 1e6      # 电阻值
        
        # 电阻热噪声功率谱密度
        noise_psd = 4 * k * T * R
        
        return np.full(len(frequencies), noise_psd)
    
    # 频率范围
    noise_freqs = np.logspace(0, 6, 1000)
    
    # 计算噪声
    noise_psd = analyze_circuit_noise(noise_freqs)
    
    # 绘制噪声谱
    plt.figure(figsize=(12, 6))
    
    plt.loglog(noise_freqs, noise_psd)
    plt.title("电阻热噪声功率谱密度")
    plt.xlabel("频率 (Hz)")
    plt.ylabel("噪声功率谱密度 (V²/Hz)")
    plt.grid(True, which="both", alpha=0.3)
    
    # 保存图像
    noise_path = os.path.join(output_dir, 'circuit_noise_spectrum.png')
    plt.savefig(noise_path, dpi=300, bbox_inches='tight')
    print(f"   电路噪声图像保存到: {noise_path}")
    
    plt.show()
    
    # 10. 非线性电路效应
    print("\n10. 非线性电路效应")
    
    # 模拟二极管非线性特性
    def diode_current(voltage, Is=1e-12, Vt=0.025):
        """二极管电流方程"""
        return Is * (np.exp(voltage / Vt) - 1)
    
    # 电压范围
    diode_voltages = np.linspace(-0.5, 0.7, 1000)
    
    # 计算二极管电流
    diode_currents = diode_current(diode_voltages)
    
    # 绘制二极管I-V特性
    plt.figure(figsize=(12, 6))
    
    plt.plot(diode_voltages, diode_currents * 1e6)
    plt.title("二极管I-V特性")
    plt.xlabel("电压 (V)")
    plt.ylabel("电流 (μA)")
    plt.grid(True, alpha=0.3)
    
    # 保存图像
    diode_path = os.path.join(output_dir, 'diode_iv_characteristic.png')
    plt.savefig(diode_path, dpi=300, bbox_inches='tight')
    print(f"   二极管I-V特性图像保存到: {diode_path}")
    
    plt.show()
    
    # 11. 电路优化设计
    print("\n11. 电路优化设计")
    print("   - 带宽优化：调整反馈电容和电阻
   - 噪声优化：选择低噪声元件
   - 稳定性优化：调整相位裕度和增益裕度
   - 温度补偿：添加温度补偿电路
   - 功耗优化：降低静态功耗")
    
    # 12. 高级电路建模技术
    print("\n12. 高级电路建模技术")
    print("   - 模型降阶：简化复杂电路模型
   - 混合信号建模：结合数字和模拟电路
   - 并行仿真：提高大电路仿真效率
   - 统计建模：考虑元件参数的统计分布
   - 电磁兼容性建模：分析电磁干扰")
    
    print("\n=== 高级电路建模演示完成 ===")
    print("\n💡 关键结论:")
    print("   1. 高级电路建模能准确模拟激光陀螺中的复杂电子电路")
    print("   2. 频率响应分析有助于优化电路带宽
   3. 温度效应对电路性能有重要影响")
    print("   4. 噪声分析有助于降低电路噪声
   5. 非线性效应需要特殊处理
   6. 电路优化设计需要平衡多个性能指标")


if __name__ == "__main__":
    advanced_circuit_modeling_demo()
    
    print("\n🎉 演示完成！你可以通过修改以下参数来观察不同结果：")
    print("   - 电路元件参数：电阻、电容、电感值
   - 仿真参数：频率范围、时间步长
   - 温度值：观察温度对电路的影响
   - 运放参数：开环增益、带宽等")
    
    print("\n下一步建议：")
    print("   - 学习 tools_data_generator.py 了解数据生成工具")
    print("   - 学习 tools_result_analyzer.py 了解结果分析工具")
    print("   - 学习 tools_visualizer.py 了解可视化工具")
    print("   - 学习 tools_model_comparator.py 了解模型比较工具")
