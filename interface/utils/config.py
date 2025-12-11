"""配置管理模块

该模块实现了配置管理功能，支持从文件加载和保存配置，
提供简洁易用的API，支持JSON和YAML格式。
"""

import json
import yaml
import os
from typing import Dict, Any, Optional

class ConfigManager:
    """配置管理类
    
    提供配置的加载、保存和管理功能，支持JSON和YAML格式。
    """
    
    def __init__(self, config_file: Optional[str] = None):
        """初始化配置管理器
        
        Args:
            config_file: 配置文件路径
        """
        self._config_file = config_file
        self._config: Dict[str, Any] = {}
        
        # 如果提供了配置文件，尝试加载配置
        if config_file and os.path.exists(config_file):
            self.load(config_file)
    
    def load(self, file_path: Optional[str] = None) -> Dict[str, Any]:
        """从文件加载配置
        
        Args:
            file_path: 配置文件路径，如果为None则使用初始化时提供的路径
            
        Returns:
            Dict[str, Any]: 加载的配置字典
            
        Raises:
            FileNotFoundError: 当配置文件不存在时抛出
            ValueError: 当配置文件格式不正确时抛出
        """
        file_path = file_path or self._config_file
        if not file_path:
            raise ValueError("未提供配置文件路径")
        
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"配置文件不存在: {file_path}")
        
        # 根据文件扩展名选择加载方式
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()
        
        with open(file_path, 'r', encoding='utf-8') as f:
            if ext in ['.json']:
                self._config = json.load(f)
            elif ext in ['.yaml', '.yml']:
                self._config = yaml.safe_load(f)
            else:
                raise ValueError(f"不支持的配置文件格式: {ext}")
        
        # 更新配置文件路径
        self._config_file = file_path
        return self._config
    
    def save(self, file_path: Optional[str] = None, format: str = "json") -> None:
        """保存配置到文件
        
        Args:
            file_path: 配置文件路径，如果为None则使用初始化时提供的路径
            format: 配置文件格式，支持 "json" 和 "yaml"
            
        Raises:
            ValueError: 当未提供配置文件路径或格式不正确时抛出
        """
        file_path = file_path or self._config_file
        if not file_path:
            raise ValueError("未提供配置文件路径")
        
        # 确保输出目录存在
        dir_name = os.path.dirname(file_path)
        if dir_name:  # 只有当目录名不为空时才创建目录
            os.makedirs(dir_name, exist_ok=True)
        
        # 根据格式选择保存方式
        format = format.lower()
        with open(file_path, 'w', encoding='utf-8') as f:
            if format == "json":
                json.dump(self._config, f, indent=2, ensure_ascii=False)
            elif format == "yaml":
                yaml.dump(self._config, f, default_flow_style=False, allow_unicode=True)
            else:
                raise ValueError(f"不支持的配置文件格式: {format}")
        
        # 更新配置文件路径
        self._config_file = file_path
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值
        
        Args:
            key: 配置键，可以使用点号分隔的路径，如 "section.key"
            default: 默认值，如果键不存在则返回
            
        Returns:
            Any: 配置值
        """
        keys = key.split('.')
        value = self._config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any) -> None:
        """设置配置值
        
        Args:
            key: 配置键，可以使用点号分隔的路径，如 "section.key"
            value: 配置值
        """
        keys = key.split('.')
        config = self._config
        
        # 遍历键路径，创建不存在的嵌套字典
        for k in keys[:-1]:
            if k not in config or not isinstance(config[k], dict):
                config[k] = {}
            config = config[k]
        
        # 设置最终值
        config[keys[-1]] = value
    
    def delete(self, key: str) -> None:
        """删除配置值
        
        Args:
            key: 配置键，可以使用点号分隔的路径，如 "section.key"
        """
        keys = key.split('.')
        config = self._config
        
        # 遍历键路径
        for k in keys[:-1]:
            if k not in config or not isinstance(config[k], dict):
                return  # 键不存在，直接返回
            config = config[k]
        
        # 删除最终键
        if keys[-1] in config:
            del config[keys[-1]]
    
    def get_all(self) -> Dict[str, Any]:
        """获取所有配置
        
        Returns:
            Dict[str, Any]: 所有配置
        """
        return self._config.copy()
    
    def set_all(self, config: Dict[str, Any]) -> None:
        """设置所有配置
        
        Args:
            config: 新的配置字典
        """
        self._config = config.copy()
    
    def merge(self, config: Dict[str, Any]) -> None:
        """合并配置
        
        Args:
            config: 要合并的配置字典
        """
        self._merge_dict(self._config, config)
    
    def _merge_dict(self, dest: Dict[str, Any], src: Dict[str, Any]) -> None:
        """递归合并字典
        
        Args:
            dest: 目标字典
            src: 源字典
        """
        for key, value in src.items():
            if key in dest and isinstance(dest[key], dict) and isinstance(value, dict):
                # 递归合并嵌套字典
                self._merge_dict(dest[key], value)
            else:
                # 覆盖或添加值
                dest[key] = value
    
    def __getitem__(self, key: str) -> Any:
        """通过下标获取配置值
        
        Args:
            key: 配置键
            
        Returns:
            Any: 配置值
        """
        return self.get(key)
    
    def __setitem__(self, key: str, value: Any) -> None:
        """通过下标设置配置值
        
        Args:
            key: 配置键
            value: 配置值
        """
        self.set(key, value)
    
    def __contains__(self, key: str) -> bool:
        """检查配置键是否存在
        
        Args:
            key: 配置键
            
        Returns:
            bool: 配置键是否存在
        """
        try:
            return self.get(key) is not None
        except:
            return False
    
    def __repr__(self) -> str:
        """返回配置的字符串表示
        
        Returns:
            str: 配置的字符串表示
        """
        return f"ConfigManager(config={self._config}, file={self._config_file})"

# 全局配置管理器实例
config_manager = ConfigManager()

# 导出便捷函数
def load_config(file_path: str) -> Dict[str, Any]:
    """加载配置（便捷函数）
    
    Args:
        file_path: 配置文件路径
        
    Returns:
        Dict[str, Any]: 加载的配置字典
    """
    return config_manager.load(file_path)

def save_config(config: Dict[str, Any], file_path: str, format: str = "json") -> None:
    """保存配置（便捷函数）
    
    Args:
        config: 配置字典
        file_path: 配置文件路径
        format: 配置文件格式
    """
    config_manager.set_all(config)
    config_manager.save(file_path, format)

def get_config(key: str, default: Any = None) -> Any:
    """获取配置（便捷函数）
    
    Args:
        key: 配置键
        default: 默认值
        
    Returns:
        Any: 配置值
    """
    return config_manager.get(key, default)

def set_config(key: str, value: Any) -> None:
    """设置配置（便捷函数）
    
    Args:
        key: 配置键
        value: 配置值
    """
    config_manager.set(key, value)
       