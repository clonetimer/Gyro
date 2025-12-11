"""组件单元测试

该模块包含各种组件的单元测试，
用于验证组件的核心功能。
"""

import unittest
import matplotlib
matplotlib.use('Agg')  # 使用无显示后端
from interface.components import (
    Button, IconButton, FloatingActionButton,
    Input, TextField, NumericInput, Slider, Checkbox, Switch,
    Dropdown, RadioGroup,
    DataTable,
    Container, Card, Column, Row,
    Text,
    ProgressBar, CircularProgress,
    LineChart, BarChart
)

class TestComponents(unittest.TestCase):
    """组件单元测试类"""
    
    def test_button_initialization(self):
        """测试按钮组件初始化"""
        button = Button(
            text="测试按钮",
            on_click=lambda e: None,
            color="white",
            bgcolor="blue",
            width=150
        )
        
        self.assertEqual(button._properties['text'], "测试按钮")
        self.assertEqual(button._properties['color'], "white")
        self.assertEqual(button._properties['bgcolor'], "blue")
        self.assertEqual(button._properties['width'], 150)
    
    def test_input_initialization(self):
        """测试输入框组件初始化"""
        input_field = Input(
            label="测试输入框",
            placeholder="请输入内容",
            value="初始值",
            width=300
        )
        
        self.assertEqual(input_field._properties['label'], "测试输入框")
        self.assertEqual(input_field._properties['placeholder_text'], "请输入内容")
        self.assertEqual(input_field._properties['value'], "初始值")
        self.assertEqual(input_field._properties['width'], 300)
    
    def test_text_initialization(self):
        """测试文本组件初始化"""
        text = Text(
            value="测试文本",
            size=20,
            color="red",
            weight="bold",
            italic=True,
            underline=True
        )
        
        self.assertEqual(text._properties['value'], "测试文本")
        self.assertEqual(text._properties['size'], 20)
        self.assertEqual(text._properties['color'], "red")
    
    def test_progress_bar_initialization(self):
        """测试进度条组件初始化"""
        progress_bar = ProgressBar(
            value=0.5,
            color="green",
            bgcolor="gray",
            width=300,
            height=10
        )
        
        self.assertEqual(progress_bar._properties['value'], 0.5)
        self.assertEqual(progress_bar._properties['color'], "green")
        self.assertEqual(progress_bar._properties['bgcolor'], "gray")
    
    def test_container_initialization(self):
        """测试容器组件初始化"""
        container = Container(
            padding=10,
            margin=5,
            width=200,
            height=100,
            bgcolor="lightgray",
            border_radius=5
        )
        
        self.assertEqual(container._properties['padding'], 10)
        self.assertEqual(container._properties['margin'], 5)
        self.assertEqual(container._properties['width'], 200)
        self.assertEqual(container._properties['height'], 100)
    
    def test_layout_initialization(self):
        """测试布局组件初始化"""
        # 测试列布局
        column = Column(
            spacing=10,
            alignment="center",
            horizontal_alignment="center"
        )
        
        # 测试行布局
        row = Row(
            spacing=15,
            alignment="center",
            vertical_alignment="center"
        )
        
        self.assertEqual(column._properties['spacing'], 10)
        self.assertEqual(row._properties['spacing'], 15)
    
    def test_line_chart_initialization(self):
        """测试折线图组件初始化"""
        line_chart = LineChart(
            width=600,
            height=400,
            title="测试折线图",
            xlabel="X轴",
            ylabel="Y轴",
            grid=True
        )
        
        self.assertEqual(line_chart._properties['width'], 600)
        self.assertEqual(line_chart._properties['height'], 400)
    
    def test_bar_chart_initialization(self):
        """测试柱状图组件初始化"""
        bar_chart = BarChart(
            width=600,
            height=400,
            title="测试柱状图",
            xlabel="X轴",
            ylabel="Y轴",
            grid=True
        )
        
        self.assertEqual(bar_chart._properties['width'], 600)
        self.assertEqual(bar_chart._properties['height'], 400)
    
    def test_event_binding(self):
        """测试组件事件绑定"""
        # 测试按钮事件绑定
        button_clicked = False
        def on_button_click(e):
            nonlocal button_clicked
            button_clicked = True
        
        button = Button(text="测试按钮", on_click=on_button_click)
        self.assertEqual(len(button._events), 1)
        self.assertIsInstance(button._events['click'], type(on_button_click))
        
        # 测试输入框事件绑定
        input_changed = False
        def on_input_change(e):
            nonlocal input_changed
            input_changed = True
        
        input_field = Input(on_change=on_input_change)
        self.assertEqual(len(input_field._events), 1)
        self.assertIsInstance(input_field._events['change'], type(on_input_change))
    
    def test_child_management(self):
        """测试组件的子组件管理"""
        # 测试列布局添加子组件
        column = Column()
        button1 = Button(text="按钮1")
        button2 = Button(text="按钮2")
        
        column.add_child(button1).add_child(button2)
        children = column.get_children()
        
        self.assertEqual(len(children), 2)
        self.assertIn(button1, children)
        self.assertIn(button2, children)
        
        # 测试移除子组件
        column.remove_child(button1)
        children = column.get_children()
        self.assertEqual(len(children), 1)
        self.assertNotIn(button1, children)
        self.assertIn(button2, children)
    
    def test_datatable_initialization(self):
        """测试数据表格组件初始化"""
        columns = [
            ("列1", "field1", 100),
            ("列2", "field2", 150),
            ("列3", "field3", 200)
        ]
        
        rows = [
            {"field1": "值1", "field2": "值2", "field3": "值3"},
            {"field1": "值4", "field2": "值5", "field3": "值6"}
        ]
        
        datatable = DataTable(columns=columns, rows=rows)
        self.assertIsNotNone(datatable)
    
    def test_dropdown_initialization(self):
        """测试下拉菜单组件初始化"""
        dropdown = Dropdown(
            label="测试下拉菜单",
            options=[("option1", "选项1"), ("option2", "选项2")],
            value="option1"
        )
        self.assertIsNotNone(dropdown)
    
    def test_checkbox_initialization(self):
        """测试复选框组件初始化"""
        checkbox = Checkbox(
            label="测试复选框",
            value=True,
            on_change=lambda e: None
        )
        self.assertEqual(checkbox._properties['label'], "测试复选框")
        self.assertEqual(checkbox._properties['value'], True)
    
    def test_switch_initialization(self):
        """测试开关组件初始化"""
        switch = Switch(
            label="测试开关",
            value=False,
            on_change=lambda e: None
        )
        self.assertEqual(switch._properties['label'], "测试开关")
        self.assertEqual(switch._properties['value'], False)
    
    def test_radio_group_initialization(self):
        """测试单选组组件初始化"""
        radio_group = RadioGroup(
            value="option1",
            options=[("option1", "选项1"), ("option2", "选项2")],
            on_change=lambda e: None
        )
        self.assertIsNotNone(radio_group)
    
    def test_slider_initialization(self):
        """测试滑块组件初始化"""
        slider = Slider(
            value=50.0,
            min=0.0,
            max=100.0,
            divisions=10,
            on_change=lambda e: None
        )
        self.assertEqual(slider._properties['value'], 50.0)
        self.assertEqual(slider._properties['min'], 0.0)
        self.assertEqual(slider._properties['max'], 100.0)
        self.assertEqual(slider._properties['divisions'], 10)

if __name__ == '__main__':
    unittest.main()