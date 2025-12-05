"""
元器件库
========

实现元器件库管理功能，支持元器件参数的添加、搜索、检索和管理。
"""

import json
import yaml
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
import logging
import os
from datetime import datetime

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ComponentType(Enum):
    """元器件类型枚举"""
    OPAMP = "opamp"                # 运放
    RESISTOR = "resistor"          # 电阻
    CAPACITOR = "capacitor"        # 电容
    INDUCTOR = "inductor"          # 电感
    DIODE = "diode"                # 二极管
    TRANSISTOR = "transistor"      # 晶体管
    FET = "fet"                    # 场效应管
    IC = "ic"                      # 集成电路
    CIRCUIT_BOARD = "circuit_board" # 电路板
    MECHANICAL = "mechanical"      # 机械部件
    SENSOR = "sensor"              # 传感器
    ACTUATOR = "actuator"          # 执行器
    OTHER = "other"                # 其他

class ComponentCategory(Enum):
    """元器件分类枚举"""
    PASSIVE = "passive"            # 无源器件
    ACTIVE = "active"              # 有源器件
    DIGITAL = "digital"            # 数字器件
    ANALOG = "analog"              # 模拟器件
    MIXED = "mixed"                # 数模混合
    OPTICAL = "optical"            # 光学器件
    POWER = "power"                # 功率器件
    HIGH_SPEED = "high_speed"      # 高速器件
    RF = "rf"                      # 射频器件
    MICROWAVE = "microwave"        # 微波器件
    OTHER = "other"                # 其他

@dataclass
class ComponentParameter:
    """元器件参数数据类"""
    name: str
    value: Any
    unit: str
    description: str = ""
    min_value: Optional[Any] = None
    max_value: Optional[Any] = None
    tolerance: Optional[float] = None
    temperature_coefficient: Optional[str] = None
    frequency_dependency: Optional[Dict[str, Any]] = None

@dataclass
class Component:
    """元器件数据类"""
    part_number: str               # 元器件型号
    manufacturer: str              # 制造商
    component_type: ComponentType  # 元器件类型
    category: ComponentCategory    # 元器件分类
    parameters: Dict[str, ComponentParameter]  # 元器件参数
    description: str = ""          # 元器件描述
    datasheet_url: Optional[str] = None  # 数据手册URL
    price: Optional[float] = None  # 价格
    stock: Optional[int] = None    # 库存数量
    package_type: Optional[str] = None  # 封装类型
    operating_temperature_range: Optional[Tuple[float, float]] = None  # 工作温度范围
    voltage_rating: Optional[float] = None  # 电压额定值
    current_rating: Optional[float] = None  # 电流额定值
    power_rating: Optional[float] = None  # 功率额定值
    created_at: datetime = datetime.now()  # 创建时间
    updated_at: datetime = datetime.now()  # 更新时间

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        data = asdict(self)
        # 转换枚举类型为字符串
        data['component_type'] = self.component_type.value
        data['category'] = self.category.value
        # 转换datetime为ISO格式字符串
        data['created_at'] = self.created_at.isoformat()
        data['updated_at'] = self.updated_at.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Component':
        """从字典创建Component实例"""
        # 转换字符串为枚举类型
        data['component_type'] = ComponentType(data['component_type'])
        data['category'] = ComponentCategory(data['category'])
        # 转换ISO格式字符串为datetime
        data['created_at'] = datetime.fromisoformat(data['created_at'])
        data['updated_at'] = datetime.fromisoformat(data['updated_at'])
        # 转换参数字典
        parameters = {}
        for param_name, param_data in data['parameters'].items():
            parameters[param_name] = ComponentParameter(**param_data)
        data['parameters'] = parameters
        return cls(**data)

class ComponentLibrary:
    """元器件库类"""
    
    def __init__(self, library_path: Optional[str] = None):
        """
        初始化元器件库
        
        Args:
            library_path: 元器件库文件路径，如果为None则创建内存库
        """
        self.library_path = library_path
        self.components: Dict[str, Component] = {}  # 元器件字典，键为型号
        self.manufacturers: Dict[str, List[str]] = {}  # 制造商到元器件型号的映射
        self.types: Dict[ComponentType, List[str]] = {}  # 类型到元器件型号的映射
        self.categories: Dict[ComponentCategory, List[str]] = {}  # 分类到元器件型号的映射
        
        # 加载库文件
        if library_path and os.path.exists(library_path):
            self.load_library()
    
    def add_component(self, component: Component) -> bool:
        """
        添加元器件到库中
        
        Args:
            component: 元器件实例
            
        Returns:
            success: 是否成功添加
        """
        if component.part_number in self.components:
            logger.warning(f"元器件 {component.part_number} 已存在于库中")
            return False
        
        # 添加到元器件字典
        self.components[component.part_number] = component
        
        # 更新制造商映射
        if component.manufacturer not in self.manufacturers:
            self.manufacturers[component.manufacturer] = []
        self.manufacturers[component.manufacturer].append(component.part_number)
        
        # 更新类型映射
        if component.component_type not in self.types:
            self.types[component.component_type] = []
        self.types[component.component_type].append(component.part_number)
        
        # 更新分类映射
        if component.category not in self.categories:
            self.categories[component.category] = []
        self.categories[component.category].append(component.part_number)
        
        logger.info(f"成功添加元器件: {component.part_number} ({component.manufacturer})")
        return True
    
    def remove_component(self, part_number: str) -> bool:
        """
        从库中移除元器件
        
        Args:
            part_number: 元器件型号
            
        Returns:
            success: 是否成功移除
        """
        if part_number not in self.components:
            logger.warning(f"元器件 {part_number} 不存在于库中")
            return False
        
        # 获取元器件实例
        component = self.components[part_number]
        
        # 从制造商映射中移除
        if component.manufacturer in self.manufacturers:
            self.manufacturers[component.manufacturer].remove(part_number)
            # 如果该制造商没有其他元器件，则移除制造商
            if not self.manufacturers[component.manufacturer]:
                del self.manufacturers[component.manufacturer]
        
        # 从类型映射中移除
        if component.component_type in self.types:
            self.types[component.component_type].remove(part_number)
            # 如果该类型没有其他元器件，则移除类型
            if not self.types[component.component_type]:
                del self.types[component.component_type]
        
        # 从分类映射中移除
        if component.category in self.categories:
            self.categories[component.category].remove(part_number)
            # 如果该分类没有其他元器件，则移除分类
            if not self.categories[component.category]:
                del self.categories[component.category]
        
        # 从元器件字典中移除
        del self.components[part_number]
        
        logger.info(f"成功移除元器件: {part_number}")
        return True
    
    def get_component(self, part_number: str) -> Optional[Component]:
        """
        根据型号获取元器件
        
        Args:
            part_number: 元器件型号
            
        Returns:
            component: 元器件实例，None表示未找到
        """
        return self.components.get(part_number)
    
    def search_components(self, **kwargs) -> List[Component]:
        """
        搜索元器件
        
        Args:
            kwargs: 搜索条件，可以是以下任意组合：
                - part_number: 元器件型号（支持模糊匹配）
                - manufacturer: 制造商（支持模糊匹配）
                - component_type: 元器件类型
                - category: 元器件分类
                - parameter_name: 参数名称
                - parameter_value: 参数值（支持范围匹配）
                - min_price: 最低价格
                - max_price: 最高价格
                - min_stock: 最低库存
                - package_type: 封装类型
                - operating_temperature: 工作温度（检查是否在范围内）
            
        Returns:
            components: 符合条件的元器件列表
        """
        result = []
        
        for component in self.components.values():
            match = True
            
            # 检查每个搜索条件
            for key, value in kwargs.items():
                if key == "part_number" and value not in component.part_number:
                    match = False
                    break
                
                elif key == "manufacturer" and value not in component.manufacturer:
                    match = False
                    break
                
                elif key == "component_type" and component.component_type != value:
                    match = False
                    break
                
                elif key == "category" and component.category != value:
                    match = False
                    break
                
                elif key == "parameter_name" and value not in component.parameters:
                    match = False
                    break
                
                elif key == "parameter_value" and "parameter_name" in kwargs:
                    param_name = kwargs["parameter_name"]
                    if param_name not in component.parameters:
                        match = False
                        break
                    param_value = component.parameters[param_name].value
                    if isinstance(value, dict):
                        # 范围匹配
                        if "min" in value and param_value < value["min"]:
                            match = False
                            break
                        if "max" in value and param_value > value["max"]:
                            match = False
                            break
                    elif param_value != value:
                        match = False
                        break
                
                elif key == "min_price" and component.price is not None and component.price < value:
                    match = False
                    break
                
                elif key == "max_price" and component.price is not None and component.price > value:
                    match = False
                    break
                
                elif key == "min_stock" and component.stock is not None and component.stock < value:
                    match = False
                    break
                
                elif key == "package_type" and component.package_type != value:
                    match = False
                    break
                
                elif key == "operating_temperature" and component.operating_temperature_range is not None:
                    temp_min, temp_max = component.operating_temperature_range
                    if not (temp_min <= value <= temp_max):
                        match = False
                        break
            
            if match:
                result.append(component)
        
        return result
    
    def filter_components_by_parameter(self, parameter_name: str, **kwargs) -> List[Component]:
        """
        根据参数过滤元器件
        
        Args:
            parameter_name: 参数名称
            kwargs: 参数过滤条件，可以是以下任意组合：
                - min_value: 最小值
                - max_value: 最大值
                - exact_value: 精确值
                - tolerance: 容差
            
        Returns:
            components: 符合条件的元器件列表
        """
        result = []
        
        for component in self.components.values():
            if parameter_name not in component.parameters:
                continue
            
            param = component.parameters[parameter_name]
            match = True
            
            # 检查每个过滤条件
            for key, value in kwargs.items():
                if key == "min_value" and param.value < value:
                    match = False
                    break
                
                elif key == "max_value" and param.value > value:
                    match = False
                    break
                
                elif key == "exact_value" and param.value != value:
                    match = False
                    break
                
                elif key == "tolerance" and param.tolerance is not None and param.tolerance > value:
                    match = False
                    break
            
            if match:
                result.append(component)
        
        return result
    
    def get_components_by_type(self, component_type: ComponentType) -> List[Component]:
        """
        根据类型获取元器件列表
        
        Args:
            component_type: 元器件类型
            
        Returns:
            components: 该类型的元器件列表
        """
        if component_type not in self.types:
            return []
        
        return [self.components[part_number] for part_number in self.types[component_type]]
    
    def get_components_by_manufacturer(self, manufacturer: str) -> List[Component]:
        """
        根据制造商获取元器件列表
        
        Args:
            manufacturer: 制造商名称
            
        Returns:
            components: 该制造商的元器件列表
        """
        if manufacturer not in self.manufacturers:
            return []
        
        return [self.components[part_number] for part_number in self.manufacturers[manufacturer]]
    
    def get_components_by_category(self, category: ComponentCategory) -> List[Component]:
        """
        根据分类获取元器件列表
        
        Args:
            category: 元器件分类
            
        Returns:
            components: 该分类的元器件列表
        """
        if category not in self.categories:
            return []
        
        return [self.components[part_number] for part_number in self.categories[category]]
    
    def update_component(self, part_number: str, **kwargs) -> bool:
        """
        更新元器件信息
        
        Args:
            part_number: 元器件型号
            kwargs: 要更新的属性和值
            
        Returns:
            success: 是否成功更新
        """
        if part_number not in self.components:
            logger.warning(f"元器件 {part_number} 不存在于库中")
            return False
        
        component = self.components[part_number]
        
        # 更新属性
        for key, value in kwargs.items():
            if hasattr(component, key):
                # 如果是参数更新，需要特殊处理
                if key == "parameters":
                    for param_name, param_value in value.items():
                        if param_name in component.parameters:
                            component.parameters[param_name] = param_value
                        else:
                            component.parameters[param_name] = param_value
                else:
                    setattr(component, key, value)
            else:
                logger.warning(f"元器件 {part_number} 没有属性: {key}")
        
        # 更新时间
        component.updated_at = datetime.now()
        
        logger.info(f"成功更新元器件: {part_number}")
        return True
    
    def load_library(self, file_path: Optional[str] = None):
        """
        从文件加载元器件库
        
        Args:
            file_path: 库文件路径，如果为None则使用初始化时的路径
        """
        path = file_path or self.library_path
        if not path:
            logger.error("没有指定库文件路径")
            return
        
        if not os.path.exists(path):
            logger.error(f"库文件不存在: {path}")
            return
        
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 清空现有库
            self.components.clear()
            self.manufacturers.clear()
            self.types.clear()
            self.categories.clear()
            
            # 加载元器件
            for component_data in data:
                component = Component.from_dict(component_data)
                self.add_component(component)
            
            logger.info(f"成功从文件加载元器件库: {path}")
        except Exception as e:
            logger.error(f"加载元器件库失败: {e}")
    
    def save_library(self, file_path: Optional[str] = None):
        """
        保存元器件库到文件
        
        Args:
            file_path: 库文件路径，如果为None则使用初始化时的路径
        """
        path = file_path or self.library_path
        if not path:
            logger.error("没有指定库文件路径")
            return
        
        try:
            # 转换为可序列化的字典
            components_data = [component.to_dict() for component in self.components.values()]
            
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(components_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"成功保存元器件库到文件: {path}")
        except Exception as e:
            logger.error(f"保存元器件库失败: {e}")
    
    def export_library(self, file_path: str, format: str = "json"):
        """
        导出元器件库
        
        Args:
            file_path: 导出文件路径
            format: 导出格式，支持json、yaml、csv
        """
        try:
            if format.lower() == "json":
                self.save_library(file_path)
            elif format.lower() in ["yaml", "yml"]:
                components_data = [component.to_dict() for component in self.components.values()]
                with open(file_path, 'w', encoding='utf-8') as f:
                    yaml.dump(components_data, f, default_flow_style=False, allow_unicode=True)
                logger.info(f"成功导出元器件库为YAML格式: {file_path}")
            elif format.lower() == "csv":
                import csv
                
                # 确定所有参数名称
                all_params = set()
                for component in self.components.values():
                    all_params.update(component.parameters.keys())
                
                # CSV表头
                fieldnames = [
                    "part_number", "manufacturer", "component_type", "category", 
                    "description", "datasheet_url", "price", "stock", "package_type"
                ] + list(all_params)
                
                with open(file_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    writer.writeheader()
                    
                    # 写入数据
                    for component in self.components.values():
                        row = {
                            "part_number": component.part_number,
                            "manufacturer": component.manufacturer,
                            "component_type": component.component_type.value,
                            "category": component.category.value,
                            "description": component.description,
                            "datasheet_url": component.datasheet_url or "",
                            "price": component.price or "",
                            "stock": component.stock or "",
                            "package_type": component.package_type or ""
                        }
                        
                        # 添加参数值
                        for param_name in all_params:
                            if param_name in component.parameters:
                                row[param_name] = f"{component.parameters[param_name].value} {component.parameters[param_name].unit}"
                            else:
                                row[param_name] = ""
                        
                        writer.writerow(row)
                
                logger.info(f"成功导出元器件库为CSV格式: {file_path}")
            else:
                logger.error(f"不支持的导出格式: {format}")
        except Exception as e:
            logger.error(f"导出元器件库失败: {e}")
    
    def import_library(self, file_path: str, format: str = "json"):
        """
        导入元器件库
        
        Args:
            file_path: 导入文件路径
            format: 导入格式，支持json、yaml
        """
        try:
            if format.lower() == "json":
                self.load_library(file_path)
            elif format.lower() in ["yaml", "yml"]:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
                
                # 加载元器件
                for component_data in data:
                    component = Component.from_dict(component_data)
                    self.add_component(component)
                
                logger.info(f"成功从YAML文件导入元器件库: {file_path}")
            else:
                logger.error(f"不支持的导入格式: {format}")
        except Exception as e:
            logger.error(f"导入元器件库失败: {e}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取库统计信息
        
        Returns:
            stats: 统计信息字典
        """
        return {
            "total_components": len(self.components),
            "total_manufacturers": len(self.manufacturers),
            "components_by_type": {type.value: len(parts) for type, parts in self.types.items()},
            "components_by_category": {category.value: len(parts) for category, parts in self.categories.items()},
            "components_by_manufacturer": {manufacturer: len(parts) for manufacturer, parts in self.manufacturers.items()}
        }

class ComponentLibraryManager:
    """元器件库管理器类"""
    
    def __init__(self):
        self.libraries: Dict[str, ComponentLibrary] = {}  # 库名称到库实例的映射
    
    def create_library(self, name: str, file_path: Optional[str] = None) -> ComponentLibrary:
        """
        创建新的元器件库
        
        Args:
            name: 库名称
            file_path: 库文件路径
            
        Returns:
            library: 元器件库实例
        """
        if name in self.libraries:
            logger.warning(f"库名称已存在: {name}")
            return self.libraries[name]
        
        library = ComponentLibrary(file_path)
        self.libraries[name] = library
        
        logger.info(f"成功创建元器件库: {name}")
        return library
    
    def get_library(self, name: str) -> Optional[ComponentLibrary]:
        """
        获取库实例
        
        Args:
            name: 库名称
            
        Returns:
            library: 元器件库实例，None表示未找到
        """
        return self.libraries.get(name)
    
    def remove_library(self, name: str) -> bool:
        """
        移除库
        
        Args:
            name: 库名称
            
        Returns:
            success: 是否成功移除
        """
        if name not in self.libraries:
            logger.warning(f"库名称不存在: {name}")
            return False
        
        del self.libraries[name]
        logger.info(f"成功移除库: {name}")
        return True
    
    def save_all_libraries(self):
        """
        保存所有库到文件
        """
        for name, library in self.libraries.items():
            library.save_library()
        
        logger.info("成功保存所有元器件库")
    
    def load_all_libraries(self, library_config: Dict[str, str]):
        """
        从配置加载所有库
        
        Args:
            library_config: 库配置，键为库名称，值为库文件路径
        """
        for name, file_path in library_config.items():
            self.create_library(name, file_path)
            self.libraries[name].load_library()
        
        logger.info(f"成功加载 {len(library_config)} 个元器件库")

# 示例用法
if __name__ == "__main__":
    print("元器件库示例")
    
    # 创建元器件库
    lib = ComponentLibrary()
    
    # 创建一个电阻元器件
    resistor = Component(
        part_number="R1234",
        manufacturer="Vishay",
        component_type=ComponentType.RESISTOR,
        category=ComponentCategory.PASSIVE,
        parameters={
            "resistance": ComponentParameter(
                name="resistance",
                value=1000,
                unit="Ω",
                description="电阻值",
                tolerance=5.0,
                temperature_coefficient="100 ppm/°C"
            ),
            "power_rating": ComponentParameter(
                name="power_rating",
                value=0.25,
                unit="W",
                description="功率额定值",
                min_value=0,
                max_value=0.25
            )
        },
        description="1kΩ 0.25W 5% 电阻",
        package_type="0805",
        operating_temperature_range=(-55, 155)
    )
    
    # 添加到库
    lib.add_component(resistor)
    
    # 创建一个运放元器件
    opamp = Component(
        part_number="OPA227",
        manufacturer="Texas Instruments",
        component_type=ComponentType.OPAMP,
        category=ComponentCategory.ACTIVE,
        parameters={
            "gain_bandwidth_product": ComponentParameter(
                name="gain_bandwidth_product",
                value=8,
                unit="MHz",
                description="增益带宽积"
            ),
            "input_offset_voltage": ComponentParameter(
                name="input_offset_voltage",
                value=25,
                unit="µV",
                description="输入失调电压"
            ),
            "slew_rate": ComponentParameter(
                name="slew_rate",
                value=2.8,
                unit="V/µs",
                description="压摆率"
            )
        },
        description="高精度运算放大器",
        datasheet_url="https://www.ti.com/lit/ds/symlink/opa227.pdf",
        price=2.50,
        package_type="DIP-8",
        operating_temperature_range=(-40, 85)
    )
    
    # 添加到库
    lib.add_component(opamp)
    
    # 搜索元器件
    print("\n搜索电阻类型的元器件:")
    resistors = lib.get_components_by_type(ComponentType.RESISTOR)
    for r in resistors:
        print(f"- {r.part_number}: {r.description}")
    
    # 搜索TI的元器件
    print("\n搜索TI制造商的元器件:")
    ti_components = lib.get_components_by_manufacturer("Texas Instruments")
    for comp in ti_components:
        print(f"- {comp.part_number}: {comp.description}")
    
    # 搜索参数
    print("\n搜索增益带宽积大于5MHz的运放:")
    high_gbw_opamps = lib.filter_components_by_parameter(
        "gain_bandwidth_product",
        min_value=5
    )
    for op in high_gbw_opamps:
        gbw = op.parameters["gain_bandwidth_product"]
        print(f"- {op.part_number}: {gbw.value} {gbw.unit}")
    
    # 获取统计信息
    stats = lib.get_statistics()
    print(f"\n库统计信息:")
    print(f"- 总元器件数: {stats['total_components']}")
    print(f"- 总制造商数: {stats['total_manufacturers']}")
    print(f"- 元器件类型分布: {stats['components_by_type']}")
    
    print("\n元器件库示例结束")
