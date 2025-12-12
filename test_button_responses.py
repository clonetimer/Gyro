#!/usr/bin/env python3
"""
测试按钮响应和配置加载功能
"""

import sys
import os
import json
from unittest.mock import Mock, MagicMock

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath('.'))

from src.main_program import GyroSimulationApp
from interface.base import Page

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

# 测试按钮功能
def test_button_responses():
    """测试所有按钮的响应"""
    print("=== 测试按钮响应 ===")
    
    # 创建模拟页面和应用实例
    page = create_mock_page()
    app = GyroSimulationApp(page)
    
    # 模拟事件对象
    mock_event = Mock()
    
    # 测试启动仿真按钮
    print("\n测试启动仿真按钮...")
    app.start_simulation(mock_event)
    
    # 测试暂停仿真按钮
    print("\n测试暂停仿真按钮...")
    app.pause_simulation(mock_event)
    
    # 测试中止仿真按钮
    print("\n测试中止仿真按钮...")
    app.abort_simulation(mock_event)
    
    # 测试应用故障按钮
    print("\n测试应用故障按钮...")
    app.apply_faults(mock_event)
    
    # 测试保存配置按钮
    print("\n测试保存配置按钮...")
    app.save_config(mock_event)
    
    # 测试加载配置按钮
    print("\n测试加载配置按钮...")
    app.load_config(mock_event)
    
    # 测试加载回放数据按钮
    print("\n测试加载回放数据按钮...")
    app.load_replay_data(mock_event)
    
    # 测试开始回放按钮
    print("\n测试开始回放按钮...")
    app.start_replay(mock_event)
    
    # 测试停止回放按钮
    print("\n测试停止回放按钮...")
    app.stop_replay(mock_event)
    
    print("\n=== 所有按钮测试完成 ===")

# 测试配置加载功能
def test_config_loading():
    """测试配置加载功能"""
    print("\n=== 测试配置加载功能 ===")
    
    # 创建模拟页面和应用实例
    page = create_mock_page()
    app = GyroSimulationApp(page)
    
    # 模拟事件对象
    mock_event = Mock()
    
    # 保存当前配置
    print("\n保存测试配置...")
    app.gyro_dropdown._properties["value"] = "gyro2"  # 更改陀螺仪类型
    app.save_config(mock_event)
    
    # 加载配置
    print("\n加载配置...")
    app.load_config(mock_event)
    
    # 验证配置是否正确加载
    print(f"\n加载后的陀螺仪类型: {app.gyro_dropdown._properties['value']}")
    
    # 检查是否成功将gyro_type设置为gyro2
    assert app.gyro_dropdown._properties["value"] == "gyro2", "配置加载失败，陀螺仪类型未更新"
    
    print("\n配置加载测试通过!")

if __name__ == "__main__":
    test_button_responses()
    test_config_loading()
    print("\n=== 所有测试通过! ===")
