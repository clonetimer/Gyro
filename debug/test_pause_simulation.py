#!/usr/bin/env python3
"""
测试暂停/继续仿真功能
"""

import sys
import os
import time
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

# 测试暂停/继续仿真功能
def test_pause_resume_simulation():
    """测试暂停/继续仿真功能"""
    print("=== 测试暂停/继续仿真功能 ===")
    
    # 创建模拟页面和应用实例
    page = create_mock_page()
    app = GyroSimulationApp(page)
    
    # 模拟事件对象
    mock_event = Mock()
    
    # 启动仿真
    print("\n1. 启动仿真...")
    app.start_simulation(mock_event)
    assert app.is_simulation_running == True, "仿真未成功启动"
    assert app.is_simulation_paused == False, "仿真初始状态应为非暂停"
    print("✓ 仿真已成功启动")
    
    # 等待1秒，让仿真运行一会
    time.sleep(1)
    
    # 暂停仿真
    print("\n2. 暂停仿真...")
    app.pause_simulation(mock_event)
    assert app.is_simulation_paused == True, "仿真未成功暂停"
    print("✓ 仿真已成功暂停")
    
    # 等待1秒，确认仿真暂停状态
    time.sleep(1)
    
    # 继续仿真
    print("\n3. 继续仿真...")
    app.pause_simulation(mock_event)
    assert app.is_simulation_paused == False, "仿真未成功继续"
    print("✓ 仿真已成功继续")
    
    # 等待1秒，让仿真继续运行一会
    time.sleep(1)
    
    # 再次暂停仿真
    print("\n4. 再次暂停仿真...")
    app.pause_simulation(mock_event)
    assert app.is_simulation_paused == True, "仿真未成功再次暂停"
    print("✓ 仿真已成功再次暂停")
    
    # 等待1秒，确认仿真暂停状态
    time.sleep(1)
    
    # 中止仿真
    print("\n5. 中止仿真...")
    app.abort_simulation(mock_event)
    assert app.is_simulation_running == False, "仿真未成功中止"
    print("✓ 仿真已成功中止")
    
    print("\n=== 所有测试通过! ===")

if __name__ == "__main__":
    test_pause_resume_simulation()
