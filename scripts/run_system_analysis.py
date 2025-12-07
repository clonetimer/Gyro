# scripts/run_system_sim.py
import numpy as np
import matplotlib.pyplot as plt
from src.system_level.control_loops import ControlLoop
from src.circuit_level.opamp_models import OpAmpParameters, TransimpedanceAmplifier
from src.simulation.monte_carlo import MonteCarloAnalyzer

def main():
    # ========== 1. 配置参数 ==========
    system_specs = {
        'bias_stability': 0.01,  # 零偏稳定性 (°/h)
        'angle_random_walk': 0.001,  # 角随机游走 (°/√h)
        'bandwidth': 100,  # 带宽 (Hz)
    }
    
    # 运放选择（可创建多个候选）
    opamp_candidates = {
        'premium': OpAmpParameters(
            name="ADA4625",
            Vn=0.9e-9,
            Vos=25e-6,
            dVos_dT=0.1e-6,
            GBW=18e6,
            price=8.50
        ),
        'standard': OpAmpParameters(
            name="OPA1612",
            Vn=1.1e-9,
            Vos=100e-6,
            dVos_dT=0.5e-6,
            GBW=10e6,
            price=3.20
        ),
        'economy': OpAmpParameters(
            name="TLV2772",
            Vn=7e-9,
            Vos=500e-6,
            dVos_dT=2e-6,
            GBW=5.5e6,
            price=1.10
        )
    }
    
    # ========== 2. 构建系统模型 ==========
    system_models = {}
    for name, params in opamp_candidates.items():
        # 创建跨阻放大器实例
        tia = TransimpedanceAmplifier(
            Rf=100e3,
            Cf=10e-12,
            opamp_params=params
        )
        
        # 创建控制环路
        control = ControlLoop(params.__dict__)
        
        system_models[name] = {
            'tia': tia,
            'control': control,
            'params': params
        }
    
    # ========== 3. 频域分析 ==========
    f = np.logspace(1, 7, 1000)  # 10Hz到10MHz
    
    plt.figure(figsize=(12, 8))
    
    for name, model in system_models.items():
        tia = model['tia']
        
        # 计算频率响应
        response = tia.frequency_response(f)
        gain = 20*np.log10(np.abs(response))
        phase = np.angle(response, deg=True)
        
        plt.subplot(2, 1, 1)
        plt.semilogx(f, gain, label=f"{name} ({model['params'].name})")
        
        plt.subplot(2, 1, 2)
        plt.semilogx(f, phase, label=f"{name}")
    
    plt.subplot(2, 1, 1)
    plt.title('Transimpedance Amplifier Frequency Response')
    plt.ylabel('Gain (dBΩ)')
    plt.grid(True, which="both", ls="--")
    plt.legend()
    
    plt.subplot(2, 1, 2)
    plt.ylabel('Phase (degrees)')
    plt.xlabel('Frequency (Hz)')
    plt.grid(True, which="both", ls="--")
    plt.legend()
    
    plt.tight_layout()
    
    # ========== 4. 噪声分析 ==========
    plt.figure(figsize=(10, 6))
    
    for name, model in system_models.items():
        tia = model['tia']
        noise_density = tia.total_output_noise(f, detector_capacitance=10e-12)
        
        plt.loglog(f, noise_density, label=f"{name}")
    
    plt.title('Output Noise Spectral Density')
    plt.xlabel('Frequency (Hz)')
    plt.ylabel('Noise (V/√Hz)')
    plt.grid(True, which="both", ls="--")
    plt.legend()
    
    # ========== 5. 蒙特卡洛分析 ==========
    mc = MonteCarloAnalyzer()
    
    # 定义参数分布
    distributions = {
        'Rf': ('normal', 100e3, 0.01),  # 1%公差
        'Cf': ('normal', 10e-12, 0.05),  # 5%公差
        'Vos': ('uniform', 0, 200e-6),  # 均匀分布
    }
    
    # 运行蒙特卡洛
    results = mc.analyze(
        system_func=lambda params: evaluate_system(params),
        distributions=distributions,
        n_runs=1000
    )
    
    # 绘制统计结果
    mc.plot_results(results)
    
    # ========== 6. 性能对比表格 ==========
    print("\n" + "="*60)
    print("LASER GYRO CONTROL CIRCUIT PERFORMANCE COMPARISON")
    print("="*60)
    
    performance_data = []
    for name, model in system_models.items():
        perf = evaluate_performance(model)
        perf['name'] = name
        perf['price'] = model['params'].price
        performance_data.append(perf)
    
    # 打印表格
    print(f"{'Config':<12} {'Bias (°/h)':<15} {'ARW (°/√h)':<15} {'PM (°)':<10} {'Cost':<10}")
    print("-"*60)
    for p in performance_data:
        print(f"{p['name']:<12} {p['bias']:<15.4f} {p['arw']:<15.6f} "
              f"{p['phase_margin']:<10.1f} ${p['price']:<9.2f}")
    
    # ========== 7. 导出报告 ==========
    generate_report(system_models, performance_data)
    
    plt.show()

def evaluate_system(params):
    """评估系统性能的函数，用于蒙特卡洛分析"""
    # 这里实现具体的性能评估逻辑
    Rf, Cf, Vos = params
    # 计算关键指标
    bias_stability = calculate_bias_stability(Vos)
    noise = calculate_noise(Rf, Cf)
    return {
        'bias': bias_stability,
        'noise': noise
    }

def evaluate_performance(model):
    """评估单个配置的性能"""
    # 简化的性能评估
    return {
        'bias': model['params'].dVos_dT * 1000,  # 简化估计
        'arw': model['params'].Vn * 1e9,  # 简化估计
        'phase_margin': model['tia'].phase_margin
    }

def generate_report(models, performance):
    """生成详细设计报告"""
    import json
    from datetime import datetime
    
    report = {
        'timestamp': datetime.now().isoformat(),
        'system_specs': system_specs,
        'component_analysis': {},
        'recommendations': []
    }
    
    # 分析结果，给出建议
    best_perf = min(performance, key=lambda x: x['bias'])
    best_value = min(performance, key=lambda x: x['bias']/x['price'])
    
    report['recommendations'].append({
        'best_performance': best_perf['name'],
        'best_value': best_value['name'],
        'rationale': '基于零偏稳定性和成本的综合考虑'
    })
    
    # 保存报告
    with open('design_report.json', 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"\nReport saved to 'design_report.json'")

if __name__ == "__main__":
    main()