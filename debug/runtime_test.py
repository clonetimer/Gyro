"""主程序运行时测试脚本

该脚本用于测试主程序的实际运行情况，特别是UI组件的构建和事件处理。
"""

import sys
import os
import time
import logging
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# 配置日志
log_dir = os.path.join(os.path.dirname(__file__), 'logs')
os.makedirs(log_dir, exist_ok=True)

log_file = os.path.join(log_dir, f'runtime_test_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('runtime_test')

def test_component_construction():
    """测试组件构建"""
    logger.info("开始测试组件构建")
    
    try:
        from interface.components import (
            Button, Input, Dropdown, Checkbox, 
            Column, Row, Card, Text, ProgressBar
        )
        
        # 测试按钮构建
        button = Button(
            text="测试按钮",
            on_click=lambda e: logger.debug("按钮被点击"),
            color="white",
            bgcolor="blue"
        )
        logger.info("成功构建按钮组件")
        
        # 测试输入框构建
        input_field = Input(
            label="测试输入框",
            placeholder="请输入内容",
            value="初始值"
        )
        logger.info("成功构建输入框组件")
        
        # 测试下拉菜单构建
        dropdown = Dropdown(
            label="测试下拉菜单",
            options=[("option1", "选项1"), ("option2", "选项2")],
            value="option1"
        )
        logger.info("成功构建下拉菜单组件")
        
        # 测试复选框构建
        checkbox = Checkbox(
            label="测试复选框",
            value=True
        )
        logger.info("成功构建复选框组件")
        
        # 测试布局构建
        layout = Column(
            controls=[
                Text("测试布局"),
                button,
                input_field,
                dropdown,
                checkbox,
                ProgressBar(value=0.5)
            ],
            spacing=10
        )
        logger.info("成功构建布局组件")
        
        # 测试卡片构建
        card = Card(
            title="测试卡片",
            content=layout
        )
        logger.info("成功构建卡片组件")
        
        logger.info("所有组件构建测试通过")
        return True
    except Exception as e:
        logger.error(f"组件构建测试失败: {e}")
        return False

def test_event_handling():
    """测试事件处理"""
    logger.info("开始测试事件处理")
    
    try:
        from interface.events import subscribe, publish
        
        # 测试多个事件处理函数
        results = []
        
        def handler1(data):
            results.append(f"handler1: {data}")
            logger.debug(f"handler1 被调用，数据: {data}")
        
        def handler2(data):
            results.append(f"handler2: {data}")
            logger.debug(f"handler2 被调用，数据: {data}")
        
        # 订阅同一事件的多个处理函数
        subscribe("multi_handler_event", handler1)
        subscribe("multi_handler_event", handler2)
        logger.info("成功订阅多个事件处理函数")
        
        # 发布事件
        publish("multi_handler_event", "测试数据")
        logger.info("成功发布事件")
        
        # 验证所有处理函数被调用
        expected_results = ["handler1: 测试数据", "handler2: 测试数据"]
        if results == expected_results:
            logger.info("多事件处理函数测试通过")
        else:
            logger.error(f"多事件处理函数测试失败: 预期 {expected_results}, 实际 {results}")
            return False
        
        # 测试事件清理
        from interface.events import event_bus
        event_bus.clear("multi_handler_event")
        
        # 再次发布事件，应该没有处理函数被调用
        results.clear()
        publish("multi_handler_event", "测试数据2")
        if not results:
            logger.info("事件清理测试通过")
        else:
            logger.error(f"事件清理测试失败: 预期 [], 实际 {results}")
            return False
        
        logger.info("所有事件处理测试通过")
        return True
    except Exception as e:
        logger.error(f"事件处理测试失败: {e}")
        return False

def test_chart_update():
    """测试图表更新"""
    logger.info("开始测试图表更新")
    
    try:
        from interface.components import LineChart
        import numpy as np
        
        # 创建折线图
        chart = LineChart(
            width=600,
            height=400,
            title="测试折线图",
            xlabel="X轴",
            ylabel="Y轴"
        )
        logger.info("成功创建折线图")
        
        # 生成测试数据
        x_data = np.linspace(0, 10, 100)
        y_data = np.sin(x_data) + 0.1 * np.sin(10 * x_data)
        
        # 更新图表数据
        chart.update_chart(x_data, y_data)
        logger.info("成功更新图表数据")
        
        # 测试实时数据更新
        for i in range(10):
            time.sleep(0.1)
            x_data = np.linspace(i, i+10, 100)
            y_data = np.sin(x_data) + 0.1 * np.sin(10 * x_data)
            chart.update_chart(x_data, y_data)
        
        logger.info("图表更新测试通过")
        return True
    except Exception as e:
        logger.error(f"图表更新测试失败: {e}")
        return False

def test_gyro_app_initialization():
    """测试陀螺仪应用初始化"""
    logger.info("开始测试陀螺仪应用初始化")
    
    try:
        from src.main_program import GyroSimulationApp
        from unittest.mock import MagicMock
        
        # 创建模拟的Page对象
        mock_page = MagicMock()
        mock_page.title = ""
        mock_page.controls = []
        mock_page.add = MagicMock()
        mock_page.update = MagicMock()
        
        # 初始化应用
        app = GyroSimulationApp(mock_page)
        logger.info("成功初始化陀螺仪应用")
        
        # 验证应用属性
        logger.info(f"应用状态: running={app.is_simulation_running}, paused={app.is_simulation_paused}")
        
        # 测试应用方法
        app.log("测试日志消息")
        logger.info(f"日志长度: {len(app.logs)}")
        
        # 测试生成陀螺仪数据
        data = app.generate_gyro_data(0.0)
        logger.info(f"生成的陀螺仪数据: {data}")
        
        logger.info("陀螺仪应用初始化测试通过")
        return True
    except Exception as e:
        logger.error(f"陀螺仪应用初始化测试失败: {e}")
        return False

def main():
    """主测试函数"""
    logger.info("开始运行时测试")
    
    # 运行各项测试
    test_results = {
        "component_construction": test_component_construction(),
        "event_handling": test_event_handling(),
        "chart_update": test_chart_update(),
        "gyro_app_initialization": test_gyro_app_initialization()
    }
    
    # 汇总测试结果
    logger.info("\n测试结果汇总:")
    passed = 0
    total = len(test_results)
    
    for test_name, result in test_results.items():
        status = "通过" if result else "失败"
        logger.info(f"{test_name}: {status}")
        if result:
            passed += 1
    
    logger.info(f"\n总体测试结果: {passed}/{total} 通过")
    
    if passed == total:
        logger.info("所有运行时测试均已通过，主程序运行正常")
        return True
    else:
        logger.error("部分运行时测试失败，主程序存在问题")
        return False

if __name__ == "__main__":
    main()
