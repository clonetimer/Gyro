"""主程序调试脚本

该脚本用于全面调试主程序的运行流程，包括UI组件的交互和事件处理。
"""

import sys
import os
import time
import logging
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# 配置日志
log_dir = os.path.join(os.path.dirname(__file__), 'logs')
os.makedirs(log_dir, exist_ok=True)

log_file = os.path.join(log_dir, f'debug_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('main_program_debugger')

def test_imports():
    """测试所有导入"""
    logger.info("开始测试导入")
    
    try:
        # 测试核心模块导入
        from interface.base import App, Page
        logger.info("成功导入 interface.base")
        
        from interface.components import (
            Button, IconButton, FloatingActionButton,
            Input, TextField, NumericInput, Slider, Checkbox, Switch,
            Dropdown, RadioGroup,
            DataTable,
            Container, Card, Column, Row,
            Text,
            ProgressBar, CircularProgress,
            LineChart, BarChart
        )
        logger.info("成功导入 interface.components")
        
        from interface.utils import ConfigManager, config_manager
        logger.info("成功导入 interface.utils")
        
        from interface.events import EventBus, event_bus, subscribe, publish
        logger.info("成功导入 interface.events")
        
        from src.main_program import GyroSimulationApp
        logger.info("成功导入 src.main_program")
        
        logger.info("所有导入测试通过")
        return True
    except Exception as e:
        logger.error(f"导入测试失败: {e}")
        return False

def test_component_registry():
    """测试组件注册机制"""
    logger.info("开始测试组件注册机制")
    
    try:
        from interface.base import BaseComponent
        
        # 获取所有注册的组件
        registry = BaseComponent._component_registry
        logger.info(f"组件注册表: {list(registry.keys())}")
        
        # 检查核心组件是否已注册
        core_components = [
            'Button', 'IconButton', 'FloatingActionButton',
            'Input', 'TextField', 'NumericInput', 'Slider', 'Checkbox', 'Switch',
            'Dropdown', 'RadioGroup',
            'DataTable',
            'Container', 'Card', 'Column', 'Row',
            'Text',
            'ProgressBar', 'CircularProgress',
            'LineChart', 'BarChart'
        ]
        
        missing_components = []
        for component in core_components:
            if component not in registry:
                missing_components.append(component)
        
        if missing_components:
            logger.warning(f"以下组件未注册: {missing_components}")
        else:
            logger.info("所有核心组件均已注册")
        
        logger.info("组件注册机制测试完成")
        return True
    except Exception as e:
        logger.error(f"组件注册机制测试失败: {e}")
        return False

def test_event_system():
    """测试事件系统"""
    logger.info("开始测试事件系统")
    
    try:
        from interface.events import event_bus, subscribe, publish
        
        # 测试事件订阅和发布
        test_data = []
        
        def event_handler(data):
            test_data.append(data)
            logger.debug(f"事件处理函数被调用，数据: {data}")
        
        # 订阅事件
        subscribe("test_event", event_handler)
        logger.info("成功订阅事件 'test_event'")
        
        # 发布事件
        publish("test_event", "测试数据1")
        publish("test_event", "测试数据2")
        logger.info("成功发布事件 'test_event'")
        
        # 验证事件处理
        if test_data == ["测试数据1", "测试数据2"]:
            logger.info("事件系统测试通过")
            return True
        else:
            logger.error(f"事件系统测试失败: 预期 [\"测试数据1\", \"测试数据2\"], 实际 {test_data}")
            return False
    except Exception as e:
        logger.error(f"事件系统测试失败: {e}")
        return False

def test_config_manager():
    """测试配置管理器"""
    logger.info("开始测试配置管理器")
    
    try:
        from interface.utils import config_manager
        import tempfile
        
        # 测试配置设置和获取
        config_manager.set("test.section.key1", "value1")
        config_manager.set("test.section.key2", 123)
        config_manager.set("test.section.key3", True)
        logger.info("成功设置配置")
        
        # 获取配置
        value1 = config_manager.get("test.section.key1")
        value2 = config_manager.get("test.section.key2")
        value3 = config_manager.get("test.section.key3")
        value4 = config_manager.get("non.existent.key", "default")
        
        logger.info(f"获取配置结果: value1={value1}, value2={value2}, value3={value3}, value4={value4}")
        
        # 验证配置
        if value1 == "value1" and value2 == 123 and value3 == True and value4 == "default":
            logger.info("配置设置和获取测试通过")
        else:
            logger.error("配置设置和获取测试失败")
            return False
        
        # 测试配置保存和加载
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            temp_file = f.name
        
        try:
            config_manager.save(temp_file)
            logger.info(f"成功保存配置到 {temp_file}")
            
            # 创建新的配置管理器并加载配置
            from interface.utils import ConfigManager
            new_config_manager = ConfigManager(temp_file)
            loaded_value = new_config_manager.get("test.section.key1")
            
            if loaded_value == "value1":
                logger.info("配置保存和加载测试通过")
            else:
                logger.error(f"配置保存和加载测试失败: 预期 'value1', 实际 {loaded_value}")
                return False
        finally:
            # 清理临时文件
            if os.path.exists(temp_file):
                os.remove(temp_file)
        
        logger.info("配置管理器测试完成")
        return True
    except Exception as e:
        logger.error(f"配置管理器测试失败: {e}")
        return False

def main():
    """主调试函数"""
    logger.info("开始调试主程序")
    
    # 运行各项测试
    test_results = {
        "imports": test_imports(),
        "component_registry": test_component_registry(),
        "event_system": test_event_system(),
        "config_manager": test_config_manager()
    }
    
    # 汇总测试结果
    logger.info("\n测试结果汇总:")
    passed = 0
    total = len(test_results)
    
    for test_name, result in test_results.items():
        status = "通过" if result else "失败"
        logger.info(f"{test_name}: {status}")
        if result:
            passed += 1
    
    logger.info(f"\n总体测试结果: {passed}/{total} 通过")
    
    if passed == total:
        logger.info("所有测试均已通过，主程序基本功能正常")
        return True
    else:
        logger.error("部分测试失败，主程序存在问题")
        return False

if __name__ == "__main__":
    main()
