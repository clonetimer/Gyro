"""
误差预算分析
==========

分析激光陀螺的误差来源和分配。
"""

import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
import yaml

@dataclass
class ErrorSource:
    """误差源定义"""
    name: str
    category: str  # 'optical', 'electronic', 'thermal', 'mechanical'
    distribution: str  # 'gaussian', 'uniform', 'triangular'
    mean: float
    std: float
    units: str
    description: str = ""
    
class ErrorBudgetAnalyzer:
    """误差预算分析器"""
    
    def __init__(self, system_specs_file: str = None):
        # 获取当前模块所在目录
        import os
        import sys
        module_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(module_dir)))
        
        # 默认配置文件路径
        if system_specs_file is None:
            system_specs_file = os.path.join(project_root, 'config', 'system_specs.yaml')
        
        try:
            with open(system_specs_file, 'r', encoding='utf-8') as f:
                self.specs = yaml.safe_load(f)
        except FileNotFoundError:
            # 如果文件不存在，使用默认配置
            self.specs = {
                "system": {
                    "name": "LaserGyro",
                    "version": "1.0.0",
                    "description": "Laser Gyroscope Simulation System"
                }
            }
        except Exception as e:
            # 其他异常，使用默认配置
            self.specs = {
                "system": {
                    "name": "LaserGyro",
                    "version": "1.0.0",
                    "description": "Laser Gyroscope Simulation System"
                }
            }
        
        self.error_sources = []
        self.allocations = {}
        
    def add_error_source(self, source: ErrorSource):
        """添加误差源"""
        self.error_sources.append(source)
        
    def load_allocation(self, allocation: Dict[str, float]):
        """加载误差分配"""
        self.allocations = allocation
        
    def rss_error(self) -> float:
        """计算RSS（平方和的平方根）误差"""
        variances = [source.std**2 for source in self.error_sources]
        total_variance = np.sum(variances)
        return np.sqrt(total_variance)
    
    def worst_case_error(self) -> float:
        """计算最坏情况误差"""
        abs_errors = [abs(source.mean) + 3*source.std for source in self.error_sources]
        return np.sum(abs_errors)
    
    def monte_carlo_analysis(
        self, n_samples: int = 10000, rng=None, seed: Optional[int] = None
    ) -> Dict:
        """Monte-Carlo analysis with stable independent RNG streams per source."""
        if rng is not None and seed is not None:
            raise ValueError("rng 和 seed 不能同时指定")
        if seed is not None:
            child_sequences = np.random.SeedSequence(seed).spawn(len(self.error_sources))
            source_rngs = [np.random.default_rng(child) for child in child_sequences]
        elif rng is not None:
            # Preserve the caller-supplied Generator contract for legacy users.
            source_rngs = [rng] * len(self.error_sources)
        else:
            source_rngs = [np.random] * len(self.error_sources)
        samples = {}

        for source, random_source in zip(self.error_sources, source_rngs):
            if source.distribution == 'gaussian':
                samples[source.name] = random_source.normal(source.mean, source.std, n_samples)
            elif source.distribution == 'uniform':
                a = source.mean - np.sqrt(3)*source.std
                b = source.mean + np.sqrt(3)*source.std
                samples[source.name] = random_source.uniform(a, b, n_samples)
            elif source.distribution == 'triangular':
                samples[source.name] = random_source.triangular(
                    source.mean - np.sqrt(6)*source.std,
                    source.mean,
                    source.mean + np.sqrt(6)*source.std,
                    n_samples
                )
        
        # 计算总误差（假设线性组合）
        total_error = np.zeros(n_samples)
        for name, sample in samples.items():
            total_error += sample
            
        # 统计结果
        stats = {
            'mean': np.mean(total_error),
            'std': np.std(total_error),
            'min': np.min(total_error),
            'max': np.max(total_error),
            'percentile_95': np.percentile(total_error, 95),
            'percentile_99': np.percentile(total_error, 99)
        }
        
        return {
            'samples': samples,
            'total_error': total_error,
            'statistics': stats
        }
    
    def sensitivity_analysis(self) -> Dict[str, float]:
        """灵敏度分析"""
        sensitivities = {}
        
        for source in self.error_sources:
            # 计算每个误差源对总误差的贡献
            contribution = source.std**2 / self.rss_error()**2 * 100
            sensitivities[source.name] = contribution
            
        return sensitivities
    
    def allocate_error_budget(self, total_spec: float) -> Dict[str, float]:
        """分配误差预算"""
        if not self.allocations:
            raise ValueError("未设置误差分配比例")
        
        allocated = {}
        rss_squared = 0
        
        for category, percentage in self.allocations.items():
            allocated[category] = total_spec * percentage / 100
            rss_squared += allocated[category]**2
            
        # 验证RSS
        rss_total = np.sqrt(rss_squared)
        
        if rss_total > total_spec:
            print(f"警告: RSS误差({rss_total:.4f})超过总指标({total_spec:.4f})")
            
        return allocated
    
    def generate_report(self) -> str:
        """生成误差预算报告"""
        report = "="*60 + "\n"
        report += "激光陀螺误差预算分析报告\n"
        report += "="*60 + "\n\n"
        
        # 误差源列表
        report += "1. 误差源分析\n"
        report += "-"*40 + "\n"
        for source in self.error_sources:
            report += f"{source.name:<20} | {source.category:<12} | "
            report += f"{source.mean:>8.3e} ± {source.std:>8.3e} {source.units}\n"
            
        # 统计结果
        report += "\n2. 统计结果\n"
        report += "-"*40 + "\n"
        rss = self.rss_error()
        worst_case = self.worst_case_error()
        report += f"RSS误差: {rss:.3e}\n"
        report += f"最坏情况误差: {worst_case:.3e}\n"
        
        # 灵敏度分析
        report += "\n3. 灵敏度分析\n"
        report += "-"*40 + "\n"
        sensitivities = self.sensitivity_analysis()
        for name, sens in sensitivities.items():
            report += f"{name:<20} | 贡献度: {sens:.2f}%\n"
            
        # 蒙特卡洛结果
        report += "\n4. 蒙特卡洛分析\n"
        report += "-"*40 + "\n"
        mc_results = self.monte_carlo_analysis(1000)
        stats = mc_results['statistics']
        report += f"均值: {stats['mean']:.3e}\n"
        report += f"标准差: {stats['std']:.3e}\n"
        report += f"95%置信区间: [{np.percentile(mc_results['total_error'], 2.5):.3e}, "
        report += f"{np.percentile(mc_results['total_error'], 97.5):.3e}]\n"
        
        return report