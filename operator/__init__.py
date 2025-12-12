#!/usr/bin/env python3
"""
激光陀螺仿真平台

该包包含激光陀螺仿真平台的核心组件，包括仿真控制器、GUI界面和数据分析工具。
"""

__version__ = "1.0.0"
__author__ = "Laser Gyro Simulation Team"
__description__ = "激光陀螺仿真平台，用于激光陀螺的仿真、监控和分析"

# 导出主要类和函数
from .simulator.simulation_controller import SimulationController

__all__ = [
    "SimulationController"
]
