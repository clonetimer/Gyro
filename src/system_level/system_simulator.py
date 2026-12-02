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
    noise_level: float = 0.5  # 0.1–1.0, scales modeled stochastic noise
    laser_wavelength: float = 632.8e-9  # m, mapped from laser_gyro config
    cavity_length: float = 0.15  # m
    cavity_area: float = 0.028  # m^2
    cavity_perimeter: float = 0.6  # m
    cavity_finesse: float = 1000.0

class FaultInjectionStream:
    """Stateful chunk processor for the system simulator's existing fault modes.

    The caller supplies the baseline error samples in chronological order.
    Random fault terms use one persistent RNG so chunk boundaries do not alter
    the generated sequence. The amplifier-offset mode accumulates pre-fault
    baseline statistics across chunks before applying the offset.
    """

    RANDOM_FAULT_SCALE = {
        "optical_imperfection": 2.0,
        "detector_noise": 3.0,
        "cavity_leak": 2.5,
        "mirror_loss": 1.5,
        "electrode_short": 4.0,
        "control_loop_failure": 3.5,
    }

    def __init__(
        self,
        time_axis: Optional[np.ndarray],
        fault_config: Dict,
        adjusted_rss_error: float,
        seed: Optional[int] = None,
        total_samples: Optional[int] = None,
        duration: Optional[float] = None,
        sample_period: Optional[float] = None,
    ):
        if time_axis is not None:
            self.time_axis = np.asarray(time_axis, dtype=float)
            if self.time_axis.ndim != 1 or self.time_axis.size < 2:
                raise ValueError("time_axis 必须是一维且至少包含 2 个采样点")
            if not np.all(np.isfinite(self.time_axis)) or np.any(np.diff(self.time_axis) <= 0):
                raise ValueError("time_axis 必须有限且严格递增")
            self.total_samples = int(self.time_axis.size)
            self.time_start = float(self.time_axis[0])
            self.duration = float(self.time_axis[-1] - self.time_axis[0])
        else:
            if total_samples is None or int(total_samples) < 2 or duration is None:
                raise ValueError("无整段 time_axis 时必须提供 total_samples 和 duration")
            self.time_axis = None
            self.total_samples = int(total_samples)
            self.time_start = 0.0
            self.duration = float(duration)
            if not np.isfinite(self.duration) or self.duration <= 0:
                raise ValueError("duration 必须为有限正数")
        if sample_period is not None:
            self.time_step = float(sample_period)
            if not np.isfinite(self.time_step) or self.time_step <= 0:
                raise ValueError("sample_period 必须为有限正数")
        else:
            # Backward-compatible endpoint grid for callers that supply only duration.
            self.time_step = self.duration / (self.total_samples - 1)
        self.fault_type = fault_config.get("fault_type", "none")
        self.severity = float(fault_config.get("fault_severity", 0.5))
        self.injection_time = float(fault_config.get("fault_injection_time", 0.0))
        if self.fault_type not in {"none", *self.RANDOM_FAULT_SCALE, "thermal_drift", "mechanical_vibration", "amplifier_offset"}:
            raise ValueError(f"不支持的故障类型: {self.fault_type}")
        if not np.isfinite(self.severity) or self.severity < 0:
            raise ValueError("fault_severity 必须是有限非负数")
        if not np.isfinite(self.injection_time):
            raise ValueError("fault_injection_time 必须是有限数值")
        if self.time_axis is not None:
            self.injection_index = int(np.searchsorted(self.time_axis, self.injection_time, side="left"))
        else:
            self.injection_index = min(self.total_samples, max(0, int(np.ceil(self.injection_time / self.time_step))))
            while self.injection_index > 0 and self._time_at(self.injection_index - 1) >= self.injection_time:
                self.injection_index -= 1
            while self.injection_index < self.total_samples and self._time_at(self.injection_index) < self.injection_time:
                self.injection_index += 1
        self.adjusted_rss_error = float(adjusted_rss_error)
        self.rng = np.random.default_rng(seed)
        self.random_fault_scale = (
            self.adjusted_rss_error * self.severity * self.RANDOM_FAULT_SCALE[self.fault_type]
            if self.fault_type in self.RANDOM_FAULT_SCALE else 0.0
        )
        self.processed_samples = 0
        self.pre_fault_sum = 0.0
        self.pre_fault_count = 0

    def _time_at(self, index: int) -> float:
        if self.time_axis is not None:
            return float(self.time_axis[index])
        return self.time_start + index * self.time_step

    def _time_chunk(self, start: int, end: int) -> np.ndarray:
        if self.time_axis is not None:
            return self.time_axis[start:end]
        return self.time_start + np.arange(start, end, dtype=float) * self.time_step

    def apply_chunk(self, baseline_error_chunk: np.ndarray) -> np.ndarray:
        """Apply fault contribution to the next sequential baseline-error chunk."""
        baseline = np.asarray(baseline_error_chunk, dtype=float)
        if baseline.ndim != 1 or baseline.size == 0:
            raise ValueError("baseline_error_chunk 必须是一维非空数组")
        start = self.processed_samples
        end = start + baseline.size
        if end > self.total_samples:
            raise ValueError("故障分块超过时间轴长度")

        indices = np.arange(start, end)
        pre_fault = indices < self.injection_index
        if np.any(pre_fault):
            self.pre_fault_sum += float(np.sum(baseline[pre_fault]))
            self.pre_fault_count += int(np.count_nonzero(pre_fault))

        output = baseline.copy()
        active = ~pre_fault
        if self.fault_type in self.RANDOM_FAULT_SCALE:
            perturbation = self.rng.normal(0.0, self.random_fault_scale, baseline.size)
            if np.any(active):
                output[active] += perturbation[active]
        elif np.any(active) and self.fault_type != "none":
            if self.fault_type == "amplifier_offset":
                mean_pre_fault = (
                    self.pre_fault_sum / self.pre_fault_count
                    if self.pre_fault_count else 0.0
                )
                output[active] += mean_pre_fault * self.severity * 5.0
            elif self.fault_type == "thermal_drift":
                ramp = (
                    indices / max(self.total_samples - 1, 1)
                ) * self.adjusted_rss_error * self.severity * 4.0
                output[active] += ramp[active]
            elif self.fault_type == "mechanical_vibration":
                vibration = (
                    np.sin(2 * np.pi * 10.0 * self._time_chunk(start, end))
                    * self.adjusted_rss_error * self.severity * 3.0
                )
                output[active] += vibration[active]

        self.processed_samples = end
        return output

class PinkNoiseStream:
    """Stateful Voss-McCartney pink-noise generator with bounded memory.

    The stream is causal and chunk-boundary invariant. It is an incremental
    approximation to a 1/f process, not bitwise-equivalent to the legacy
    whole-record FFT realization used by batch simulate().
    """

    def __init__(self, rng=None, rows: int = 16, amplitude: float = 1e-7):
        if rows < 4:
            raise ValueError("pink-noise rows 至少为 4")
        self.rng = rng if rng is not None else np.random.default_rng()
        self.rows = int(rows)
        self.amplitude = float(amplitude)
        self.values = np.asarray(self.rng.standard_normal(self.rows), dtype=float)
        self.counter = 0
        self.scale = self.amplitude / np.sqrt(self.rows)

    def generate(self, n_samples: int) -> np.ndarray:
        if n_samples < 0:
            raise ValueError("n_samples 不能为负数")
        output = np.empty(int(n_samples), dtype=float)
        for index in range(int(n_samples)):
            self.counter += 1
            trailing = (self.counter & -self.counter).bit_length() - 1
            row = min(trailing, self.rows - 1)
            self.values[row] = self.rng.standard_normal()
            output[index] = np.sum(self.values) * self.scale
        return output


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
            length=self.params.cavity_length,
            perimeter=self.params.cavity_perimeter,
            area=self.params.cavity_area,
            wavelength=self.params.laser_wavelength,
            finesse=self.params.cavity_finesse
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
            
    def _rotation_profile_chunk(self, start: int, stop: int, total: int,
                                profile_type: Optional[str] = None) -> Tuple[np.ndarray, np.ndarray]:
        """Generate one deterministic input/time chunk without allocating a full record."""
        profile_type = profile_type or self.params.rotation_profile
        if total < 2 or start < 0 or stop < start or stop > total:
            raise ValueError("旋转剖面分块索引无效")
        # duration is the nominal record length; N=floor(duration*Fs)
        # samples occupy [0, duration) with uniform spacing 1/Fs.
        time = np.arange(start, stop, dtype=float) / float(self.params.sample_rate)
        amplitude = float(self.params.rotation_amplitude)
        if profile_type == "step":
            rotation = np.where(time >= float(self.params.duration) / 3.0, amplitude, 0.0)
        elif profile_type == "sine":
            rotation = amplitude * np.sin(2 * np.pi * time)
        elif profile_type == "ramp":
            rotation = amplitude * time / float(self.params.duration)
        else:
            raise ValueError(
                f"旋转剖面 {profile_type!r} 不支持有界分块生成；random 保留整段滤波路径"
            )
        return time, np.asarray(rotation, dtype=float)

    def iter_rotation_profile_chunks(self, chunk_size: int = 50000,
                                     profile_type: Optional[str] = None,
                                     total_samples: Optional[int] = None):
        """Yield deterministic step/sine/ramp inputs in bounded chunks.

        The random profile deliberately remains on the legacy whole-record
        filtfilt path because independently filtering chunks changes edge
        transients and is not scientifically equivalent.
        """
        if chunk_size < 1:
            raise ValueError("chunk_size 必须大于 0")
        selected = profile_type or self.params.rotation_profile
        total = int(
            total_samples if total_samples is not None
            else self.params.duration * self.params.sample_rate
        )
        if total < 2:
            raise ValueError("仿真采样点数必须至少为 2")
        if selected == "random":
            raise ValueError(
                "random 旋转剖面依赖整段 filtfilt；为避免伪装成有界内存，"
                "分步模式暂不支持该剖面，请改用 step/sine/ramp 或快速仿真"
            )
        for start in range(0, total, chunk_size):
            stop = min(start + chunk_size, total)
            yield self._rotation_profile_chunk(start, stop, total, selected)

    def generate_rotation_profile(self, profile_type: str = None) -> np.ndarray:
        """Generate the legacy full-record profile for batch simulation."""
        if profile_type is None:
            profile_type = self.params.rotation_profile
        n_samples = int(self.params.duration * self.params.sample_rate)
        if profile_type == "random":
            time = np.arange(n_samples, dtype=float) / float(self.params.sample_rate)
            from scipy import signal
            rotation = np.random.randn(len(time)) * self.params.rotation_amplitude
            b, a = signal.butter(4, 0.1, 'low')
            rotation = signal.filtfilt(b, a, rotation)
            self.time_vector = time
            return rotation
        chunks = list(self.iter_rotation_profile_chunks(
            chunk_size=max(n_samples, 1), profile_type=profile_type
        ))
        if not chunks:
            raise ValueError("仿真采样点数必须至少为 2")
        self.time_vector = np.concatenate([item[0] for item in chunks])
        return np.concatenate([item[1] for item in chunks])
    
    def add_noise(
        self, signal: np.ndarray, noise_type: str = "white", rng=None
    ) -> np.ndarray:
        """添加噪声；可注入 Generator，保持旧调用兼容。"""
        random_source = rng if rng is not None else np.random
        if not self.params.noise_enabled:
            return signal
            
        noise_scale = float(self.params.noise_level)
        if noise_type == "white":
            noise = random_source.standard_normal(len(signal)) * 1e-3 * noise_scale
        elif noise_type == "flicker":
            # 1/f噪声
            noise = self._generate_flicker_noise(len(signal), rng=rng) * noise_scale
        elif noise_type == "brownian":
            # 布朗噪声
            noise = np.cumsum(random_source.standard_normal(len(signal))) * 1e-7 * noise_scale
        else:
            noise = np.zeros_like(signal)
            
        return signal + noise
    
    def _generate_flicker_noise(self, n_samples: int, rng=None) -> np.ndarray:
        """生成1/f噪声；可注入 RNG 以支持可复现的分块实验。"""
        # 使用Voss算法
        # NumPy FFT keeps the 1/f generator independent of SciPy.
        
        n = n_samples
        f = np.arange(1, n//2 + 1)
        psd = 1 / f
        random_source = rng if rng is not None else np.random
        phase = random_source.uniform(0, 2*np.pi, len(f))
        
        # 创建对称频谱
        spectrum = np.zeros(n, dtype=complex)
        spectrum[1:n//2 + 1] = np.sqrt(psd) * np.exp(1j * phase)
        # 只赋值到n-1，确保长度匹配
        # For odd record lengths there is no Nyquist bin; include the
        # highest positive-frequency bin in the mirrored half.
        mirror_stop = (n + 1) // 2
        spectrum[n//2 + 1:n] = np.conj(spectrum[1:mirror_stop][::-1])
        
        noise = np.real(np.fft.ifft(spectrum))
        noise = noise / np.std(noise) * 1e-7  # 归一化
        
        return noise
    
    def iter_ideal_signal_chunks(
        self,
        rotation_profile: Optional[np.ndarray] = None,
        chunk_size: int = 50000,
    ):
        """Yield the deterministic Sagnac signal path in bounded time chunks.

        This is the first incremental kernel primitive, not yet the complete
        system simulator: stochastic noise, fault injection, control-loop
        dynamics and Monte-Carlo error-budget finalization remain in simulate().
        Keeping this boundary explicit prevents the workbench from presenting
        a partial signal path as a fully integrated real-time physical model.
        """
        if chunk_size < 1:
            raise ValueError("chunk_size 必须大于 0")

        if rotation_profile is None:
            rotation = self.generate_rotation_profile()
        else:
            rotation = np.asarray(rotation_profile, dtype=float)
            if rotation.ndim != 1 or rotation.size < 2:
                raise ValueError("rotation_profile 必须是一维且至少包含 2 个采样点")
            if not np.all(np.isfinite(rotation)):
                raise ValueError("rotation_profile 必须全部为有限数值")
            self.time_vector = np.arange(rotation.size, dtype=float) / float(self.params.sample_rate)

        time_axis = self.time_vector
        cumulative_phase = 0.0
        for start in range(0, rotation.size, chunk_size):
            end = min(start + chunk_size, rotation.size)
            rotation_chunk = rotation[start:end]
            beat_chunk = self.sagnac.beat_frequency(rotation_chunk)
            frequency_chunk = self.sagnac.frequency_shift(rotation_chunk)
            phase_chunk = self.sagnac.phase_shift(
                rotation_chunk, 1 / self.params.sample_rate
            )
            phase_increments = 2 * np.pi * beat_chunk / self.params.sample_rate
            accumulated_chunk = np.cumsum(phase_increments) + cumulative_phase
            if accumulated_chunk.size:
                cumulative_phase = float(accumulated_chunk[-1])

            yield {
                "time": time_axis[start:end],
                "rotation_rate": rotation_chunk,
                "frequency_shift": frequency_chunk,
                "beat_frequency": beat_chunk,
                "phase_output": phase_chunk,
                "accumulated_phase": accumulated_chunk,
            }

    def iter_noisy_signal_chunks(
        self,
        rotation_profile: Optional[np.ndarray] = None,
        chunk_size: int = 50000,
        seed: Optional[int] = None,
        include_brownian: bool = False,
        sample_count: Optional[int] = None,
    ):
        """Yield Sagnac chunks with bounded-state stochastic noise.

        White and Brownian increments are drawn per chunk from independent RNG
        substreams. Flicker noise uses a stateful Voss-McCartney pink-noise
        approximation whose state is O(rows), independent of record length.
        Its seeded realization is invariant to chunk boundaries, but is not
        bitwise-equivalent to the legacy whole-record FFT flicker realization
        used by batch simulate(). Brownian remains opt-in to preserve the
        default batch model semantics.

        This remains an incremental signal/noise primitive, not the complete
        system simulator (control, fault and error-budget states are separate).
        """
        if chunk_size < 1:
            raise ValueError("chunk_size 必须大于 0")

        # Deterministic step/sine/ramp inputs are generated lazily per chunk.
        # An explicitly supplied ndarray remains supported for existing callers.
        if rotation_profile is None:
            total_samples = int(
                sample_count if sample_count is not None
                else self.params.duration * self.params.sample_rate
            )
            if total_samples < 2:
                raise ValueError("仿真采样点数必须至少为 2")
            input_chunks = self.iter_rotation_profile_chunks(
                chunk_size=chunk_size, total_samples=total_samples
            )
            self.time_vector = None
        else:
            rotation = np.asarray(rotation_profile, dtype=float)
            if rotation.ndim != 1 or rotation.size < 2:
                raise ValueError("rotation_profile 必须是一维且至少包含 2 个采样点")
            if not np.all(np.isfinite(rotation)):
                raise ValueError("rotation_profile 必须全部为有限数值")
            total_samples = int(rotation.size)
            self.time_vector = None
            def supplied_chunks():
                for offset in range(0, total_samples, chunk_size):
                    end = min(offset + chunk_size, total_samples)
                    times = np.arange(offset, end, dtype=float) / float(self.params.sample_rate)
                    yield times, rotation[offset:end]
            input_chunks = supplied_chunks()

        if seed is None:
            white_rng = pink_rng = brownian_rng = np.random
        else:
            white_seed, pink_seed, brownian_seed = np.random.SeedSequence(seed).spawn(3)
            white_rng = np.random.default_rng(white_seed)
            pink_rng = np.random.default_rng(pink_seed)
            brownian_rng = np.random.default_rng(brownian_seed)
        noise_enabled = bool(self.params.noise_enabled)
        noise_scale = float(getattr(self.params, "noise_level", 0.5))
        # Independent named substreams make each process invariant to chunk
        # boundaries. PinkNoiseStream retains only octave rows and RNG state.
        pink_stream = (
            PinkNoiseStream(rng=pink_rng, amplitude=1e-7)
            if noise_enabled else None
        )
        brownian_state = 0.0

        for time_chunk, ideal in input_chunks:
            chunk_length = len(ideal)
            frequency = self.sagnac.frequency_shift(ideal)
            if noise_enabled:
                white = white_rng.standard_normal(chunk_length) * 1e-3 * noise_scale
                flicker = pink_stream.generate(chunk_length) * noise_scale
                if include_brownian:
                    brownian_increments = brownian_rng.standard_normal(chunk_length) * 1e-7 * noise_scale
                    brownian = np.cumsum(brownian_increments) + brownian_state
                    if brownian.size:
                        brownian_state = float(brownian[-1])
                else:
                    brownian = np.zeros(chunk_length, dtype=float)
                noisy_frequency = frequency + white + flicker + brownian
            else:
                white = np.zeros(chunk_length, dtype=float)
                flicker = np.zeros(chunk_length, dtype=float)
                brownian = np.zeros(chunk_length, dtype=float)
                noisy_frequency = frequency.copy()

            yield {
                "time": time_chunk,
                "rotation_rate": ideal,
                "frequency_shift": frequency,
                "beat_frequency": self.sagnac.beat_frequency(ideal),
                "white_noise": white,
                "flicker_noise": flicker,
                "brownian_noise": brownian,
                "noisy_frequency_shift": noisy_frequency,
            }

    def simulate(
        self,
        rotation_profile: Optional[np.ndarray] = None,
        seed: Optional[int] = None,
    ) -> Dict:
        """执行系统仿真；seed 可选，用于配对随机工况复现。"""
        if seed is None:
            noise_rng = phase_rng = fault_rng = mc_rng = np.random
            mc_seed = None
        else:
            from .random_streams import component_generators
            streams = component_generators(seed)
            noise_rng = streams["signal_noise"]
            phase_rng = streams["phase_error"]
            fault_rng = streams["fault_injection"]
            mc_rng = None
            from .random_streams import derive_component_seeds
            mc_seed = derive_component_seeds(seed)["monte_carlo"]
        print("开始系统仿真...")
        
        # 生成或使用提供的旋转剖面
        if rotation_profile is None:
            rotation = self.generate_rotation_profile()
        else:
            rotation = rotation_profile
            if self.time_vector is None:
                n_samples = len(rotation_profile)
                self.time_vector = np.arange(n_samples, dtype=float) / float(self.params.sample_rate)
        
        # 计算萨格纳克频移
        frequency_shift = self.sagnac.frequency_shift(rotation)
        
        # 添加噪声
        if self.params.noise_enabled:
            frequency_shift = self.add_noise(frequency_shift, "white", rng=noise_rng)
            frequency_shift = self.add_noise(frequency_shift, "flicker", rng=noise_rng)
        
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
        mc_results = (
            self.error_budget.monte_carlo_analysis(1000, rng=mc_rng)
            if seed is None else
            self.error_budget.monte_carlo_analysis(1000, seed=mc_seed)
        )
        sensitivities = self.error_budget.sensitivity_analysis()
        
        # 应用误差源到相位输出
        # 计算RSS误差
        rss_error = self.error_budget.rss_error()
        
        # 获取萨格纳克灵敏度，考虑谐振腔精细度
        sensitivity = self.sagnac.sensitivity(shot_noise_limit=False)
        
        # 根据灵敏度调整误差信号幅度
        # 精细度越低，灵敏度越低，误差越大
        adjusted_rss_error = rss_error * (1.0 + (1000 - self.sagnac.cavity.finesse) / 1000)
        
        # 生成误差信号
        error_signal = phase_rng.normal(0, adjusted_rss_error, len(accumulated_phase))
        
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
                        optical_error = fault_rng.normal(0, adjusted_rss_error * fault_severity * 2, len(accumulated_phase))
                        error_signal[injection_index:] += optical_error[injection_index:]
                    elif fault_type == 'detector_noise':
                        # 探测器噪声：增加高频噪声
                        detector_noise = fault_rng.normal(0, adjusted_rss_error * fault_severity * 3, len(accumulated_phase))
                        error_signal[injection_index:] += detector_noise[injection_index:]
                    elif fault_type == 'amplifier_offset':
                        # 放大器偏移：添加直流偏移
                        offset = np.mean(error_signal[:injection_index]) * fault_severity * 5
                        error_signal[injection_index:] += offset
                    elif fault_type == 'thermal_drift':
                        # 热漂移：随时间变化的漂移
                        drift = np.linspace(0, adjusted_rss_error * fault_severity * 4, len(accumulated_phase))
                        error_signal[injection_index:] += drift[injection_index:]
                    elif fault_type == 'mechanical_vibration':
                        # 机械振动：正弦振动
                        vibration_freq = 10.0  # 10Hz振动
                        vibration = np.sin(2 * np.pi * vibration_freq * self.time_vector) * adjusted_rss_error * fault_severity * 3
                        error_signal[injection_index:] += vibration[injection_index:]
                    elif fault_type == 'cavity_leak':
                        # 谐振腔漏气：增加相位噪声
                        cavity_error = fault_rng.normal(0, adjusted_rss_error * fault_severity * 2.5, len(accumulated_phase))
                        error_signal[injection_index:] += cavity_error[injection_index:]
                    elif fault_type == 'mirror_loss':
                        # 反射镜损耗：降低信号幅度（通过增加误差实现）
                        mirror_loss = fault_rng.normal(0, adjusted_rss_error * fault_severity * 1.5, len(accumulated_phase))
                        error_signal[injection_index:] += mirror_loss[injection_index:]
                    elif fault_type == 'electrode_short':
                        # 电极短路：增加大的随机误差
                        electrode_error = fault_rng.normal(0, adjusted_rss_error * fault_severity * 4, len(accumulated_phase))
                        error_signal[injection_index:] += electrode_error[injection_index:]
                    elif fault_type == 'control_loop_failure':
                        # 控制环路故障：增加控制误差
                        control_error = fault_rng.normal(0, adjusted_rss_error * fault_severity * 3.5, len(accumulated_phase))
                        error_signal[injection_index:] += control_error[injection_index:]
        
        # 应用误差到输出
        corrupted_phase = accumulated_phase + error_signal
        corrupted_phase_output = phase_output + error_signal[:len(phase_output)]
        
        # 存储结果
        self.results = {
            'time': self.time_vector,
            'rotation_rate': rotation,
            'true_rotation_rate': rotation,  # 真实输入旋转
            'frequency_shift': frequency_shift,
            'beat_frequency': beat_frequency,
            'phase_output': corrupted_phase_output,  # 带误差的相位输出
            'accumulated_phase': corrupted_phase,  # 带误差的累积相位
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
        """计算性能指标"""
        if not self.results:
            raise ValueError("请先运行仿真")
            
        # 使用带误差的累积相位作为性能评估基础
        accumulated_phase = self.results['accumulated_phase']
        time = self.results['time']
        true_rotation = self.results['true_rotation_rate']
        
        # 计算角速度输出（通过相位微分）
        gyro_output = np.gradient(accumulated_phase) * self.params.sample_rate / (2 * np.pi)
        
        # 计算零偏稳定性（Allan方差）
        allan_dev = self._calculate_allan_variance(gyro_output, time)
        
        # 计算标度因数非线性度
        scale_factor_error = self._calculate_scale_factor_error()
        
        # 计算带宽
        bandwidth = self._estimate_bandwidth()
        
        # 计算噪声基底（使用陀螺仪输出的噪声部分）
        # 找到输入旋转接近零的时间段
        zero_rotation_mask = true_rotation < np.percentile(true_rotation, 10)
        noise_floor = np.std(gyro_output[zero_rotation_mask]) if np.any(zero_rotation_mask) else np.nan
        
        metrics = {
            'bias_stability': allan_dev.get('min', 0),
            'angle_random_walk': allan_dev.get('slope', 0),
            'scale_factor_nonlinearity': scale_factor_error,
            'bandwidth': bandwidth,
            'noise_floor': noise_floor,
            'dynamic_range': np.max(np.abs(gyro_output)),
            'linearity_error': np.polyfit(time, gyro_output, 1)[1]  # 线性拟合残差
        }
        
        return metrics
    
    def _calculate_allan_variance(self, signal: np.ndarray, time: np.ndarray) -> Dict:
        """Calculate overlapping Allan deviation for uniformly sampled rate data."""
        from .allan_analysis import overlapping_allan_deviation

        time_values = np.asarray(time, dtype=float)
        if time_values.ndim != 1 or time_values.size != len(signal) or time_values.size < 4:
            raise ValueError("Allan 分析要求时间轴与信号等长且至少 4 个样本")
        intervals = np.diff(time_values)
        if not np.all(np.isfinite(intervals)) or np.any(intervals <= 0):
            raise ValueError("Allan 分析时间轴必须有限且严格递增")
        dt = float(np.median(intervals))
        if not np.allclose(intervals, dt, rtol=1e-7, atol=max(1e-15, dt * 1e-9)):
            raise ValueError("Allan 分析要求均匀采样时间轴")

        result = overlapping_allan_deviation(signal, dt)
        deviation = result["allan_deviation"]
        finite = deviation[np.isfinite(deviation)]
        result["min"] = float(np.min(finite)) if finite.size else float("nan")
        result["sample_period_s"] = dt
        result["input_kind"] = "rate_samples"
        result["interpretation"] = (
            "overlapping Allan deviation of supplied rate samples; "
            "minimum is not automatically gyro bias stability"
        )
        return result

    def _calculate_scale_factor_error(self) -> float:
        """计算标度因数误差"""
        # 简化实现
        true_rotation = self.results['true_rotation_rate']  # 真实输入旋转
        phase = self.results['accumulated_phase']  # 带误差的累积相位
        
        # 线性拟合
        coeffs = np.polyfit(true_rotation, phase, 1)
        predicted = np.polyval(coeffs, true_rotation)
        residuals = phase - predicted
        
        # 非线性度（最大相对误差）
        phase_range = np.max(phase) - np.min(phase)
        if phase_range > 0:
            max_error = np.max(np.abs(residuals)) / phase_range * 100
        else:
            max_error = 0.0
        
        return max_error
    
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