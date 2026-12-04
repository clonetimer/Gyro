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
    noise_level: float = 1.0
    random_seed: Optional[int] = None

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
            
    def generate_rotation_profile(
        self, profile_type: Optional[str] = None, *, rng: Optional[np.random.Generator] = None
    ) -> np.ndarray:
        """生成旋转剖面"""
        if profile_type is None:
            profile_type = self.params.rotation_profile
            
        n_samples = int(self.params.duration * self.params.sample_rate)
        time = np.arange(n_samples) / self.params.sample_rate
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
            rng = rng if rng is not None else np.random.default_rng(self.params.random_seed)
            rotation = rng.normal(0, self.params.rotation_amplitude, len(time))
            b, a = signal.butter(4, 0.1, 'low')
            rotation = signal.filtfilt(b, a, rotation)
            
        else:
            raise ValueError(f"未知的旋转剖面类型: {profile_type}")
            
        return rotation
    
    def add_noise(
        self, signal: np.ndarray, noise_type: str = "white", *,
        rng: Optional[np.random.Generator] = None,
    ) -> np.ndarray:
        """按配置幅度为频移添加噪声。"""
        if not self.params.noise_enabled or self.params.noise_level == 0:
            return signal

        rng = rng if rng is not None else np.random.default_rng(self.params.random_seed)
        if noise_type == "white":
            noise = rng.normal(0, 1e-3, len(signal))
        elif noise_type == "flicker":
            noise = self._generate_flicker_noise(len(signal), rng)
        elif noise_type == "brownian":
            noise = np.cumsum(rng.standard_normal(len(signal))) * 1e-7
        else:
            noise = np.zeros_like(signal)

        return signal + self.params.noise_level * noise

    def _generate_flicker_noise(self, n_samples: int, rng: np.random.Generator) -> np.ndarray:
        """生成具有 1/f 功率谱的实值噪声。"""
        if n_samples < 2:
            return np.zeros(n_samples)

        frequency_bins = np.arange(1, n_samples // 2 + 1)
        phase = rng.uniform(0, 2 * np.pi, len(frequency_bins))
        spectrum = np.r_[0, np.exp(1j * phase) / np.sqrt(frequency_bins)]
        noise = np.fft.irfft(spectrum, n=n_samples)
        return noise * (1e-7 / np.std(noise))

    def simulate(self, rotation_profile: Optional[np.ndarray] = None) -> Dict:
        """执行系统仿真。"""
        print("开始系统仿真...")
        if not np.isfinite(self.params.noise_level) or self.params.noise_level < 0:
            raise ValueError("噪声水平必须为非负有限数值")

        rng = np.random.default_rng(self.params.random_seed)
        if rotation_profile is None:
            rotation = self.generate_rotation_profile(rng=rng)
        else:
            rotation = np.asarray(rotation_profile, dtype=float)
            self.time_vector = np.arange(len(rotation)) / self.params.sample_rate

        rss_error = self.error_budget.rss_error()
        finesse_correction = max(0.0, 1.0 + (1000 - self.sagnac.cavity.finesse) / 1000)
        adjusted_rss_error = rss_error * finesse_correction
        error_signal = np.zeros_like(rotation)
        if self.params.noise_enabled and self.params.noise_level > 0:
            error_signal = rng.normal(0, adjusted_rss_error * self.params.noise_level, len(rotation))

        # 动态故障注入逻辑
        # 检查是否有外部传递的故障配置
        if hasattr(self, 'fault_config'):
            fault_config = self.fault_config
            fault_type = fault_config.get('fault_type', 'none')
            fault_severity = fault_config.get('fault_severity', 0.5)
            fault_injection_time = fault_config.get('fault_injection_time', 0.0)
            
            if fault_type != 'none':
                # 找到故障注入时间点的索引
                injection_index = np.where(self.time_vector >= fault_injection_time)[0]
                if len(injection_index) > 0:
                    injection_index = injection_index[0]
                    
                    # 根据故障类型调整误差信号
                    if fault_type == 'optical_imperfection':
                        # 光学缺陷：增加相位误差
                        optical_error = rng.normal(0, adjusted_rss_error * fault_severity * 2, len(rotation))
                        error_signal[injection_index:] += optical_error[injection_index:]
                    elif fault_type == 'detector_noise':
                        # 探测器噪声：增加高频噪声
                        detector_noise = rng.normal(0, adjusted_rss_error * fault_severity * 3, len(rotation))
                        error_signal[injection_index:] += detector_noise[injection_index:]
                    elif fault_type == 'amplifier_offset':
                        # 放大器偏移：添加直流偏移
                        offset = adjusted_rss_error * fault_severity * 5
                        error_signal[injection_index:] += offset
                    elif fault_type == 'thermal_drift':
                        # 热漂移：随时间变化的漂移
                        drift = np.linspace(0, adjusted_rss_error * fault_severity * 4, len(rotation))
                        error_signal[injection_index:] += drift[injection_index:]
                    elif fault_type == 'mechanical_vibration':
                        # 机械振动：正弦振动
                        vibration_freq = 10.0  # 10Hz振动
                        vibration = np.sin(2 * np.pi * vibration_freq * self.time_vector) * adjusted_rss_error * fault_severity * 3
                        error_signal[injection_index:] += vibration[injection_index:]
                    elif fault_type == 'cavity_leak':
                        # 谐振腔漏气：增加相位噪声
                        cavity_error = rng.normal(0, adjusted_rss_error * fault_severity * 2.5, len(rotation))
                        error_signal[injection_index:] += cavity_error[injection_index:]
                    elif fault_type == 'mirror_loss':
                        # 反射镜损耗：降低信号幅度（通过增加误差实现）
                        mirror_loss = rng.normal(0, adjusted_rss_error * fault_severity * 1.5, len(rotation))
                        error_signal[injection_index:] += mirror_loss[injection_index:]
                    elif fault_type == 'electrode_short':
                        # 电极短路：增加大的随机误差
                        electrode_error = rng.normal(0, adjusted_rss_error * fault_severity * 4, len(rotation))
                        error_signal[injection_index:] += electrode_error[injection_index:]
                    elif fault_type == 'control_loop_failure':
                        # 控制环路故障：增加控制误差
                        control_error = rng.normal(0, adjusted_rss_error * fault_severity * 3.5, len(rotation))
                        error_signal[injection_index:] += control_error[injection_index:]
        
        # 角速度误差先转换为频移。拍频、相位和估计角速度共用同一测量信号。
        frequency_shift = self.sagnac.frequency_shift(rotation + error_signal)
        frequency_shift = self.add_noise(frequency_shift, "white", rng=rng)
        frequency_shift = self.add_noise(frequency_shift, "flicker", rng=rng)
        bias_frequency = float(self.sagnac.beat_frequency(0.0))
        scale_factor = self.sagnac.scale_factor()
        beat_frequency = bias_frequency + frequency_shift
        phase_per_hz = 2 * np.pi / self.params.sample_rate
        accumulated_phase = np.cumsum(phase_per_hz * beat_frequency)

        disturbances = {
            "frequency_lock": frequency_shift[:1000],
            "dither_control": frequency_shift[:1000],
        }
        control_results = self.control_system.simulate(disturbances, self.time_vector[:1000])
        mc_results = self.error_budget.monte_carlo_analysis(1000, rng=rng)
        sensitivities = self.error_budget.sensitivity_analysis()

        # 存储结果
        self.results = {
            'time': self.time_vector,
            'rotation_rate': rotation,
            'true_rotation_rate': rotation,  # 真实输入旋转
            'frequency_shift': frequency_shift,
            'beat_frequency': beat_frequency,
            'beat_bias_frequency': bias_frequency,
            'scale_factor_hz_per_rad_s': scale_factor,
            'phase_output': phase_per_hz * frequency_shift,
            'accumulated_phase': accumulated_phase,
            'estimated_rotation_rate': (beat_frequency - bias_frequency) / scale_factor,
            'control_results': control_results,
            'error_budget': {
                'monte_carlo': mc_results,
                'sensitivities': sensitivities,
                'rss_error': rss_error
            }
        }
        
        print("系统仿真完成!")
        return self.results
    
    def calculate_performance_metrics(self) -> Dict:
        """根据角速度测量值和输入参考计算本次试验指标。"""
        if not self.results:
            raise ValueError("请先运行仿真")

        true_rotation = self.results['true_rotation_rate']
        measured_rotation = self.results['estimated_rotation_rate']
        error = measured_rotation - true_rotation
        dt = 1 / self.params.sample_rate
        allan_dev = self._calculate_allan_variance(error, dt)
        linearity_error = self._calculate_linearity_error(true_rotation, measured_rotation)
        zero_rate_error = error[np.abs(true_rotation) <= 1e-12]

        return {
            'bias_stability': allan_dev['min'],
            'allan_min_interval_s': allan_dev['min_interval_s'],
            'allan_max_interval_s': allan_dev['max_interval_s'],
            'angle_random_walk': allan_dev['short_term_random_walk'],
            'scale_factor_nonlinearity': (
                100 * linearity_error / np.ptp(true_rotation) if linearity_error is not None else None
            ),
            'bandwidth': self._estimate_bandwidth(),
            'noise_floor': float(np.std(zero_rate_error)) if len(zero_rate_error) >= 2 else None,
            'dynamic_range': float(np.max(np.abs(measured_rotation))),
            'linearity_error': linearity_error,
        }

    def _calculate_allan_variance(self, error: np.ndarray, dt: float) -> Dict:
        """以非重叠分段计算角速度测量误差的 Allan 方差。"""
        max_samples = len(error) // 2
        if max_samples < 1:
            return dict.fromkeys(('min', 'min_interval_s', 'max_interval_s', 'short_term_random_walk'))

        target_tau = np.logspace(-3, 0, 50)
        bins = np.unique(np.clip(np.rint(target_tau / dt).astype(int), 1, max_samples))
        deviations = []
        for size in bins:
            count = len(error) // size
            means = error[:count * size].reshape(count, size).mean(axis=1)
            deviations.append(np.sqrt(0.5 * np.mean(np.diff(means) ** 2)))

        min_index = int(np.argmin(deviations))
        one_sample_variance = 0.5 * np.mean(np.diff(error) ** 2)
        return {
            'min': float(deviations[min_index]),
            'min_interval_s': float(bins[min_index] * dt),
            'max_interval_s': float(bins[-1] * dt),
            'short_term_random_walk': float(np.sqrt(one_sample_variance * dt)),
        }

    @staticmethod
    def _calculate_linearity_error(reference: np.ndarray, measured: np.ndarray) -> Optional[float]:
        """拟合带截距的标度关系，返回最大角速度残差。"""
        if np.ptp(reference) == 0:
            return None

        # 用归一化输入拟合，避免输入范围很小或有较大固定偏置时的病态。
        normalized = (reference - reference.min()) / np.ptp(reference)
        coefficients = np.polyfit(normalized, measured, 1)
        residual = measured - np.polyval(coefficients, normalized)
        return float(np.max(np.abs(residual)))

    def _estimate_bandwidth(self) -> float:
        """估计带宽"""
        # 使用固定带宽值作为简化实现，实际应用中应使用频率响应分析
        # 基于误差信号计算带宽
        rss_error = self.results['error_budget']['rss_error']
        
        # 根据误差大小调整带宽（故障情况下误差大，带宽降低）
        base_bandwidth = 50000.0  # 基础带宽
        
        # 简单模型：误差越大，带宽越低
        adjusted_bandwidth = base_bandwidth * (1.0 / (1.0 + rss_error * 1e6))
        
        return adjusted_bandwidth
    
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
