"""BaseComponent单元测试

该模块包含BaseComponent类的单元测试，
用于验证BaseComponent类的核心功能。
"""

import unittest
from interface.base import BaseComponent, Page, App

class TestBaseComponent(unittest.TestCase):
    """BaseComponent单元测试类"""
    
    def test_initialization(self):
        """测试BaseComponent初始化"""
        component = BaseComponent()
        self.assertEqual(component._properties, {})
        self.assertEqual(component._events, {})
        self.assertEqual(component._children, [])
        self.assertIsNone(component._parent)
        self.assertIsNone(component._built_control)
    
    def test_component_registry(self):
        """测试组件注册机制"""
        # 定义一个测试组件类
        class TestComponent(BaseComponent):
            def build(self):
                pass
        
        # 验证组件是否被自动注册
        self.assertIn('TestComponent', BaseComponent._component_registry)
        self.assertEqual(BaseComponent._component_registry['TestComponent'], TestComponent)
        
        # 测试通过名称获取组件类
        component_cls = BaseComponent.get_component('TestComponent')
        self.assertEqual(component_cls, TestComponent)
    
    def test_get_component_invalid(self):
        """测试获取不存在的组件"""
        with self.assertRaises(ValueError):
            BaseComponent.get_component('NonExistentComponent')
    
    def test_property_setting(self):
        """测试属性设置"""
        component = BaseComponent()
        
        # 测试通过__getattr__设置属性
        component.property1('value1').property2(123).property3(True)
        
        self.assertEqual(component._properties, {
            'property1': 'value1',
            'property2': 123,
            'property3': True
        })
    
    def test_event_binding(self):
        """测试事件绑定"""
        component = BaseComponent()
        
        # 定义测试事件处理函数
        def test_handler(e):
            pass
        
        # 绑定事件
        component.on('click', test_handler)
        component.on('change', lambda e: None)
        
        self.assertEqual(len(component._events), 2)
        self.assertEqual(component._events['click'], test_handler)
        self.assertIsInstance(component._events['change'], type(lambda: None))
    
    def test_child_management(self):
        """测试子组件管理"""
        parent = BaseComponent()
        child1 = BaseComponent()
        child2 = BaseComponent()
        
        # 添加子组件
        parent.add_child(child1).add_child(child2)
        
        # 验证子组件添加
        children = parent.get_children()
        self.assertEqual(len(children), 2)
        self.assertIn(child1, children)
        self.assertIn(child2, children)
        
        # 验证父组件关系
        self.assertEqual(child1.get_parent(), parent)
        self.assertEqual(child2.get_parent(), parent)
        
        # 移除子组件
        parent.remove_child(child1)
        children = parent.get_children()
        self.assertEqual(len(children), 1)
        self.assertNotIn(child1, children)
        self.assertIn(child2, children)
        
        # 验证父组件关系被移除
        self.assertIsNone(child1.get_parent())
        self.assertEqual(child2.get_parent(), parent)
    
    def test_build_method(self):
        """测试build方法"""
        component = BaseComponent()
        
        # 测试未实现build方法时抛出异常
        with self.assertRaises(NotImplementedError):
            component.build()
        
        # 测试实现build方法的组件
        class TestComponent(BaseComponent):
            def build(self):
                return 'test_control'
        
        test_component = TestComponent()
        result = test_component.build()
        self.assertEqual(result, 'test_control')
    
    def test_repr(self):
        """测试__repr__方法"""
        component = BaseComponent()
        component.property1('value1').on('click', lambda e: None)
        
        repr_str = repr(component)
        self.assertIn('BaseComponent', repr_str)
        self.assertIn('property1', repr_str)
        self.assertIn('value1', repr_str)
        self.assertIn('click', repr_str)

class TestPage(unittest.TestCase):
    """Page类单元测试"""
    
    def test_page_initialization(self):
        """测试Page初始化"""
        # 创建一个模拟的flet.Page对象
        class MockFletPage:
            def __init__(self):
                self.title = ""
                self.window_width = 0
                self.window_height = 0
                self.theme_mode = None
                self.controls = []
                
            def add(self, *controls):
                self.controls.extend(controls)
                
            def update(self):
                pass
        
        mock_page = MockFletPage()
        page = Page(mock_page)
        self.assertEqual(page._page, mock_page)
    
    def test_page_add_control(self):
        """测试Page添加控件"""
        # 创建一个模拟的flet.Page对象
        class MockFletPage:
            def __init__(self):
                self.controls = []
                
            def add(self, *controls):
                self.controls.extend(controls)
                
            def update(self):
                pass
        
        mock_page = MockFletPage()
        page = Page(mock_page)
        
        # 测试添加flet控件
        mock_control = "mock_control"
        page.add(mock_control)
        self.assertIn(mock_control, mock_page.controls)
        
        # 测试添加BaseComponent
        class TestComponent(BaseComponent):
            def build(self):
                return "built_control"
        
        component = TestComponent()
        page.add(component)
        self.assertIn("built_control", mock_page.controls)
    
    def test_page_set_theme_mode(self):
        """测试Page设置主题模式"""
        # 创建一个模拟的flet.Page对象
        class MockFletPage:
            def __init__(self):
                self.theme_mode = None
                
            def update(self):
                pass
        
        mock_page = MockFletPage()
        page = Page(mock_page)
        
        # 测试设置亮色主题
        page.set_theme_mode("light")
        self.assertIsNotNone(mock_page.theme_mode)
        
        # 测试设置暗色主题
        page.set_theme_mode("dark")
        self.assertIsNotNone(mock_page.theme_mode)
        
        # 测试设置系统主题
        page.set_theme_mode("system")
        self.assertIsNotNone(mock_page.theme_mode)

class TestApp(unittest.TestCase):
    """App类单元测试"""
    
    def test_app_initialization(self):
        """测试App初始化"""
        app = App(title="Test App", width=1024, height=768)
        self.assertEqual(app._title, "Test App")
        self.assertEqual(app._width, 1024)
        self.assertEqual(app._height, 768)

if __name__ == '__main__':
    unittest.main()