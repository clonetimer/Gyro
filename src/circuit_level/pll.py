"""
锁相环/解调模型
==============

实现锁相环的相位检测、环路滤波、VCO模型等功能，以及信号解调功能。
"""

import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, Callable
from enum import Enum
import matplotlib.pyplot as plt
from scipy import signal

class PhaseDetectorType(Enum):
    """相位检测器类型枚举"""
    ANALOG_MULTIPLIER = "analog_multiplier"  # 模拟乘法器
    DIGITAL_XOR = "digital_xor"              # 数字异或门
    SAMPLE_HOLD = "sample_hold"              # 采样保持
    PHASE_FREQUENCY_DETECTOR = "pfd"         # 鉴频鉴相器
    EXCLUSIVE_OR = "xor"                     # 异或门

class LoopFilterType(Enum):
    """环路滤波器类型枚举"""
    PASSIVE_RC = "passive_rc"                # 无源RC滤波器
    ACTIVE_LPF = "active_lpf"                # 有源低通滤波器
    ACTIVE_PI = "active_pi"                  # 有源PI滤波器
    ACTIVE_PID = "active_pid"                # 有源PID滤波器

class VCOType(Enum):
    """VCO类型枚举"""
    ANALOG = "analog"                        # 模拟VCO
    DIGITAL = "digital"                      # 数字VCO
    SAW = "saw"                              # 声表面波VCO
    YIG = "yig"                              # 钇铁石榴石VCO

@dataclass
class PhaseDetectorParameters:
    """相位检测器参数数据类"""
    type: PhaseDetectorType = PhaseDetectorType.ANALOG_MULTIPLIER
    gain: float = 0.5                         # 相位检测器增益 (V/rad)
    offset: float = 0.0                       # 直流偏移 (V)
    noise_spectral_density: float = 1e-9      # 噪声谱密度 (V/√Hz)
    bandwidth: float = 100e6                  # 带宽 (Hz)

@dataclass
class LoopFilterParameters:
    """环路滤波器参数数据类"""
    type: LoopFilterType = LoopFilterType.ACTIVE_PI
    R1: float = 10e3                          # 电阻1 (Ω)
    R2: float = 100e3                         # 电阻2 (Ω)
    C1: float = 10e-9                         # 电容1 (F)
    C2: float = 1e-9                          # 电容2 (F)
    gain: float = 1.0                         # 滤波器增益 (V/V)
    opamp_bandwidth: float = 10e6             # 运放带宽 (Hz)

@dataclass
class VCOParameters:
    """VCO参数数据类"""
    type: VCOType = VCOType.ANALOG
    center_frequency: float = 100e6           # 中心频率 (Hz)
    tuning_range: float = 10e6                # 调谐范围 (Hz)
    tuning_sensitivity: float = 1e6           # 调谐灵敏度 (Hz/V)
    phase_noise: float = 1e-9                 # 相位噪声 (rad/√Hz)
    amplitude: float = 1.0                    # 输出幅度 (V)
    offset: float = 0.0                       # 直流偏移 (V)
    saturation: float = 5.0                   # 饱和电压 (V)

@dataclass
class PLLParameters:
    """PLL参数数据类"""
    pd_params: Optional[PhaseDetectorParameters] = None
    lf_params: Optional[LoopFilterParameters] = None
    vco_params: Optional[VCOParameters] = None
    reference_frequency: float = 100e6        # 参考频率 (Hz)
    loop_bandwidth: float = 10e3              # 环路带宽 (Hz)
    phase_margin: float = 45.0                # 相位裕度 (degrees)
    temperature: float = 25.0                 # 温度 (°C)

class PhaseDetector:
    """相位检测器模型"""
    
    def __init__(self, params: PhaseDetectorParameters):
        self.params = params
    
    def detect_phase(self, reference: np.ndarray, feedback: np.ndarray, time: np.ndarray) -> np.ndarray:
        """
        检测两个信号之间的相位差
        
        Args:
            reference: 参考信号
            feedback: 反馈信号
            time: 时间数组 (s)
            
        Returns:
            phase_error: 相位误差信号 (V)
        """
        dt = time[1] - time[0]
        
        if self.params.type == PhaseDetectorType.ANALOG_MULTIPLIER:
            # 模拟乘法器相位检测器
            phase_error = reference * feedback * self.params.gain
        
        elif self.params.type == PhaseDetectorType.DIGITAL_XOR:
            # 数字异或门相位检测器
            ref_digital = np.where(reference > 0, 1.0, -1.0)
            fb_digital = np.where(feedback > 0, 1.0, -1.0)
            phase_error = (ref_digital != fb_digital).astype(float) * self.params.gain
        
        elif self.params.type == PhaseDetectorType.SAMPLE_HOLD:
            # 采样保持相位检测器
            phase_error = np.zeros_like(time)
            # 找到参考信号的上升沿
            rising_edges = np.where(np.diff(reference) > 0)[0]
            for edge in rising_edges:
                if edge < len(time) - 1:
                    phase_error[edge:] = feedback[edge] * self.params.gain
        
        elif self.params.type == PhaseDetectorType.PHASE_FREQUENCY_DETECTOR:
            # 鉴频鉴相器
            phase_error = self._pfd_phase_detect(reference, feedback, time)
        
        else:
            raise ValueError(f"未知的相位检测器类型: {self.params.type}")
        
        # 添加偏移和噪声
        phase_error += self.params.offset
        
        if self.params.noise_spectral_density > 0:
            noise = np.random.randn(len(time)) * self.params.noise_spectral_density / np.sqrt(dt)
            phase_error += noise
        
        return phase_error
    
    def _pfd_phase_detect(self, reference: np.ndarray, feedback: np.ndarray, time: np.ndarray) -> np.ndarray:
        """鉴频鉴相器实现"""
        # 简化的PFD实现
        ref_edges = np.where(np.diff(reference) > 0)[0]
        fb_edges = np.where(np.diff(feedback) > 0)[0]
        
        phase_error = np.zeros_like(time)
        
        # 计算边缘之间的时间差
        i = j = 0
        while i < len(ref_edges) and j < len(fb_edges):
            ref_edge = ref_edges[i]
            fb_edge = fb_edges[j]
            
            if ref_edge < fb_edge:
                # 参考信号领先
                phase_error[ref_edge:fb_edge] = self.params.gain * 0.5
                i += 1
            else:
                # 反馈信号领先
                phase_error[fb_edge:ref_edge] = -self.params.gain * 0.5
                j += 1
        
        return phase_error
    
    def frequency_response(self, f: np.ndarray) -> np.ndarray:
        """
        计算相位检测器的频率响应
        
        Args:
            f: 频率数组 (Hz)
            
        Returns:
            H: 频率响应
        """
        # 相位检测器的频率响应（简化模型）
        H = np.ones_like(f) * self.params.gain
        
        # 应用带宽限制
        cutoff = self.params.bandwidth
        H[np.abs(f) > cutoff] *= np.exp(-(np.abs(f[np.abs(f) > cutoff]) - cutoff) / cutoff)
        
        return H

class LoopFilter:
    """环路滤波器模型"""
    
    def __init__(self, params: LoopFilterParameters):
        self.params = params
        self._calculate_filter_coefficients()
    
    def _calculate_filter_coefficients(self):
        """计算滤波器系数"""
        if self.params.type == LoopFilterType.PASSIVE_RC:
            # 无源RC滤波器
            self.a = [1, 1/(2*np.pi*self.params.R1*self.params.C1)]
            self.b = [1/(2*np.pi*self.params.R1*self.params.C1), 0]
        
        elif self.params.type == LoopFilterType.ACTIVE_LPF:
            # 有源低通滤波器
            self.a = [1, 1/(2*np.pi*self.params.R1*self.params.C1)]
            self.b = [self.params.gain, 0]
        
        elif self.params.type == LoopFilterType.ACTIVE_PI:
            # 有源PI滤波器
            s1 = 1/(self.params.R1*self.params.C1)
            s2 = 1/(self.params.R2*self.params.C2)
            self.a = [1, s1 + s2, s1*s2]
            self.b = [self.params.gain*(s1 + s2), self.params.gain*s1*s2]
        
        else:
            raise ValueError(f"未知的环路滤波器类型: {self.params.type}")
    
    def filter(self, input_signal: np.ndarray, time: np.ndarray) -> np.ndarray:
        """
        对输入信号进行滤波
        
        Args:
            input_signal: 输入信号
            time: 时间数组 (s)
            
        Returns:
            filtered_signal: 滤波后的信号
        """
        dt = time[1] - time[0]
        
        # 使用scipy的lfilter函数实现滤波
        b, a = self._get_discrete_coefficients(dt)
        filtered_signal = signal.lfilter(b, a, input_signal)
        
        return filtered_signal
    
    def _get_discrete_coefficients(self, dt: float) -> Tuple[np.ndarray, np.ndarray]:
        """获取离散时间滤波器系数"""
        # 使用双线性变换将连续时间传递函数转换为离散时间
        s = signal.TransferFunction(self.b, self.a)
        z = s.to_discrete(dt, method='bilinear')
        return z.num, z.den
    
    def frequency_response(self, f: np.ndarray) -> np.ndarray:
        """
        计算环路滤波器的频率响应
        
        Args:
            f: 频率数组 (Hz)
            
        Returns:
            H: 频率响应
        """
        s = 1j * 2 * np.pi * f
        
        # 计算连续时间传递函数
        H_num = np.polyval(self.b, s)
        H_den = np.polyval(self.a, s)
        H = H_num / H_den
        
        return H
    
    def plot_frequency_response(self, f_min: float = 1, f_max: float = 1e6, save_path: Optional[str] = None):
        """
        绘制环路滤波器的频率响应
        
        Args:
            f_min: 起始频率 (Hz)
            f_max: 终止频率 (Hz)
            save_path: 保存路径，None表示不保存
        """
        f = np.logspace(np.log10(f_min), np.log10(f_max), 1000)
        H = self.frequency_response(f)
        
        plt.figure(figsize=(10, 6))
        
        # 绘制幅值响应
        plt.subplot(2, 1, 1)
        plt.semilogx(f, 20 * np.log10(np.abs(H)))
        plt.grid(True, which='both', ls='--')
        plt.ylabel('幅值 (dB)')
        plt.title('环路滤波器频率响应')
        
        # 绘制相位响应
        plt.subplot(2, 1, 2)
        plt.semilogx(f, np.angle(H, deg=True))
        plt.grid(True, which='both', ls='--')
        plt.xlabel('频率 (Hz)')
        plt.ylabel('相位 (°)')
        plt.ylim([-180, 0])
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"频率响应图已保存至: {save_path}")
        else:
            plt.show()

class VCO:
    """压控振荡器模型"""
    
    def __init__(self, params: VCOParameters):
        self.params = params
        self.phase = 0.0  # 初始相位 (rad)
    
    def generate_output(self, control_voltage: np.ndarray, time: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        生成VCO输出信号
        
        Args:
            control_voltage: 控制电压 (V)
            time: 时间数组 (s)
            
        Returns:
            (output, frequency): VCO输出信号和瞬时频率
        """
        dt = time[1] - time[0]
        output = np.zeros_like(time)
        frequency = np.zeros_like(time)
        
        for i, t in enumerate(time):
            # 计算瞬时频率
            f_inst = self.params.center_frequency + self.params.tuning_sensitivity * control_voltage[i]
            
            # 限制频率范围
            f_min = self.params.center_frequency - self.params.tuning_range / 2
            f_max = self.params.center_frequency + self.params.tuning_range / 2
            f_inst = np.clip(f_inst, f_min, f_max)
            
            frequency[i] = f_inst
            
            # 更新相位
            self.phase += 2 * np.pi * f_inst * dt
            
            # 生成输出信号
            output[i] = self.params.amplitude * np.sin(self.phase) + self.params.offset
        
        return output, frequency
    
    def add_phase_noise(self, signal: np.ndarray, time: np.ndarray) -> np.ndarray:
        """
        向VCO输出添加相位噪声
        
        Args:
            signal: VCO输出信号
            time: 时间数组 (s)
            
        Returns:
            noisy_signal: 带噪声的输出信号
        """
        if self.params.phase_noise <= 0:
            return signal
        
        dt = time[1] - time[0]
        # 生成相位噪声
        phase_noise = np.cumsum(np.random.randn(len(time)) * self.params.phase_noise / np.sqrt(dt))
        
        # 应用相位噪声
        noisy_signal = signal * np.cos(phase_noise) - np.sin(self.phase + phase_noise) * np.sin(phase_noise)
        
        return noisy_signal
    
    def frequency_response(self, f: np.ndarray) -> np.ndarray:
        """
        计算VCO的频率响应
        
        Args:
            f: 频率数组 (Hz)
            
        Returns:
            H: 频率响应
        """
        # VCO的频率响应（简化模型）
        H = np.zeros_like(f, dtype=complex)
        
        # 在中心频率附近的响应
        mask = np.abs(f - self.params.center_frequency) < self.params.tuning_range / 2
        H[mask] = self.params.amplitude
        
        return H

class PLL:
    """锁相环模型"""
    
    def __init__(self, params: PLLParameters):
        self.params = params
        
        # 初始化组件
        self._init_components()
    
    def _init_components(self):
        """初始化PLL组件"""
        self.pd = PhaseDetector(self.params.pd_params or PhaseDetectorParameters())
        self.lf = LoopFilter(self.params.lf_params or LoopFilterParameters())
        self.vco = VCO(self.params.vco_params or VCOParameters())
    
    def simulate(self, time: np.ndarray, reference_signal: Optional[np.ndarray] = None) -> Dict[str, np.ndarray]:
        """
        执行PLL仿真
        
        Args:
            time: 时间数组 (s)
            reference_signal: 参考信号，None表示使用内部生成的正弦波
            
        Returns:
            results: 仿真结果
        """
        dt = time[1] - time[0]
        
        # 生成参考信号（如果未提供）
        if reference_signal is None:
            reference_signal = np.sin(2 * np.pi * self.params.reference_frequency * time)
        
        # 初始化信号数组
        phase_error = np.zeros_like(time)
        filtered_error = np.zeros_like(time)
        vco_control = np.zeros_like(time)
        vco_output = np.zeros_like(time)
        vco_frequency = np.zeros_like(time)
        
        # 初始条件
        vco_control[0] = 0.0
        
        # 生成初始VCO输出
        vco_output[0], vco_frequency[0] = self.vco.generate_output(np.array([vco_control[0]]), np.array([time[0]]))
        
        # 执行仿真
        for i in range(1, len(time)):
            # 相位检测
            phase_error[i] = self.pd.detect_phase(
                reference_signal[:i+1], 
                vco_output[:i+1], 
                time[:i+1]
            )[-1]
            
            # 环路滤波
            filtered_error[i] = self.lf.filter(phase_error[:i+1], time[:i+1])[-1]
            
            # VCO控制
            vco_control[i] = filtered_error[i]
            
            # VCO输出
            vco_out, freq = self.vco.generate_output(
                np.array([vco_control[i]]), 
                np.array([time[i]])
            )
            vco_output[i] = vco_out[0]
            vco_frequency[i] = freq[0]
        
        # 计算锁定状态
        locked = self._check_lock(phase_error, time)
        
        results = {
            'time': time,
            'reference_signal': reference_signal,
            'phase_error': phase_error,
            'filtered_error': filtered_error,
            'vco_control': vco_control,
            'vco_output': vco_output,
            'vco_frequency': vco_frequency,
            'locked': locked
        }
        
        return results
    
    def _check_lock(self, phase_error: np.ndarray, time: np.ndarray) -> bool:
        """
        检查PLL是否锁定
        
        Args:
            phase_error: 相位误差信号
            time: 时间数组 (s)
            
        Returns:
            locked: 是否已锁定
        """
        # 检查相位误差的方差是否低于阈值
        # 只检查最后10%的样本
        window_size = max(100, int(len(time) * 0.1))
        recent_error = phase_error[-window_size:]
        
        if len(recent_error) < window_size:
            return False
        
        error_variance = np.var(recent_error)
        threshold = 0.1  # 锁定阈值（归一化）
        
        return error_variance < threshold
    
    def demodulate(self, input_signal: np.ndarray, carrier_frequency: float, time: np.ndarray) -> np.ndarray:
        """
        使用PLL解调输入信号
        
        Args:
            input_signal: 输入调制信号
            carrier_frequency: 载波频率 (Hz)
            time: 时间数组 (s)
            
        Returns:
            demodulated: 解调后的信号
        """
        # 生成参考载波
        reference = np.sin(2 * np.pi * carrier_frequency * time)
        
        # 执行PLL仿真
        pll_results = self.simulate(time, reference_signal=input_signal)
        
        # 从VCO控制电压中提取调制信号
        demodulated = pll_results['vco_control']
        
        return demodulated
    
    def calculate_lock_time(self, results: Dict[str, np.ndarray]) -> float:
        """
        计算PLL锁定时间
        
        Args:
            results: PLL仿真结果
            
        Returns:
            lock_time: 锁定时间 (s)
        """
        phase_error = results['phase_error']
        time = results['time']
        
        # 找到相位误差稳定在阈值以下的时间点
        threshold = 0.1  # 锁定阈值
        for i, error in enumerate(phase_error):
            if i > len(time) * 0.1:  # 跳过前10%的时间
                window = min(100, len(phase_error) - i)
                if np.all(np.abs(phase_error[i:i+window]) < threshold):
                    return time[i]
        
        return np.inf
    
    def frequency_response(self, f: np.ndarray) -> np.ndarray:
        """
        计算PLL的频率响应
        
        Args:
            f: 频率数组 (Hz)
            
        Returns:
            H: 频率响应
        """
        # PLL开环传递函数：PD * LF * VCO
        H_pd = self.pd.frequency_response(f)
        H_lf = self.lf.frequency_response(f)
        H_vco = self.vco.frequency_response(f)
        
        # 开环传递函数
        H_open = H_pd * H_lf * H_vco
        
        # 闭环传递函数
        H_closed = H_open / (1 + H_open)
        
        return H_closed
    
    def plot_results(self, results: Dict[str, np.ndarray], save_path: Optional[str] = None):
        """
        绘制PLL仿真结果
        
        Args:
            results: PLL仿真结果
            save_path: 保存路径，None表示不保存
        """
        fig, axes = plt.subplots(3, 2, figsize=(15, 12))
        
        # 参考信号和VCO输出
        ax = axes[0, 0]
        ax.plot(results['time'][:1000], results['reference_signal'][:1000], label='参考信号')
        ax.plot(results['time'][:1000], results['vco_output'][:1000], label='VCO输出')
        ax.set_xlabel('时间 (s)')
        ax.set_ylabel('幅值 (V)')
        ax.set_title('参考信号和VCO输出')
        ax.legend()
        ax.grid(True)
        
        # 相位误差
        ax = axes[0, 1]
        ax.plot(results['time'], results['phase_error'])
        ax.set_xlabel('时间 (s)')
        ax.set_ylabel('相位误差 (V)')
        ax.set_title('相位误差')
        ax.grid(True)
        
        # 环路滤波器输出
        ax = axes[1, 0]
        ax.plot(results['time'], results['filtered_error'])
        ax.set_xlabel('时间 (s)')
        ax.set_ylabel('滤波器输出 (V)')
        ax.set_title('环路滤波器输出')
        ax.grid(True)
        
        # VCO控制电压
        ax = axes[1, 1]
        ax.plot(results['time'], results['vco_control'])
        ax.set_xlabel('时间 (s)')
        ax.set_ylabel('控制电压 (V)')
        ax.set_title('VCO控制电压')
        ax.grid(True)
        
        # VCO频率
        ax = axes[2, 0]
        ax.plot(results['time'], results['vco_frequency'] / 1e6)
        ax.set_xlabel('时间 (s)')
        ax.set_ylabel('频率 (MHz)')
        ax.set_title('VCO频率')
        ax.grid(True)
        
        # 锁定状态
        ax = axes[2, 1]
        ax.text(0.5, 0.5, f'锁定状态: {"已锁定" if results["locked"] else "未锁定"}', 
                fontsize=16, ha='center', va='center', transform=ax.transAxes)
        ax.set_title('PLL锁定状态')
        ax.axis('off')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"PLL仿真结果图已保存至: {save_path}")
        else:
            plt.show()

class PLLDesigner:
    """PLL设计工具"""
    
    def __init__(self):
        self.pll_designs = []
    
    def create_pll(self, params: PLLParameters) -> PLL:
        """
        创建PLL设计
        
        Args:
            params: PLL参数
            
        Returns:
            pll: PLL实例
        """
        pll = PLL(params)
        self.pll_designs.append(pll)
        return pll
    
    def optimize_loop_filter(self, pll: PLL, target_bandwidth: float, target_phase_margin: float) -> LoopFilterParameters:
        """
        优化环路滤波器参数
        
        Args:
            pll: PLL实例
            target_bandwidth: 目标带宽 (Hz)
            target_phase_margin: 目标相位裕度 (degrees)
            
        Returns:
            optimized_lf_params: 优化后的环路滤波器参数
        """
        # 简化的优化算法
        # 根据目标带宽和相位裕度计算所需的滤波器参数
        # 这里使用近似公式
        
        # 计算所需的环路增益
        K_vco = pll.vco.params.tuning_sensitivity
        K_pd = pll.pd.params.gain
        
        # 计算所需的滤波器时间常数
        tau1 = 1 / (2 * np.pi * target_bandwidth)
        tau2 = tau1 * np.tan(target_phase_margin * np.pi / 180)
        
        # 转换为RC参数
        R1 = 10e3  # 固定电阻1
        C1 = tau1 / R1
        R2 = 100e3  # 固定电阻2
        C2 = tau2 / R2
        
        optimized_lf_params = LoopFilterParameters(
            type=LoopFilterType.ACTIVE_PI,
            R1=R1,
            R2=R2,
            C1=C1,
            C2=C2,
            gain=1.0
        )
        
        return optimized_lf_params
    
    def compare_pll_performance(self, time: np.ndarray) -> Dict[str, Dict[str, float]]:
        """
        比较多个PLL设计的性能
        
        Args:
            time: 时间数组 (s)
            
        Returns:
            comparison: 比较结果
        """
        if not self.pll_designs:
            raise ValueError("没有PLL设计可以比较")
        
        results = {}
        
        for i, pll in enumerate(self.pll_designs):
            # 运行仿真
            sim_results = pll.simulate(time)
            
            # 计算性能指标
            lock_time = pll.calculate_lock_time(sim_results)
            phase_error_rms = np.sqrt(np.mean(sim_results['phase_error']**2))
            bandwidth = np.max(sim_results['vco_frequency']) - np.min(sim_results['vco_frequency'])
            
            results[f'PLL_{i+1}'] = {
                'lock_time': lock_time,
                'phase_error_rms': phase_error_rms,
                'bandwidth': bandwidth,
                'locked': sim_results['locked']
            }
        
        return results
