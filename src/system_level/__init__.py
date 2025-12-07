"""
系统级建模模块
============

包含激光陀螺系统级的建模和仿真功能：
- 萨格纳克效应模型
- 控制环路设计
- 误差预算分析
- 系统级仿真器
"""

from .sagnac import CavityParameters, SagnacEffect
from .control_loops import ControlLoop, FrequencyLockLoop, DitherControl
from .error_budget import ErrorBudgetAnalyzer
from .system_simulator import LaserGyroSystemSimulator

__all__ = [
    'CavityParameters',
    'SagnacEffect',
    'ControlLoop',
    'FrequencyLockLoop', 
    'DitherControl',
    'ErrorBudgetAnalyzer',
    'LaserGyroSystemSimulator'
]