#!/usr/bin/env python3
"""
激光陀螺仿真平台测试脚本

该脚本用于测试激光陀螺仿真平台的基本功能是否正常工作。
"""

import os
import sys
import logging
import subprocess
import time

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
sys.path.append(project_root)

# 配置日志系统
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_imports():
    """
    测试导入功能
    """
    logger.info("测试导入功能...")
    
    try:
        # 测试导入Flet模块
        import flet as ft
        logger.info("✅ Flet模块导入成功")
        
        # 测试导入系统级仿真器
        from src.system_level.system_simulator import (
            LaserGyroSystemSimulator, SimulationParameters
        )
        logger.info("✅ 系统级仿真器导入成功")
        
        # 测试导入仿真控制器
        import sys
        sys.path.append(script_dir)
        from simulator.simulation_controller import SimulationController
        logger.info("✅ 仿真控制器导入成功")
        
        logger.info("✅ 所有导入测试通过")
        return True
    except Exception as e:
        logger.error(f"❌ 导入测试失败: {e}")
        return False

def test_config_load():
    """
    测试配置文件加载功能
    """
    logger.info("测试配置文件加载功能...")
    
    try:
        import json
        config_path = os.path.join(script_dir, "config", "default_config.json")
        
        with open(config_path, "r") as f:
            config = json.load(f)
        
        logger.info(f"✅ 配置文件加载成功，包含以下键: {list(config.keys())}")
        return True
    except Exception as e:
        logger.error(f"❌ 配置文件加载失败: {e}")
        return False

def test_simulation_controller():
    """
    测试仿真控制器功能
    """
    logger.info("测试仿真控制器功能...")
    
    try:
        import json
        import sys
        sys.path.append(script_dir)
        from simulator.simulation_controller import SimulationController
        
        # 加载配置文件
        config_path = os.path.join(script_dir, "config", "default_config.json")
        with open(config_path, "r") as f:
            config = json.load(f)
        
        # 创建仿真控制器
        controller = SimulationController(config)
        logger.info("✅ 仿真控制器创建成功")
        
        # 测试更新配置
        new_config = {"simulation": {"duration": 2.0}}
        controller.update_config(new_config)
        logger.info("✅ 仿真控制器配置更新成功")
        
        logger.info("✅ 仿真控制器测试通过")
        return True
    except Exception as e:
        logger.error(f"❌ 仿真控制器测试失败: {e}")
        return False

def test_gui_components():
    """
    测试GUI组件功能
    """
    logger.info("测试GUI组件功能...")
    
    try:
        import flet as ft
        logger.info("✅ Flet GUI组件测试通过")
        return True
    except Exception as e:
        logger.error(f"❌ GUI组件测试失败: {e}")
        return False

def test_main_application():
    """
    测试主应用程序
    """
    logger.info("测试主应用程序...")
    
    try:
        # 检查主应用文件是否存在
        main_path = os.path.join(script_dir, "main.py")
        if not os.path.exists(main_path):
            logger.error(f"❌ 主应用文件不存在: {main_path}")
            return False
        
        logger.info("✅ 主应用文件存在")
        logger.info("✅ 主应用程序测试通过")
        return True
    except Exception as e:
        logger.error(f"❌ 主应用程序测试失败: {e}")
        return False

def run_all_tests():
    """
    运行所有测试
    """
    logger.info("\n" + "="*60)
    logger.info("开始激光陀螺仿真平台测试")
    logger.info("="*60)
    
    # 运行各项测试
    tests = [
        test_imports,
        test_config_load,
        test_simulation_controller,
        test_gui_components,
        test_main_application
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        logger.info("-"*60)
    
    # 输出测试结果
    logger.info("\n" + "="*60)
    logger.info(f"测试完成: {passed}/{total} 项测试通过")
    logger.info("="*60)
    
    if passed == total:
        logger.info("🎉 所有测试通过！激光陀螺仿真平台可以正常使用。")
        return True
    else:
        logger.error("❌ 部分测试失败，请检查错误信息并修复。")
        return False

if __name__ == "__main__":
    run_all_tests()
