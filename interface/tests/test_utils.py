"""工具模块单元测试

该模块包含工具模块的单元测试，
用于验证工具模块的核心功能。
"""

import unittest
import tempfile
import os
from interface.events import EventBus, event_bus, subscribe, unsubscribe, publish, clear_events
from interface.utils import (
    StyleManager, style_manager, define_style, get_style, apply_style,
    hex_to_rgb, rgb_to_hex,
    ConfigManager, config_manager, load_config, save_config, get_config, set_config
)

class TestEventBus(unittest.TestCase):
    """事件总线单元测试类"""
    
    def test_event_bus_initialization(self):
        """测试事件总线初始化"""
        bus = EventBus()
        self.assertEqual(bus._subscribers, {})
    
    def test_event_subscription_and_publishing(self):
        """测试事件订阅和发布"""
        bus = EventBus()
        event_data = []
        
        def event_handler(data):
            event_data.append(data)
        
        # 订阅事件
        bus.subscribe("test_event", event_handler)
        
        # 发布事件
        bus.publish("test_event", "测试数据")
        
        # 验证事件处理函数被调用
        self.assertEqual(event_data, ["测试数据"])
        
        # 再次发布事件
        bus.publish("test_event", "更多数据")
        self.assertEqual(event_data, ["测试数据", "更多数据"])
    
    def test_event_unsubscription(self):
        """测试取消事件订阅"""
        bus = EventBus()
        event_data = []
        
        def event_handler(data):
            event_data.append(data)
        
        # 订阅事件
        bus.subscribe("test_event", event_handler)
        
        # 取消订阅
        bus.unsubscribe("test_event", event_handler)
        
        # 发布事件，验证事件处理函数没有被调用
        bus.publish("test_event", "测试数据")
        self.assertEqual(event_data, [])
    
    def test_event_bus_singleton(self):
        """测试事件总线单例模式"""
        bus1 = EventBus()
        bus2 = EventBus()
        self.assertIsNot(bus1, bus2)
        
        # 测试全局事件总线
        self.assertIsInstance(event_bus, EventBus)
    
    def test_event_bus_clear(self):
        """测试清空事件订阅"""
        bus = EventBus()
        
        def event_handler1(data):
            pass
        
        def event_handler2(data):
            pass
        
        # 订阅两个事件
        bus.subscribe("event1", event_handler1)
        bus.subscribe("event2", event_handler2)
        
        # 清空所有事件
        bus.clear()
        self.assertEqual(bus._subscribers, {})
        
        # 订阅事件后清空指定事件
        bus.subscribe("event1", event_handler1)
        bus.subscribe("event2", event_handler2)
        bus.clear("event1")
        self.assertEqual(list(bus._subscribers.keys()), ["event2"])
    
    def test_event_bus_convenience_functions(self):
        """测试事件总线便捷函数"""
        event_data = []
        
        def event_handler(data):
            event_data.append(data)
        
        # 使用便捷函数订阅事件
        subscribe("test_event", event_handler)
        
        # 使用便捷函数发布事件
        publish("test_event", "便捷函数测试")
        
        self.assertEqual(event_data, ["便捷函数测试"])
        
        # 使用便捷函数取消订阅
        unsubscribe("test_event", event_handler)
        publish("test_event", "应该不会被处理")
        self.assertEqual(event_data, ["便捷函数测试"])
        
        # 使用便捷函数清空事件
        subscribe("test_event", event_handler)
        clear_events("test_event")
        publish("test_event", "应该不会被处理")
        self.assertEqual(event_data, ["便捷函数测试"])

class TestStyleManager(unittest.TestCase):
    """样式管理单元测试类"""
    
    def test_style_manager_initialization(self):
        """测试样式管理器初始化"""
        manager = StyleManager()
        self.assertEqual(manager._styles, {})
    
    def test_style_definition(self):
        """测试样式定义"""
        manager = StyleManager()
        
        # 定义样式
        manager.define_style("button_style", color="white", bgcolor="blue", width=150)
        
        # 获取样式
        style = manager.get_style("button_style")
        self.assertEqual(style, {
            "color": "white",
            "bgcolor": "blue",
            "width": 150
        })
    
    def test_style_inheritance(self):
        """测试样式继承"""
        manager = StyleManager()
        
        # 定义父样式
        manager.define_style("base_style", color="white", bgcolor="blue")
        
        # 定义子样式，继承父样式
        manager.define_style("derived_style", parent="base_style", width=150, height=50)
        
        # 获取子样式，验证继承关系
        style = manager.get_style("derived_style")
        self.assertEqual(style, {
            "color": "white",
            "bgcolor": "blue",
            "width": 150,
            "height": 50
        })
    
    def test_style_combination(self):
        """测试样式组合"""
        manager = StyleManager()
        
        # 定义两个样式
        manager.define_style("style1", color="white", bgcolor="blue")
        manager.define_style("style2", width=150, height=50)
        
        # 组合样式
        combined_style = manager.combine_styles("style1", "style2")
        self.assertEqual(combined_style, {
            "color": "white",
            "bgcolor": "blue",
            "width": 150,
            "height": 50
        })
    
    def test_style_override(self):
        """测试样式覆盖"""
        manager = StyleManager()
        
        # 定义两个具有相同属性的样式
        manager.define_style("style1", color="red", bgcolor="blue")
        manager.define_style("style2", color="white", width=150)
        
        # 组合样式，后面的样式覆盖前面的样式
        combined_style = manager.combine_styles("style1", "style2")
        self.assertEqual(combined_style["color"], "white")  # style2覆盖了style1的color属性
        self.assertEqual(combined_style["bgcolor"], "blue")  # style1的bgcolor属性保留
        self.assertEqual(combined_style["width"], 150)  # style2的width属性保留
    
    def test_style_manager_singleton(self):
        """测试样式管理器单例模式"""
        manager1 = StyleManager()
        manager2 = StyleManager()
        self.assertIsNot(manager1, manager2)
        
        # 测试全局样式管理器
        self.assertIsInstance(style_manager, StyleManager)
    
    def test_style_convenience_functions(self):
        """测试样式管理便捷函数"""
        # 清空全局样式管理器
        style_manager._styles = {}
        
        # 使用便捷函数定义样式
        define_style("test_style", color="red", bgcolor="blue")
        
        # 使用便捷函数获取样式
        style = get_style("test_style")
        self.assertEqual(style, {
            "color": "red",
            "bgcolor": "blue"
        })
        
        # 测试apply_style函数
        class TestComponent:
            def __init__(self):
                self.color = None
                self.bgcolor = None
        
        component = TestComponent()
        apply_style(component, "test_style")
        self.assertEqual(component.color, "red")
        self.assertEqual(component.bgcolor, "blue")
    
    def test_color_conversion(self):
        """测试颜色转换函数"""
        # 测试十六进制转RGB
        rgb = hex_to_rgb("#FF0000")
        self.assertEqual(rgb, (255, 0, 0))
        
        rgb = hex_to_rgb("#00FF00")
        self.assertEqual(rgb, (0, 255, 0))
        
        rgb = hex_to_rgb("#0000FF")
        self.assertEqual(rgb, (0, 0, 255))
        
        # 测试简写十六进制转RGB
        rgb = hex_to_rgb("#FFF")
        self.assertEqual(rgb, (255, 255, 255))
        
        # 测试RGB转十六进制
        hex_color = rgb_to_hex((255, 0, 0))
        self.assertEqual(hex_color, "#ff0000")
        
        hex_color = rgb_to_hex((0, 255, 0))
        self.assertEqual(hex_color, "#00ff00")
        
        hex_color = rgb_to_hex((0, 0, 255))
        self.assertEqual(hex_color, "#0000ff")

class TestConfigManager(unittest.TestCase):
    """配置管理单元测试类"""
    
    def test_config_manager_initialization(self):
        """测试配置管理器初始化"""
        manager = ConfigManager()
        self.assertEqual(manager._config, {})
        self.assertIsNone(manager._config_file)
    
    def test_config_setting_and_getting(self):
        """测试配置设置和获取"""
        manager = ConfigManager()
        
        # 设置配置
        manager.set("section1.key1", "value1")
        manager.set("section1.key2", 123)
        manager.set("section2.key1", True)
        
        # 获取配置
        self.assertEqual(manager.get("section1.key1"), "value1")
        self.assertEqual(manager.get("section1.key2"), 123)
        self.assertEqual(manager.get("section2.key1"), True)
        
        # 获取不存在的配置
        self.assertIsNone(manager.get("non.existent.key"))
        self.assertEqual(manager.get("non.existent.key", "default"), "default")
        
        # 使用下标操作
        manager["section3.key1"] = "value3"
        self.assertEqual(manager["section3.key1"], "value3")
        
        # 检查配置是否存在
        self.assertIn("section1.key1", manager)
        self.assertNotIn("non.existent.key", manager)
    
    def test_config_saving_and_loading(self):
        """测试配置保存和加载"""
        # 创建临时文件
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            temp_file = f.name
        
        try:
            manager = ConfigManager()
            
            # 设置配置
            manager.set("section1.key1", "value1")
            manager.set("section1.key2", 123)
            manager.set("section2.key1", True)
            
            # 保存配置
            manager.save(temp_file)
            
            # 创建新的配置管理器，加载配置
            new_manager = ConfigManager(temp_file)
            
            # 验证加载的配置
            self.assertEqual(new_manager.get("section1.key1"), "value1")
            self.assertEqual(new_manager.get("section1.key2"), 123)
            self.assertEqual(new_manager.get("section2.key1"), True)
        finally:
            # 删除临时文件
            os.unlink(temp_file)
    
    def test_config_merging(self):
        """测试配置合并"""
        manager = ConfigManager()
        
        # 设置初始配置
        manager.set("section1.key1", "value1")
        manager.set("section1.key2", 123)
        manager.set("section2.key1", True)
        
        # 合并新配置
        new_config = {
            "section1": {
                "key1": "new_value1",  # 覆盖现有值
                "key3": "value3"       # 添加新值
            },
            "section3": {
                "key1": "value4"       # 添加新节
            }
        }
        
        manager.merge(new_config)
        
        # 验证配置
        self.assertEqual(manager.get("section1.key1"), "new_value1")
        self.assertEqual(manager.get("section1.key2"), 123)  # 保留现有值
        self.assertEqual(manager.get("section1.key3"), "value3")  # 添加新值
        self.assertEqual(manager.get("section2.key1"), True)  # 保留现有节
        self.assertEqual(manager.get("section3.key1"), "value4")  # 添加新节
    
    def test_config_manager_singleton(self):
        """测试配置管理器单例模式"""
        manager1 = ConfigManager()
        manager2 = ConfigManager()
        self.assertIsNot(manager1, manager2)
        
        # 测试全局配置管理器
        self.assertIsInstance(config_manager, ConfigManager)
    
    def test_config_convenience_functions(self):
        """测试配置管理便捷函数"""
        # 清空全局配置管理器
        config_manager._config = {}
        
        # 使用便捷函数设置配置
        set_config("section1.key1", "value1")
        set_config("section1.key2", 123)
        
        # 使用便捷函数获取配置
        self.assertEqual(get_config("section1.key1"), "value1")
        self.assertEqual(get_config("section1.key2"), 123)
        
        # 创建临时文件测试保存和加载
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            temp_file = f.name
        
        try:
            # 使用便捷函数保存配置
            save_config(config_manager._config, temp_file)
            
            # 使用便捷函数加载配置
            loaded_config = load_config(temp_file)
            self.assertEqual(loaded_config, config_manager._config)
        finally:
            # 删除临时文件
            os.unlink(temp_file)
    
    def test_config_deletion(self):
        """测试配置删除"""
        manager = ConfigManager()
        
        # 设置配置
        manager.set("section1.key1", "value1")
        manager.set("section1.key2", 123)
        manager.set("section2.key1", True)
        
        # 删除配置
        manager.delete("section1.key1")
        self.assertIsNone(manager.get("section1.key1"))
        self.assertEqual(manager.get("section1.key2"), 123)  # 其他配置保留
        
        # 删除不存在的配置，应该不报错
        manager.delete("non.existent.key")
    
    def test_config_yaml_support(self):
        """测试YAML配置支持"""
        # 创建临时YAML文件
        with tempfile.NamedTemporaryFile(suffix=".yaml", delete=False) as f:
            temp_file = f.name
        
        try:
            manager = ConfigManager()
            
            # 设置配置
            manager.set("section1.key1", "value1")
            manager.set("section1.key2", 123)
            
            # 保存为YAML格式
            manager.save(temp_file, format="yaml")
            
            # 创建新的配置管理器，加载YAML配置
            new_manager = ConfigManager(temp_file)
            
            # 验证加载的配置
            self.assertEqual(new_manager.get("section1.key1"), "value1")
            self.assertEqual(new_manager.get("section1.key2"), 123)
        finally:
            # 删除临时文件
            os.unlink(temp_file)

if __name__ == '__main__':
    unittest.main()