#!/usr/bin/env python3
"""
测试所有电路级模块类是否能被正确导入
"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath('.'))

try:
    import src.circuit_level
    from src.circuit_level import *
    
    print("✅ 成功导入所有电路级模块类")
    print(f"\n导入的类数量: {len(src.circuit_level.__all__)}")
    print("\n导入的类列表:")
    for i, cls_name in enumerate(src.circuit_level.__all__, 1):
        print(f"{i:2d}. {cls_name}")
    
    # 检查是否有缺失的类
    expected_classes = [
        # 运放模型
        'OpAmpType', 'OpAmpParameters', 'BehavioralOpAmp', 
        'PrecisionOpAmp', 'LowNoiseOpAmp', 'OpAmpComparator',
        
        # 光电二极管
        'PhotodiodeModel',
        
        # 跨阻放大器
        'TransimpedanceAmpParameters', 'TransimpedanceAmplifier', 
        'TransimpedanceAmpDesigner', 'TiaDesigner',
        
        # PLL和锁相
        'PhaseDetectorType', 'LoopFilterType', 'VCOType',
        'PhaseDetectorParameters', 'LoopFilterParameters', 'VCOParameters',
        'PLLParameters', 'PhaseDetector', 'LoopFilter', 'VCO', 'PLL', 'PLLDesigner',
        
        # 滤波器
        'FilterType', 'FilterDesignMethod', 'WindowType',
        'FilterSpecifications', 'FilterCoefficients', 'FilterDesigner', 'FilterDesignTool',
        
        # 噪声分析
        'NoiseType', 'NoiseSourceType', 'NoiseSource',
        'NoiseBudgetEntry', 'NoiseAnalyzer', 'NoiseAnalyzerTool',
        
        # 电路仿真
        'ComponentType', 'SimulationType', 'CircuitComponent',
        'SimulationParameters', 'SimulationResult', 'CircuitSimulator', 'CircuitDesignTool'
    ]
    
    print(f"\n预期的类数量: {len(expected_classes)}")
    
    # 检查是否有缺失的类
    missing_classes = [cls for cls in expected_classes if cls not in src.circuit_level.__all__]
    if missing_classes:
        print(f"\n❌ 缺失的类: {missing_classes}")
    else:
        print("\n✅ 所有预期的类都已正确导入")
        
    # 检查是否有多余的类
    extra_classes = [cls for cls in src.circuit_level.__all__ if cls not in expected_classes]
    if extra_classes:
        print(f"\n⚠️  额外的类: {extra_classes}")
    else:
        print("\n✅ 没有多余的类")
        
    # 验证每个类都能被正确实例化（简单验证）
    print("\n\n🔍 验证部分类的实例化:")
    test_classes = [
        'PhotodiodeModel',
        'TransimpedanceAmpParameters',
        'PhaseDetector',
        'FilterDesigner',
        'NoiseAnalyzer',
        'CircuitSimulator'
    ]
    
    for cls_name in test_classes:
        try:
            cls = getattr(src.circuit_level, cls_name)
            # 尝试实例化，对于不同类使用不同的参数
            if cls_name == 'PhotodiodeModel':
                instance = cls()
            elif cls_name == 'TransimpedanceAmpParameters':
                instance = cls()
            elif cls_name == 'PhaseDetector':
                instance = cls()
            elif cls_name == 'FilterDesigner':
                instance = cls()
            elif cls_name == 'NoiseAnalyzer':
                instance = cls()
            elif cls_name == 'CircuitSimulator':
                instance = cls()
            print(f"  ✅ {cls_name}: 实例化成功")
        except Exception as e:
            print(f"  ⚠️  {cls_name}: 实例化失败 - {e}")
            
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)

except Exception as e:
    print(f"❌ 发生错误: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
