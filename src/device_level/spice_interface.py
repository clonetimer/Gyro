"""
SPICE接口
=========

实现与SPICE仿真器的交互功能，支持网表生成、仿真运行和结果解析。
"""

import os
import re
import subprocess
import tempfile
import logging
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import numpy as np

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SpiceSimulatorType(Enum):
    """SPICE仿真器类型枚举"""
    NGSPICE = "ngspice"      # NGSPICE仿真器
    LTSPICE = "ltspice"      # LTSPICE仿真器
    HSPICE = "hspice"        # HSPICE仿真器
    XYCE = "xyce"            # Xyce仿真器
    QSPICE = "qspice"        # QSPICE仿真器
    CUSTOM = "custom"        # 自定义仿真器

class SpiceAnalysisType(Enum):
    """SPICE分析类型枚举"""
    DC = "dc"                # DC分析
    AC = "ac"                # AC分析
    TRANSIENT = "transient"  # 瞬态分析
    OP = "op"                # 工作点分析
    NOISE = "noise"          # 噪声分析
    PZ = "pz"                # 极点-零点分析
    SENS = "sens"            # 灵敏度分析
    PARAM = "param"          # 参数扫描
    MONTE_CARLO = "monte_carlo"  # 蒙特卡洛分析

class SpiceComponentType(Enum):
    """SPICE元器件类型枚举"""
    RESISTOR = "r"           # 电阻
    CAPACITOR = "c"          # 电容
    INDUCTOR = "l"           # 电感
    DIODE = "d"              # 二极管
    BIPOLAR = "q"            # 双极型晶体管
    MOSFET = "m"             # MOSFET
    OPAMP = "xopamp"         # 运放（子电路）
    VSOURCE = "v"            # 电压源
    ISOURCE = "i"            # 电流源
    CCCS = "f"               # 电流控制电流源
    CCVS = "g"               # 电流控制电压源
    VCCS = "h"               # 电压控制电流源
    VCVS = "e"               # 电压控制电压源
    SUB_CIRCUIT = "x"        # 子电路调用
    OTHER = "other"          # 其他

@dataclass
class SpiceComponent:
    """SPICE元器件数据类"""
    name: str                  # 元器件名称
    component_type: SpiceComponentType  # 元器件类型
    nodes: List[str]           # 节点列表
    parameters: Dict[str, Any]  # 元器件参数
    model: Optional[str] = None  # 元器件模型
    subcircuit: Optional[str] = None  # 子电路名称（如果是子电路调用）

    def to_spice_string(self) -> str:
        """转换为SPICE网表字符串"""
        # 构建节点字符串
        nodes_str = " ".join(self.nodes)
        
        # 构建参数字符串
        params_str = ""
        if self.component_type == SpiceComponentType.RESISTOR:
            params_str = f" {self.parameters.get('resistance', 1000)}"
        elif self.component_type == SpiceComponentType.CAPACITOR:
            params_str = f" {self.parameters.get('capacitance', 1e-6)}"
        elif self.component_type == SpiceComponentType.INDUCTOR:
            params_str = f" {self.parameters.get('inductance', 1e-3)}"
        elif self.component_type in [SpiceComponentType.DIODE, SpiceComponentType.BIPOLAR, SpiceComponentType.MOSFET]:
            if self.model:
                params_str = f" {self.model}"
        elif self.component_type == SpiceComponentType.VSOURCE:
            if self.parameters.get('type') == 'dc':
                params_str = f" dc {self.parameters.get('dc_value', 0)}"
            elif self.parameters.get('type') == 'ac':
                params_str = f" ac {self.parameters.get('ac_amplitude', 1)} {self.parameters.get('ac_phase', 0)}"
            elif self.parameters.get('type') == 'sin':
                params_str = f" sin {self.parameters.get('dc_offset', 0)} {self.parameters.get('amplitude', 1)} {self.parameters.get('frequency', 1000)} {self.parameters.get('delay', 0)} {self.parameters.get('damping', 0)} {self.parameters.get('phase', 0)}"
        elif self.component_type == SpiceComponentType.ISOURCE:
            if self.parameters.get('type') == 'dc':
                params_str = f" dc {self.parameters.get('dc_value', 0)}"
        elif self.component_type == SpiceComponentType.SUB_CIRCUIT:
            # 子电路调用：Xxxx node1 node2 node3 ... subcircuit_name param1=value1 param2=value2 ...
            subcircuit_name = self.subcircuit or ""
            params = []
            for key, value in self.parameters.items():
                params.append(f"{key}={value}")
            params_str = f" {subcircuit_name} " + " ".join(params)
        
        # 构建完整的SPICE行
        spice_str = f"{self.name} {nodes_str}{params_str}"
        return spice_str

@dataclass
class SpiceModel:
    """SPICE模型数据类"""
    name: str                  # 模型名称
    model_type: str            # 模型类型（如D, NPN, NMOS等）
    parameters: Dict[str, Any]  # 模型参数

    def to_spice_string(self) -> str:
        """转换为SPICE模型字符串"""
        # 构建参数字符串
        params_str = ""
        for key, value in self.parameters.items():
            params_str += f" {key}={value}"
        
        # 构建完整的SPICE模型行
        spice_str = f".model {self.name} {self.model_type}{params_str}"
        return spice_str

@dataclass
class SpiceSubCircuit:
    """SPICE子电路数据类"""
    name: str                  # 子电路名称
    nodes: List[str]           # 子电路节点列表
    components: List[SpiceComponent]  # 子电路内部元器件
    models: List[SpiceModel]   # 子电路内部模型
    parameters: Dict[str, Any]  # 子电路参数

    def to_spice_string(self) -> str:
        """转换为SPICE子电路字符串"""
        # 构建节点字符串
        nodes_str = " ".join(self.nodes)
        
        # 构建参数字符串
        params_str = ""
        if self.parameters:
            params_str = " " + " ".join([f"{key}={{value}}" for key, value in self.parameters.items()])
        
        # 构建子电路开始行
        spice_str = f".subckt {self.name}{params_str} {nodes_str}\n"
        
        # 添加模型
        for model in self.models:
            spice_str += f"{model.to_spice_string()}\n"
        
        # 添加元器件
        for component in self.components:
            spice_str += f"{component.to_spice_string()}\n"
        
        # 添子电路结束行
        spice_str += f".ends {self.name}\n"
        
        return spice_str

@dataclass
class SpiceAnalysis:
    """SPICE分析数据类"""
    analysis_type: SpiceAnalysisType  # 分析类型
    parameters: Dict[str, Any]        # 分析参数
    output_nodes: List[str] = None    # 输出节点列表
    output_parameters: List[str] = None  # 输出参数列表

    def to_spice_string(self) -> str:
        """转换为SPICE分析命令字符串"""
        if self.analysis_type == SpiceAnalysisType.DC:
            # DC分析：.dc source start stop step [source2 start2 stop2 step2] ...
            source = self.parameters.get('source', 'v1')
            start = self.parameters.get('start', 0)
            stop = self.parameters.get('stop', 10)
            step = self.parameters.get('step', 0.1)
            spice_str = f".dc {source} {start} {stop} {step}"
        
        elif self.analysis_type == SpiceAnalysisType.AC:
            # AC分析：.ac type np fstart fstop
            ac_type = self.parameters.get('type', 'dec')  # dec, oct, lin
            np = self.parameters.get('np', 10)
            fstart = self.parameters.get('fstart', 1)
            fstop = self.parameters.get('fstop', 1e6)
            spice_str = f".ac {ac_type} {np} {fstart} {fstop}"
        
        elif self.analysis_type == SpiceAnalysisType.TRANSIENT:
            # 瞬态分析：.tran tstep tstop [tstart [tmax]] [uic]
            tstep = self.parameters.get('tstep', 1e-6)
            tstop = self.parameters.get('tstop', 1e-3)
            tstart = self.parameters.get('tstart', 0)
            tmax = self.parameters.get('tmax', tstep)
            uic = "uic" if self.parameters.get('uic', False) else ""
            spice_str = f".tran {tstep} {tstop} {tstart} {tmax} {uic}"
        
        elif self.analysis_type == SpiceAnalysisType.OP:
            # 工作点分析：.op
            spice_str = ".op"
        
        elif self.analysis_type == SpiceAnalysisType.NOISE:
            # 噪声分析：.noise v(out) src dec 10 1 1e6
            output_var = self.parameters.get('output_var', 'v(out)')
            src = self.parameters.get('src', 'v1')
            ac_type = self.parameters.get('type', 'dec')
            np = self.parameters.get('np', 10)
            fstart = self.parameters.get('fstart', 1)
            fstop = self.parameters.get('fstop', 1e6)
            spice_str = f".noise {output_var} {src} {ac_type} {np} {fstart} {fstop}"
        
        elif self.analysis_type == SpiceAnalysisType.PZ:
            # 极点-零点分析：.pz v(out) v(in)
            output_var = self.parameters.get('output_var', 'v(out)')
            input_var = self.parameters.get('input_var', 'v(in)')
            spice_str = f".pz {output_var} {input_var}"
        
        else:
            spice_str = f".{self.analysis_type.value}"
        
        return spice_str

@dataclass
class SpiceNetlist:
    """SPICE网表数据类"""
    title: str = "Spice Netlist"  # 网表标题
    components: List[SpiceComponent] = None  # 元器件列表
    models: List[SpiceModel] = None  # 模型列表
    sub_circuits: List[SpiceSubCircuit] = None  # 子电路列表
    analyses: List[SpiceAnalysis] = None  # 分析列表
    includes: List[str] = None  # 包含文件列表
    controls: List[str] = None  # 控制语句列表
    outputs: List[str] = None  # 输出语句列表
    options: Dict[str, Any] = None  # 选项

    def __post_init__(self):
        """初始化默认值"""
        if self.components is None:
            self.components = []
        if self.models is None:
            self.models = []
        if self.sub_circuits is None:
            self.sub_circuits = []
        if self.analyses is None:
            self.analyses = []
        if self.includes is None:
            self.includes = []
        if self.controls is None:
            self.controls = []
        if self.outputs is None:
            self.outputs = []
        if self.options is None:
            self.options = {}

    def add_component(self, component: SpiceComponent):
        """添加元器件"""
        self.components.append(component)

    def add_model(self, model: SpiceModel):
        """添加模型"""
        self.models.append(model)

    def add_sub_circuit(self, sub_circuit: SpiceSubCircuit):
        """添加子电路"""
        self.sub_circuits.append(sub_circuit)

    def add_analysis(self, analysis: SpiceAnalysis):
        """添加分析"""
        self.analyses.append(analysis)

    def add_include(self, include_file: str):
        """添加包含文件"""
        self.includes.append(include_file)

    def add_control(self, control_statement: str):
        """添加控制语句"""
        self.controls.append(control_statement)

    def add_output(self, output_statement: str):
        """添加输出语句"""
        self.outputs.append(output_statement)

    def set_option(self, name: str, value: Any):
        """设置选项"""
        self.options[name] = value

    def to_spice_string(self) -> str:
        """转换为SPICE网表字符串"""
        spice_str = f"*{self.title}\n\n"
        
        # 添加包含文件
        for include in self.includes:
            spice_str += f".include {include}\n"
        if self.includes:
            spice_str += "\n"
        
        # 添加选项
        for key, value in self.options.items():
            spice_str += f".option {key}={value}\n"
        if self.options:
            spice_str += "\n"
        
        # 添加模型
        for model in self.models:
            spice_str += f"{model.to_spice_string()}\n"
        if self.models:
            spice_str += "\n"
        
        # 添加子电路
        for sub_circuit in self.sub_circuits:
            spice_str += f"{sub_circuit.to_spice_string()}\n"
        if self.sub_circuits:
            spice_str += "\n"
        
        # 添加元器件
        for component in self.components:
            spice_str += f"{component.to_spice_string()}\n"
        spice_str += "\n"
        
        # 添加分析
        for analysis in self.analyses:
            spice_str += f"{analysis.to_spice_string()}\n"
        if self.analyses:
            spice_str += "\n"
        
        # 添加输出语句
        for output in self.outputs:
            spice_str += f".print {output}\n"
        if self.outputs:
            spice_str += "\n"
        
        # 添加控制语句
        for control in self.controls:
            spice_str += f"{control}\n"
        
        # 添加结束语句
        spice_str += f".end\n"
        
        return spice_str

    def save_to_file(self, file_path: str):
        """保存网表到文件"""
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(self.to_spice_string())
        logger.info(f"成功保存SPICE网表到文件: {file_path}")

@dataclass
class SpiceSimulationResult:
    """SPICE仿真结果数据类"""
    analysis_type: SpiceAnalysisType  # 分析类型
    success: bool                  # 仿真是否成功
    data: Dict[str, np.ndarray]    # 仿真数据，键为变量名，值为数组
    axes: Dict[str, np.ndarray]    # 坐标轴数据，如频率、时间等
    messages: List[str] = None     # 仿真消息
    warnings: List[str] = None     # 仿真警告
    errors: List[str] = None       # 仿真错误
    runtime: float = 0.0           # 仿真运行时间（秒）

    def __post_init__(self):
        """初始化默认值"""
        if self.messages is None:
            self.messages = []
        if self.warnings is None:
            self.warnings = []
        if self.errors is None:
            self.errors = []

class SpiceInterface:
    """SPICE接口类"""
    
    def __init__(self, simulator_type: SpiceSimulatorType = SpiceSimulatorType.NGSPICE, simulator_path: Optional[str] = None):
        """
        初始化SPICE接口
        
        Args:
            simulator_type: SPICE仿真器类型
            simulator_path: 仿真器可执行文件路径
        """
        self.simulator_type = simulator_type
        self.simulator_path = simulator_path
        self._set_default_paths()
        self._set_default_commands()
    
    def _set_default_paths(self):
        """设置默认仿真器路径"""
        if not self.simulator_path:
            if self.simulator_type == SpiceSimulatorType.NGSPICE:
                # 尝试在系统路径中查找ngspice
                self.simulator_path = "ngspice"
            elif self.simulator_type == SpiceSimulatorType.LTSPICE:
                # LTSPICE通常安装在C:\Program Files\LTC\LTspiceXVII\XVIIx64.exe
                self.simulator_path = "C:\Program Files\LTC\LTspiceXVII\XVIIx64.exe"
            elif self.simulator_type == SpiceSimulatorType.HSPICE:
                self.simulator_path = "hspice"
            elif self.simulator_type == SpiceSimulatorType.XYCE:
                self.simulator_path = "xyce"
            elif self.simulator_type == SpiceSimulatorType.QSPICE:
                self.simulator_path = "qspice64"
    
    def _set_default_commands(self):
        """设置默认仿真命令"""
        self.commands = {
            SpiceSimulatorType.NGSPICE: ["-b", "-o"],  # 批处理模式，指定输出文件
            SpiceSimulatorType.LTSPICE: ["-Run", "-b"],  # 运行，批处理模式
            SpiceSimulatorType.HSPICE: ["-i", "-o"],  # 输入文件，输出文件
            SpiceSimulatorType.XYCE: ["-b"],  # 批处理模式
            SpiceSimulatorType.QSPICE: ["-Run", "-b"],  # 运行，批处理模式
        }
    
    def generate_netlist(self, netlist: SpiceNetlist) -> str:
        """
        生成SPICE网表字符串
        
        Args:
            netlist: SpiceNetlist对象
            
        Returns:
            spice_str: SPICE网表字符串
        """
        return netlist.to_spice_string()
    
    def run_simulation(self, netlist: SpiceNetlist, output_file: Optional[str] = None, work_dir: Optional[str] = None) -> SpiceSimulationResult:
        """
        运行SPICE仿真
        
        Args:
            netlist: SpiceNetlist对象
            output_file: 输出文件路径
            work_dir: 工作目录
            
        Returns:
            result: SpiceSimulationResult对象
        """
        import tempfile
        import time
        
        # 创建临时目录
        temp_dir = work_dir or tempfile.mkdtemp()
        
        # 生成网表文件
        netlist_file = os.path.join(temp_dir, "netlist.sp")
        netlist.save_to_file(netlist_file)
        
        # 设置输出文件
        output_file = output_file or os.path.join(temp_dir, "output.txt")
        
        # 构建仿真命令
        cmd = self._build_simulation_command(netlist_file, output_file)
        
        logger.info(f"运行SPICE仿真命令: {' '.join(cmd)}")
        
        # 运行仿真
        start_time = time.time()
        try:
            result = subprocess.run(
                cmd,
                cwd=temp_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=300  # 5分钟超时
            )
            runtime = time.time() - start_time
            
            logger.info(f"SPICE仿真完成，运行时间: {runtime:.2f}秒，返回码: {result.returncode}")
            
            # 解析结果
            simulation_result = self._parse_simulation_output(output_file, netlist.analyses[0].analysis_type if netlist.analyses else SpiceAnalysisType.OP)
            simulation_result.runtime = runtime
            
            # 处理仿真输出
            if result.returncode == 0:
                simulation_result.success = True
                simulation_result.messages.extend(result.stdout.splitlines())
            else:
                simulation_result.success = False
                simulation_result.errors.extend(result.stderr.splitlines() + result.stdout.splitlines())
                logger.error(f"SPICE仿真失败: {result.stderr}")
            
            return simulation_result
        except subprocess.TimeoutExpired:
            runtime = time.time() - start_time
            logger.error(f"SPICE仿真超时，运行时间: {runtime:.2f}秒")
            return SpiceSimulationResult(
                analysis_type=netlist.analyses[0].analysis_type if netlist.analyses else SpiceAnalysisType.OP,
                success=False,
                data={},
                axes={},
                errors=[f"仿真超时，运行时间: {runtime:.2f}秒"],
                runtime=runtime
            )
        except Exception as e:
            runtime = time.time() - start_time
            logger.error(f"SPICE仿真出错: {e}")
            return SpiceSimulationResult(
                analysis_type=netlist.analyses[0].analysis_type if netlist.analyses else SpiceAnalysisType.OP,
                success=False,
                data={},
                axes={},
                errors=[f"仿真出错: {str(e)}"],
                runtime=runtime
            )
    
    def _build_simulation_command(self, netlist_file: str, output_file: str) -> List[str]:
        """
        构建仿真命令
        
        Args:
            netlist_file: 网表文件路径
            output_file: 输出文件路径
            
        Returns:
            cmd: 仿真命令列表
        """
        cmd = [self.simulator_path]
        
        # 添加仿真器特定的命令行参数
        if self.simulator_type in self.commands:
            cmd.extend(self.commands[self.simulator_type])
        
        # 根据仿真器类型添加输入输出文件
        if self.simulator_type == SpiceSimulatorType.NGSPICE:
            cmd.extend([netlist_file, output_file])
        elif self.simulator_type == SpiceSimulatorType.LTSPICE:
            cmd.append(netlist_file)
        elif self.simulator_type == SpiceSimulatorType.HSPICE:
            cmd.extend([netlist_file, "-o", output_file])
        elif self.simulator_type == SpiceSimulatorType.XYCE:
            cmd.append(netlist_file)
        elif self.simulator_type == SpiceSimulatorType.QSPICE:
            cmd.append(netlist_file)
        
        return cmd
    
    def _parse_simulation_output(self, output_file: str, analysis_type: SpiceAnalysisType) -> SpiceSimulationResult:
        """
        解析SPICE仿真输出
        
        Args:
            output_file: 输出文件路径
            analysis_type: 分析类型
            
        Returns:
            result: SpiceSimulationResult对象
        """
        result = SpiceSimulationResult(
            analysis_type=analysis_type,
            success=True,
            data={},
            axes={}
        )
        
        # 读取输出文件
        try:
            with open(output_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except FileNotFoundError:
            result.success = False
            result.errors.append(f"输出文件不存在: {output_file}")
            return result
        
        # 解析不同类型的分析结果
        if analysis_type == SpiceAnalysisType.AC:
            result = self._parse_ac_output(lines, result)
        elif analysis_type == SpiceAnalysisType.TRANSIENT:
            result = self._parse_transient_output(lines, result)
        elif analysis_type == SpiceAnalysisType.DC:
            result = self._parse_dc_output(lines, result)
        elif analysis_type == SpiceAnalysisType.OP:
            result = self._parse_op_output(lines, result)
        elif analysis_type == SpiceAnalysisType.NOISE:
            result = self._parse_noise_output(lines, result)
        
        return result
    
    def _parse_ac_output(self, lines: List[str], result: SpiceSimulationResult) -> SpiceSimulationResult:
        """
        解析AC分析输出
        
        Args:
            lines: 输出文件行列表
            result: SpiceSimulationResult对象
            
        Returns:
            result: 更新后的SpiceSimulationResult对象
        """
        # 示例AC输出格式：
        #  frequency          v(out)          v(in)
        #  1.000000e+00     9.999500e-01     1.000000e+00
        #  1.258925e+00     9.999375e-01     1.000000e+00
        
        data = {}
        freq_data = []
        
        # 查找数据开始行
        data_start = False
        headers = []
        for line in lines:
            line = line.strip()
            if not line or line.startswith('*') or line.startswith('.'):
                continue
            
            # 查找表头
            if 'frequency' in line.lower():
                headers = line.split()
                data_start = True
                # 初始化数据字典
                for header in headers[1:]:  # 跳过frequency列
                    data[header] = []
                continue
            
            if data_start:
                values = line.split()
                if len(values) < len(headers):
                    continue
                
                # 读取频率
                freq = float(values[0])
                freq_data.append(freq)
                
                # 读取各节点数据
                for i, header in enumerate(headers[1:]):
                    # 对于AC分析，数据格式为实部+虚部或幅度+相位
                    # 这里假设是幅度+相位（如ngspice的输出）
                    if len(values) > i+1:
                        try:
                            # 尝试解析为复数
                            value_str = values[i+1]
                            if '+' in value_str or '-' in value_str and 'e' not in value_str.lower():
                                # 复数格式：1.234e+00+5.678e-01i
                                # 注意：不同仿真器的AC输出格式可能不同，这里需要根据实际情况调整
                                data[header].append(complex(value_str))
                            else:
                                # 假设是幅度，相位在后面的列
                                if len(values) > i+2:
                                    mag = float(values[i+1])
                                    phase = float(values[i+2])
                                    # 转换为复数：mag * e^(j*phase_degrees)
                                    phase_rad = np.deg2rad(phase)
                                    data[header].append(mag * np.exp(1j * phase_rad))
                                else:
                                    data[header].append(float(value_str))
                        except ValueError:
                            continue
        
        # 转换为numpy数组
        result.axes['frequency'] = np.array(freq_data)
        for key, values in data.items():
            result.data[key] = np.array(values)
        
        return result
    
    def _parse_transient_output(self, lines: List[str], result: SpiceSimulationResult) -> SpiceSimulationResult:
        """
        解析瞬态分析输出
        
        Args:
            lines: 输出文件行列表
            result: SpiceSimulationResult对象
            
        Returns:
            result: 更新后的SpiceSimulationResult对象
        """
        # 示例瞬态输出格式：
        #  time          v(out)          v(in)
        #  0.000000e+00     0.000000e+00     0.000000e+00
        #  1.000000e-06     9.999500e-07     1.000000e-06
        
        data = {}
        time_data = []
        
        # 查找数据开始行
        data_start = False
        headers = []
        for line in lines:
            line = line.strip()
            if not line or line.startswith('*') or line.startswith('.'):
                continue
            
            # 查找表头
            if 'time' in line.lower():
                headers = line.split()
                data_start = True
                # 初始化数据字典
                for header in headers[1:]:  # 跳过time列
                    data[header] = []
                continue
            
            if data_start:
                values = line.split()
                if len(values) < len(headers):
                    continue
                
                # 读取时间
                time = float(values[0])
                time_data.append(time)
                
                # 读取各节点数据
                for i, header in enumerate(headers[1:]):
                    if len(values) > i+1:
                        try:
                            data[header].append(float(values[i+1]))
                        except ValueError:
                            continue
        
        # 转换为numpy数组
        result.axes['time'] = np.array(time_data)
        for key, values in data.items():
            result.data[key] = np.array(values)
        
        return result
    
    def _parse_dc_output(self, lines: List[str], result: SpiceSimulationResult) -> SpiceSimulationResult:
        """
        解析DC分析输出
        
        Args:
            lines: 输出文件行列表
            result: SpiceSimulationResult对象
            
        Returns:
            result: 更新后的SpiceSimulationResult对象
        """
        # 示例DC输出格式：
        #  v1          v(out)          v(in)
        #  0.000000e+00     0.000000e+00     0.000000e+00
        #  1.000000e+00     9.999500e-01     1.000000e+00
        
        data = {}
        source_data = []
        
        # 查找数据开始行
        data_start = False
        headers = []
        for line in lines:
            line = line.strip()
            if not line or line.startswith('*') or line.startswith('.'):
                continue
            
            # 查找表头
            if len(line.split()) > 1:
                # 假设第一列是扫描的源
                headers = line.split()
                data_start = True
                # 初始化数据字典
                for header in headers[1:]:  # 跳过头列（扫描源）
                    data[header] = []
                continue
            
            if data_start:
                values = line.split()
                if len(values) < len(headers):
                    continue
                
                # 读取扫描源值
                source_value = float(values[0])
                source_data.append(source_value)
                
                # 读取各节点数据
                for i, header in enumerate(headers[1:]):
                    if len(values) > i+1:
                        try:
                            data[header].append(float(values[i+1]))
                        except ValueError:
                            continue
        
        # 转换为numpy数组
        if headers:
            result.axes[headers[0]] = np.array(source_data)
        for key, values in data.items():
            result.data[key] = np.array(values)
        
        return result
    
    def _parse_op_output(self, lines: List[str], result: SpiceSimulationResult) -> SpiceSimulationResult:
        """
        解析工作点分析输出
        
        Args:
            lines: 输出文件行列表
            result: SpiceSimulationResult对象
            
        Returns:
            result: 更新后的SpiceSimulationResult对象
        """
        # 示例OP输出格式：
        # Node voltages:
        # (n1) = 1.000000e+00
        # (n2) = 2.000000e+00
        # (out) = 3.000000e+00
        
        data = {}
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('*') or line.startswith('.'):
                continue
            
            # 查找节点电压
            if '=' in line and ('(' in line or 'node' in line.lower()):
                # 解析节点电压：(node_name) = value
                match = re.search(r'\((\w+)\)\s*=\s*([+-]?\d*\.\d+[eE][+-]?\d*)', line)
                if match:
                    node_name = match.group(1)
                    value = float(match.group(2))
                    data[f'v({node_name})'] = np.array([value])
        
        result.data = data
        return result
    
    def _parse_noise_output(self, lines: List[str], result: SpiceSimulationResult) -> SpiceSimulationResult:
        """
        解析噪声分析输出
        
        Args:
            lines: 输出文件行列表
            result: SpiceSimulationResult对象
            
        Returns:
            result: 更新后的SpiceSimulationResult对象
        """
        # 示例噪声输出格式：
        #  frequency          inoise_total        onoise_total
        #  1.000000e+00     1.234567e-09     7.890123e-08
        #  1.258925e+00     2.345678e-09     8.901234e-08
        
        data = {}
        freq_data = []
        
        # 查找数据开始行
        data_start = False
        headers = []
        for line in lines:
            line = line.strip()
            if not line or line.startswith('*') or line.startswith('.'):
                continue
            
            # 查找表头
            if 'frequency' in line.lower() and ('inoise' in line.lower() or 'onoise' in line.lower()):
                headers = line.split()
                data_start = True
                # 初始化数据字典
                for header in headers[1:]:  # 跳过frequency列
                    data[header] = []
                continue
            
            if data_start:
                values = line.split()
                if len(values) < len(headers):
                    continue
                
                # 读取频率
                freq = float(values[0])
                freq_data.append(freq)
                
                # 读取各噪声数据
                for i, header in enumerate(headers[1:]):
                    if len(values) > i+1:
                        try:
                            data[header].append(float(values[i+1]))
                        except ValueError:
                            continue
        
        # 转换为numpy数组
        result.axes['frequency'] = np.array(freq_data)
        for key, values in data.items():
            result.data[key] = np.array(values)
        
        return result
    
    def create_subcircuit(self, name: str, nodes: List[str], components: List[SpiceComponent], models: Optional[List[SpiceModel]] = None) -> SpiceSubCircuit:
        """
        创建SPICE子电路
        
        Args:
            name: 子电路名称
            nodes: 子电路节点列表
            components: 子电路内部元器件列表
            models: 子电路内部模型列表
            
        Returns:
            sub_circuit: SpiceSubCircuit对象
        """
        return SpiceSubCircuit(
            name=name,
            nodes=nodes,
            components=components,
            models=models or [],
            parameters={}
        )
    
    def generate_opamp_subcircuit(self, opamp_name: str, gain: float = 1e6, bandwidth: float = 1e6, slew_rate: float = 1e6) -> SpiceSubCircuit:
        """
        生成运放子电路
        
        Args:
            opamp_name: 运放名称
            gain: 开环增益
            bandwidth: 带宽
            slew_rate: 压摆率
            
        Returns:
            sub_circuit: SpiceSubCircuit对象
        """
        # 简单的运放宏模型：基于VCVS的压控电压源
        # 节点：in+ in- vcc gnd out
        nodes = ["in+", "in-", "vcc", "gnd", "out"]
        
        # 创建子电路内部元器件
        # 1. 差分到单端转换（使用VCVS）
        # 2. 开环增益级（使用VCVS，带有频率响应）
        # 3. 输出级（带有饱和特性）
        
        # 这里使用简化模型，实际应用中可能需要更复杂的宏模型
        components = [
            # 差分到单端转换：E1 in_diff gnd in+ in- 1
            SpiceComponent(
                name="E1",
                component_type=SpiceComponentType.VCVS,
                nodes=["in_diff", "gnd", "in+", "in-"],
                parameters={"gain": 1}
            ),
            # 主增益级：E2 out_int gnd in_diff gnd {gain}
            # 注意：实际应用中需要添加频率响应和压摆率限制
            # 这里使用简化模型，假设是理想运放
            SpiceComponent(
                name="E2",
                component_type=SpiceComponentType.VCVS,
                nodes=["out_int", "gnd", "in_diff", "gnd"],
                parameters={"gain": gain}
            ),
            # 输出缓冲：E3 out gnd out_int gnd 1
            SpiceComponent(
                name="E3",
                component_type=SpiceComponentType.VCVS,
                nodes=["out", "gnd", "out_int", "gnd"],
                parameters={"gain": 1}
            )
        ]
        
        sub_circuit = SpiceSubCircuit(
            name=opamp_name,
            nodes=nodes,
            components=components,
            models=[],
            parameters={
                "gain": gain,
                "bandwidth": bandwidth,
                "slew_rate": slew_rate
            }
        )
        
        return sub_circuit

# 示例用法
if __name__ == "__main__":
    print("SPICE接口示例")
    
    # 创建SPICE接口
    spice = SpiceInterface(simulator_type=SpiceSimulatorType.NGSPICE)
    
    # 创建一个简单的RC低通滤波器网表
    netlist = SpiceNetlist(title="RC Low Pass Filter")
    
    # 添加元器件
    # 电压源：V1 in gnd dc 1 ac 1 sin 0 1 1k
    vsource = SpiceComponent(
        name="V1",
        component_type=SpiceComponentType.VSOURCE,
        nodes=["in", "gnd"],
        parameters={
            "type": "ac",
            "dc_value": 1,
            "ac_amplitude": 1
        }
    )
    netlist.add_component(vsource)
    
    # 电阻：R1 in out 1k
    resistor = SpiceComponent(
        name="R1",
        component_type=SpiceComponentType.RESISTOR,
        nodes=["in", "out"],
        parameters={"resistance": 1000}
    )
    netlist.add_component(resistor)
    
    # 电容：C1 out gnd 1u
    capacitor = SpiceComponent(
        name="C1",
        component_type=SpiceComponentType.CAPACITOR,
        nodes=["out", "gnd"],
        parameters={"capacitance": 1e-6}
    )
    netlist.add_component(capacitor)
    
    # 添加AC分析
    ac_analysis = SpiceAnalysis(
        analysis_type=SpiceAnalysisType.AC,
        parameters={
            "type": "dec",
            "np": 10,
            "fstart": 1,
            "fstop": 1e6
        }
    )
    netlist.add_analysis(ac_analysis)
    
    # 添加输出语句
    netlist.add_output("ac v(out) v(in)")
    
    # 生成网表
    spice_netlist = netlist.to_spice_string()
    print("\n生成的SPICE网表:")
    print(spice_netlist)
    
    # 保存网表到文件
    netlist.save_to_file("rc_filter.sp")
    
    print("\nSPICE接口示例结束")
    print("注意：要运行完整的仿真，需要安装相应的SPICE仿真器")
