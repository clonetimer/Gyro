#!/usr/bin/env python3
"""
测试脚本：验证仿真过程是否正常显示

该脚本用于测试GyroSimulationApp中的仿真过程是否能正常显示，
包括图表更新、进度条变化和日志记录等功能。
"""

import sys
import os
import time

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

# 模拟Flet的Page类，用于初始化GyroSimulationApp
class MockPage:
    """模拟Flet的Page类"""
    def __init__(self):
        self.title = ""
        self.controls = []
    
    def add(self, *controls):
        """模拟添加控件"""
        self.controls.extend(controls)
    
    def update(self):
        """模拟更新页面"""
        pass

# 导入GyroSimulationApp类
from src.main_program import GyroSimulationApp

def test_simulation_process():
    """测试仿真过程是否正常显示"""
    print("=== 测试GyroSimulationApp的仿真过程 ===")
    
    # 创建模拟的Page对象
    mock_page = MockPage()
    
    # 初始化GyroSimulationApp
    app = GyroSimulationApp(mock_page)
    
    # 模拟事件对象
    class MockEvent:
        def __init__(self):
            self.control = None
    
    mock_event = MockEvent()
    
    print("\n=== 启动仿真 ===")
    # 启动仿真
    app.start_simulation(mock_event)
    
    # 检查仿真状态
    print(f"仿真运行状态: {app.is_simulation_running}")
    print(f"仿真暂停状态: {app.is_simulation_paused}")
    print(f"仿真线程状态: {app.simulation_thread.is_alive() if app.simulation_thread else '未启动'}")
    print(f"时间线程状态: {app.time_thread.is_alive() if hasattr(app, 'time_thread') else '未启动'}")
    
    # 等待仿真运行一段时间
    print("\n=== 等待仿真运行 5 秒 ===")
    for i in range(5):
        time.sleep(1)
        print(f"\n第 {i+1} 秒:")
        print(f"  仿真运行状态: {app.is_simulation_running}")
        print(f"  仿真暂停状态: {app.is_simulation_paused}")
        print(f"  日志数量: {len(app.logs)}")
        
        # 检查日志内容
        if app.logs:
            print(f"  最新日志: {app.logs[-1]}")
        
        # 检查图表数据
        if hasattr(app.real_time_chart, '_x_data') and hasattr(app.real_time_chart, '_y_data'):
            x_data = app.real_time_chart._x_data
            y_data = app.real_time_chart._y_data
            print(f"  图表数据点数量: {len(x_data)} (x), {len(y_data)} (y)")
            if x_data and y_data:
                print(f"  最新数据点: x={x_data[-1]:.2f}, y={y_data[-1]:.2f}")
    
    # 暂停仿真
    print("\n=== 暂停仿真 ===")
    app.pause_simulation(mock_event)
    print(f"仿真运行状态: {app.is_simulation_running}")
    print(f"仿真暂停状态: {app.is_simulation_paused}")
    
    # 等待1秒
    time.sleep(1)
    
    # 继续仿真
    print("\n=== 继续仿真 ===")
    app.pause_simulation(mock_event)
    print(f"仿真运行状态: {app.is_simulation_running}")
    print(f"仿真暂停状态: {app.is_simulation_paused}")
    
    # 等待1秒
    time.sleep(1)
    
    # 中止仿真
    print("\n=== 中止仿真 ===")
    app.abort_simulation(mock_event)
    print(f"仿真运行状态: {app.is_simulation_running}")
    print(f"仿真暂停状态: {app.is_simulation_paused}")
    
    # 等待1秒，让线程停止
    time.sleep(1)
    print(f"仿真线程状态: {app.simulation_thread.is_alive() if app.simulation_thread else '未启动'}")
    print(f"时间线程状态: {app.time_thread.is_alive() if hasattr(app, 'time_thread') else '未启动'}")
    
    # 检查最终日志
    print(f"\n最终日志数量: {len(app.logs)}")
    print("\n=== 日志内容 ===")
    for log in app.logs:
        print(log)
    
    print("\n=== 测试完成 ===")

if __name__ == "__main__":
    test_simulation_process()
