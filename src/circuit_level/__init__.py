"""
电路级建模模块
=============

包含激光陀螺电路级的详细建模：
- 运放行为模型（包含非理想特性）
- 跨阻放大器设计与分析
- 锁相环与解调电路
- 滤波器设计
- 噪声分析
- 电路级仿真器
"""

from .opamp_models import *
from .transimpedance import *
from .pll import *
from .filter_design import *
from .noise_analysis import *
from .circuit_simulator import *

__all__ = [
    # 运放模型
    'OpAmpType',
    'OpAmpParameters',
    'BehavioralOpAmp',
    'PrecisionOpAmp',
    'LowNoiseOpAmp',
    'OpAmpComparator',
    
    # 光电二极管
    'PhotodiodeModel',
    
    # 跨阻放大器
    'TransimpedanceAmpParameters',
    'TransimpedanceAmplifier',
    'TransimpedanceAmpDesigner',
    'TiaDesigner',
    
    # PLL和锁相
    'PhaseDetectorType',
    'LoopFilterType',
    'VCOType',
    'PhaseDetectorParameters',
    'LoopFilterParameters',
    'VCOParameters',
    'PLLParameters',
    'PhaseDetector',
    'LoopFilter',
    'VCO',
    'PLL',
    'PLLDesigner',
    
    # 滤波器
    'FilterType',
    'FilterDesignMethod',
    'WindowType',
    'FilterSpecifications',
    'FilterCoefficients',
    'FilterDesigner',
    'FilterDesignTool',
    
    # 噪声分析
    'NoiseType',
    'NoiseSourceType',
    'NoiseSource',
    'NoiseBudgetEntry',
    'NoiseAnalyzer',
    'NoiseAnalyzerTool',
    
    # 电路仿真
    'ComponentType',
    'SimulationType',
    'CircuitComponent',
    'SimulationParameters',
    'SimulationResult',
    'CircuitSimulator',
    'CircuitDesignTool'
]