"""
数据手册解析器
==============

实现从PDF/HTML数据手册中提取元器件参数的功能，支持多种格式和参数类型。
"""

import re
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import logging
import os

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DatasheetFormat(Enum):
    """数据手册格式枚举"""
    PDF = "pdf"
    HTML = "html"
    TEXT = "text"
    XML = "xml"
    JSON = "json"

class ParameterType(Enum):
    """参数类型枚举"""
    VOLTAGE = "voltage"          # 电压
    CURRENT = "current"          # 电流
    RESISTANCE = "resistance"    # 电阻
    CAPACITANCE = "capacitance"  # 电容
    INDUCTANCE = "inductance"    # 电感
    FREQUENCY = "frequency"      # 频率
    POWER = "power"              # 功率
    GAIN = "gain"                # 增益
    BANDWIDTH = "bandwidth"      # 带宽
    TEMPERATURE = "temperature"  # 温度
    TIME = "time"                # 时间
    ANGLE = "angle"              # 角度
    IMPEDANCE = "impedance"      # 阻抗
    NOISE = "noise"              # 噪声
    EFFICIENCY = "efficiency"    # 效率
    DIMENSION = "dimension"      # 尺寸
    OTHER = "other"              # 其他

@dataclass
class ExtractedParameter:
    """提取的参数数据类"""
    name: str
    value: Any
    unit: str
    parameter_type: ParameterType = ParameterType.OTHER
    description: str = ""
    page_number: Optional[int] = None
    confidence: float = 1.0  # 置信度，0-1之间
    source_text: str = ""     # 提取参数的原始文本

class DatasheetParser:
    """数据手册解析器基类"""
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.format = self._detect_format(file_path)
        self.content = ""
        self.parameters = []
        self.metadata = {}
    
    def _detect_format(self, file_path: str) -> DatasheetFormat:
        """
        检测数据手册格式
        
        Args:
            file_path: 文件路径
            
        Returns:
            format: 数据手册格式
        """
        ext = os.path.splitext(file_path)[1].lower()
        
        if ext == ".pdf":
            return DatasheetFormat.PDF
        elif ext in [".html", ".htm"]:
            return DatasheetFormat.HTML
        elif ext == ".txt":
            return DatasheetFormat.TEXT
        elif ext == ".xml":
            return DatasheetFormat.XML
        elif ext == ".json":
            return DatasheetFormat.JSON
        else:
            raise ValueError(f"不支持的文件格式: {ext}")
    
    def load(self) -> bool:
        """
        加载数据手册内容
        
        Returns:
            success: 是否成功加载
        """
        try:
            if self.format == DatasheetFormat.PDF:
                self._load_pdf()
            elif self.format == DatasheetFormat.HTML:
                self._load_html()
            elif self.format == DatasheetFormat.TEXT:
                self._load_text()
            elif self.format == DatasheetFormat.XML:
                self._load_xml()
            elif self.format == DatasheetFormat.JSON:
                self._load_json()
            
            logger.info(f"成功加载数据手册: {self.file_path}")
            return True
        except Exception as e:
            logger.error(f"加载数据手册失败: {e}")
            return False
    
    def _load_pdf(self):
        """加载PDF文件"""
        try:
            from PyPDF2 import PdfReader
            
            with open(self.file_path, 'rb') as f:
                reader = PdfReader(f)
                text = ""
                for page in reader.pages:
                    text += page.extract_text()
            
            self.content = text
            self.metadata['num_pages'] = len(reader.pages)
        except ImportError:
            logger.error("PyPDF2库未安装，无法解析PDF文件")
            raise
    
    def _load_html(self):
        """加载HTML文件"""
        try:
            from bs4 import BeautifulSoup
            
            with open(self.file_path, 'r', encoding='utf-8') as f:
                soup = BeautifulSoup(f, 'html.parser')
                self.content = soup.get_text()
        except ImportError:
            logger.error("BeautifulSoup库未安装，无法解析HTML文件")
            raise
    
    def _load_text(self):
        """加载文本文件"""
        with open(self.file_path, 'r', encoding='utf-8') as f:
            self.content = f.read()
    
    def _load_xml(self):
        """加载XML文件"""
        with open(self.file_path, 'r', encoding='utf-8') as f:
            self.content = f.read()
    
    def _load_json(self):
        """加载JSON文件"""
        with open(self.file_path, 'r', encoding='utf-8') as f:
            import json
            self.content = json.load(f)
    
    def parse(self):
        """解析数据手册"""
        if not self.content:
            self.load()
    
    def extract_parameters(self, parameter_names: List[str]) -> List[ExtractedParameter]:
        """
        提取指定名称的参数
        
        Args:
            parameter_names: 要提取的参数名称列表
            
        Returns:
            extracted_params: 提取的参数列表
        """
        if not self.content:
            self.load()
        
        extracted_params = []
        
        for name in parameter_names:
            param = self._extract_single_parameter(name)
            if param:
                extracted_params.append(param)
        
        self.parameters = extracted_params
        return extracted_params
    
    def _extract_single_parameter(self, parameter_name: str) -> Optional[ExtractedParameter]:
        """
        提取单个参数
        
        Args:
            parameter_name: 参数名称
            
        Returns:
            param: 提取的参数，None表示未找到
        """
        # 构建正则表达式模式
        patterns = self._build_patterns(parameter_name)
        
        for pattern in patterns:
            match = re.search(pattern, self.content, re.IGNORECASE | re.MULTILINE)
            if match:
                # 解析匹配结果
                param = self._parse_match(match, parameter_name)
                if param:
                    return param
        
        logger.warning(f"未找到参数: {parameter_name}")
        return None
    
    def _build_patterns(self, parameter_name: str) -> List[str]:
        """
        构建参数提取的正则表达式模式
        
        Args:
            parameter_name: 参数名称
            
        Returns:
            patterns: 正则表达式模式列表
        """
        # 构建多种模式以提高匹配成功率
        patterns = []
        
        # 基础模式：参数名 + 分隔符 + 值 + 单位
        base_pattern = re.escape(parameter_name) + r'\s*[:=]\s*([\d.]+)\s*([a-zA-ZµΩπ-]+)'
        patterns.append(base_pattern)
        
        # 可选单位模式
        patterns.append(re.escape(parameter_name) + r'\s*[:=]\s*([\d.]+)\s*([a-zA-ZµΩπ-]*)')
        
        # 范围模式：最小值 - 最大值
        patterns.append(re.escape(parameter_name) + r'\s*[:=]\s*([\d.]+)\s*-\s*([\d.]+)\s*([a-zA-ZµΩπ-]+)')
        
        # 带有描述的模式
        patterns.append(re.escape(parameter_name) + r'\s*[:=]\s*([\d.]+)\s*([a-zA-ZµΩπ-]+)\s*(.*?)\n')
        
        # 缩写形式
        patterns.append(re.escape(parameter_name) + r'\s*[:=]\s*([\d.]+[eE][+-]?\d*)\s*([a-zA-ZµΩπ-]*)')
        
        return patterns
    
    def _parse_match(self, match: re.Match, parameter_name: str) -> Optional[ExtractedParameter]:
        """
        解析正则表达式匹配结果
        
        Args:
            match: 正则表达式匹配结果
            parameter_name: 参数名称
            
        Returns:
            param: 提取的参数
        """
        groups = match.groups()
        source_text = match.group(0)
        
        if len(groups) < 2:
            return None
        
        # 处理不同的匹配组情况
        if len(groups) == 2:
            # 模式：值 + 单位
            value_str, unit = groups
            value = self._convert_value(value_str)
        
        elif len(groups) == 3 and groups[1].replace('.', '').replace('-', '').isdigit():
            # 模式：最小值 - 最大值
            min_val = self._convert_value(groups[0])
            max_val = self._convert_value(groups[1])
            unit = groups[2]
            value = (min_val + max_val) / 2  # 使用平均值
        
        else:
            # 其他情况
            value_str = groups[0]
            unit = groups[1]
            value = self._convert_value(value_str)
        
        # 清理单位
        unit = unit.strip()
        if not unit:
            unit = self._infer_unit(parameter_name, value)
        
        # 确定参数类型
        param_type = self._infer_parameter_type(parameter_name, unit)
        
        param = ExtractedParameter(
            name=parameter_name,
            value=value,
            unit=unit,
            parameter_type=param_type,
            description="",
            source_text=source_text
        )
        
        return param
    
    def _convert_value(self, value_str: str) -> Any:
        """
        转换参数值字符串为适当的类型
        
        Args:
            value_str: 值字符串
            
        Returns:
            value: 转换后的值
        """
        value_str = value_str.strip()
        
        # 处理科学计数法
        if 'e' in value_str.lower():
            try:
                return float(value_str)
            except ValueError:
                pass
        
        # 处理普通数值
        try:
            if '.' in value_str:
                return float(value_str)
            else:
                return int(value_str)
        except ValueError:
            return value_str
    
    def _infer_unit(self, parameter_name: str, value: Any) -> str:
        """
        推断参数单位
        
        Args:
            parameter_name: 参数名称
            value: 参数值
            
        Returns:
            unit: 推断的单位
        """
        # 根据参数名称推断单位
        unit_map = {
            "gain": "",
            "bandwidth": "Hz",
            "voltage": "V",
            "current": "A",
            "resistance": "Ω",
            "capacitance": "F",
            "inductance": "H",
            "power": "W",
            "temperature": "°C",
            "time": "s",
            "noise": "V/√Hz"
        }
        
        for key, unit in unit_map.items():
            if key.lower() in parameter_name.lower():
                return unit
        
        return ""
    
    def _infer_parameter_type(self, parameter_name: str, unit: str) -> ParameterType:
        """
        推断参数类型
        
        Args:
            parameter_name: 参数名称
            unit: 参数单位
            
        Returns:
            param_type: 推断的参数类型
        """
        # 根据单位推断参数类型
        unit_type_map = {
            "V": ParameterType.VOLTAGE,
            "A": ParameterType.CURRENT,
            "Ω": ParameterType.RESISTANCE,
            "F": ParameterType.CAPACITANCE,
            "H": ParameterType.INDUCTANCE,
            "Hz": ParameterType.FREQUENCY,
            "W": ParameterType.POWER,
            "°C": ParameterType.TEMPERATURE,
            "s": ParameterType.TIME,
            "dB": ParameterType.GAIN,
            "V/√Hz": ParameterType.NOISE,
            "A/√Hz": ParameterType.NOISE
        }
        
        if unit in unit_type_map:
            return unit_type_map[unit]
        
        # 根据参数名称推断
        name_type_map = {
            "gain": ParameterType.GAIN,
            "bandwidth": ParameterType.BANDWIDTH,
            "voltage": ParameterType.VOLTAGE,
            "current": ParameterType.CURRENT,
            "resistance": ParameterType.RESISTANCE,
            "capacitance": ParameterType.CAPACITANCE,
            "inductance": ParameterType.INDUCTANCE,
            "power": ParameterType.POWER,
            "temperature": ParameterType.TEMPERATURE,
            "time": ParameterType.TIME,
            "noise": ParameterType.NOISE,
            "efficiency": ParameterType.EFFICIENCY
        }
        
        for key, param_type in name_type_map.items():
            if key.lower() in parameter_name.lower():
                return param_type
        
        return ParameterType.OTHER
    
    def save_parameters(self, output_file: str, format: str = "json"):
        """
        保存提取的参数到文件
        
        Args:
            output_file: 输出文件路径
            format: 输出格式，支持json、yaml、csv
        """
        if not self.parameters:
            logger.warning("没有提取的参数可以保存")
            return
        
        if format.lower() == "json":
            self._save_json(output_file)
        elif format.lower() in ["yaml", "yml"]:
            self._save_yaml(output_file)
        elif format.lower() == "csv":
            self._save_csv(output_file)
        else:
            logger.error(f"不支持的输出格式: {format}")
    
    def _save_json(self, output_file: str):
        """保存为JSON格式"""
        import json
        
        # 将参数转换为可序列化的字典
        param_dicts = []
        for param in self.parameters:
            param_dict = {
                "name": param.name,
                "value": param.value,
                "unit": param.unit,
                "type": param.parameter_type.value,
                "description": param.description,
                "confidence": param.confidence,
                "source_text": param.source_text
            }
            param_dicts.append(param_dict)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(param_dicts, f, indent=2, ensure_ascii=False)
    
    def _save_yaml(self, output_file: str):
        """保存为YAML格式"""
        try:
            import yaml
            
            # 将参数转换为可序列化的字典
            param_dicts = []
            for param in self.parameters:
                param_dict = {
                    "name": param.name,
                    "value": param.value,
                    "unit": param.unit,
                    "type": param.parameter_type.value,
                    "description": param.description,
                    "confidence": param.confidence,
                    "source_text": param.source_text
                }
                param_dicts.append(param_dict)
            
            with open(output_file, 'w', encoding='utf-8') as f:
                yaml.dump(param_dicts, f, default_flow_style=False, allow_unicode=True)
        except ImportError:
            logger.error("PyYAML库未安装，无法保存为YAML格式")
            raise
    
    def _save_csv(self, output_file: str):
        """保存为CSV格式"""
        import csv
        
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            fieldnames = ["name", "value", "unit", "type", "description", "confidence", "source_text"]
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for param in self.parameters:
                writer.writerow({
                    "name": param.name,
                    "value": param.value,
                    "unit": param.unit,
                    "type": param.parameter_type.value,
                    "description": param.description,
                    "confidence": param.confidence,
                    "source_text": param.source_text
                })
    
    def get_parameters_dict(self) -> Dict[str, Any]:
        """
        获取参数字典，方便直接使用
        
        Returns:
            params_dict: 参数字典，键为参数名称，值为参数值
        """
        return {param.name: param.value for param in self.parameters}
    
    def get_parameters_with_units(self) -> Dict[str, Tuple[Any, str]]:
        """
        获取带单位的参数字典
        
        Returns:
            params_dict: 参数字典，键为参数名称，值为 (值, 单位) 元组
        """
        return {param.name: (param.value, param.unit) for param in self.parameters}

class OpAmpDatasheetParser(DatasheetParser):
    """运放数据手册解析器"""
    
    def __init__(self, file_path: str):
        super().__init__(file_path)
        self.opamp_params = {
            "gain_bandwidth_product": None,
            "input_offset_voltage": None,
            "input_bias_current": None,
            "input_noise": None,
            "slew_rate": None,
            "supply_voltage_range": None,
            "power_consumption": None,
            "common_mode_rejection_ratio": None,
            "power_supply_rejection_ratio": None,
            "output_current": None,
            "unity_gain_bandwidth": None
        }
    
    def parse(self):
        """解析运放数据手册"""
        if not self.content:
            self.load()
        
        # 提取常见运放参数
        opamp_parameter_names = [
            "gain bandwidth product",
            "input offset voltage",
            "input bias current",
            "input noise",
            "slew rate",
            "supply voltage range",
            "power consumption",
            "common mode rejection ratio",
            "power supply rejection ratio",
            "output current",
            "unity gain bandwidth"
        ]
        
        self.parameters = self.extract_parameters(opamp_parameter_names)
        
        # 更新运放参数字典
        for param in self.parameters:
            # 将参数名称转换为snake_case
            key = param.name.lower().replace(" ", "_")
            if key in self.opamp_params:
                self.opamp_params[key] = param
    
    def get_opamp_params(self) -> Dict[str, ExtractedParameter]:
        """
        获取运放参数
        
        Returns:
            opamp_params: 运放参数字典
        """
        if not self.parameters:
            self.parse()
        
        return self.opamp_params

class ResistorDatasheetParser(DatasheetParser):
    """电阻数据手册解析器"""
    
    def __init__(self, file_path: str):
        super().__init__(file_path)
        self.resistor_params = {
            "resistance": None,
            "tolerance": None,
            "power_rating": None,
            "temperature_coefficient": None,
            "maximum_voltage": None,
            "operating_temperature_range": None
        }
    
    def parse(self):
        """解析电阻数据手册"""
        if not self.content:
            self.load()
        
        # 提取常见电阻参数
        resistor_parameter_names = [
            "resistance",
            "tolerance",
            "power rating",
            "temperature coefficient",
            "maximum voltage",
            "operating temperature range"
        ]
        
        self.parameters = self.extract_parameters(resistor_parameter_names)
        
        # 更新电阻参数字典
        for param in self.parameters:
            # 将参数名称转换为snake_case
            key = param.name.lower().replace(" ", "_")
            if key in self.resistor_params:
                self.resistor_params[key] = param
    
    def get_resistor_params(self) -> Dict[str, ExtractedParameter]:
        """
        获取电阻参数
        
        Returns:
            resistor_params: 电阻参数字典
        """
        if not self.parameters:
            self.parse()
        
        return self.resistor_params

class CapacitorDatasheetParser(DatasheetParser):
    """电容数据手册解析器"""
    
    def __init__(self, file_path: str):
        super().__init__(file_path)
        self.capacitor_params = {
            "capacitance": None,
            "tolerance": None,
            "voltage_rating": None,
            "temperature_coefficient": None,
            "esr": None,
            "leakage_current": None,
            "operating_temperature_range": None
        }
    
    def parse(self):
        """解析电容数据手册"""
        if not self.content:
            self.load()
        
        # 提取常见电容参数
        capacitor_parameter_names = [
            "capacitance",
            "tolerance",
            "voltage rating",
            "temperature coefficient",
            "esr",
            "leakage current",
            "operating temperature range"
        ]
        
        self.parameters = self.extract_parameters(capacitor_parameter_names)
        
        # 更新电容参数字典
        for param in self.parameters:
            # 将参数名称转换为snake_case
            key = param.name.lower().replace(" ", "_")
            if key in self.capacitor_params:
                self.capacitor_params[key] = param
    
    def get_capacitor_params(self) -> Dict[str, ExtractedParameter]:
        """
        获取电容参数
        
        Returns:
            capacitor_params: 电容参数字典
        """
        if not self.parameters:
            self.parse()
        
        return self.capacitor_params

class DatasheetParserFactory:
    """数据手册解析器工厂类"""
    
    @staticmethod
    def create_parser(file_path: str, component_type: str) -> DatasheetParser:
        """
        创建数据手册解析器实例
        
        Args:
            file_path: 数据手册文件路径
            component_type: 元器件类型
            
        Returns:
            parser: 数据手册解析器实例
        """
        component_type = component_type.lower()
        
        if component_type in ["opamp", "operational amplifier"]:
            return OpAmpDatasheetParser(file_path)
        elif component_type == "resistor":
            return ResistorDatasheetParser(file_path)
        elif component_type == "capacitor":
            return CapacitorDatasheetParser(file_path)
        else:
            # 使用通用解析器
            return DatasheetParser(file_path)

def parse_datasheet(file_path: str, component_type: str = "generic") -> DatasheetParser:
    """
    解析数据手册的便捷函数
    
    Args:
        file_path: 数据手册文件路径
        component_type: 元器件类型
        
    Returns:
        parser: 数据手册解析器实例
    """
    parser = DatasheetParserFactory.create_parser(file_path, component_type)
    parser.parse()
    return parser

# 示例用法
if __name__ == "__main__":
    # 创建一个简单的测试
    print("数据手册解析器示例")
    
    # 测试文本解析
    test_content = """Gain Bandwidth Product: 10 MHz
Input Offset Voltage: 100 uV
Supply Voltage Range: 5V - 18V
Power Consumption: 5 mW
"""
    
    # 保存为临时文件
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(test_content)
        temp_file = f.name
    
    try:
        # 创建解析器
        parser = DatasheetParser(temp_file)
        
        # 提取参数
        params = parser.extract_parameters(["Gain Bandwidth Product", "Input Offset Voltage", "Power Consumption"])
        
        # 打印结果
        print("\n提取的参数:")
        for param in params:
            print(f"- {param.name}: {param.value} {param.unit} ({param.parameter_type.value})")
            print(f"  置信度: {param.confidence}, 源文本: '{param.source_text}'")
    finally:
        # 删除临时文件
        os.remove(temp_file)
    
    print("\n解析器示例结束")
