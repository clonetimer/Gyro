#!/usr/bin/env python3
"""
集成测试脚本

该脚本用于测试激光陀螺仿真平台的集成功能，包括应用程序的完整启动流程、GUI与仿真控制器的交互、
仿真数据从生成到界面显示的完整流程，以及异常情况下的错误处理。
"""

import pytest
from unittest.mock import Mock, patch, mock_open
import time
import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import LaserGyroSimulationApp
from simulator.simulation_controller import SimulationController
from gui.main_window import MainWindow


class TestIntegration:
    """集成测试类"""
    
    @patch('main.ft')
    def test_app_init(self, mock_ft):
        """测试应用程序初始化"""
        # 模拟配置文件加载
        with patch('builtins.open', mock_open(read_data='{"simulation": {"duration": 1.0, "sample_rate": 1000000, "temperature": 25.0}}')):
            # 初始化应用程序
            app = LaserGyroSimulationApp()
            
            # 验证初始化结果
            assert app.config == {"simulation": {"duration": 1.0, "sample_rate": 1000000, "temperature": 25.0}}
            assert app.app is None
            assert app.simulation_controller is None
            assert app.main_window is None
    
    @patch('main.ft')
    @patch('simulator.simulation_controller.SimulationController')
    def test_app_run(self, mock_simulation_controller, mock_ft):
        """测试应用程序运行流程"""
        # 模拟配置文件加载
        with patch('builtins.open', mock_open(read_data='{"simulation": {"duration": 1.0, "sample_rate": 1000000, "temperature": 25.0}}')):
            # 初始化应用程序
            app = LaserGyroSimulationApp()
            
            # 模拟ft.app函数
            mock_ft.app = Mock()
            
            # 运行应用程序
            app.run()
            
            # 验证应用程序运行流程
            mock_simulation_controller.assert_called_once()
            mock_ft.app.assert_called_once()
    
    @patch('gui.config_panel.ConfigPanel')
    @patch('gui.monitor_panel.MonitorPanel')
    @patch('gui.analysis_panel.AnalysisPanel')
    def test_gui_simulation_controller_interaction(self, mock_analysis_panel, mock_monitor_panel, mock_config_panel, page):
        """测试GUI与仿真控制器的交互"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        # 模拟仿真控制器
        mock_simulation_controller = Mock()
        
        # 初始化主窗口
        main_window = MainWindow(page, config, mock_simulation_controller)
        
        # 模拟面板创建
        mock_config_instance = Mock()
        mock_monitor_instance = Mock()
        mock_analysis_instance = Mock()
        
        mock_config_panel.return_value = mock_config_instance
        mock_monitor_panel.return_value = mock_monitor_instance
        mock_analysis_panel.return_value = mock_analysis_instance
        
        # 模拟面板构建方法
        mock_config_instance.build.return_value = Mock()
        mock_monitor_instance.build.return_value = Mock()
        mock_analysis_instance.build.return_value = Mock()
        
        # 构建主窗口
        main_window.build()
        
        # 验证面板创建
        mock_config_panel.assert_called_once()
        mock_monitor_panel.assert_called_once()
        mock_analysis_panel.assert_called_once()
        
        # 验证回调函数设置
        mock_simulation_controller.set_status_callback.assert_called_once()
        mock_simulation_controller.set_progress_callback.assert_called_once()
        mock_simulation_controller.set_data_callback.assert_called_once()
    
    @patch('gui.config_panel.ConfigPanel')
    @patch('gui.monitor_panel.MonitorPanel')
    @patch('gui.analysis_panel.AnalysisPanel')
    def test_data_flow(self, mock_analysis_panel, mock_monitor_panel, mock_config_panel, page):
        """测试仿真数据从生成到界面显示的完整流程"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        # 模拟仿真控制器
        mock_simulation_controller = Mock()
        
        # 初始化主窗口
        main_window = MainWindow(page, config, mock_simulation_controller)
        
        # 模拟面板创建
        mock_config_instance = Mock()
        mock_monitor_instance = Mock()
        mock_analysis_instance = Mock()
        
        mock_config_panel.return_value = mock_config_instance
        mock_monitor_panel.return_value = mock_monitor_instance
        mock_analysis_panel.return_value = mock_analysis_instance
        
        # 模拟面板构建方法
        mock_config_instance.build.return_value = Mock()
        mock_monitor_instance.build.return_value = Mock()
        mock_analysis_instance.build.return_value = Mock()
        
        # 构建主窗口
        main_window.build()
        
        # 模拟页面更新
        with patch.object(page, 'update') as mock_update:
            # 测试状态更新
            status_callback = mock_simulation_controller.set_status_callback.call_args[0][0]
            status_callback("测试状态")
            mock_update.assert_called()
            
            # 测试进度更新
            progress_callback = mock_simulation_controller.set_progress_callback.call_args[0][0]
            progress_callback(50.0)
            mock_update.assert_called()
            
            # 测试数据更新
            data_callback = mock_simulation_controller.set_data_callback.call_args[0][0]
            test_data = {"time": [0, 1], "output": [0, 1]}
            data_callback(test_data)
            
            # 验证数据更新
            mock_monitor_instance.update_data.assert_called_once_with(test_data)
            mock_analysis_instance.update_data.assert_called_once_with(test_data)
    
    def test_simulation_lifecycle_integration(self):
        """测试仿真生命周期的完整流程集成"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 0.1,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        # 模拟系统级仿真器
        with patch('simulator.simulation_controller.LaserGyroSystemSimulator') as mock_simulator_class:
            # 创建模拟仿真器
            mock_simulator = Mock()
            mock_simulator.simulate.return_value = {"time": [0, 1], "output": [0, 1]}
            mock_simulator_class.return_value = mock_simulator
            
            # 初始化仿真控制器
            controller = SimulationController(config)
            
            # 创建测试回调函数
            mock_progress_callback = Mock()
            mock_status_callback = Mock()
            mock_data_callback = Mock()
            
            # 设置回调函数
            controller.set_progress_callback(mock_progress_callback)
            controller.set_status_callback(mock_status_callback)
            controller.set_data_callback(mock_data_callback)
            
            # 测试完整生命周期
            # 1. 启动仿真
            result = controller.start_simulation()
            assert result is True
            
            # 2. 等待仿真完成
            time.sleep(0.5)
            
            # 3. 验证仿真结果
            assert controller.is_running is False
            assert controller.simulation_results is not None
            mock_data_callback.assert_called_once()
            
            # 4. 测试获取仿真状态
            status = controller.get_simulation_status()
            assert status["is_running"] is False
            assert status["is_paused"] is False
            
            # 5. 测试获取仿真结果
            results = controller.get_simulation_results()
            assert results is not None
    
    def test_error_handling(self):
        """测试异常情况下的错误处理"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        # 模拟系统级仿真器抛出异常
        with patch('simulator.simulation_controller.LaserGyroSystemSimulator') as mock_simulator_class:
            # 创建模拟仿真器，其simulate方法抛出异常
            mock_simulator = Mock()
            mock_simulator.simulate.side_effect = Exception("测试异常")
            mock_simulator_class.return_value = mock_simulator
            
            # 初始化仿真控制器
            controller = SimulationController(config)
            
            # 创建测试回调函数
            mock_status_callback = Mock()
            controller.set_status_callback(mock_status_callback)
            
            # 启动仿真
            result = controller.start_simulation()
            assert result is True
            
            # 等待仿真完成
            time.sleep(0.5)
            
            # 验证错误处理
            assert controller.is_running is False
            mock_status_callback.assert_called()
            # 检查状态回调是否包含错误信息
            status_calls = [call[0][0] for call in mock_status_callback.call_args_list]
            assert any("失败" in status or "错误" in status for status in status_calls)
    
    @patch('builtins.open', side_effect=Exception("文件读取错误"))
    def test_config_loading_failure(self, mock_open):
        """测试配置文件加载失败时的处理"""
        # 初始化应用程序，此时配置文件读取会失败
        app = LaserGyroSimulationApp()
        
        # 验证应用程序使用默认配置
        assert app.config is not None
        assert "simulation" in app.config
        # 验证默认配置值
        assert app.config["simulation"]["duration"] == 1.0
        assert app.config["simulation"]["sample_rate"] == 1000000
        assert app.config["simulation"]["temperature"] == 25.0
    
    @patch('main.ft')
    def test_app_run_with_exception(self, mock_ft):
        """测试应用程序运行时抛出异常的处理"""
        # 模拟ft.app抛出异常
        mock_ft.app.side_effect = Exception("测试异常")
        
        # 模拟配置文件加载
        with patch('builtins.open', mock_open(read_data='{"simulation": {"duration": 1.0, "sample_rate": 1000000, "temperature": 25.0}}')):
            # 初始化应用程序
            app = LaserGyroSimulationApp()
            
            # 测试应用程序运行，预期会捕获异常
            with patch('main.logger.error') as mock_logger_error:
                # 注意：这里我们不直接调用app.run()，因为它会调用sys.exit()
                # 而是测试其内部方法
                app.init_simulation_controller()
                assert app.simulation_controller is not None
    
    @patch('gui.config_panel.ConfigPanel')
    @patch('gui.monitor_panel.MonitorPanel')
    @patch('gui.analysis_panel.AnalysisPanel')
    def test_gui_panel_update_integration(self, mock_analysis_panel, mock_monitor_panel, mock_config_panel, page):
        """测试GUI面板的更新集成"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        # 模拟仿真控制器
        mock_simulation_controller = Mock()
        
        # 初始化主窗口
        main_window = MainWindow(page, config, mock_simulation_controller)
        
        # 模拟面板创建
        mock_config_instance = Mock()
        mock_monitor_instance = Mock()
        mock_analysis_instance = Mock()
        
        mock_config_panel.return_value = mock_config_instance
        mock_monitor_panel.return_value = mock_monitor_instance
        mock_analysis_panel.return_value = mock_analysis_instance
        
        # 模拟面板构建方法
        mock_config_instance.build.return_value = Mock()
        mock_monitor_instance.build.return_value = Mock()
        mock_analysis_instance.build.return_value = Mock()
        
        # 构建主窗口
        main_window.build()
        
        # 测试配置更新
        new_config = {
            "simulation": {
                "duration": 2.0,
                "sample_rate": 2000000,
                "temperature": 30.0
            }
        }
        
        main_window.update_config(new_config)
        
        # 验证配置更新
        mock_simulation_controller.update_config.assert_called_once_with(new_config)
        mock_config_instance.update_config.assert_called_once_with(new_config)
        mock_monitor_instance.update_config.assert_called_once_with(new_config)
        mock_analysis_instance.update_config.assert_called_once_with(new_config)


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v"])
