"""主程序测试脚本

该脚本用于测试主程序的基本结构和功能，包括类定义、函数调用等。
"""

import sys
import os
import unittest
from unittest.mock import MagicMock, patch

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# 导入被测试的模块
from src.main_program import GyroSimulationApp

class TestGyroSimulationApp(unittest.TestCase):
    """测试GyroSimulationApp类"""
    
    def setUp(self):
        """设置测试环境"""
        # 创建模拟的Page对象
        self.mock_page = MagicMock()
        self.mock_page.title = ""
        self.mock_page.controls = []
        
        # 模拟Page的add和update方法
        self.mock_page.add = MagicMock()
        self.mock_page.update = MagicMock()
    
    def test_initialization(self):
        """测试应用初始化"""
        app = GyroSimulationApp(self.mock_page)
        
        # 验证初始化属性
        self.assertFalse(app.is_simulation_running)
        self.assertFalse(app.is_simulation_paused)
        self.assertIsNone(app.simulation_thread)
        self.assertEqual(app.simulation_data, [])
        self.assertEqual(app.logs, [])
        
        # 验证界面布局被调用
        self.mock_page.add.assert_called_once()
    
    def test_component_initialization(self):
        """测试组件初始化"""
        app = GyroSimulationApp(self.mock_page)
        
        # 验证关键组件被初始化
        self.assertIsNotNone(app.gyro_dropdown)
        self.assertIsNotNone(app.fault_injection_panel)
        self.assertIsNotNone(app.simulation_config_panel)
        self.assertIsNotNone(app.real_time_chart)
        self.assertIsNotNone(app.simulation_controls)
        self.assertIsNotNone(app.log_container)
        self.assertIsNotNone(app.replay_panel)
    
    @patch('threading.Thread')
    def test_start_simulation(self, mock_thread):
        """测试启动仿真功能"""
        app = GyroSimulationApp(self.mock_page)
        
        # 模拟事件
        mock_e = MagicMock()
        
        # 调用启动仿真方法
        app.start_simulation(mock_e)
        
        # 验证状态变化
        self.assertTrue(app.is_simulation_running)
        self.assertFalse(app.is_simulation_paused)
        
        # 验证线程被创建和启动
        mock_thread.assert_called_once()
        mock_thread.return_value.daemon = True
        mock_thread.return_value.start.assert_called_once()
    
    def test_pause_simulation(self):
        """测试暂停仿真功能"""
        app = GyroSimulationApp(self.mock_page)
        
        # 先启动仿真
        app.is_simulation_running = True
        app.is_simulation_paused = False
        
        # 模拟事件
        mock_e = MagicMock()
        
        # 调用暂停仿真方法
        app.pause_simulation(mock_e)
        
        # 验证状态变化
        self.assertTrue(app.is_simulation_paused)
        
        # 再次调用，应该恢复
        app.pause_simulation(mock_e)
        self.assertFalse(app.is_simulation_paused)
    
    def test_abort_simulation(self):
        """测试中止仿真功能"""
        app = GyroSimulationApp(self.mock_page)
        
        # 先启动仿真
        app.is_simulation_running = True
        
        # 模拟事件
        mock_e = MagicMock()
        
        # 调用中止仿真方法
        app.abort_simulation(mock_e)
        
        # 验证状态变化
        self.assertFalse(app.is_simulation_running)
    
    def test_generate_gyro_data(self):
        """测试陀螺仪数据生成"""
        app = GyroSimulationApp(self.mock_page)
        
        # 测试不同时间点的数据生成
        data1 = app.generate_gyro_data(0.0)
        data2 = app.generate_gyro_data(1.0)
        data3 = app.generate_gyro_data(2.0)
        
        # 验证数据类型
        self.assertIsInstance(data1, float)
        self.assertIsInstance(data2, float)
        self.assertIsInstance(data3, float)
        
        # 验证数据值在合理范围内
        self.assertLessEqual(abs(data1), 1.1)  # 主信号+噪声的最大幅值约为1.1
        self.assertLessEqual(abs(data2), 1.1)
        self.assertLessEqual(abs(data3), 1.1)
    
    def test_log_functionality(self):
        """测试日志功能"""
        app = GyroSimulationApp(self.mock_page)
        
        # 测试日志记录
        test_message = "测试日志消息"
        app.log(test_message)
        
        # 验证日志被添加
        self.assertEqual(len(app.logs), 1)
        self.assertIn(test_message, app.logs[0])
    
    def test_save_load_config(self):
        """测试配置保存和加载功能"""
        app = GyroSimulationApp(self.mock_page)
        
        # 模拟事件
        mock_e = MagicMock()
        
        # 测试保存配置
        app.save_config(mock_e)
        
        # 验证配置文件是否创建
        config_file = "simulation_config.json"
        self.assertTrue(os.path.exists(config_file))
        
        # 清理测试文件
        if os.path.exists(config_file):
            os.remove(config_file)

if __name__ == '__main__':
    # 运行测试并生成测试报告
    unittest.main(verbosity=2)
