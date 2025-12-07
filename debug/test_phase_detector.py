#!/usr/bin/env python3
"""
测试PhaseDetector类的实例化
"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath('.'))

try:
    import src.circuit_level
    
    print("✅ 开始测试PhaseDetector类实例化")
    
    # 首先创建PhaseDetectorParameters实例
    params = src.circuit_level.PhaseDetectorParameters()
    print("  ✅ PhaseDetectorParameters实例化成功")
    
    # 然后使用params实例化PhaseDetector
    phase_detector = src.circuit_level.PhaseDetector(params)
    print("  ✅ PhaseDetector实例化成功")
    
    print("\n✅ PhaseDetector类完整测试通过！")
    
except Exception as e:
    print(f"❌ 测试失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
