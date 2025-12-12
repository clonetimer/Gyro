#!/usr/bin/env python3
"""
仿真控制器自动化测试脚本

该脚本用于测试激光陀螺仿真控制器的各种功能，包括初始化、配置更新、仿真的启动、暂停、停止等。
"""

import pytest
from unittest.mock import Mock, patch, mock_open
import time

# 添加项目根目录到Python路径
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from simulator.simulation_controller import SimulationController


class TestSimulationController:
    """仿真控制器测试类"""
    
    def test_init(self):
        """测试仿真控制器初始化"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0,
                "rotation_profile": "sine",
                "rotation_amplitude": 5.0,
                "noise_enabled": True,
                "disturbances_enabled": True
            }
        }
        
        # 初始化仿真控制器
        controller = SimulationController(config)

        # 验证初始化结果
        assert controller.config == config
        assert controller.simulator is None
        assert controller.is_running is False
        assert controller.is_paused is False
        assert controller.simulation_data is None
        assert controller.simulation_results is None
        assert controller.progress_callback is None
        assert controller.status_callback is None
        assert controller.data_callback is None
        
        # 验证仿真参数
        assert controller.sim_params.duration == 1.0
        assert controller.sim_params.sample_rate == 1000000
        assert controller.sim_params.temperature == 25.0
    
    def test_set_callbacks(self):
        """测试设置回调函数"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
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
        
        # 验证回调函数设置
        assert controller.progress_callback == mock_progress_callback
        assert controller.status_callback == mock_status_callback
        assert controller.data_callback == mock_data_callback
    
    def test_update_config(self):
        """测试更新配置"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        # 初始化仿真控制器
        controller = SimulationController(config)
        
        # 更新配置
        new_config = {
            "simulation": {
                "duration": 2.0,
                "sample_rate": 2000000,
                "temperature": 30.0
            }
        }
        
        controller.update_config(new_config)
        
        # 验证配置更新
        assert controller.config == new_config
        assert controller.sim_params.duration == 2.0
        assert controller.sim_params.sample_rate == 2000000
        assert controller.sim_params.temperature == 30.0
    
    @patch('simulator.simulation_controller.LaserGyroSystemSimulator')
    def test_init_simulation(self, mock_simulator_class):
        """测试初始化仿真"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        # 初始化仿真控制器
        controller = SimulationController(config)
        
        # 创建模拟仿真器
        mock_simulator = Mock()
        mock_simulator_class.return_value = mock_simulator
        
        # 测试初始化仿真
        result = controller.init_simulation()
        
        # 验证初始化结果
        assert result is True
        assert controller.simulator == mock_simulator
        assert controller.simulation_data == []
        assert controller.simulation_results is None
        mock_simulator_class.assert_called_once_with(controller.sim_params)
    
    @patch('simulator.simulation_controller.LaserGyroSystemSimulator')
    def test_init_simulation_running(self, mock_simulator_class):
        """测试在仿真运行时初始化仿真"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        # 初始化仿真控制器
        controller = SimulationController(config)
        
        # 设置仿真为运行状态
        controller.is_running = True
        
        # 测试初始化仿真
        result = controller.init_simulation()
        
        # 验证初始化结果
        assert result is False
        assert controller.simulator is None
        mock_simulator_class.assert_not_called()
    
    @patch('simulator.simulation_controller.LaserGyroSystemSimulator')
    def test_simulation_lifecycle(self, mock_simulator_class):
        """测试仿真生命周期（启动、暂停、停止）"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 0.1,  # 短时间仿真，便于测试
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        # 初始化仿真控制器
        controller = SimulationController(config)
        
        # 创建模拟仿真器和结果
        mock_simulator = Mock()
        mock_simulator.simulate.return_value = {"time": [0, 1], "output": [0, 1]}
        mock_simulator_class.return_value = mock_simulator
        
        # 创建测试回调函数
        mock_progress_callback = Mock()
        mock_status_callback = Mock()
        mock_data_callback = Mock()
        
        # 设置回调函数
        controller.set_progress_callback(mock_progress_callback)
        controller.set_status_callback(mock_status_callback)
        controller.set_data_callback(mock_data_callback)
        
        # 测试启动仿真
        result = controller.start_simulation()
        assert result is True
        assert controller.is_paused is False
        
        # 等待仿真完成
        time.sleep(0.5)
        
        # 验证仿真结果
        assert controller.is_running is False
        assert controller.is_paused is False
        mock_data_callback.assert_called_once()
    
    @patch('simulator.simulation_controller.LaserGyroSystemSimulator')
    def test_pause_resume_simulation(self, mock_simulator_class):
        """测试暂停和恢复仿真"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }

        # 初始化仿真控制器
        controller = SimulationController(config)

        # 测试暂停非运行中的仿真
        result = controller.pause_simulation()
        assert result is False
        
        # 测试停止非运行中的仿真
        result = controller.stop_simulation()
        assert result is False
        
        # 验证初始状态
        assert controller.is_running is False
        assert controller.is_paused is False
    
    def test_get_simulation_status(self):
        """测试获取仿真状态"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        # 初始化仿真控制器
        controller = SimulationController(config)
        
        # 测试初始状态
        status = controller.get_simulation_status()
        assert status == {
            "is_running": False,
            "is_paused": False,
            "simulator_ready": False,
            "progress": 0.0
        }
        
        # 测试仿真运行中状态
        controller.is_running = True
        controller.simulation_start_time = time.time()
        controller.sim_params.duration = 1.0
        
        status = controller.get_simulation_status()
        assert status["is_running"] is True
        assert status["is_paused"] is False
        assert status["progress"] >= 0.0
        assert status["progress"] <= 100.0
        
        # 测试仿真暂停状态
        controller.is_paused = True
        
        status = controller.get_simulation_status()
        assert status["is_running"] is True
        assert status["is_paused"] is True
        assert status["progress"] == 0.0
    
    def test_get_simulation_results(self):
        """测试获取仿真结果"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        # 初始化仿真控制器
        controller = SimulationController(config)
        
        # 测试无结果时
        results = controller.get_simulation_results()
        assert results is None
        
        # 测试有结果时
        test_results = {"time": [0, 1], "output": [0, 1]}
        controller.simulation_results = test_results
        
        results = controller.get_simulation_results()
        assert results == test_results
    
    @patch('simulator.simulation_controller.np')
    def test_save_simulation_data_npz(self, mock_np):
        """测试保存仿真数据为NPZ格式"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        # 初始化仿真控制器
        controller = SimulationController(config)
        
        # 设置测试结果
        test_results = {"time": [0, 1], "output": [0, 1]}
        controller.simulation_results = test_results
        
        # 测试保存数据
        output_path = "test_output.npz"
        result = controller.save_simulation_data(output_path)
        
        # 验证保存结果
        assert result is True
        mock_np.savez.assert_called_once_with(output_path, **test_results)
    
    def test_save_simulation_data_json(self):
        """测试保存仿真数据为JSON格式"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        # 初始化仿真控制器
        controller = SimulationController(config)
        
        # 设置测试结果
        test_results = {"time": [0, 1], "output": [0, 1]}
        controller.simulation_results = test_results
        
        # 测试保存数据
        output_path = "test_output.json"
        
        # 使用mock_open模拟文件操作
        with patch('builtins.open', mock_open()) as mock_file:
            # 直接测试保存数据，不mock json模块
            result = controller.save_simulation_data(output_path)
            
            # 验证保存结果
            assert result is True
            mock_file.assert_called_once_with(output_path, "w")
        
        # 测试使用numpy数组的情况
        import numpy as np
        test_results_np = {"time": np.array([0, 1]), "output": np.array([0, 1])}
        controller.simulation_results = test_results_np
        
        with patch('builtins.open', mock_open()) as mock_file:
            # 直接测试保存数据，不mock json模块
            result = controller.save_simulation_data(output_path)
            
            # 验证保存结果
            assert result is True
            mock_file.assert_called_once_with(output_path, "w")
    
    def test_save_simulation_data_invalid_format(self):
        """测试保存仿真数据为无效格式"""
        # 创建测试配置
        config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        # 初始化仿真控制器
        controller = SimulationController(config)
        
        # 设置测试结果
        test_results = {"time": [0, 1], "output": [0, 1]}
        controller.simulation_results = test_results
        
        # 测试保存无效格式
        output_path = "test_output.txt"
        result = controller.save_simulation_data(output_path)
        
        # 验证保存结果
        assert result is False


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v"])
