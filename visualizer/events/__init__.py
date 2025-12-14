"""事件处理模块

该模块提供了便捷的事件处理机制，支持组件间的事件通信，
提供事件总线、事件监听和发布等功能。
"""

from typing import Callable, Dict, List, Any

class EventBus:
    """事件总线类
    
    实现了简单的事件总线机制，支持事件的发布和订阅。
    """
    
    def __init__(self):
        # 事件订阅者字典，格式：{事件名: [订阅者函数1, 订阅者函数2, ...]}
        self._subscribers: Dict[str, List[Callable]] = {}
    
    def subscribe(self, event_name: str, callback: Callable) -> None:
        """订阅事件
        
        Args:
            event_name: 事件名称
            callback: 事件处理函数
        """
        if event_name not in self._subscribers:
            self._subscribers[event_name] = []
        self._subscribers[event_name].append(callback)
    
    def unsubscribe(self, event_name: str, callback: Callable) -> None:
        """取消订阅事件
        
        Args:
            event_name: 事件名称
            callback: 事件处理函数
        """
        if event_name in self._subscribers:
            if callback in self._subscribers[event_name]:
                self._subscribers[event_name].remove(callback)
            # 如果没有订阅者了，删除该事件
            if not self._subscribers[event_name]:
                del self._subscribers[event_name]
    
    def publish(self, event_name: str, *args: Any, **kwargs: Any) -> None:
        """发布事件
        
        Args:
            event_name: 事件名称
            *args: 位置参数
            **kwargs: 关键字参数
        """
        if event_name in self._subscribers:
            for callback in self._subscribers[event_name]:
                callback(*args, **kwargs)
    
    def clear(self, event_name: str = None) -> None:
        """清空事件订阅者
        
        Args:
            event_name: 事件名称，如果为None则清空所有事件
        """
        if event_name:
            if event_name in self._subscribers:
                del self._subscribers[event_name]
        else:
            self._subscribers.clear()

# 全局事件总线实例
event_bus = EventBus()

# 导出便捷函数
def subscribe(event_name: str, callback: Callable) -> None:
    """订阅事件（便捷函数）
    
    Args:
        event_name: 事件名称
        callback: 事件处理函数
    """
    event_bus.subscribe(event_name, callback)

def unsubscribe(event_name: str, callback: Callable) -> None:
    """取消订阅事件（便捷函数）
    
    Args:
        event_name: 事件名称
        callback: 事件处理函数
    """
    event_bus.unsubscribe(event_name, callback)

def publish(event_name: str, *args: Any, **kwargs: Any) -> None:
    """发布事件（便捷函数）
    
    Args:
        event_name: 事件名称
        *args: 位置参数
        **kwargs: 关键字参数
    """
    event_bus.publish(event_name, *args, **kwargs)

def clear_events(event_name: str = None) -> None:
    """清空事件订阅者（便捷函数）
    
    Args:
        event_name: 事件名称，如果为None则清空所有事件
    """
    event_bus.clear(event_name)