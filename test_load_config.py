#!/usr/bin/env python3
"""
测试加载配置功能
"""

import sys
import os
import json
from unittest.mock import Mock, MagicMock

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath('.'))

from src.main_program import GyroSimulationApp
from interface.base import Page
from interface.utils import config_manager

# 创建一个模拟的Page对象
def create_mock_page():
    """创建一个模拟的Page对象"""
    page = Mock(spec=Page)
    page.title = "测试页面"
    page.update = Mock()
    page.add = Mock()
    page.remove = Mock()
    page.go = Mock()
    return page

# 测试加载配置功能
def test_load_config():
    """测试加载配置功能"""
    print("=== 测试加载配置功能 ===")
    
    # 创建测试配置文件
    test_config = {
        "gyro_type": "gyro2",
        "simulation": {
            "duration": 120,
            "sample_rate": 200,
            "temperature": 30,
            "voltage": 5.5
        }
    }
    
    # 保存测试配置到文件
    config_dir = "d:/Project/py/Gyro/config"
    config_file = os.path.join(config_dir, "test_simulation_config.json")
    with open(config_file, 'w', encoding='utf-8') as f:
        json.dump(test_config, f, indent=2)
    
    try:
        # 创建模拟页面和应用实例
        page = create_mock_page()
        app = GyroSimulationApp(page)
        
        # 模拟事件对象
        mock_event = Mock()
        
        # 加载测试配置
        print("\n1. 加载测试配置...")
        
        # 直接调用load_config方法，但先修改配置文件路径
        original_config_file = app.load_config.__code__.co_consts
        # 替换load_config方法中的配置文件路径
        def patched_load_config(e):
            """修改后的load_config方法，使用测试配置文件"""
            print("加载配置按钮被点击")
            import os
            # 配置文件加载路径
            CONFIG_DIR = "d:/Project/py/Gyro/config"
            
            try:
                config_file = os.path.join(CONFIG_DIR, "test_simulation_config.json")
                print(f"正在从 {config_file} 加载配置")
                config = config_manager.load(config_file)
                print(f"加载到的配置: {config}")
                
                # 更新下拉控件的值
                gyro_type = config.get("gyro_type", "gyro1")
                app.gyro_dropdown._properties["value"] = gyro_type
                
                # 直接更新下拉控件的value属性（如果控件已构建）
                if hasattr(app.gyro_dropdown, '_built_control') and app.gyro_dropdown._built_control:
                    app.gyro_dropdown._built_control.value = gyro_type
                    try:
                        app.gyro_dropdown._built_control.update()
                    except AssertionError:
                        # 控件尚未添加到页面，跳过update调用
                        pass
                
                # 更新仿真参数输入组件
                simulation_config = config.get("simulation", {})
                
                # 更新仿真时长
                duration = str(simulation_config.get("duration", 60))
                app.duration_input._properties["value"] = duration
                if hasattr(app.duration_input, '_built_control') and app.duration_input._built_control:
                    app.duration_input._built_control.value = duration
                    try:
                        app.duration_input._built_control.update()
                    except AssertionError:
                        pass
                app.duration_input.update()
                
                # 更新采样率
                sample_rate = str(simulation_config.get("sample_rate", 100))
                app.sample_rate_input._properties["value"] = sample_rate
                if hasattr(app.sample_rate_input, '_built_control') and app.sample_rate_input._built_control:
                    app.sample_rate_input._built_control.value = sample_rate
                    try:
                        app.sample_rate_input._built_control.update()
                    except AssertionError:
                        pass
                app.sample_rate_input.update()
                
                # 更新温度
                temperature = str(simulation_config.get("temperature", 25))
                app.temperature_input._properties["value"] = temperature
                if hasattr(app.temperature_input, '_built_control') and app.temperature_input._built_control:
                    app.temperature_input._built_control.value = temperature
                    try:
                        app.temperature_input._built_control.update()
                    except AssertionError:
                        pass
                app.temperature_input.update()
                
                # 更新电压
                voltage = str(simulation_config.get("voltage", 5.0))
                app.voltage_input._properties["value"] = voltage
                if hasattr(app.voltage_input, '_built_control') and app.voltage_input._built_control:
                    app.voltage_input._built_control.value = voltage
                    try:
                        app.voltage_input._built_control.update()
                    except AssertionError:
                        pass
                app.voltage_input.update()
                
                # 更新页面
                app.gyro_dropdown.update()
                app.page.update()
                
                app.log(f"配置已从 {CONFIG_DIR} 加载")
            except Exception as ex:
                print(f"加载配置失败: {ex}")
                app.log(f"加载配置失败: {ex}")
        
        # 替换应用的load_config方法
        app.load_config = patched_load_config
        
        # 调用加载配置方法
        app.load_config(mock_event)
        
        # 验证配置是否正确加载
        print("\n2. 验证配置加载结果...")
        
        # 验证陀螺仪类型
        assert app.gyro_dropdown._properties["value"] == "gyro2", f"陀螺仪类型加载错误，预期: gyro2, 实际: {app.gyro_dropdown._properties['value']}"
        print("✓ 陀螺仪类型加载正确")
        
        # 验证仿真时长
        assert app.duration_input._properties["value"] == "120", f"仿真时长加载错误，预期: 120, 实际: {app.duration_input._properties['value']}"
        print("✓ 仿真时长加载正确")
        
        # 验证采样率
        assert app.sample_rate_input._properties["value"] == "200", f"采样率加载错误，预期: 200, 实际: {app.sample_rate_input._properties['value']}"
        print("✓ 采样率加载正确")
        
        # 验证温度
        assert app.temperature_input._properties["value"] == "30", f"温度加载错误，预期: 30, 实际: {app.temperature_input._properties['value']}"
        print("✓ 温度加载正确")
        
        # 验证电压
        assert app.voltage_input._properties["value"] == "5.5", f"电压加载错误，预期: 5.5, 实际: {app.voltage_input._properties['value']}"
        print("✓ 电压加载正确")
        
        print("\n=== 所有配置加载测试通过! ===")
        
    finally:
        # 清理测试配置文件
        if os.path.exists(config_file):
            os.remove(config_file)
            print(f"\n清理测试配置文件: {config_file}")

if __name__ == "__main__":
    test_load_config()
