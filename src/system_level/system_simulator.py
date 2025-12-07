"""
系统级仿真器
==========

激光陀螺系统级仿真器，集成各个子系统。
"""

import numpy as np
from typing import Dict, List, Tuple, Optional
import matplotlib.pyplot as plt
from dataclasses import dataclass

from .sagnac import SagnacEffect, CavityParameters
from .control_loops import ControlSystem, FrequencyLockLoop, DitherControl, LoopParameters
from .error_budget import ErrorBudgetAnalyzer, ErrorSource

@dataclass
class SimulationParameters:
    """仿真参数"""
    duration: float = 1.0  # 仿真时长, s
    sample_rate: float = 1e6  # 采样率, Hz
    temperature: float = 25.0  # 温度, °C
    rotation_profile: str = "step"  # 旋转剖面类型
    rotation_amplitude: float = 1.0  # 旋转幅度, rad/s
    noise_enabled: bool = True
    disturbances_enabled: bool = True

class LaserGyroSystemSimulator:
    """激光陀螺系统仿真器"""
    
    def __init__(self, params: Optional[SimulationParameters] = None):
        self.params = params or SimulationParameters()
        
        # 初始化子系统
        self._init_cavity()
        self._init_control_system()
        self._init_error_budget()
        
        # 仿真结果
        self.results = {}
        self.time_vector = None
        
    def _init_cavity(self):
        """初始化谐振腔"""
        cavity_params = CavityParameters(
            length=0.15,
            perimeter=0.6,
            area=0.028,
            wavelength=632.8e-9,
            finesse=1000
        )
        self.sagnac = SagnacEffect(cavity_params)
        
    def _init_control_system(self):
        """初始化控制系统"""
        self.control_system = ControlSystem()
        
        # 频率锁定环
        freq_lock_params = LoopParameters(
            name="frequency_lock",
            type="frequency_lock",
            bandwidth=10,
            phase_margin=60,
            gain_margin=10,
            proportional_gain=1e6,
            integral_gain=1e3
        )
        freq_lock = FrequencyLockLoop(freq_lock_params)
        self.control_system.add_loop("frequency_lock", freq_lock)
        
        # 抖动控制环
        dither_params = LoopParameters(
            name="dither_control",
            type="dither",
            bandwidth=100,
            phase_margin=45,
            gain_margin=12,
            proportional_gain=0.1,
            integral_gain=0.01
        )
        dither = DitherControl(dither_params, dither_freq=500)
        self.control_system.add_loop("dither_control", dither)
        
    def _init_error_budget(self):
        """初始化误差预算"""
        self.error_budget = ErrorBudgetAnalyzer()
        
        # 添加典型误差源
        error_sources = [
            ErrorSource("optical_imperfections", "optical", "gaussian", 0, 1e-6, "rad/s"),
            ErrorSource("detector_noise", "electronic", "gaussian", 0, 2e-6, "rad/s"),
            ErrorSource("amplifier_offset", "electronic", "gaussian", 0, 5e-7, "rad/s"),
            ErrorSource("thermal_drift", "thermal", "gaussian", 0, 3e-6, "rad/s"),
            ErrorSource("mechanical_vibration", "mechanical", "gaussian", 0, 1e-6, "rad/s")
        ]
        
        for source in error_sources:
            self.error_budget.add_error_source(source)
            
    def generate_rotation_profile(self, profile_type: str = None) -> np.ndarray:
        """生成旋转剖面"""
        if profile_type is None:
            profile_type = self.params.rotation_profile
            
        n_samples = int(self.params.duration * self.params.sample_rate)
        time = np.linspace(0, self.params.duration, n_samples)
        self.time_vector = time
        
        if profile_type == "step":
            # 阶跃响应
            step_time = self.params.duration / 3
            rotation = np.zeros_like(time)
            rotation[time >= step_time] = self.params.rotation_amplitude
            
        elif profile_type == "sine":
            # 正弦旋转
            frequency = 1.0  # Hz
            rotation = self.params.rotation_amplitude * np.sin(2 * np.pi * frequency * time)
            
        elif profile_type == "ramp":
            # 斜坡
            rotation = self.params.rotation_amplitude * time / self.params.duration
            
        elif profile_type == "random":
            # 随机旋转（带限）
            from scipy import signal
            rotation = np.random.randn(len(time)) * self.params.rotation_amplitude
            b, a = signal.butter(4, 0.1, 'low')
            rotation = signal.filtfilt(b, a, rotation)
            
        else:
            raise ValueError(f"未知的旋转剖面类型: {profile_type}")
            
        return rotation
    
    def add_noise(self, signal: np.ndarray, noise_type: str = "white") -> np.ndarray:
        """添加噪声"""
        if not self.params.noise_enabled:
            return signal
            
        if noise_type == "white":
            noise = np.random.randn(len(signal)) * 1e-3
        elif noise_type == "flicker":
            # 1/f噪声
            noise = self._generate_flicker_noise(len(signal))
        elif noise_type == "brownian":
            # 布朗噪声
            noise = np.cumsum(np.random.randn(len(signal))) * 1e-7
        else:
            noise = np.zeros_like(signal)
            
        return signal + noise
    
    def _generate_flicker_noise(self, n_samples: int) -> np.ndarray:
        """生成1/f噪声"""
        # 使用Voss算法
        from scipy import fftpack
        
        n = n_samples
        f = np.arange(1, n//2 + 1)
        psd = 1 / f
        phase = np.random.uniform(0, 2*np.pi, len(f))
        
        # 创建对称频谱
        spectrum = np.zeros(n, dtype=complex)
        spectrum[1:n//2 + 1] = np.sqrt(psd) * np.exp(1j * phase)
        # 只赋值到n-1，确保长度匹配
        spectrum[n//2 + 1:n] = np.conj(spectrum[1:n//2][::-1])
        
        noise = np.real(fftpack.ifft(spectrum))
        noise = noise / np.std(noise) * 1e-7  # 归一化
        
        return noise
    
    def simulate(self, rotation_profile: Optional[np.ndarray] = None) -> Dict:
        """执行系统仿真"""
        print("开始系统仿真...")
        
        # 生成或使用提供的旋转剖面
        if rotation_profile is None:
            rotation = self.generate_rotation_profile()
        else:
            rotation = rotation_profile
            if self.time_vector is None:
                n_samples = len(rotation_profile)
                self.time_vector = np.linspace(0, self.params.duration, n_samples)
        
        # 计算萨格纳克频移
        frequency_shift = self.sagnac.frequency_shift(rotation)
        
        # 添加噪声
        if self.params.noise_enabled:
            frequency_shift = self.add_noise(frequency_shift, "white")
            frequency_shift = self.add_noise(frequency_shift, "flicker")
        
        # 仿真控制环路
        disturbances = {
            "frequency_lock": frequency_shift[:1000],  # 示例
            "dither_control": frequency_shift[:1000]
        }
        control_results = self.control_system.simulate(disturbances, self.time_vector[:1000])
        
        # 计算输出信号
        beat_frequency = self.sagnac.beat_frequency(rotation)
        phase_output = self.sagnac.phase_shift(rotation, 1/self.params.sample_rate)
        
        # 累积相位（模拟计数器输出）
        accumulated_phase = np.cumsum(2 * np.pi * beat_frequency) / self.params.sample_rate
        
        # 误差预算分析
        mc_results = self.error_budget.monte_carlo_analysis(1000)
        sensitivities = self.error_budget.sensitivity_analysis()
        
        # 存储结果
        self.results = {
            'time': self.time_vector,
            'rotation_rate': rotation,
            'frequency_shift': frequency_shift,
            'beat_frequency': beat_frequency,
            'phase_output': phase_output,
            'accumulated_phase': accumulated_phase,
            'control_results': control_results,
            'error_budget': {
                'monte_carlo': mc_results,
                'sensitivities': sensitivities,
                'rss_error': self.error_budget.rss_error()
            }
        }
        
        print("系统仿真完成!")
        return self.results
    
    def calculate_performance_metrics(self) -> Dict:
        """计算性能指标"""
        if not self.results:
            raise ValueError("请先运行仿真")
            
        rotation = self.results['rotation_rate']
        time = self.results['time']
        
        # 计算零偏稳定性（Allan方差）
        allan_dev = self._calculate_allan_variance(rotation, time)
        
        # 计算标度因数非线性度
        scale_factor_error = self._calculate_scale_factor_error()
        
        # 计算带宽
        bandwidth = self._estimate_bandwidth()
        
        metrics = {
            'bias_stability': allan_dev.get('min', 0),
            'angle_random_walk': allan_dev.get('slope', 0),
            'scale_factor_nonlinearity': scale_factor_error,
            'bandwidth': bandwidth,
            'noise_floor': np.std(rotation[rotation < np.percentile(rotation, 10)]),
            'dynamic_range': np.max(np.abs(rotation)),
            'linearity_error': np.polyfit(time, rotation, 1)[1]  # 线性拟合残差
        }
        
        return metrics
    
    def _calculate_allan_variance(self, signal: np.ndarray, time: np.ndarray) -> Dict:
        """计算Allan方差"""
        from scipy import signal as sp_signal
        
        # 简化实现
        tau = np.logspace(-3, 0, 50)  # 相关时间
        allan_var = np.zeros_like(tau)
        
        for i, t in enumerate(tau):
            n_avg = int(t / (time[1] - time[0]))
            if n_avg > len(signal) // 2:
                allan_var[i] = np.nan
                continue
                
            # 分段平均
            n_segments = len(signal) // n_avg
            segments = signal[:n_segments * n_avg].reshape(n_segments, n_avg)
            means = np.mean(segments, axis=1)
            
            # 计算Allan方差
            if len(means) > 1:
                allan_var[i] = 0.5 * np.mean((means[1:] - means[:-1])**2)
            else:
                allan_var[i] = np.nan
        
        return {
            'tau': tau,
            'allan_variance': allan_var,
            'min': np.nanmin(np.sqrt(allan_var))
        }
    
    def _calculate_scale_factor_error(self) -> float:
        """计算标度因数误差"""
        # 简化实现
        rotation = self.results['rotation_rate']
        phase = self.results['accumulated_phase']
        
        # 线性拟合
        coeffs = np.polyfit(rotation, phase, 1)
        predicted = np.polyval(coeffs, rotation)
        residuals = phase - predicted
        
        # 非线性度（最大相对误差）
        max_error = np.max(np.abs(residuals)) / (np.max(phase) - np.min(phase)) * 100
        
        return max_error
    
    def _estimate_bandwidth(self) -> float:
        """估计带宽"""
        # 频率响应分析
        from scipy import signal
        
        rotation = self.results['rotation_rate']
        output = self.results['phase_output']
        
        # 计算频率响应
        f, Pxx = signal.welch(rotation, self.params.sample_rate)
        _, Pyy = signal.welch(output, self.params.sample_rate)
        
        # 找到-3dB点
        coherence = np.sqrt(Pyy / Pxx)
        idx_3db = np.where(coherence < np.max(coherence) / np.sqrt(2))[0]
        
        if len(idx_3db) > 0:
            bandwidth = f[idx_3db[0]]
        else:
            bandwidth = f[-1]
            
        return bandwidth
    
    def plot_results(self, save_path: Optional[str] = None):
        """绘制仿真结果"""
        if not self.results:
            raise ValueError("请先运行仿真")
            
        fig, axes = plt.subplots(3, 2, figsize=(15, 12))
        
        # 1. 旋转速率
        ax = axes[0, 0]
        ax.plot(self.results['time'], self.results['rotation_rate'])
        ax.set_xlabel('时间 (s)')
        ax.set_ylabel('旋转速率 (rad/s)')
        ax.set_title('输入旋转速率')
        ax.grid(True)
        
        # 2. 拍频信号
        ax = axes[0, 1]
        ax.plot(self.results['time'][:1000], self.results['beat_frequency'][:1000])
        ax.set_xlabel('时间 (s)')
        ax.set_ylabel('拍频 (Hz)')
        ax.set_title('拍频信号')
        ax.grid(True)
        
        # 3. 累积相位
        ax = axes[1, 0]
        ax.plot(self.results['time'], self.results['accumulated_phase'])
        ax.set_xlabel('时间 (s)')
        ax.set_ylabel('累积相位 (rad)')
        ax.set_title('输出相位')
        ax.grid(True)
        
        # 4. Allan方差
        ax = axes[1, 1]
        if 'error_budget' in self.results:
            mc_results = self.results['error_budget']['monte_carlo']
            ax.hist(mc_results['total_error'], bins=50, alpha=0.7)
            ax.set_xlabel('总误差')
            ax.set_ylabel('频率')
            ax.set_title('误差分布')
            ax.grid(True)
        
        # 5. 灵敏度分析
        ax = axes[2, 0]
        if 'error_budget' in self.results:
            sensitivities = self.results['error_budget']['sensitivities']
            names = list(sensitivities.keys())
            values = list(sensitivities.values())
            
            ax.barh(names, values)
            ax.set_xlabel('贡献度 (%)')
            ax.set_title('误差源灵敏度分析')
            ax.grid(True)
        
        # 6. 控制信号
        ax = axes[2, 1]
        if 'control_results' in self.results:
            for name, result in self.results['control_results'].items():
                if 'control_signal' in result:
                    ax.plot(result['time'], result['control_signal'], label=name)
            ax.set_xlabel('时间 (s)')
            ax.set_ylabel('控制信号')
            ax.set_title('控制环路输出')
            ax.legend()
            ax.grid(True)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"图形已保存至: {save_path}")
            
        plt.show()