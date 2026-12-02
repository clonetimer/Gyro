"""
控制环路模型
==========

激光陀螺的控制环路建模，包括稳频环、偏置控制环等。
"""

import numpy as np
from scipy import signal
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import control

@dataclass
class LoopParameters:
    """控制环路参数"""
    name: str
    type: str  # 'frequency_lock', 'dither', 'bias_control'
    bandwidth: float  # Hz
    phase_margin: float  # degrees
    gain_margin: float  # dB
    proportional_gain: float
    integral_gain: float
    derivative_gain: float = 0.0

class ControlLoop:
    """通用控制环路基类"""
    
    def __init__(self, params: LoopParameters):
        self.params = params
        self._build_controller()
        
    def _build_controller(self):
        """构建控制器传递函数"""
        # PID控制器
        Kp = self.params.proportional_gain
        Ki = self.params.integral_gain
        Kd = self.params.derivative_gain
        
        # 连续时间PID
        if Ki > 0:
            num = [Kd, Kp, Ki]
            den = [1, 0]
        else:
            num = [Kd, Kp]
            den = [1]
            
        self.controller_tf = signal.TransferFunction(num, den)
        
    def frequency_response(self, frequencies: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """计算频率响应"""
        w = 2 * np.pi * frequencies
        w, mag, phase = signal.bode(self.controller_tf, w)
        return mag, phase
    
    def step_response(self, time: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """计算阶跃响应"""
        t, y = signal.step(self.controller_tf, T=time)
        return t, y
    
    def update_gains(self, Kp: Optional[float] = None, 
                    Ki: Optional[float] = None,
                    Kd: Optional[float] = None):
        """更新控制器增益"""
        if Kp is not None:
            self.params.proportional_gain = Kp
        if Ki is not None:
            self.params.integral_gain = Ki
        if Kd is not None:
            self.params.derivative_gain = Kd
            
        self._build_controller()
    
    def stability_margins(self) -> Dict[str, float]:
        """计算稳定性裕度"""
        # 转换为控制库格式
        sys = control.tf(self.controller_tf.num, self.controller_tf.den)
        
        # 计算稳定性裕度
        gm, pm, wg, wp = control.margin(sys)
        
        return {
            'gain_margin': gm,
            'phase_margin': pm,
            'gain_crossover_freq': wg,
            'phase_crossover_freq': wp
        }

class FrequencyLockLoop(ControlLoop):
    """频率锁定环"""
    
    def __init__(self, params: LoopParameters, cavity_freq: float = 4.74e14):
        super().__init__(params)
        self.cavity_freq = cavity_freq  # 谐振腔频率, Hz
        self.locked = False
        self.error_signal = 0.0
        self.integral_error = 0.0
        self.last_error = 0.0

    def reset_pid_state(self) -> None:
        """Reset discrete PID history before an independent transient run."""
        self.integral_error = 0.0
        self.last_error = 0.0
        
    def lock(
        self,
        measured_freq: float,
        reference_freq: float,
        dt: Optional[float] = None,
    ) -> float:
        """
        执行锁定操作
        
        Args:
            measured_freq: 测量频率
            reference_freq: 参考频率
            
        Returns:
            控制电压
        """
        error = measured_freq - reference_freq
        self.error_signal = error
        
        # Discrete PID. Integrate the error over the actual controller
        # timestep; a one-element np.trapz([error]) is always zero and was
        # removed in NumPy 2.4. The derivative term is per second.
        step = float(dt) if dt is not None else 1.0 / (10.0 * self.params.bandwidth)
        if not np.isfinite(step) or step <= 0:
            raise ValueError("频率锁定环 dt 必须为有限正数")
        previous_error = self.last_error
        self.integral_error += 0.5 * (previous_error + error) * step
        derivative_error = (error - previous_error) / step
        control_signal = (
            self.params.proportional_gain * error
            + self.params.integral_gain * self.integral_error
            + self.params.derivative_gain * derivative_error
        )
        self.last_error = error
        
        # 检查锁定状态
        if abs(error) < self.params.bandwidth / 10:
            self.locked = True
        else:
            self.locked = False
            
        return control_signal
    
    def simulate_lock_transient(self, freq_perturbation: np.ndarray, duration: float = 0.1) -> Dict:
        """
        模拟锁定瞬态过程

        Args:
            freq_perturbation: 频率扰动数组
            duration: 仿真时长

        Returns:
            仿真结果
        """
        dt = 1 / (10 * self.params.bandwidth)
        self.reset_pid_state()
        time = np.arange(0, duration, dt)

        freq_error = np.zeros_like(time)
        control_signal = np.zeros_like(time)
        locked = np.zeros_like(time, dtype=bool)

        # 初始频率误差 - 只使用数组的第一个元素作为初始扰动
        freq_error[0] = freq_perturbation[0]
        
        for i in range(1, len(time)):
            # 计算控制信号
            control_signal[i] = self.lock(freq_error[i-1], 0, dt=dt)
            
            # 更新频率误差（简化模型）
            freq_error[i] = freq_error[i-1] - control_signal[i] * dt
            
            # 记录锁定状态
            locked[i] = self.locked
            
        return {
            'time': time,
            'freq_error': freq_error,
            'control_signal': control_signal,
            'locked': locked
        }

class DitherControl(ControlLoop):
    """抖动控制"""
    
    def __init__(self, params: LoopParameters, dither_freq: float = 500):
        super().__init__(params)
        self.dither_freq = dither_freq  # 抖动频率, Hz
        self.dither_amplitude = 0.0
        self.modulation_type = 'sinusoidal'
        
    def generate_dither_signal(self, time: np.ndarray, amplitude: float) -> np.ndarray:
        """生成抖动信号"""
        if self.modulation_type == 'sinusoidal':
            signal = amplitude * np.sin(2 * np.pi * self.dither_freq * time)
        elif self.modulation_type == 'square':
            signal = amplitude * signal.square(2 * np.pi * self.dither_freq * time)
        elif self.modulation_type == 'triangle':
            signal = amplitude * signal.sawtooth(2 * np.pi * self.dither_freq * time, 0.5)
        else:
            raise ValueError(f"未知的调制类型: {self.modulation_type}")
            
        return signal
    
    def demodulate(self, input_signal: np.ndarray, dither_signal: np.ndarray) -> np.ndarray:
        """解调信号"""
        # 同步解调
        demodulated = input_signal * dither_signal
        
        # 低通滤波
        # 确保bandwidth是标量
        cutoff = self.params.bandwidth
        if isinstance(cutoff, np.ndarray):
            cutoff = np.mean(cutoff)  # 使用平均值作为截止频率
        
        # 对于低通滤波器，使用较低的截止频率（例如100 Hz）
        # 或者使用fs参数指定采样频率，这样Wn可以是实际频率
        fs = 1000  # 假设采样频率为1000 Hz
        b, a = signal.butter(4, cutoff, 'low', fs=fs)
        filtered = signal.filtfilt(b, a, demodulated)
        
        return filtered
    
    def extract_error_signal(self, demodulated_signal: np.ndarray) -> float:
        """提取误差信号"""
        # 过零检测或包络检测
        error = np.mean(demodulated_signal)
        return error
    
    def simulate_dither_control(self, input_signal: np.ndarray, time: np.ndarray) -> Dict:
        """模拟抖动控制过程"""
        # 生成抖动信号
        dither_signal = self.generate_dither_signal(time, self.dither_amplitude)
        
        # 解调
        demodulated = self.demodulate(input_signal, dither_signal)
        
        # 提取误差信号
        error = self.extract_error_signal(demodulated)
        
        # 生成控制信号
        control_signal = self.params.proportional_gain * error
        
        return {
            'time': time,
            'dither_signal': dither_signal,
            'demodulated': demodulated,
            'error': error,
            'control_signal': control_signal
        }

class ControlSystem:
    """完整控制系统"""
    
    def __init__(self):
        self.loops = {}
        self.interactions = {}
        
    def add_loop(self, name: str, loop: ControlLoop):
        """添加控制环"""
        self.loops[name] = loop
        
    def set_interaction(self, loop1: str, loop2: str, coupling_factor: float):
        """设置环间耦合"""
        self.interactions[(loop1, loop2)] = coupling_factor
        
    def simulate(self, disturbances: Dict[str, np.ndarray], time: np.ndarray) -> Dict:
        """仿真整个控制系统"""
        results = {}
        
        for name, loop in self.loops.items():
            if name in disturbances:
                if isinstance(loop, FrequencyLockLoop):
                    results[name] = loop.simulate_lock_transient(disturbances[name])
                elif isinstance(loop, DitherControl):
                    results[name] = loop.simulate_dither_control(disturbances[name], time)
                    
        return results