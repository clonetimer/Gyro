"""测试脚本

该脚本用于测试Gyro Interface工具集的基本功能，
验证组件创建、配置和事件绑定是否正常工作。
"""

import sys
import os

# 添加src目录到Python路径
sys.path.insert(0, os.path.abspath('src'))

# 导入必要的模块
from interface import App, Page
from interface.components import Button, Input
from interface.layout import Column

# 创建应用实例
app = App(title="Gyro Interface 测试", width=600, height=400)

def main(page: Page):
    """主函数，创建和配置界面
    
    Args:
        page: Page对象，用于操作界面
    """
    # 设置页面主题
    page.set_theme_mode("light")
    
    # 创建组件
    def on_button_click(e):
        """按钮点击事件处理函数"""
        print("按钮被点击")
        input_field.value = "按钮被点击"
        page.update()
    
    button = Button(
        text="点击我",
        on_click=on_button_click,
        color="white",
        bgcolor="blue"
    )
    
    input_field = Input(
        label="输入框",
        placeholder="请输入内容"
    )
    
    # 创建布局
    layout = Column(
        children=[button, input_field],
        spacing=20,
        alignment="center"
    )
    
    # 添加布局到页面
    page.add(layout)
    
    # 更新页面
    page.update()

# 运行应用
if __name__ == "__main__":
    app.run(main)