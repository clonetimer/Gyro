#!/usr/bin/env python3
"""
测试运行环境配置

该文件用于配置测试环境、提供测试夹具（fixtures）、管理测试资源的生命周期，
并统一测试报告格式。
"""

import pytest
from unittest.mock import Mock, MagicMock
import flet as ft
import sys
import os

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="function")
def page():
    """
    提供模拟的Flet页面对象
    
    该夹具用于测试FLET界面组件，提供一个模拟的Page对象，
    包含常用的方法和属性。
    
    Returns:
        Mock: 模拟的Page对象
    """
    # 创建模拟的Page对象
    mock_page = Mock(spec=ft.Page)
    
    # 设置基本属性
    mock_page.title = "测试页面"
    mock_page.window_width = 1200
    mock_page.window_height = 800
    mock_page.theme_mode = ft.ThemeMode.LIGHT
    
    # 设置方法
    mock_page.add = Mock()
    mock_page.update = Mock()
    mock_page.remove = Mock()
    mock_page.clean = Mock()
    mock_page.go = Mock()
    mock_page.controls = []
    mock_page.app = Mock()
    
    return mock_page


@pytest.fixture(scope="function")
def test_config():
    """
    提供测试配置
    
    该夹具用于提供测试所需的配置字典，包含仿真参数、界面配置等。
    
    Returns:
        dict: 测试配置字典
    """
    return {
        "simulation": {
            "duration": 1.0,
            "sample_rate": 1000000,
            "temperature": 25.0,
            "rotation_profile": "sine",
            "rotation_amplitude": 5.0,
            "noise_enabled": True,
            "disturbances_enabled": True
        },
        "interface": {
            "theme": "light",
            "language": "zh-CN",
            "auto_save": True
        }
    }


@pytest.fixture(scope="function")
def mock_simulation_controller():
    """
    提供模拟的仿真控制器
    
    该夹具用于提供一个模拟的SimulationController对象，
    用于测试GUI组件与仿真控制器的交互。
    
    Returns:
        Mock: 模拟的SimulationController对象
    """
    from simulator.simulation_controller import SimulationController
    
    # 创建模拟的SimulationController对象
    mock_controller = Mock(spec=SimulationController)
    
    # 设置基本属性
    mock_controller.config = {
        "simulation": {
            "duration": 1.0,
            "sample_rate": 1000000,
            "temperature": 25.0
        }
    }
    mock_controller.is_running = False
    mock_controller.is_paused = False
    mock_controller.simulation_results = None
    
    # 设置方法
    mock_controller.set_progress_callback = Mock()
    mock_controller.set_status_callback = Mock()
    mock_controller.set_data_callback = Mock()
    mock_controller.update_config = Mock()
    mock_controller.init_simulation = Mock(return_value=True)
    mock_controller.start_simulation = Mock(return_value=True)
    mock_controller.pause_simulation = Mock(return_value=True)
    mock_controller.stop_simulation = Mock(return_value=True)
    mock_controller.get_simulation_status = Mock(return_value={
        "is_running": False,
        "is_paused": False,
        "simulator_ready": True,
        "progress": 0.0
    })
    mock_controller.get_simulation_results = Mock(return_value=None)
    mock_controller.calculate_performance_metrics = Mock(return_value={})
    mock_controller.save_simulation_data = Mock(return_value=True)
    
    return mock_controller


@pytest.fixture(scope="function")
def mock_main_window(page, test_config, mock_simulation_controller):
    """
    提供模拟的主窗口
    
    该夹具用于提供一个模拟的MainWindow对象，
    用于测试主窗口的构建和功能。
    
    Returns:
        Mock: 模拟的MainWindow对象
    """
    from gui.main_window import MainWindow
    
    # 创建MainWindow对象
    main_window = MainWindow(page, test_config, mock_simulation_controller)
    
    # 模拟面板创建
    main_window.config_panel = Mock()
    main_window.config_panel.build = Mock(return_value=Mock())
    main_window.config_panel.update_config = Mock()
    
    main_window.monitor_panel = Mock()
    main_window.monitor_panel.build = Mock(return_value=Mock())
    main_window.monitor_panel.update_config = Mock()
    main_window.monitor_panel.update_data = Mock()
    
    main_window.analysis_panel = Mock()
    main_window.analysis_panel.build = Mock(return_value=Mock())
    main_window.analysis_panel.update_config = Mock()
    main_window.analysis_panel.update_data = Mock()
    
    return main_window


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """
    设置测试环境
    
    该夹具用于在测试会话开始前设置测试环境，
    包括配置日志、设置环境变量等。
    
    Yields:
        None
    """
    import logging
    
    # 配置日志，只输出错误信息
    logging.basicConfig(
        level=logging.ERROR,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        encoding='utf-8'
    )
    
    # 设置环境变量
    os.environ['TEST_MODE'] = '1'
    
    yield
    
    # 清理测试环境
    if 'TEST_MODE' in os.environ:
        del os.environ['TEST_MODE']


@pytest.fixture(scope="function", autouse=True)
def setup_function(request):
    """
    在每个测试函数前执行的设置
    
    该夹具用于在每个测试函数前执行一些设置操作，
    如打印测试函数名称等。
    
    Args:
        request: 测试请求对象
    """
    # 打印测试函数名称
    print(f"\n=== 测试: {request.function.__name__} ===")
    
    yield
    
    # 测试函数执行后清理
    print(f"=== 测试完成: {request.function.__name__} ===")


# 配置测试报告格式
@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    """
    配置测试运行
    
    该钩子函数用于配置测试运行，
    如设置测试报告格式、测试超时时间等。
    
    Args:
        config: 测试配置对象
    """
    # 设置测试报告格式
    config.option.htmlpath = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'test_report.html'
    )
    config.option.self_contained_html = True
    
    # 设置测试超时时间（秒）
    config.option.timeout = 30


# 配置测试收集
@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config, items):
    """
    修改测试项
    
    该钩子函数用于修改测试项，
    如排序测试项、添加标记等。
    
    Args:
        config: 测试配置对象
        items: 测试项列表
    """
    # 按名称排序测试项
    items.sort(key=lambda x: x.name)
    
    # 为所有测试项添加默认标记
    for item in items:
        if "unit" not in item.keywords and "integration" not in item.keywords:
            item.add_marker(pytest.mark.unit)


# 配置测试结果输出
@pytest.hookimpl(tryfirst=True)
def pytest_terminal_summary(terminalreporter, exitstatus, config):
    """
    生成终端测试摘要
    
    该钩子函数用于在测试结束后生成终端测试摘要，
    包括测试通过数、失败数、跳过数等。
    
    Args:
        terminalreporter: 终端报告器
        exitstatus: 退出状态
        config: 测试配置对象
    """
    # 获取测试结果
    passed = len([rep for rep in terminalreporter.stats.get('passed', []) if rep.when == 'call'])
    failed = len([rep for rep in terminalreporter.stats.get('failed', []) if rep.when == 'call'])
    skipped = len([rep for rep in terminalreporter.stats.get('skipped', []) if rep.when == 'call'])
    errors = len([rep for rep in terminalreporter.stats.get('error', []) if rep.when == 'call'])
    
    # 输出测试摘要
    terminalreporter.write_sep("=", "测试摘要")
    terminalreporter.write(f"通过: {passed}\n")
    terminalreporter.write(f"失败: {failed}\n")
    terminalreporter.write(f"跳过: {skipped}\n")
    terminalreporter.write(f"错误: {errors}\n")
    terminalreporter.write(f"总测试数: {passed + failed + skipped + errors}\n")
    terminalreporter.write_sep("=")


# 配置测试超时
@pytest.hookimpl(tryfirst=True)
def pytest_addoption(parser):
    """
    添加测试选项
    
    该钩子函数用于添加测试选项，
    如测试超时时间、测试报告格式等。
    
    Args:
        parser: 测试选项解析器
    """
    parser.addoption(
        "--timeout", action="store", default=30,
        help="测试超时时间（秒）"
    )
    
    parser.addoption(
        "--html", action="store", default="test_report.html",
        help="HTML测试报告路径"
    )
    
    parser.addoption(
        "--self-contained-html", action="store_true", default=True,
        help="生成自包含的HTML报告"
    )
