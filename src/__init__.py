"""
激光陀螺建模框架
============

一个全面的激光陀螺控制电路建模和分析框架。
"""

__version__ = "1.0.0"
__author__ = "激光陀螺建模团队"
__email__ = "laser_gyro_modeling@example.com"

# 导入主要模块
from .system_level import *
from .circuit_level import *
from .device_level import *
from .simulation import *
from .visualization import *
from .utils import *

# 版本信息
def get_version():
    return __version__

# 模块初始化
print(f"激光陀螺建模框架 v{__version__} 已加载")