#!/usr/bin/env python3
"""
FLET界面自动化测试脚本

该脚本用于测试激光陀螺仿真平台的FLET界面，包括界面构建、标签页切换、状态更新等功能。
"""

import pytest
import flet as ft
from unittest.mock import Mock, patch
from pathlib import Path

# 添加项目根目录到Python路径
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gui.main_window import MainWindow
from gui.palette import SIGNAL


class TestFletInterface:
    """FLET界面测试类"""
    
    def test_main_window_init(self, page: ft.Page):
        """测试主窗口初始化"""
        # 创建模拟配置和仿真控制器
        mock_config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        mock_controller = Mock()
        
        # 初始化主窗口
        main_window = MainWindow(page, mock_config, mock_controller)
        
        # 验证主窗口属性
        assert main_window.page == page
        assert main_window.config == mock_config
        assert main_window.simulation_controller == mock_controller
        assert main_window.config_panel is None
        assert main_window.monitor_panel is None
        assert main_window.analysis_panel is None
    
    def test_main_window_build(self, page: ft.Page):
        """测试主窗口构建"""
        # 创建模拟配置和仿真控制器
        mock_config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        mock_controller = Mock()
        
        # 初始化主窗口
        main_window = MainWindow(page, mock_config, mock_controller)
        
        # 模拟面板构建
        with patch.object(main_window, '_create_config_panel') as mock_create_config_panel:
            with patch.object(main_window, '_create_monitor_panel') as mock_create_monitor_panel:
                with patch.object(main_window, '_create_analysis_panel') as mock_create_analysis_panel:
                    with patch.object(main_window, '_create_tabs') as mock_create_tabs:
                        with patch.object(main_window, '_create_status_bar') as mock_create_status_bar:
                            with patch.object(main_window, '_setup_callbacks') as mock_setup_callbacks:
                                # 构建主窗口
                                main_window.build()
                                
                                # 验证方法调用
                                mock_create_config_panel.assert_called_once()
                                mock_create_monitor_panel.assert_called_once()
                                mock_create_analysis_panel.assert_called_once()
                                mock_create_tabs.assert_called_once()
                                mock_create_status_bar.assert_called_once()
                                mock_setup_callbacks.assert_called_once()
    
    def test_on_status_update(self, page: ft.Page):
        """测试状态更新回调"""
        # 创建模拟配置和仿真控制器
        mock_config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        mock_controller = Mock()
        
        # 初始化主窗口
        main_window = MainWindow(page, mock_config, mock_controller)
        
        main_window._create_status_bar()
        
        # 模拟页面更新
        with patch.object(page, 'update') as mock_update:
            # 测试不同状态更新
            test_cases = [
                ("初始化完成", ft.Colors.GREEN_800),
                ("仿真开始", SIGNAL),
                ("仿真失败", ft.Colors.RED_800),
                ("仿真完成", ft.Colors.GREEN_800)
            ]
            
            for status, expected_color in test_cases:
                main_window._on_status_update(status)
                
                # 验证状态更新
                assert main_window.status_label.value == status
                assert main_window.status_label.color == expected_color
                mock_update.assert_called()
    
    def test_on_progress_update(self, page: ft.Page):
        """测试进度更新回调"""
        # 创建模拟配置和仿真控制器
        mock_config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }

        mock_controller = Mock()

        # 初始化主窗口
        main_window = MainWindow(page, mock_config, mock_controller)

        main_window._create_status_bar()

        # 模拟页面更新
        with patch.object(page, 'update') as mock_update:
            test_cases = [
                (0.0, False),
                (50.0, True),
                (100.0, False)
            ]
            
            for progress, expected_visible in test_cases:
                main_window._on_progress_update(progress)
                
                # 验证进度更新
                assert main_window.progress_bar.value == progress / 100
                assert main_window.progress_bar.visible == expected_visible
                mock_update.assert_called()
    
    def test_update_config(self, page: ft.Page):
        """测试配置更新"""
        # 创建模拟配置和仿真控制器
        mock_config = {
            "simulation": {
                "duration": 1.0,
                "sample_rate": 1000000,
                "temperature": 25.0
            }
        }
        
        mock_controller = Mock()
        
        # 初始化主窗口
        main_window = MainWindow(page, mock_config, mock_controller)
        
        # 模拟面板创建
        mock_config_panel = Mock()
        mock_monitor_panel = Mock()
        mock_analysis_panel = Mock()
        
        main_window.config_panel = mock_config_panel
        main_window.monitor_panel = mock_monitor_panel
        main_window.analysis_panel = mock_analysis_panel
        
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
        assert main_window.config == new_config
        mock_controller.update_config.assert_called_once_with(new_config)
        mock_config_panel.update_config.assert_called_once_with(new_config)
        mock_monitor_panel.update_config.assert_called_once_with(new_config)
        mock_analysis_panel.update_config.assert_called_once_with(new_config)


if __name__ == "__main__":
    # 运行测试
    pytest.main([__file__, "-v"])
