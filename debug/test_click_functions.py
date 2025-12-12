#!/usr/bin/env python3
"""
测试脚本：直接调用click处理函数，无需GUI界面

该脚本用于测试GyroSimulationApp中的各种click处理函数是否能正常工作，
无需启动GUI界面，方便调试和功能验证。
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

def test_click_functions():
    """测试各种click处理函数"""
    print("=== 测试GyroSimulationApp的click处理函数 ===")
    
    # 创建模拟的Page对象
    mock_page = MockPage()
    
    # 初始化GyroSimulationApp
    app = GyroSimulationApp(mock_page)
    
    # 模拟事件对象
    class MockEvent:
        def __init__(self):
            self.control = None
    
    mock_event = MockEvent()
    
    # 测试列表：(函数名, 函数对象, 预期行为描述)
    test_cases = [
        ("start_simulation", app.start_simulation, "启动仿真"),
        ("pause_simulation", app.pause_simulation, "暂停仿真"),
        ("pause_simulation", app.pause_simulation, "继续仿真"),
        ("abort_simulation", app.abort_simulation, "中止仿真"),
        ("apply_faults", app.apply_faults, "应用故障"),
        ("save_config", app.save_config, "保存配置"),
        ("load_config", app.load_config, "加载配置"),
        ("browse_replay_file", app.browse_replay_file, "浏览回放文件"),
        ("load_replay_data", app.load_replay_data, "加载回放数据"),
        ("start_replay", app.start_replay, "开始回放"),
        ("stop_replay", app.stop_replay, "停止回放"),
    ]
    
    # 执行测试
    for func_name, func, description in test_cases:
        try:
            print(f"\n测试 {description} ({func_name}):")
            func(mock_event)
            print(f"✅ {description} 执行成功")
            
            # 检查仿真状态变化（针对启动/暂停/中止操作）
            if func_name in ["start_simulation", "pause_simulation", "abort_simulation"]:
                print(f"   仿真运行状态: {app.is_simulation_running}")
                print(f"   仿真暂停状态: {app.is_simulation_paused}")
                
                # 启动仿真后等待一下，观察线程是否正常启动
                if func_name == "start_simulation":
                    time.sleep(1)
                    print(f"   仿真线程状态: {app.simulation_thread.is_alive() if app.simulation_thread else '未启动'}")
                    print(f"   时间线程状态: {app.time_thread.is_alive() if hasattr(app, 'time_thread') else '未启动'}")
                    
        except Exception as e:
            print(f"❌ {description} 执行失败: {e}")
    
    print("\n=== 测试完成 ===")

if __name__ == "__main__":
    test_click_functions()
