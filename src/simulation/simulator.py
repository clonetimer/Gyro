"""
主仿真器
======

协调不同模块进行系统仿真，支持多种数值积分方法。
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Callable
import warnings
import time
from dataclasses import dataclass, field
from enum import Enum
import pickle
import json

class IntegrationMethod(Enum):
    """数值积分方法"""
    EULER = "euler"
    RK4 = "rk4"
    TRAPEZOIDAL = "trapezoidal"
    ADAPTIVE_RK45 = "adaptive_rk45"
    BACKWARD_EULER = "backward_euler"

@dataclass
class SimulationConfig:
    """仿真配置"""
    duration: float = 1.0  # 仿真时长 (s)
    sample_rate: float = 1e6  # 采样率 (Hz)
    method: IntegrationMethod = IntegrationMethod.RK4  # 数值积分方法
    rtol: float = 1e-6  # 相对容差
    atol: float = 1e-9  # 绝对容差
    max_step: float = 1e-3  # 最大步长
    min_step: float = 1e-9  # 最小步长
    verbose: bool = True
    save_all_states: bool = False
    log_level: str = "INFO"  # DEBUG, INFO, WARNING, ERROR
    
    def __post_init__(self):
        """验证配置"""
        if self.duration <= 0:
            raise ValueError("仿真时长必须大于0")
        if self.sample_rate <= 0:
            raise ValueError("采样率必须大于0")
        if self.rtol <= 0:
            raise ValueError("相对容差必须大于0")
        if self.atol <= 0:
            raise ValueError("绝对容差必须大于0")

class StateSpaceModel:
    """状态空间模型基类"""
    
    def __init__(self, n_states: int, n_inputs: int, n_outputs: int):
        self.n_states = n_states
        self.n_inputs = n_inputs
        self.n_outputs = n_outputs
        self.state_names = [f"state_{i}" for i in range(n_states)]
        self.input_names = [f"input_{i}" for i in range(n_inputs)]
        self.output_names = [f"output_{i}" for i in range(n_outputs)]
        
    def state_derivatives(self, t: float, x: np.ndarray, u: np.ndarray) -> np.ndarray:
        """
        计算状态导数
        
        Args:
            t: 当前时间
            x: 状态向量
            u: 输入向量
            
        Returns:
            dx/dt: 状态导数
        """
        raise NotImplementedError("子类必须实现此方法")
        
    def outputs(self, t: float, x: np.ndarray, u: np.ndarray) -> np.ndarray:
        """
        计算输出
        
        Args:
            t: 当前时间
            x: 状态向量
            u: 输入向量
            
        Returns:
            y: 输出向量
        """
        raise NotImplementedError("子类必须实现此方法")
        
    def initial_conditions(self) -> np.ndarray:
        """初始条件"""
        return np.zeros(self.n_states)

class Simulator:
    """主仿真器"""
    
    def __init__(self, config: Optional[SimulationConfig] = None):
        self.config = config or SimulationConfig()
        self.system = None
        self.results = {}
        self.stats = {}
        self.logger = self._setup_logger()
        
    def _setup_logger(self):
        """设置日志记录器"""
        class Logger:
            def __init__(self, level):
                self.level = level
                self.levels = {"DEBUG": 0, "INFO": 1, "WARNING": 2, "ERROR": 3}
                
            def log(self, msg, level="INFO"):
                if self.levels[level] >= self.levels[self.level]:
                    prefix = f"[{level}]" if level != "INFO" else ""
                    print(f"{prefix} {msg}")
                    
        return Logger(self.config.log_level)
        
    def set_system(self, system: StateSpaceModel):
        """设置系统模型"""
        self.system = system
        
    def add_input(self, name: str, signal_generator: Callable):
        """添加输入信号"""
        if not hasattr(self, 'inputs'):
            self.inputs = {}
        self.inputs[name] = signal_generator
        
    def simulate(self, 
                 initial_conditions: Optional[Dict[str, float]] = None,
                 inputs: Optional[Dict[str, np.ndarray]] = None) -> Dict:
        """
        执行仿真
        
        Args:
            initial_conditions: 初始条件
            inputs: 外部输入
            
        Returns:
            仿真结果
        """
        if self.system is None:
            raise ValueError("未设置系统模型")
            
        self.logger.log("开始仿真...", "INFO")
        start_time = time.time()
        
        # 准备仿真
        self._prepare_simulation(initial_conditions, inputs)
        
        # 根据方法选择积分器
        if self.config.method == IntegrationMethod.EULER:
            results = self._simulate_euler()
        elif self.config.method == IntegrationMethod.RK4:
            results = self._simulate_rk4()
        elif self.config.method == IntegrationMethod.TRAPEZOIDAL:
            results = self._simulate_trapezoidal()
        elif self.config.method == IntegrationMethod.ADAPTIVE_RK45:
            results = self._simulate_adaptive_rk45()
        else:
            raise ValueError(f"不支持的积分方法: {self.config.method}")
            
        # 计算统计信息
        self._compute_statistics(results)
        
        elapsed = time.time() - start_time
        self.logger.log(f"仿真完成，耗时: {elapsed:.2f}秒", "INFO")
        
        return results
    
    def _prepare_simulation(self, 
                          initial_conditions: Optional[Dict[str, float]],
                          inputs: Optional[Dict[str, np.ndarray]]):
        """准备仿真"""
        # 设置初始条件
        self.x0 = self.system.initial_conditions()
        if initial_conditions:
            for i, name in enumerate(self.system.state_names):
                if name in initial_conditions:
                    self.x0[i] = initial_conditions[name]
                    
        # 设置输入
        self.external_inputs = inputs or {}
        
        # 计算时间向量
        dt = 1.0 / self.config.sample_rate
        n_steps = int(self.config.duration / dt) + 1
        self.time_vector = np.linspace(0, self.config.duration, n_steps)
        
        # 初始化结果存储
        self.results = {
            'time': self.time_vector,
            'states': np.zeros((n_steps, self.system.n_states)),
            'outputs': np.zeros((n_steps, self.system.n_outputs)),
            'inputs': np.zeros((n_steps, self.system.n_inputs))
        }
        
        # 存储初始值
        self.results['states'][0] = self.x0
        self.results['outputs'][0] = self.system.outputs(0, self.x0, 
                                                        np.zeros(self.system.n_inputs))
        
    def _simulate_euler(self) -> Dict:
        """欧拉法积分"""
        dt = self.time_vector[1] - self.time_vector[0]
        x = self.x0.copy()
        
        for i in range(1, len(self.time_vector)):
            t = self.time_vector[i]
            
            # 获取输入
            u = self._get_input(t)
            
            # 计算导数
            dx = self.system.state_derivatives(t, x, u)
            
            # 欧拉积分
            x = x + dx * dt
            
            # 计算输出
            y = self.system.outputs(t, x, u)
            
            # 存储结果
            self.results['states'][i] = x
            self.results['outputs'][i] = y
            self.results['inputs'][i] = u
            
        return self.results
    
    def _simulate_rk4(self) -> Dict:
        """4阶龙格-库塔法积分"""
        dt = self.time_vector[1] - self.time_vector[0]
        x = self.x0.copy()
        
        for i in range(1, len(self.time_vector)):
            t = self.time_vector[i-1]
            
            # 获取输入（在时间中点）
            u = self._get_input(t + dt/2)
            
            # RK4系数
            k1 = self.system.state_derivatives(t, x, u)
            k2 = self.system.state_derivatives(t + dt/2, x + k1*dt/2, u)
            k3 = self.system.state_derivatives(t + dt/2, x + k2*dt/2, u)
            k4 = self.system.state_derivatives(t + dt, x + k3*dt, u)
            
            # RK4积分
            x = x + (k1 + 2*k2 + 2*k3 + k4) * dt / 6
            
            # 计算输出
            y = self.system.outputs(t + dt, x, u)
            
            # 存储结果
            self.results['states'][i] = x
            self.results['outputs'][i] = y
            self.results['inputs'][i] = u
            
        return self.results
    
    def _simulate_trapezoidal(self) -> Dict:
        """梯形法积分（隐式）"""
        dt = self.time_vector[1] - self.time_vector[0]
        x = self.x0.copy()
        
        for i in range(1, len(self.time_vector)):
            t = self.time_vector[i]
            t_prev = self.time_vector[i-1]
            
            # 获取输入
            u = self._get_input(t)
            u_prev = self._get_input(t_prev)
            
            # 预测-校正
            # 预测（欧拉）
            dx_pred = self.system.state_derivatives(t_prev, x, u_prev)
            x_pred = x + dx_pred * dt
            
            # 校正（梯形）
            dx_corr = self.system.state_derivatives(t, x_pred, u)
            x = x + (dx_pred + dx_corr) * dt / 2
            
            # 计算输出
            y = self.system.outputs(t, x, u)
            
            # 存储结果
            self.results['states'][i] = x
            self.results['outputs'][i] = y
            self.results['inputs'][i] = u
            
        return self.results
    
    def _simulate_adaptive_rk45(self) -> Dict:
        """自适应RK45积分"""
        # 实现自适应步长控制
        x = self.x0.copy()
        t = 0.0
        dt = self.config.max_step
        
        # 结果存储（自适应大小）
        time_points = [t]
        state_points = [x.copy()]
        
        while t < self.config.duration:
            # 计算两个步长的RK4和RK5
            k1 = self.system.state_derivatives(t, x, self._get_input(t))
            k2 = self.system.state_derivatives(t + dt/4, x + k1*dt/4, self._get_input(t + dt/4))
            k3 = self.system.state_derivatives(t + 3*dt/8, 
                                              x + 3*k1*dt/32 + 9*k2*dt/32,
                                              self._get_input(t + 3*dt/8))
            k4 = self.system.state_derivatives(t + 12*dt/13,
                                              x + 1932*k1*dt/2197 - 7200*k2*dt/2197 + 
                                              7296*k3*dt/2197,
                                              self._get_input(t + 12*dt/13))
            k5 = self.system.state_derivatives(t + dt,
                                              x + 439*k1*dt/216 - 8*k2*dt + 
                                              3680*k3*dt/513 - 845*k4*dt/4104,
                                              self._get_input(t + dt))
            k6 = self.system.state_derivatives(t + dt/2,
                                              x - 8*k1*dt/27 + 2*k2*dt -
                                              3544*k3*dt/2565 + 1859*k4*dt/4104 -
                                              11*k5*dt/40,
                                              self._get_input(t + dt/2))
            
            # 4阶和5阶估计
            x4 = x + dt * (25*k1/216 + 1408*k3/2565 + 2197*k4/4104 - k5/5)
            x5 = x + dt * (16*k1/135 + 6656*k3/12825 + 28561*k4/56430 - 
                          9*k5/50 + 2*k6/55)
            
            # 误差估计
            error = np.max(np.abs(x5 - x4))
            
            # 步长调整
            if error < self.config.atol:
                # 接受步长
                t = t + dt
                x = x5
                
                # 存储结果
                time_points.append(t)
                state_points.append(x.copy())
                
                # 增加步长
                if error > 0:
                    dt = min(self.config.max_step, 
                           0.9 * dt * (self.config.rtol / error)**0.2)
            else:
                # 减小步长
                dt = max(self.config.min_step, 
                       0.9 * dt * (self.config.rtol / error)**0.25)
                
        # 插值到均匀时间网格
        from scipy import interpolate
        time_points = np.array(time_points)
        state_points = np.array(state_points)
        
        # 创建插值函数
        interp_func = interpolate.interp1d(time_points, state_points, 
                                          axis=0, kind='cubic',
                                          fill_value="extrapolate")
        
        # 计算均匀时间网格上的值
        uniform_time = self.time_vector
        uniform_states = interp_func(uniform_time)
        
        # 计算输出
        uniform_outputs = np.zeros((len(uniform_time), self.system.n_outputs))
        uniform_inputs = np.zeros((len(uniform_time), self.system.n_inputs))
        
        for i, t in enumerate(uniform_time):
            u = self._get_input(t)
            uniform_outputs[i] = self.system.outputs(t, uniform_states[i], u)
            uniform_inputs[i] = u
            
        self.results = {
            'time': uniform_time,
            'states': uniform_states,
            'outputs': uniform_outputs,
            'inputs': uniform_inputs,
            'adaptive_time': time_points,
            'adaptive_states': state_points
        }
        
        return self.results
    
    def _get_input(self, t: float) -> np.ndarray:
        """获取输入向量"""
        u = np.zeros(self.system.n_inputs)
        
        # 从外部输入获取
        for i, name in enumerate(self.system.input_names):
            if name in self.external_inputs:
                # 时间序列输入
                if isinstance(self.external_inputs[name], np.ndarray):
                    # 找到最近的时间点
                    idx = np.searchsorted(self.time_vector, t)
                    idx = min(idx, len(self.time_vector)-1)
                    u[i] = self.external_inputs[name][idx]
                else:
                    # 函数输入
                    u[i] = self.external_inputs[name](t)
                    
        return u
    
    def _compute_statistics(self, results: Dict):
        """计算统计信息"""
        self.stats = {
            'duration': self.config.duration,
            'sample_rate': self.config.sample_rate,
            'num_samples': len(results['time']),
            'states': {},
            'outputs': {},
            'inputs': {}
        }
        
        # 状态统计
        for i, name in enumerate(self.system.state_names):
            data = results['states'][:, i]
            self.stats['states'][name] = self._compute_data_stats(data)
            
        # 输出统计
        for i, name in enumerate(self.system.output_names):
            data = results['outputs'][:, i]
            self.stats['outputs'][name] = self._compute_data_stats(data)
            
        # 输入统计
        for i, name in enumerate(self.system.input_names):
            data = results['inputs'][:, i]
            self.stats['inputs'][name] = self._compute_data_stats(data)
            
    def _compute_data_stats(self, data: np.ndarray) -> Dict:
        """计算数据统计"""
        return {
            'mean': np.mean(data),
            'std': np.std(data),
            'rms': np.sqrt(np.mean(data**2)),
            'min': np.min(data),
            'max': np.max(data),
            'peak_to_peak': np.ptp(data),
            'dynamic_range': 20*np.log10(np.max(np.abs(data))/np.min(np.abs(data)+1e-12)),
            'crest_factor': np.max(np.abs(data)) / np.sqrt(np.mean(data**2))
        }
    
    def get_state_trajectory(self, state_name: str) -> np.ndarray:
        """获取状态轨迹"""
        if state_name in self.system.state_names:
            idx = self.system.state_names.index(state_name)
            return self.results['states'][:, idx]
        else:
            raise ValueError(f"未知状态: {state_name}")
            
    def get_output_trajectory(self, output_name: str) -> np.ndarray:
        """获取输出轨迹"""
        if output_name in self.system.output_names:
            idx = self.system.output_names.index(output_name)
            return self.results['outputs'][:, idx]
        else:
            raise ValueError(f"未知输出: {output_name}")
            
    def analyze_stability(self) -> Dict:
        """分析系统稳定性"""
        if self.system is None:
            raise ValueError("未设置系统模型")
            
        # 线性化系统（简化）
        # 在实际应用中，需要计算雅可比矩阵
        stability = {
            'method': 'numerical_simulation',
            'max_state_growth': 0,
            'steady_state_error': 0,
            'oscillation_amplitude': 0
        }
        
        # 检查状态是否发散
        for i, name in enumerate(self.system.state_names):
            state_data = self.results['states'][:, i]
            
            # 计算最后10%的变化
            n_samples = len(state_data)
            last_segment = state_data[int(0.9*n_samples):]
            
            if len(last_segment) > 1:
                # 检查发散
                diff = np.diff(last_segment)
                stability['max_state_growth'] = max(stability['max_state_growth'], 
                                                   np.max(np.abs(diff)))
                
                # 检查稳态误差
                mean_value = np.mean(last_segment)
                stability['steady_state_error'] = max(stability['steady_state_error'],
                                                     np.std(last_segment) / (abs(mean_value) + 1e-12))
                
        # 检查振荡
        for i, name in enumerate(self.system.output_names):
            output_data = self.results['outputs'][:, i]
            
            # FFT分析
            from scipy import signal
            f, Pxx = signal.welch(output_data, self.config.sample_rate)
            
            # 找到主要频率
            if len(Pxx) > 0:
                dominant_freq = f[np.argmax(Pxx)]
                stability['oscillation_amplitude'] = np.sqrt(np.max(Pxx))
                stability['dominant_frequency'] = dominant_freq
                
        stability['stable'] = (stability['max_state_growth'] < 1e-3 and 
                              stability['steady_state_error'] < 0.1)
        
        return stability
    
    def export_results(self, filename: str, format: str = 'npz'):
        """导出仿真结果"""
        if format == 'npz':
            np.savez(filename, **self.results)
        elif format == 'h5':
            import h5py
            with h5py.File(filename, 'w') as f:
                for key, value in self.results.items():
                    f.create_dataset(key, data=value)
        elif format == 'csv':
            # 导出为CSV
            import pandas as pd
            
            # 创建DataFrame
            data_dict = {'time': self.results['time']}
            
            # 添加状态
            for i, name in enumerate(self.system.state_names):
                data_dict[name] = self.results['states'][:, i]
                
            # 添加输出
            for i, name in enumerate(self.system.output_names):
                data_dict[name] = self.results['outputs'][:, i]
                
            df = pd.DataFrame(data_dict)
            df.to_csv(filename, index=False)
            
        elif format == 'pickle':
            with open(filename, 'wb') as f:
                pickle.dump(self.results, f)
                
        else:
            raise ValueError(f"不支持的导出格式: {format}")
            
        self.logger.log(f"仿真结果已导出至: {filename}", "INFO")
        
    def plot_results(self, 
                    variables: Optional[List[str]] = None,
                    figsize: Tuple[float, float] = (12, 8)):
        """绘制仿真结果"""
        import matplotlib.pyplot as plt
        
        if variables is None:
            variables = self.system.output_names[:4]  # 只显示前4个输出
            
        n_plots = len(variables)
        fig, axes = plt.subplots(n_plots, 1, figsize=figsize, sharex=True)
        
        if n_plots == 1:
            axes = [axes]
            
        time = self.results['time']
        
        for i, var_name in enumerate(variables):
            ax = axes[i]
            
            if var_name in self.system.state_names:
                data = self.get_state_trajectory(var_name)
                color = 'blue'
            elif var_name in self.system.output_names:
                data = self.get_output_trajectory(var_name)
                color = 'green'
            elif var_name in self.system.input_names:
                idx = self.system.input_names.index(var_name)
                data = self.results['inputs'][:, idx]
                color = 'red'
            else:
                continue
                
            ax.plot(time, data, color=color, linewidth=1.5)
            ax.set_ylabel(var_name)
            ax.grid(True, alpha=0.3)
            
            # 添加统计信息
            stats = self._compute_data_stats(data)
            ax.text(0.02, 0.95, f"均值: {stats['mean']:.3e}\nRMS: {stats['rms']:.3e}",
                   transform=ax.transAxes, verticalalignment='top',
                   bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
            
        axes[-1].set_xlabel('时间 (s)')
        fig.suptitle('仿真结果', fontsize=14)
        fig.tight_layout()
        plt.show()
        
        return fig, axes