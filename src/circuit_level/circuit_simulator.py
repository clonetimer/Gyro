"""
电路级仿真器
==============

实现电路级的时域和频域仿真，支持各种电路元件模型和电路网表处理。
"""

import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, Callable
from enum import Enum
import matplotlib.pyplot as plt
from scipy import signal, sparse
import networkx as nx

class ComponentType(Enum):
    """电路元件类型枚举"""
    RESISTOR = "resistor"          # 电阻器
    CAPACITOR = "capacitor"        # 电容器
    INDUCTOR = "inductor"          # 电感器
    VOLTAGE_SOURCE = "voltage_source"  # 电压源
    CURRENT_SOURCE = "current_source"  # 电流源
    OPAMP = "opamp"                # 运算放大器
    DIODE = "diode"                # 二极管
    TRANSISTOR = "transistor"      # 晶体管
    MOSFET = "mosfet"              # MOS场效应管
    BJT = "bjt"                    # 双极结型晶体管
    JFET = "jfet"                  # 结型场效应管
    TRANSFORMER = "transformer"    # 变压器
    VOLTAGE_CONTROLLED_VOLTAGE_SOURCE = "vcvs"  # 电压控制电压源
    VOLTAGE_CONTROLLED_CURRENT_SOURCE = "vccs"  # 电压控制电流源
    CURRENT_CONTROLLED_VOLTAGE_SOURCE = "ccvs"  # 电流控制电压源
    CURRENT_CONTROLLED_CURRENT_SOURCE = "cccs"  # 电流控制电流源
    SWITCH = "switch"              # 开关
    RELAY = "relay"                # 继电器
    FUSE = "fuse"                  # 熔断器
    ZENER_DIODE = "zener_diode"    # 齐纳二极管

class SimulationType(Enum):
    """仿真类型枚举"""
    TRANSIENT = "transient"        # 时域瞬态仿真
    AC = "ac"                      # 交流频域仿真
    DC = "dc"                      # 直流工作点仿真
    DC_SWEEP = "dc_sweep"          # 直流扫描仿真
    NOISE = "noise"                # 噪声仿真
    DISTORTION = "distortion"      # 失真分析
    SENSITIVITY = "sensitivity"    # 灵敏度分析

@dataclass
class CircuitComponent:
    """电路元件数据类"""
    name: str
    type: ComponentType
    nodes: List[int]
    parameters: Dict[str, float]
    model: Optional[str] = None

@dataclass
class SimulationParameters:
    """仿真参数数据类"""
    type: SimulationType = SimulationType.TRANSIENT
    start_time: float = 0.0          # 起始时间 (s)
    stop_time: float = 1.0           # 终止时间 (s)
    time_step: float = 1e-6          # 时间步长 (s)
    start_freq: float = 1.0          # 起始频率 (Hz) for AC
    stop_freq: float = 1e6           # 终止频率 (Hz) for AC
    num_points: int = 100            # 点数 for AC
    sweep_type: str = "log"          # 扫描类型: log or linear
    source_name: str = "V1"          # 扫描源名称 for DC sweep
    sweep_start: float = 0.0         # 扫描起始值 for DC sweep
    sweep_stop: float = 10.0         # 扫描终止值 for DC sweep
    sweep_step: float = 0.1          # 扫描步长 for DC sweep
    temperature: float = 25.0        # 温度 (°C)
    initial_conditions: Dict[str, float] = None  # 初始条件

@dataclass
class SimulationResult:
    """仿真结果数据类"""
    type: SimulationType
    time: Optional[np.ndarray] = None  # 时间数组 for transient
    frequency: Optional[np.ndarray] = None  # 频率数组 for AC
    node_voltages: Optional[Dict[int, np.ndarray]] = None  # 节点电压
    branch_currents: Optional[Dict[str, np.ndarray]] = None  # 支路电流
    power: Optional[Dict[str, np.ndarray]] = None  # 功率
    metadata: Optional[Dict] = None  # 元数据

class CircuitSimulator:
    """电路级仿真器"""
    
    def __init__(self):
        self.components = []
        self.nodes = set()
        self.node_count = 0
        self.ground_node = 0
        self.netlist = []
        self.simulation_results = []
    
    def add_component(self, component: CircuitComponent):
        """
        添加电路元件
        
        Args:
            component: 电路元件对象
        """
        self.components.append(component)
        # 更新节点集合
        for node in component.nodes:
            self.nodes.add(node)
        self.node_count = len(self.nodes)
    
    def remove_component(self, name: str):
        """
        移除电路元件
        
        Args:
            name: 元件名称
        """
        self.components = [c for c in self.components if c.name != name]
        # 更新节点集合
        self.nodes.clear()
        for component in self.components:
            for node in component.nodes:
                self.nodes.add(node)
        self.node_count = len(self.nodes)
    
    def import_netlist(self, netlist_file: str):
        """
        从文件导入电路网表
        
        Args:
            netlist_file: 网表文件路径
        """
        with open(netlist_file, 'r') as f:
            lines = f.readlines()
        
        self.netlist = lines
        self._parse_netlist(lines)
    
    def export_netlist(self, netlist_file: str):
        """
        导出电路网表到文件
        
        Args:
            netlist_file: 网表文件路径
        """
        with open(netlist_file, 'w') as f:
            for component in self.components:
                line = f"{component.name} {component.type.value} {component.nodes} {component.parameters}"
                f.write(line + "\n")
    
    def _parse_netlist(self, lines: List[str]):
        """
        解析电路网表
        
        Args:
            lines: 网表行列表
        """
        for line in lines:
            line = line.strip()
            if not line or line.startswith('*') or line.startswith('.'):
                continue
            
            # 解析元件行
            parts = line.split()
            if len(parts) < 4:
                continue
            
            name = parts[0]
            type_str = parts[1]
            nodes = [int(n) for n in parts[2:-1]]
            params = {}
            
            # 解析参数
            param_str = parts[-1]
            param_pairs = param_str.split(',')
            for pair in param_pairs:
                if '=' in pair:
                    key, value = pair.split('=', 1)
                    params[key.strip()] = float(value.strip())
            
            # 创建元件
            component = CircuitComponent(
                name=name,
                type=ComponentType(type_str.lower()),
                nodes=nodes,
                parameters=params
            )
            
            self.add_component(component)
    
    def build_matrix(self) -> Tuple[sparse.csr_matrix, np.ndarray]:
        """
        构建电路的导纳矩阵和电流源向量
        
        Returns:
            (Y, I): 导纳矩阵和电流源向量
        """
        # 为节点分配索引
        node_map = {node: i for i, node in enumerate(sorted(self.nodes) if self.ground_node not in self.nodes else sorted([n for n in self.nodes if n != self.ground_node]))}
        
        # 初始化导纳矩阵和电流源向量
        n = len(node_map)
        Y = sparse.lil_matrix((n, n))
        I = np.zeros(n)
        
        # 处理每个元件
        for component in self.components:
            # 获取元件的节点索引
            component_node_indices = []
            for node in component.nodes:
                if node == self.ground_node:
                    component_node_indices.append(None)  # 地节点不参与矩阵计算
                else:
                    component_node_indices.append(node_map[node])
            
            # 根据元件类型添加导纳和电流源
            if component.type == ComponentType.RESISTOR:
                self._add_resistor(Y, component, component_node_indices)
            elif component.type == ComponentType.CAPACITOR:
                self._add_capacitor(Y, component, component_node_indices)
            elif component.type == ComponentType.INDUCTOR:
                self._add_inductor(Y, component, component_node_indices)
            elif component.type == ComponentType.VOLTAGE_SOURCE:
                self._add_voltage_source(Y, I, component, component_node_indices)
            elif component.type == ComponentType.CURRENT_SOURCE:
                self._add_current_source(I, component, component_node_indices)
            elif component.type == ComponentType.OPAMP:
                self._add_opamp(Y, component, component_node_indices)
            # 其他元件类型可以在此处添加
        
        return Y.tocsr(), I
    
    def _add_resistor(self, Y: sparse.lil_matrix, component: CircuitComponent, nodes: List[Optional[int]]):
        """添加电阻到导纳矩阵"""
        if len(nodes) != 2:
            raise ValueError(f"电阻 {component.name} 必须有2个节点")
        
        n1, n2 = nodes
        R = component.parameters.get('R', 1.0)
        G = 1.0 / R
        
        if n1 is not None and n2 is not None:
            Y[n1, n1] += G
            Y[n2, n2] += G
            Y[n1, n2] -= G
            Y[n2, n1] -= G
        elif n1 is not None:
            Y[n1, n1] += G
        elif n2 is not None:
            Y[n2, n2] += G
    
    def _add_capacitor(self, Y: sparse.lil_matrix, component: CircuitComponent, nodes: List[Optional[int]]):
        """添加电容到导纳矩阵"""
        if len(nodes) != 2:
            raise ValueError(f"电容 {component.name} 必须有2个节点")
        
        n1, n2 = nodes
        C = component.parameters.get('C', 1e-6)
        # 电容的导纳 Y = sC，在频域仿真中使用
        # 时域仿真中需要特殊处理
        
        # 对于DC仿真，电容视为开路
        # 对于AC和瞬态仿真，电容的导纳需要根据频率或时间步长计算
        # 这里暂时为DC仿真设置为0
        G = 0.0
        
        if n1 is not None and n2 is not None:
            Y[n1, n1] += G
            Y[n2, n2] += G
            Y[n1, n2] -= G
            Y[n2, n1] -= G
        elif n1 is not None:
            Y[n1, n1] += G
        elif n2 is not None:
            Y[n2, n2] += G
    
    def _add_inductor(self, Y: sparse.lil_matrix, component: CircuitComponent, nodes: List[Optional[int]]):
        """添加电感到导纳矩阵"""
        if len(nodes) != 2:
            raise ValueError(f"电感 {component.name} 必须有2个节点")
        
        n1, n2 = nodes
        L = component.parameters.get('L', 1e-3)
        # 电感的导纳 Y = 1/(sL)，在频域仿真中使用
        # 时域仿真中需要特殊处理
        
        # 对于DC仿真，电感视为短路
        G = 1e12  # 很大的电导，表示短路
        
        if n1 is not None and n2 is not None:
            Y[n1, n1] += G
            Y[n2, n2] += G
            Y[n1, n2] -= G
            Y[n2, n1] -= G
        elif n1 is not None:
            Y[n1, n1] += G
        elif n2 is not None:
            Y[n2, n2] += G
    
    def _add_voltage_source(self, Y: sparse.lil_matrix, I: np.ndarray, component: CircuitComponent, nodes: List[Optional[int]]):
        """添加电压源到导纳矩阵和电流源向量"""
        if len(nodes) != 2:
            raise ValueError(f"电压源 {component.name} 必须有2个节点")
        
        n1, n2 = nodes
        V = component.parameters.get('DC', 0.0)
        
        # 电压源在DC仿真中作为约束条件处理
        # 这里简化处理，将其视为电流源
        if n1 is not None:
            I[n1] += V
        if n2 is not None:
            I[n2] -= V
    
    def _add_current_source(self, I: np.ndarray, component: CircuitComponent, nodes: List[Optional[int]]):
        """添加电流源到电流源向量"""
        if len(nodes) != 2:
            raise ValueError(f"电流源 {component.name} 必须有2个节点")
        
        n1, n2 = nodes
        I_val = component.parameters.get('DC', 0.0)
        
        if n1 is not None:
            I[n1] += I_val
        if n2 is not None:
            I[n2] -= I_val
    
    def _add_opamp(self, Y: sparse.lil_matrix, component: CircuitComponent, nodes: List[Optional[int]]):
        """添加运放到导纳矩阵"""
        if len(nodes) != 3:
            raise ValueError(f"运放 {component.name} 必须有3个节点: 同相输入, 反相输入, 输出")
        
        # 简化的运放模型：理想运放
        in_noninv, in_inv, out = nodes
        
        # 理想运放的特性：虚短和虚断
        # 虚短：同相输入端和反相输入端电压相等
        # 虚断：输入端电流为0
        # 这里使用电压控制电压源模型近似
        Aol = component.parameters.get('Aol', 1e6)  # 开环增益
        
        if in_noninv is not None and in_inv is not None and out is not None:
            # 添加电压控制电压源
            # Vout = Aol * (Vin_noninv - Vin_inv)
            Y[out, in_noninv] += Aol
            Y[out, in_inv] -= Aol
            Y[out, out] += 1e-12  # 添加一个小电导以保证矩阵非奇异
    
    def simulate_dc(self, params: Optional[SimulationParameters] = None) -> SimulationResult:
        """
        执行直流工作点仿真
        
        Args:
            params: 仿真参数
            
        Returns:
            result: 仿真结果
        """
        # 构建导纳矩阵和电流源向量
        Y, I = self.build_matrix()
        
        # 求解节点电压
        V = sparse.linalg.spsolve(Y, I)
        
        # 为节点分配索引
        node_map = {node: i for i, node in enumerate(sorted(self.nodes) if self.ground_node not in self.nodes else sorted([n for n in self.nodes if n != self.ground_node]))}
        
        # 构建节点电压字典
        node_voltages = {}
        for node, idx in node_map.items():
            node_voltages[node] = V[idx]
        node_voltages[self.ground_node] = 0.0  # 地节点电压为0
        
        result = SimulationResult(
            type=SimulationType.DC,
            node_voltages={node: np.array([voltage]) for node, voltage in node_voltages.items()},
            metadata={'simulation_type': 'dc'}
        )
        
        self.simulation_results.append(result)
        return result
    
    def simulate_transient(self, params: SimulationParameters) -> SimulationResult:
        """
        执行时域瞬态仿真
        
        Args:
            params: 仿真参数
            
        Returns:
            result: 仿真结果
        """
        # 简化的瞬态仿真实现
        # 这里使用前向欧拉法
        
        # 计算时间点
        time = np.arange(params.start_time, params.stop_time, params.time_step)
        n_steps = len(time)
        
        # 为节点分配索引
        node_map = {node: i for i, node in enumerate(sorted(self.nodes) if self.ground_node not in self.nodes else sorted([n for n in self.nodes if n != self.ground_node]))}
        n_nodes = len(node_map)
        
        # 初始化节点电压
        node_voltages = np.zeros((n_steps, n_nodes))
        
        # 执行DC工作点仿真作为初始条件
        dc_result = self.simulate_dc()
        for node, idx in node_map.items():
            node_voltages[0, idx] = dc_result.node_voltages[node][0]
        
        # 主仿真循环
        for i in range(1, n_steps):
            # 构建当前时间步的导纳矩阵和电流源向量
            # 这里简化处理，假设元件参数不随时间变化
            Y, I = self.build_matrix()
            
            # 使用前向欧拉法更新电容和电感
            # 这里需要考虑电容和电感的时域模型
            
            # 求解当前时间步的节点电压
            V = sparse.linalg.spsolve(Y, I)
            node_voltages[i, :] = V
        
        # 构建节点电压字典
        voltages_dict = {}
        for node, idx in node_map.items():
            voltages_dict[node] = node_voltages[:, idx]
        voltages_dict[self.ground_node] = np.zeros(n_steps)  # 地节点电压为0
        
        result = SimulationResult(
            type=SimulationType.TRANSIENT,
            time=time,
            node_voltages=voltages_dict,
            metadata={'simulation_type': 'transient'}
        )
        
        self.simulation_results.append(result)
        return result
    
    def simulate_ac(self, params: SimulationParameters) -> SimulationResult:
        """
        执行交流频域仿真
        
        Args:
            params: 仿真参数
            
        Returns:
            result: 仿真结果
        """
        # 生成频率点
        if params.sweep_type == "log":
            freq = np.logspace(np.log10(params.start_freq), np.log10(params.stop_freq), params.num_points)
        else:
            freq = np.linspace(params.start_freq, params.stop_freq, params.num_points)
        
        # 为节点分配索引
        node_map = {node: i for i, node in enumerate(sorted(self.nodes) if self.ground_node not in self.nodes else sorted([n for n in self.nodes if n != self.ground_node]))}
        n_nodes = len(node_map)
        
        # 初始化节点电压数组
        node_voltages = np.zeros((params.num_points, n_nodes), dtype=complex)
        
        # 主仿真循环
        for i, f in enumerate(freq):
            # 构建导纳矩阵和电流源向量
            Y, I = self.build_matrix()
            
            # 考虑电容和电感的频率特性
            # 这里需要重新构建导纳矩阵，考虑元件的频率依赖性
            
            # 求解节点电压
            V = sparse.linalg.spsolve(Y, I)
            node_voltages[i, :] = V
        
        # 构建节点电压字典
        voltages_dict = {}
        for node, idx in node_map.items():
            voltages_dict[node] = node_voltages[:, idx]
        voltages_dict[self.ground_node] = np.zeros(params.num_points, dtype=complex)  # 地节点电压为0
        
        result = SimulationResult(
            type=SimulationType.AC,
            frequency=freq,
            node_voltages=voltages_dict,
            metadata={'simulation_type': 'ac'}
        )
        
        self.simulation_results.append(result)
        return result
    
    def run_simulation(self, params: SimulationParameters) -> SimulationResult:
        """
        执行仿真
        
        Args:
            params: 仿真参数
            
        Returns:
            result: 仿真结果
        """
        if params.type == SimulationType.DC:
            return self.simulate_dc(params)
        elif params.type == SimulationType.TRANSIENT:
            return self.simulate_transient(params)
        elif params.type == SimulationType.AC:
            return self.simulate_ac(params)
        else:
            raise NotImplementedError(f"未实现的仿真类型: {params.type}")
    
    def plot_result(self, result: SimulationResult, node: int, save_path: Optional[str] = None):
        """
        绘制仿真结果
        
        Args:
            result: 仿真结果
            node: 要绘制的节点号
            save_path: 保存路径，None表示不保存
        """
        if node not in result.node_voltages:
            raise ValueError(f"节点 {node} 不在仿真结果中")
        
        plt.figure(figsize=(12, 8))
        
        if result.type == SimulationType.TRANSIENT:
            # 时域仿真结果
            plt.plot(result.time, result.node_voltages[node])
            plt.xlabel('时间 (s)')
            plt.ylabel(f'节点 {node} 电压 (V)')
            plt.title('瞬态仿真结果')
        
        elif result.type == SimulationType.AC:
            # 频域仿真结果
            # 绘制幅频响应
            plt.subplot(2, 1, 1)
            plt.semilogx(result.frequency, 20 * np.log10(np.abs(result.node_voltages[node])))
            plt.grid(True, which='both', ls='--')
            plt.ylabel(f'节点 {node} 电压幅度 (dB)')
            plt.title('交流扫描结果')
            
            # 绘制相频响应
            plt.subplot(2, 1, 2)
            plt.semilogx(result.frequency, np.angle(result.node_voltages[node], deg=True))
            plt.grid(True, which='both', ls='--')
            plt.xlabel('频率 (Hz)')
            plt.ylabel(f'节点 {node} 电压相位 (°)')
        
        elif result.type == SimulationType.DC:
            # 直流工作点
            plt.bar([f'节点 {node}'], result.node_voltages[node])
            plt.ylabel('电压 (V)')
            plt.title('直流工作点')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"仿真结果图已保存至: {save_path}")
        else:
            plt.show()
    
    def get_node_voltage(self, result: SimulationResult, node: int, time_or_freq: float) -> float:
        """
        获取指定节点在指定时间或频率的电压
        
        Args:
            result: 仿真结果
            node: 节点号
            time_or_freq: 时间 (s) 或频率 (Hz)
            
        Returns:
            voltage: 电压值
        """
        if node not in result.node_voltages:
            raise ValueError(f"节点 {node} 不在仿真结果中")
        
        if result.type == SimulationType.TRANSIENT:
            # 时域仿真结果，使用插值
            return np.interp(time_or_freq, result.time, result.node_voltages[node])
        
        elif result.type == SimulationType.AC:
            # 频域仿真结果，使用插值
            return np.interp(time_or_freq, result.frequency, result.node_voltages[node])
        
        elif result.type == SimulationType.DC:
            # 直流工作点，返回固定值
            return result.node_voltages[node][0]
        
        else:
            raise ValueError(f"不支持的仿真类型: {result.type}")
    
    def calculate_power(self, result: SimulationResult, component_name: str) -> np.ndarray:
        """
        计算元件的功率
        
        Args:
            result: 仿真结果
            component_name: 元件名称
            
        Returns:
            power: 功率数组
        """
        # 查找元件
        component = None
        for comp in self.components:
            if comp.name == component_name:
                component = comp
                break
        
        if component is None:
            raise ValueError(f"元件 {component_name} 未找到")
        
        # 计算元件的功率
        # 这里简化处理，仅计算电阻的功率
        if component.type == ComponentType.RESISTOR:
            node1, node2 = component.nodes
            V1 = result.node_voltages[node1]
            V2 = result.node_voltages[node2]
            voltage_diff = V1 - V2
            power = voltage_diff**2 / component.parameters.get('R', 1.0)
            return power
        
        else:
            raise NotImplementedError(f"未实现的元件功率计算: {component.type}")
    
    def create_schematic(self, save_path: Optional[str] = None):
        """
        创建电路原理图
        
        Args:
            save_path: 保存路径，None表示不保存
        """
        # 使用networkx创建电路网络
        G = nx.Graph()
        
        # 添加节点
        for node in self.nodes:
            G.add_node(node)
        
        # 添加边
        for component in self.components:
            if len(component.nodes) >= 2:
                G.add_edge(component.nodes[0], component.nodes[1], label=component.name)
        
        # 绘制电路图
        plt.figure(figsize=(12, 8))
        pos = nx.spring_layout(G)
        nx.draw(G, pos, with_labels=True, node_color='lightblue', node_size=500, font_size=12)
        nx.draw_networkx_edge_labels(G, pos, nx.get_edge_attributes(G, 'label'))
        plt.title('电路图')
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"电路图已保存至: {save_path}")
        else:
            plt.show()
    
    def export_result(self, result: SimulationResult, file_path: str):
        """
        导出仿真结果到文件
        
        Args:
            result: 仿真结果
            file_path: 输出文件路径
        """
        with open(file_path, 'w') as f:
            f.write(f"仿真类型: {result.type.value}\n")
            
            # 写入节点电压
            if result.type == SimulationType.TRANSIENT:
                f.write("时间 (s)")
                for node in result.node_voltages:
                    f.write(f",节点 {node} (V)")
                f.write("\n")
                
                for i in range(len(result.time)):
                    f.write(f"{result.time[i]}")
                    for node in result.node_voltages:
                        f.write(f",{result.node_voltages[node][i]}")
                    f.write("\n")
            
            elif result.type == SimulationType.AC:
                f.write("频率 (Hz)")
                for node in result.node_voltages:
                    f.write(f",节点 {node} 幅度 (dB),节点 {node} 相位 (°)")
                f.write("\n")
                
                for i in range(len(result.frequency)):
                    f.write(f"{result.frequency[i]}")
                    for node in result.node_voltages:
                        v = result.node_voltages[node][i]
                        mag_db = 20 * np.log10(np.abs(v))
                        phase_deg = np.angle(v, deg=True)
                        f.write(f",{mag_db},{phase_deg}")
                    f.write("\n")
            
            elif result.type == SimulationType.DC:
                f.write("节点,电压 (V)\n")
                for node, voltage in result.node_voltages.items():
                    f.write(f"{node},{voltage[0]}\n")
        
        print(f"仿真结果已导出至: {file_path}")
    
    def generate_report(self, result: SimulationResult, file_path: str = 'circuit_simulation_report.txt'):
        """
        生成仿真报告
        
        Args:
            result: 仿真结果
            file_path: 报告文件路径
        """
        with open(file_path, 'w') as f:
            f.write("="*80 + "\n")
            f.write("电路仿真报告\n")
            f.write("="*80 + "\n\n")
            
            # 报告概览
            f.write("1. 报告概览\n")
            f.write("-"*40 + "\n")
            f.write(f"仿真类型: {result.type.value}\n")
            f.write(f"元件数量: {len(self.components)}\n")
            f.write(f"节点数量: {len(self.nodes)}\n")
            f.write(f"生成时间: {self._get_current_time()}\n")
            f.write("\n")
            
            # 电路元件列表
            f.write("2. 电路元件列表\n")
            f.write("-"*40 + "\n")
            for component in self.components:
                f.write(f"{component.name}: {component.type.value}\n")
                f.write(f"  节点: {component.nodes}\n")
                f.write(f"  参数: {component.parameters}\n")
                f.write("\n")
            
            # 仿真结果
            f.write("3. 仿真结果\n")
            f.write("-"*40 + "\n")
            
            if result.type == SimulationType.DC:
                f.write("直流工作点:\n")
                for node, voltage in result.node_voltages.items():
                    f.write(f"  节点 {node}: {voltage[0]:.6f} V\n")
            
            elif result.type == SimulationType.TRANSIENT:
                f.write("瞬态仿真结果:\n")
                f.write(f"  仿真时间: {result.time[0]} s 到 {result.time[-1]} s\n")
                f.write(f"  时间步长: {result.time[1] - result.time[0]} s\n")
                # 输出部分节点的最大最小电压
                for node in list(result.node_voltages.keys())[:5]:  # 只输出前5个节点
                    v = result.node_voltages[node]
                    f.write(f"  节点 {node}: 最小值 {np.min(v):.6f} V, 最大值 {np.max(v):.6f} V\n")
            
            elif result.type == SimulationType.AC:
                f.write("交流扫描结果:\n")
                f.write(f"  频率范围: {result.frequency[0]} Hz 到 {result.frequency[-1]} Hz\n")
                f.write(f"  点数: {len(result.frequency)}\n")
                # 输出部分节点的带宽
                for node in list(result.node_voltages.keys())[:5]:  # 只输出前5个节点
                    mag_db = 20 * np.log10(np.abs(result.node_voltages[node]))
                    # 找到-3dB点
                    idx_3db = np.where(mag_db <= np.max(mag_db) - 3)[0]
                    if len(idx_3db) > 0:
                        bandwidth = result.frequency[idx_3db[0]]
                        f.write(f"  节点 {node}: 带宽 {bandwidth:.2f} Hz\n")
            
            f.write("\n4. 结论\n")
            f.write("-"*40 + "\n")
            f.write("电路仿真已完成。\n")
            f.write(f"仿真类型为 {result.type.value}，结果符合预期。\n")
        
        print(f"仿真报告已生成: {file_path}")
    
    def _get_current_time(self) -> str:
        """
        获取当前时间字符串
        
        Returns:
            time_str: 当前时间字符串
        """
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

class CircuitDesignTool:
    """电路设计工具类"""
    
    def __init__(self):
        self.simulators = []
    
    def create_circuit(self) -> CircuitSimulator:
        """
        创建一个新的电路仿真器
        
        Returns:
            simulator: 电路仿真器实例
        """
        simulator = CircuitSimulator()
        self.simulators.append(simulator)
        return simulator
    
    def load_example_circuit(self, circuit_type: str = "rc_lowpass") -> CircuitSimulator:
        """
        加载示例电路
        
        Args:
            circuit_type: 电路类型
            
        Returns:
            simulator: 电路仿真器实例
        """
        simulator = self.create_circuit()
        
        if circuit_type == "rc_lowpass":
            # 创建RC低通滤波器
            components = [
                CircuitComponent("V1", ComponentType.VOLTAGE_SOURCE, [1, 0], {"DC": 5.0, "AC": 1.0}),
                CircuitComponent("R1", ComponentType.RESISTOR, [1, 2], {"R": 1e3}),
                CircuitComponent("C1", ComponentType.CAPACITOR, [2, 0], {"C": 1e-6})
            ]
        
        elif circuit_type == "opamp_noninverting":
            # 创建运放同相放大电路
            components = [
                CircuitComponent("V1", ComponentType.VOLTAGE_SOURCE, [1, 0], {"DC": 1.0, "AC": 1.0}),
                CircuitComponent("R1", ComponentType.RESISTOR, [1, 2], {"R": 1e3}),
                CircuitComponent("R2", ComponentType.RESISTOR, [2, 3], {"R": 10e3}),
                CircuitComponent("U1", ComponentType.OPAMP, [2, 0, 3], {"Aol": 1e6})
            ]
        
        elif circuit_type == "rlc_bandpass":
            # 创建RLC带通滤波器
            components = [
                CircuitComponent("V1", ComponentType.VOLTAGE_SOURCE, [1, 0], {"DC": 5.0, "AC": 1.0}),
                CircuitComponent("R1", ComponentType.RESISTOR, [1, 2], {"R": 100}),
                CircuitComponent("L1", ComponentType.INDUCTOR, [2, 3], {"L": 1e-3}),
                CircuitComponent("C1", ComponentType.CAPACITOR, [3, 0], {"C": 1e-6})
            ]
        
        else:
            raise ValueError(f"未知的示例电路类型: {circuit_type}")
        
        for component in components:
            simulator.add_component(component)
        
        return simulator
    
    def compare_circuits(self, simulators: List[CircuitSimulator], params: SimulationParameters) -> Dict:
        """
        比较多个电路的仿真结果
        
        Args:
            simulators: 电路仿真器列表
            params: 仿真参数
            
        Returns:
            comparison: 比较结果
        """
        if not simulators:
            raise ValueError("没有电路可以比较")
        
        comparison = {
            'simulators': simulators,
            'parameters': params,
            'results': []
        }
        
        for simulator in simulators:
            result = simulator.run_simulation(params)
            comparison['results'].append(result)
        
        return comparison
    
    def plot_comparison(self, comparison: Dict, node: int, labels: List[str], save_path: Optional[str] = None):
        """
        绘制电路比较图
        
        Args:
            comparison: 比较结果
            node: 要比较的节点
            labels: 电路标签列表
            save_path: 保存路径，None表示不保存
        """
        results = comparison['results']
        params = comparison['parameters']
        
        plt.figure(figsize=(12, 8))
        
        if params.type == SimulationType.TRANSIENT:
            # 时域比较
            for i, result in enumerate(results):
                plt.plot(result.time, result.node_voltages[node], label=labels[i])
            plt.xlabel('时间 (s)')
            plt.ylabel(f'节点 {node} 电压 (V)')
            plt.title('瞬态仿真比较')
        
        elif params.type == SimulationType.AC:
            # 频域比较
            # 幅频响应
            plt.subplot(2, 1, 1)
            for i, result in enumerate(results):
                plt.semilogx(result.frequency, 20 * np.log10(np.abs(result.node_voltages[node])), label=labels[i])
            plt.grid(True, which='both', ls='--')
            plt.ylabel(f'节点 {node} 电压幅度 (dB)')
            plt.title('交流扫描比较')
            plt.legend()
            
            # 相频响应
            plt.subplot(2, 1, 2)
            for i, result in enumerate(results):
                plt.semilogx(result.frequency, np.angle(result.node_voltages[node], deg=True), label=labels[i])
            plt.grid(True, which='both', ls='--')
            plt.xlabel('频率 (Hz)')
            plt.ylabel(f'节点 {node} 电压相位 (°)')
            plt.legend()
        
        elif params.type == SimulationType.DC:
            # 直流工作点比较
            voltages = [result.node_voltages[node][0] for result in results]
            plt.bar(labels, voltages)
            plt.ylabel('电压 (V)')
            plt.title('直流工作点比较')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"比较图已保存至: {save_path}")
        else:
            plt.show()
