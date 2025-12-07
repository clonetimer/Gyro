"""
仿真引擎模块
==========

包含高级仿真和分析工具：
- 蒙特卡洛分析
- 灵敏度分析
- 优化器
- 参数扫描
- 主仿真器
"""

from .simulator import Simulator, SimulationConfig
from .monte_carlo import MonteCarloAnalyzer, Distribution
from .sensitivity import SensitivityAnalyzer, SobolAnalyzer, MorrisAnalyzer
from .optimizer import Optimizer, GeneticAlgorithm, ParticleSwarmOptimizer, GradientBasedOptimizer
from .parameter_sweep import ParameterSweep, GridSearch

__all__ = [
    # 主仿真器
    'Simulator',
    'SimulationConfig',
    
    # 蒙特卡洛分析
    'MonteCarloAnalyzer',
    'Distribution',
    
    # 灵敏度分析
    'SensitivityAnalyzer',
    'SobolAnalyzer',
    'MorrisAnalyzer',
    
    # 优化器
    'Optimizer',
    'GeneticAlgorithm',
    'ParticleSwarmOptimizer',
    'GradientBasedOptimizer',
    
    # 参数扫描
    'ParameterSweep',
    'GridSearch'
]