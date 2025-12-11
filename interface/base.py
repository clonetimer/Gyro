"""基础组件和工具类

该模块定义了工具集的核心基础类，包括App、Page和BaseComponent等，
为整个工具集提供统一的组件管理和生命周期控制。
"""

import flet as ft
from typing import Any, Callable, List, Optional, Dict, Union

class BaseComponent:
    """所有组件的基类，提供统一的组件管理和配置接口
    
    核心功能：
    - 统一的组件配置和构建机制
    - 支持属性的链式配置
    - 组件生命周期管理
    - 事件绑定基础支持
    - 组件注册和管理机制
    """
    
    # 组件注册表，用于管理所有组件类
    _component_registry = {}
    
    def __init_subclass__(cls, **kwargs):
        """子类初始化时自动注册组件"""
        super().__init_subclass__(**kwargs)
        # 注册组件类
        component_name = cls.__name__
        BaseComponent._component_registry[component_name] = cls
    
    def __init__(self):
        self._properties: Dict[str, Any] = {}
        self._events: Dict[str, Callable] = {}
        self._children: List[BaseComponent] = []
        self._parent: Optional[BaseComponent] = None
        self._built_control: Optional[ft.Control] = None
        
    @classmethod
    def get_component(cls, component_name: str):
        """根据组件名称获取组件类
        
        Args:
            component_name: 组件名称
            
        Returns:
            BaseComponent: 组件类
            
        Raises:
            ValueError: 当组件不存在时抛出异常
        """
        component_cls = cls._component_registry.get(component_name)
        if not component_cls:
            raise ValueError(f"组件 {component_name} 不存在")
        return component_cls
    
    def __getattr__(self, name: str) -> Callable:
        """支持链式配置，返回一个设置属性的方法"""
        # 普通属性设置 - 只对不存在的属性返回setter方法
        def setter(value: Any = None, **kwargs) -> "BaseComponent":
            self._properties[name] = value
            return self
        return setter
    
    def on(self, event_name: str, handler: Callable) -> "BaseComponent":
        """绑定事件处理函数
        
        Args:
            event_name: 事件名称，如 "click"、"change" 等
            handler: 事件处理函数
            
        Returns:
            self: 返回自身，支持链式调用
        """
        self._events[event_name] = handler
        return self
    
    def add_child(self, child: "BaseComponent") -> "BaseComponent":
        """添加子组件
        
        Args:
            child: 子组件实例
            
        Returns:
            self: 返回自身，支持链式调用
        """
        self._children.append(child)
        child._parent = self
        return self
    
    def remove_child(self, child: "BaseComponent") -> "BaseComponent":
        """移除子组件
        
        Args:
            child: 子组件实例
            
        Returns:
            self: 返回自身，支持链式调用
        """
        if child in self._children:
            self._children.remove(child)
            child._parent = None
        return self
    
    def get_children(self) -> List["BaseComponent"]:
        """获取所有子组件
        
        Returns:
            List[BaseComponent]: 子组件列表
        """
        return self._children.copy()
    
    def get_parent(self) -> Optional["BaseComponent"]:
        """获取父组件
        
        Returns:
            Optional[BaseComponent]: 父组件实例
        """
        return self._parent
    
    def build(self) -> ft.Control:
        """构建Flet控件对象，子类必须实现此方法
        
        Returns:
            ft.Control: Flet控件对象
            
        Raises:
            NotImplementedError: 当子类未实现此方法时抛出
            RuntimeError: 当构建过程中出现错误时抛出
        """
        raise NotImplementedError(f"子类 {self.__class__.__name__} 必须实现build方法")
    
    def _apply_properties(self, control: ft.Control) -> None:
        """将属性应用到Flet控件对象
        
        Args:
            control: Flet控件对象
            
        Raises:
            TypeError: 当属性类型不匹配时抛出
            AttributeError: 当控件不支持该属性时抛出
        """
        for key, value in self._properties.items():
            if hasattr(control, key):
                try:
                    setattr(control, key, value)
                except (TypeError, ValueError) as e:
                    raise TypeError(f"为组件 {self.__class__.__name__} 设置属性 {key} 时出错: {e}")
    
    def _bind_events(self, control: ft.Control) -> None:
        """绑定事件到Flet控件对象
        
        Args:
            control: Flet控件对象
            
        Raises:
            TypeError: 当事件处理函数类型不正确时抛出
            AttributeError: 当控件不支持该事件时抛出
        """
        for event_name, handler in self._events.items():
            event_attr = f"on_{event_name}"
            if hasattr(control, event_attr):
                if not callable(handler):
                    raise TypeError(f"事件处理函数必须是可调用对象，而不是 {type(handler).__name__}")
                try:
                    setattr(control, event_attr, handler)
                except (TypeError, ValueError) as e:
                    raise TypeError(f"为组件 {self.__class__.__name__} 绑定事件 {event_name} 时出错: {e}")
    
    def update(self) -> None:
        """更新组件
        
        如果组件已经构建，重新应用属性和绑定事件，并调用Flet控件的update方法
        """
        if self._built_control:
            self._apply_properties(self._built_control)
            self._bind_events(self._built_control)
            # 调用Flet控件的update方法，通知界面更新
            # 捕获AssertionError，避免控件未添加到页面时导致线程崩溃
            try:
                self._built_control.update()
            except AssertionError:
                # 控件尚未添加到页面，跳过update调用
                pass
            # 递归更新子组件
            for child in self._children:
                child.update()
    
    def __repr__(self) -> str:
        """返回组件的字符串表示
        
        Returns:
            str: 组件的字符串表示
        """
        return f"{self.__class__.__name__}(properties={self._properties}, events={self._events})"

class Page:
    """页面类，封装Flet的Page对象
    
    提供页面级别的配置和操作接口，简化页面管理。
    """
    
    def __init__(self, page: ft.Page):
        self._page = page
    
    def __getattr__(self, name: str) -> Any:
        """代理到原始Page对象的属性和方法"""
        return getattr(self._page, name)
    
    def add(self, *controls: Union[ft.Control, BaseComponent]) -> None:
        """添加控件到页面
        
        支持添加BaseComponent实例或Flet Control实例。
        
        Args:
            *controls: 要添加的控件
        """
        flet_controls = []
        for control in controls:
            if isinstance(control, BaseComponent):
                flet_controls.append(control.build())
            else:
                flet_controls.append(control)
        self._page.add(*flet_controls)
    
    def update(self) -> None:
        """更新页面
        """
        self._page.update()
    
    def set_theme_mode(self, mode: str) -> None:
        """设置页面主题模式
        
        Args:
            mode: 主题模式，可选值："light"、"dark"、"system"
        """
        if mode == "light":
            self._page.theme_mode = ft.ThemeMode.LIGHT
        elif mode == "dark":
            self._page.theme_mode = ft.ThemeMode.DARK
        else:
            self._page.theme_mode = ft.ThemeMode.SYSTEM
        self._page.update()

class App:
    """应用程序类，封装Flet的app对象
    
    提供应用程序级别的配置和启动接口，简化应用管理。
    """
    
    def __init__(self, title: str = "Gyro Interface", width: int = 800, height: int = 600):
        """初始化应用程序
        
        Args:
            title: 应用程序标题
            width: 窗口宽度
            height: 窗口高度
        """
        self._title = title
        self._width = width
        self._height = height
    
    def run(self, main_function: Callable[[Page], None]) -> None:
        """启动应用程序
        
        Args:
            main_function: 主函数，接收Page对象作为参数
        """
        def wrapper(page: ft.Page):
            # 配置页面
            page.title = self._title
            page.window_width = self._width
            page.window_height = self._height
            
            # 调用主函数
            main_function(Page(page))
        
        ft.app(target=wrapper)
    
    def run_web(self, main_function: Callable[[Page], None], port: int = 8080) -> None:
        """以Web模式启动应用程序
        
        Args:
            main_function: 主函数，接收Page对象作为参数
            port: Web服务器端口
        """
        def wrapper(page: ft.Page):
            # 配置页面
            page.title = self._title
            page.window_width = self._width
            page.window_height = self._height
            
            # 调用主函数
            main_function(Page(page))
        
        ft.app(target=wrapper, view=ft.WEB_BROWSER, port=port)
