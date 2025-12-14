"""工具函数模块

该模块提供了各种工具函数，包括样式管理、颜色处理、
尺寸计算等功能，用于辅助界面组件的开发和使用。
"""

from typing import Dict, List, Any, Tuple, Optional

class StyleManager:
    """样式管理类
    
    提供统一的样式管理功能，支持样式的定义、复用、继承和应用。
    """
    
    def __init__(self):
        # 样式字典，格式：{样式名: {属性名: 属性值, '_parent': 父样式名}}
        self._styles: Dict[str, Dict[str, Any]] = {}
    
    def define_style(self, name: str, parent: Optional[str] = None, **kwargs) -> None:
        """定义样式
        
        Args:
            name: 样式名称
            parent: 父样式名称，用于样式继承
            **kwargs: 样式属性
        """
        # 如果有父样式，继承父样式的属性
        style = {}
        if parent and parent in self._styles:
            parent_style = self._styles[parent].copy()
            # 移除父样式标记
            parent_style.pop('_parent', None)
            style.update(parent_style)
        
        # 添加当前样式属性，覆盖父样式的同名属性
        style.update(kwargs)
        # 添加父样式标记
        if parent:
            style['_parent'] = parent
        
        self._styles[name] = style
    
    def get_style(self, name: str) -> Dict[str, Any]:
        """获取样式
        
        Args:
            name: 样式名称
            
        Returns:
            Dict[str, Any]: 样式属性字典，不包含父样式标记
        """
        style = self._styles.get(name, {}).copy()
        # 移除父样式标记
        style.pop('_parent', None)
        return style
    
    def combine_styles(self, *style_names: str) -> Dict[str, Any]:
        """组合多个样式
        
        Args:
            *style_names: 样式名称列表
            
        Returns:
            Dict[str, Any]: 组合后的样式属性字典
        """
        combined_style = {}
        for style_name in style_names:
            style = self.get_style(style_name)
            combined_style.update(style)
        return combined_style
    
    def apply_style(self, component, *style_names: str) -> None:
        """应用样式到组件
        
        Args:
            component: 组件对象
            *style_names: 样式名称列表，后面的样式会覆盖前面样式的同名属性
        """
        # 组合所有样式
        combined_style = self.combine_styles(*style_names)
        
        # 应用样式到组件
        for key, value in combined_style.items():
            if hasattr(component, key):
                setattr(component, key, value)
    
    def has_style(self, name: str) -> bool:
        """检查样式是否存在
        
        Args:
            name: 样式名称
            
        Returns:
            bool: 样式是否存在
        """
        return name in self._styles
    
    def remove_style(self, name: str) -> None:
        """移除样式
        
        Args:
            name: 样式名称
        """
        if name in self._styles:
            del self._styles[name]
    
    def list_styles(self) -> List[str]:
        """列出所有样式名称
        
        Returns:
            List[str]: 样式名称列表
        """
        return list(self._styles.keys())

# 全局样式管理器实例
style_manager = StyleManager()

# 导入配置管理模块
from .config import (
    ConfigManager, config_manager,
    load_config, save_config, get_config, set_config
)

# 导出便捷函数
def define_style(name: str, **kwargs) -> None:
    """定义样式（便捷函数）
    
    Args:
        name: 样式名称
        **kwargs: 样式属性
    """
    style_manager.define_style(name, **kwargs)

def get_style(name: str) -> Dict[str, Any]:
    """获取样式（便捷函数）
    
    Args:
        name: 样式名称
        
    Returns:
        Dict[str, Any]: 样式属性字典
    """
    return style_manager.get_style(name)

def apply_style(component, *style_names: str) -> None:
    """应用样式到组件（便捷函数）
    
    Args:
        component: 组件对象
        *style_names: 样式名称列表
    """
    style_manager.apply_style(component, *style_names)

def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """将十六进制颜色转换为RGB颜色
    
    Args:
        hex_color: 十六进制颜色字符串，格式为 "#RRGGBB"
        
    Returns:
        Tuple[int, int, int]: RGB颜色值，范围0-255
    """
    hex_color = hex_color.lstrip('#')
    if len(hex_color) == 3:
        hex_color = ''.join([c*2 for c in hex_color])
    r = int(hex_color[0:2], 16)
    g = int(hex_color[2:4], 16)
    b = int(hex_color[4:6], 16)
    return (r, g, b)

def rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
    """将RGB颜色转换为十六进制颜色
    
    Args:
        rgb: RGB颜色值，范围0-255
        
    Returns:
        str: 十六进制颜色字符串，格式为 "#RRGGBB"
    """
    r, g, b = rgb
    return f"#{r:02x}{g:02x}{b:02x}"

# 导出所有工具
get_config = get_config
set_config = set_config
load_config = load_config
save_config = save_config
ConfigManager = ConfigManager
config_manager = config_manager