#!/usr/bin/env python3
"""
测试整个激光陀螺建模框架的完整性
"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath('.'))

def test_module_import(module_name, description):
    """测试单个模块的导入"""
    try:
        module = __import__(module_name)
        print(f"✅ {description}: 导入成功")
        return module
    except Exception as e:
        print(f"❌ {description}: 导入失败 - {e}")
        return None

def test_package_structure():
    """测试整个项目的包结构"""
    print("\n🔍 开始测试项目包结构")
    
    # 测试顶级模块
    test_module_import('src', '主模块 src')
    
    # 测试子模块
    submodules = [
        ('src.system_level', '系统级模块'),
        ('src.circuit_level', '电路级模块'),
        ('src.device_level', '器件级模块'),
        ('src.simulation', '仿真引擎模块'),
        ('src.visualization', '可视化工具模块'),
        ('src.utils', '通用工具模块')
    ]
    
    for module_name, description in submodules:
        test_module_import(module_name, description)
    
    print("\n📦 包结构测试完成")

def test_core_functionality():
    """测试核心功能"""
    print("\n🔬 开始测试核心功能")
    
    try:
        # 测试系统级建模
        from src.system_level import SagnacEffect, CavityParameters
        cavity_params = CavityParameters(length=1.0, perimeter=3.14, area=0.785)
        sagnac = SagnacEffect(cavity_params)
        print("  ✅ SagnacEffect: 实例化成功")
        
        # 测试电路级建模
        from src.circuit_level import PhotodiodeModel
        photodiode = PhotodiodeModel()
        print("  ✅ PhotodiodeModel: 实例化成功")
        
        # 测试器件级工具
        from src.device_level import ComponentLibrary
        component_lib = ComponentLibrary()
        print("  ✅ ComponentLibrary: 实例化成功")
        
        # 测试仿真引擎
        from src.simulation import Simulator
        simulator = Simulator()
        print("  ✅ Simulator: 实例化成功")
        
        # 测试可视化工具
        from src.visualization import PlotManager
        plot_manager = PlotManager()
        print("  ✅ PlotManager: 实例化成功")
        
        # 测试通用工具
        from src.utils import cartesian_to_polar
        r, theta = cartesian_to_polar(3.0, 4.0)
        print(f"  ✅ cartesian_to_polar: 计算成功 (结果: r={r:.2f}, theta={theta:.2f})")
        
        print("\n✅ 核心功能测试通过！")
        
    except Exception as e:
        print(f"❌ 核心功能测试失败 - {e}")
        import traceback
        traceback.print_exc()

def main():
    """主测试函数"""
    print("🚀 激光陀螺建模框架完整性测试")
    print("=" * 50)
    
    # 测试包结构
    test_package_structure()
    
    # 测试核心功能
    test_core_functionality()
    
    print("\n" + "=" * 50)
    print("🎉 项目测试完成！")

if __name__ == "__main__":
    main()
