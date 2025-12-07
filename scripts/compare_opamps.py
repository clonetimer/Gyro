#!/usr/bin/env python3
"""
比较不同运放在激光陀螺电路中的性能
"""

import numpy as np
import matplotlib.pyplot as plt
from src.circuit_level.opamp_models import (
    OpAmpParameters, BehavioralOpAmp, OpAmpComparator,
    PrecisionOpAmp, LowNoiseOpAmp
)
from src.circuit_level.transimpedance import TransimpedanceAmplifier

def main():
    """主函数"""
    print("\n=== 运放性能比较工具 ===")
    
    # 1. 定义运放候选列表
    opamp_candidates = define_opamp_candidates()
    
    # 2. 创建比较器
    comparator = OpAmpComparator()
    for name, params in opamp_candidates.items():
        opamp = BehavioralOpAmp(params)
        comparator.add_opamp(name, opamp)
    
    # 3. 进行各种比较
    print("\n1. 噪声性能比较")
    noise_results = comparator.compare_noise(bandwidth=1e6)
    print_noise_comparison(noise_results)
    
    print("\n2. 失调性能比较")
    offset_results = comparator.compare_offset(temperature_range=(-40, 85))
    print_offset_comparison(offset_results)
    
    # 4. 跨阻放大器性能比较
    print("\n3. 跨阻放大器性能比较")
    tia_results = compare_transimpedance_performance(opamp_candidates)
    
    # 5. 生成综合评分
    print("\n4. 综合评分")
    scores = comparator.overall_score()
    print_overall_scores(scores)
    
    # 6. 绘制比较图表
    print("\n5. 绘制比较图表")
    plot_comparison_charts(noise_results, offset_results, tia_results, scores)
    
    print("\n=== 比较完成 ===")

def define_opamp_candidates():
    """定义运放候选列表"""
    return {
        'ADA4625': OpAmpParameters(
            name="ADA4625",
            manufacturer="Analog Devices",
            type="precision",
            Vos=25e-6,
            dVos_dT=0.1e-6,
            en=0.9e-9,
            en_fc=1,
            GBW=18e6,
            SR=22e6,
            CMRR=120,
            price=8.50
        ),
        'OPA1612': OpAmpParameters(
            name="OPA1612",
            manufacturer="Texas Instruments",
            type="precision",
            Vos=100e-6,
            dVos_dT=0.5e-6,
            en=1.1e-9,
            en_fc=4,
            GBW=10e6,
            SR=16e6,
            CMRR=110,
            price=3.20
        ),
        'LTC6268': OpAmpParameters(
            name="LTC6268",
            manufacturer="Linear Technology",
            type="low_noise",
            Vos=50e-6,
            dVos_dT=0.2e-6,
            en=1.0e-9,
            en_fc=5,
            GBW=16e6,
            SR=33e6,
            CMRR=115,
            price=5.10
        ),
        'TLV2772': OpAmpParameters(
            name="TLV2772",
            manufacturer="Texas Instruments",
            type="general_purpose",
            Vos=500e-6,
            dVos_dT=2.0e-6,
            en=7.0e-9,
            en_fc=100,
            GBW=5.5e6,
            SR=3.5e6,
            CMRR=80,
            price=1.10
        ),
        'AD8675': OpAmpParameters(
            name="AD8675",
            manufacturer="Analog Devices",
            type="precision",
            Vos=15e-6,
            dVos_dT=0.05e-6,
            en=2.8e-9,
            en_fc=10,
            GBW=10e6,
            SR=2.5e6,
            CMRR=120,
            price=4.80
        )
    }

def compare_transimpedance_performance(opamp_candidates):
    """比较运放在跨阻放大器中的性能"""
    results = {}
    
    # 跨阻放大器配置
    tia_config = {
        'Rin': 1e12,  # 输入电阻 (Ω)
        'Rf': 100e3,  # 反馈电阻 (Ω)
        'Cf': 10e-12,  # 反馈电容 (F)
        'C_in': 10e-12,  # 输入电容 (F)
        'temperature': 25.0  # 温度 (°C)
    }
    
    # 频率范围
    f = np.logspace(0, 6, 1000)  # 1Hz到1MHz
    
    for name, params in opamp_candidates.items():
        # 创建跨阻放大器
        tia = TransimpedanceAmplifier(
            params=params,
            Rin=tia_config['Rin'],
            Rf=tia_config['Rf'],
            Cf=tia_config['Cf'],
            C_in=tia_config['C_in'],
            temperature=tia_config['temperature']
        )
        
        # 计算频率响应
        transfer_func = tia.transfer_function(f)
        gain = 20 * np.log10(np.abs(transfer_func))
        phase = np.angle(transfer_func, deg=True)
        
        # 计算相位裕度
        stability = tia.analyze_stability()
        phase_margin = stability['phase_margin']
        
        # 计算噪声
        noise_psd = tia.noise_analysis(f)
        total_noise = np.sqrt(np.trapz(noise_psd, f))
        
        results[name] = {
            'gain': gain,
            'phase': phase,
            'phase_margin': phase_margin,
            'total_noise': total_noise,
            'noise_psd': noise_psd,
            'bandwidth': calculate_3db_bandwidth(f, gain)
        }
    
    return results

def calculate_3db_bandwidth(f, gain):
    """计算-3dB带宽"""
    max_gain = np.max(gain)
    target_gain = max_gain - 3
    
    # 找到第一个低于-3dB的点
    idx = np.where(gain <= target_gain)[0]
    if len(idx) > 0:
        return f[idx[0]]
    else:
        return f[-1]  # 带宽超出频率范围

def print_noise_comparison(results):
    """打印噪声比较结果"""
    print("   运放名称      | 总噪声 (μV) | 噪声密度 (nV/√Hz) | 1/f转折频率 (Hz)")
    print("   " + "-"*60)
    for name, data in results.items():
        print(f"   {name:<14} | {data['total_noise_v']*1e6:>11.3f} | {data['noise_density']*1e9:>17.2f} | {data['flicker_corner']:>17.0f}")

def print_offset_comparison(results):
    """打印失调比较结果"""
    print("   运放名称      | 初始失调 (μV) | 失调漂移 (μV/°C) | 温度范围失调变化 (μV)")
    print("   " + "-"*65)
    for name, data in results.items():
        print(f"   {name:<14} | {data['Vos_initial']*1e6:>13.1f} | {data['Vos_drift']*1e6:>16.2f} | {data['Vos_span']*1e6:>24.1f}")

def print_overall_scores(scores):
    """打印综合评分"""
    print("   运放名称      | 总分 | 噪声评分 | 失调评分 | 带宽评分 | 功耗评分 | 成本评分")
    print("   " + "-"*80)
    for name, data in scores.items():
        total = data['total_score']
        components = data['components']
        print(f"   {name:<14} | {total*100:>4.1f} | {components['noise']*100:>9.1f} | {components['offset']*100:>9.1f} | {components['bandwidth']*100:>9.1f} | {components['power']*100:>9.1f} | {components['cost']*100:>9.1f}")

def plot_comparison_charts(noise_results, offset_results, tia_results, scores):
    """绘制比较图表"""
    # 创建图表目录
    import os
    os.makedirs('results/plots/opamp_comparison', exist_ok=True)
    
    # 1. 噪声比较图
    plt.figure(figsize=(10, 6))
    names = list(noise_results.keys())
    total_noise = [r['total_noise_v']*1e6 for r in noise_results.values()]
    noise_density = [r['noise_density']*1e9 for r in noise_results.values()]
    
    x = np.arange(len(names))
    width = 0.35
    
    plt.bar(x - width/2, total_noise, width, label='总噪声 (μV)')
    plt.bar(x + width/2, noise_density, width, label='噪声密度 (nV/√Hz)')
    plt.xlabel('运放型号')
    plt.ylabel('噪声指标')
    plt.title('运放噪声性能比较')
    plt.xticks(x, names, rotation=45)
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig('results/plots/opamp_comparison/noise_comparison.png', dpi=300)
    
    # 2. 失调比较图
    plt.figure(figsize=(10, 6))
    vos_initial = [r['Vos_initial']*1e6 for r in offset_results.values()]
    vos_span = [r['Vos_span']*1e6 for r in offset_results.values()]
    
    plt.bar(x - width/2, vos_initial, width, label='初始失调 (μV)')
    plt.bar(x + width/2, vos_span, width, label='温度范围失调变化 (μV)')
    plt.xlabel('运放型号')
    plt.ylabel('失调指标')
    plt.title('运放失调性能比较')
    plt.xticks(x, names, rotation=45)
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig('results/plots/opamp_comparison/offset_comparison.png', dpi=300)
    
    # 3. 跨阻放大器带宽和相位裕度比较
    plt.figure(figsize=(10, 6))
    bandwidths = [r['bandwidth']/1e3 for r in tia_results.values()]
    phase_margins = [r['phase_margin'] for r in tia_results.values()]
    
    ax1 = plt.gca()
    ax2 = ax1.twinx()
    
    ax1.bar(x - width/2, bandwidths, width, label='-3dB带宽 (kHz)', color='blue')
    ax2.bar(x + width/2, phase_margins, width, label='相位裕度 (°)', color='red', alpha=0.7)
    
    ax1.set_xlabel('运放型号')
    ax1.set_ylabel('带宽 (kHz)')
    ax2.set_ylabel('相位裕度 (°)')
    plt.title('跨阻放大器性能比较')
    plt.xticks(x, names, rotation=45)
    
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    plt.legend(lines1 + lines2, labels1 + labels2, loc='upper left')
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig('results/plots/opamp_comparison/tia_performance.png', dpi=300)
    
    # 4. 综合评分图
    plt.figure(figsize=(10, 6))
    total_scores = [data['total_score']*100 for data in scores.values()]
    
    plt.bar(names, total_scores, color='green')
    plt.xlabel('运放型号')
    plt.ylabel('综合评分 (0-100)')
    plt.title('运放综合评分')
    plt.xticks(rotation=45)
    plt.ylim(0, 100)
    plt.grid(True, alpha=0.3, axis='y')
    plt.tight_layout()
    plt.savefig('results/plots/opamp_comparison/overall_scores.png', dpi=300)
    
    plt.close('all')
    print("   图表已保存到 results/plots/opamp_comparison/")

if __name__ == "__main__":
    main()
