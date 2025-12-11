"""基础示例

该示例展示了如何使用Gyro Interface工具集创建一个简单的交互仿真界面，
包括各种组件的创建、配置和事件绑定。
"""

# 使用相对导入
from .. import App, Page
from ..components import (
    Button, IconButton, FloatingActionButton,
    Input, TextField, NumericInput, Slider, Checkbox, Switch,
    Dropdown, RadioGroup,
    DataTable
)
import flet as ft
from ..layout import Column, Row, Container, Card
from ..events import publish, subscribe

# 创建应用实例
app = App(title="Gyro Interface 基础示例", width=900, height=600)

# 定义全局变量，用于组件间通信
counter = 0

# 订阅事件
subscribe("counter_updated", lambda value: print(f"计数器更新: {value}"))

def main(page: Page):
    """主函数，创建和配置界面
    
    Args:
        page: Page对象，用于操作界面
    """
    # 全局变量
    global counter
    
    # 设置页面主题
    page.set_theme_mode("light")
    
    # 创建各种组件
    
    # 1. 按钮组件
    def on_button_click(e):
        """按钮点击事件处理函数"""
        global counter
        counter += 1
        counter_label.value = f"计数器: {counter}"
        page.update()
        # 发布事件
        publish("counter_updated", counter)
    
    button = Button(
        text="点击我",
        on_click=on_button_click,
        color="white",
        bgcolor="blue",
        width=150
    )
    
    icon_button = IconButton(
        icon="add",
        on_click=on_button_click,
        color="green",
        icon_size=24
    )
    
    fab = FloatingActionButton(
        icon="refresh",
        on_click=lambda e: print("刷新按钮被点击"),
        bgcolor="red"
    )
    
    # 2. 输入组件
    def on_text_change(e):
        """文本变化事件处理函数"""
        print(f"文本变化: {e.control.value}")
    
    input_field = Input(
        label="普通输入框",
        placeholder="请输入内容",
        on_change=on_text_change,
        width=300
    )
    
    numeric_input = NumericInput(
        label="数值输入框",
        placeholder="请输入数字",
        width=300
    )
    
    def on_slider_change(e):
        """滑块变化事件处理函数"""
        slider_value.value = f"滑块值: {e.control.value}"
        page.update()
    
    slider = Slider(
        value=50.0,
        min=0.0,
        max=100.0,
        divisions=10,
        on_change=on_slider_change,
        width=300
    )
    
    slider_value = ft.Text(value="滑块值: 50.0")
    
    checkbox = Checkbox(
        label="同意条款",
        on_change=lambda e: print(f"复选框状态: {e.control.value}")
    )
    
    switch = Switch(
        label="启用功能",
        on_change=lambda e: print(f"开关状态: {e.control.value}")
    )
    
    # 3. 下拉菜单组件
    dropdown = Dropdown(
        label="选择选项",
        options=[
            ("option1", "选项1"),
            ("option2", "选项2"),
            ("option3", "选项3")
        ],
        on_change=lambda e: print(f"下拉选择: {e.control.value}"),
        width=300
    )
    
    radio_group = RadioGroup(
        value="option1",
        options=[
            ("option1", "单选1"),
            ("option2", "单选2"),
            ("option3", "单选3")
        ],
        on_change=lambda e: print(f"单选选择: {e.control.value}")
    )
    
    # 4. 数据表格组件
    data_table = DataTable(
        columns=[
            ("姓名", "name", 150),
            ("年龄", "age", 100),
            ("性别", "gender", 100),
            ("职位", "position", 200)
        ],
        rows=[
            {"name": "张三", "age": 28, "gender": "男", "position": "工程师"},
            {"name": "李四", "age": 32, "gender": "女", "position": "设计师"},
            {"name": "王五", "age": 25, "gender": "男", "position": "测试员"},
            {"name": "赵六", "age": 35, "gender": "女", "position": "项目经理"}
        ],
        width=600,
        height=200
    )
    
    # 5. 布局组件
    def create_card(title, content):
        """创建卡片组件"""
        return Card(
            content=Container(
                content=Column(
                    children=[
                        ft.Text(title, size=18, weight="bold"),
                        content
                    ],
                    spacing=10
                ),
                padding=16,
                margin=8
            )
        )
    
    # 创建计数器标签
    counter_label = ft.Text(value=f"计数器: {counter}", size=20, weight="bold")
    
    # 构建主布局
    layout = Column(
        children=[
            # 标题
            Container(
                content=ft.Text("Gyro Interface 基础示例", size=24, weight="bold"),
                padding=20,
                alignment="center",
                bgcolor="#f0f0f0"
            ),
            
            # 按钮演示卡片
            create_card(
                "按钮组件演示",
                Row(
                    children=[button, icon_button, fab],
                    spacing=20,
                    alignment="center"
                )
            ),
            
            # 计数器演示卡片
            create_card(
                "计数器演示",
                Container(
                    content=counter_label,
                    padding=20,
                    alignment="center"
                )
            ),
            
            # 输入组件演示卡片
            create_card(
                "输入组件演示",
                Column(
                    children=[
                        input_field,
                        numeric_input,
                        Row(
                            children=[slider, slider_value],
                            spacing=20
                        ),
                        Row(
                            children=[checkbox, switch],
                            spacing=40
                        )
                    ],
                    spacing=15
                )
            ),
            
            # 下拉菜单演示卡片
            create_card(
                "下拉菜单演示",
                Column(
                    children=[dropdown, radio_group],
                    spacing=20
                )
            ),
            
            # 数据表格演示卡片
            create_card(
                "数据表格演示",
                data_table
            )
        ],
        spacing=10,
        padding=20
    )
    
    # 将布局添加到页面
    page.add(layout)
    
    # 更新页面
    page.update()

# 运行应用
if __name__ == "__main__":
    app.run(main)