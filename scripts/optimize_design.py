# scripts/optimize_design.py
import numpy as np
from scipy.optimize import differential_evolution
from concurrent.futures import ProcessPoolExecutor

class CircuitOptimizer:
    """电路参数优化器"""
    
    def __init__(self, system_model):
        self.model = system_model
        
    def objective_function(self, x):
        """目标函数：权衡性能与成本"""
        # x = [Rf, Cf, opamp_choice_index, ...]
        Rf, Cf = x[0], x[1]
        
        # 1. 计算性能指标
        phase_margin = self.calculate_phase_margin(Rf, Cf)
        noise = self.calculate_noise(Rf, Cf)
        cost = self.calculate_cost(Rf, Cf, x[2])
        
        # 2. 加权目标函数
        # 最大化相位裕度，最小化噪声和成本
        weight_pm = 1.0
        weight_noise = 0.5
        weight_cost = 0.2
        
        score = (weight_pm * (90 - phase_margin) +  # 相位裕度越接近90越好
                 weight_noise * noise * 1e9 +        # 噪声(nV/√Hz)
                 weight_cost * cost)                 # 成本
        
        return score
    
    def optimize(self):
        """执行优化"""
        bounds = [
            (10e3, 1e6),      # Rf范围
            (1e-12, 100e-12), # Cf范围
            (0, 2),           # 运放选择（离散）
        ]
        
        result = differential_evolution(
            self.objective_function,
            bounds,
            maxiter=100,
            popsize=15,
            disp=True
        )
        
        return result.x, result.fun
    
    def parameter_sweep(self):
        """参数扫描分析"""
        Rf_values = np.logspace(4, 6, 20)  # 10k到1M
        Cf_values = np.logspace(-12, -10, 15)  # 1pF到100pF
        
        results = []
        for Rf in Rf_values:
            for Cf in Cf_values:
                pm = self.calculate_phase_margin(Rf, Cf)
                noise = self.calculate_noise(Rf, Cf)
                results.append((Rf, Cf, pm, noise))
        
        return np.array(results)