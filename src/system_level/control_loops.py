"""
控制环路模型
==========

激光陀螺的控制环路建模，包括稳频环、偏置控制环等。
"""

import numpy as np
from scipy import signal
from scipy.linalg import expm
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import control


def _uniform_sample_rate(time: np.ndarray) -> Optional[float]:
    if time.ndim != 1 or not np.all(np.isfinite(time)):
        raise ValueError("时间轴必须是一维有限序列")
    intervals = np.diff(time)
    if not intervals.size:
        return None
    if intervals[0] <= 0 or not np.allclose(intervals, intervals[0], rtol=1e-8, atol=0):
        raise ValueError("环路仿真要求递增且均匀的时间轴")
    return float(1 / intervals[0])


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
            num = [Kp, Ki] if Kd == 0 else [Kd, Kp, Ki]
            den = [1, 0]
        else:
            num = [Kp] if Kd == 0 else [Kd, Kp]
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
    """以单位积分环节表示调频执行器的线性频率锁定环。"""

    def __init__(self, params: LoopParameters, cavity_freq: float = 4.74e14):
        super().__init__(params)
        self.cavity_freq = cavity_freq
        self.locked = False
        self.error_signal = 0.0
        self.last_error = None
        self.integral_error = 0.0

    def lock(self, measured_freq: float, reference_freq: float, *, dt: Optional[float] = None) -> float:
        """从连续测量逐步计算 PID 调频速率（Hz/s）。"""
        dt = 1 / (10 * self.params.bandwidth) if dt is None else dt
        if not np.isfinite(dt) or dt <= 0:
            raise ValueError("锁频采样间隔须为正的有限数值")
        error = measured_freq - reference_freq
        derivative = 0.0
        if self.last_error is not None:
            self.integral_error += 0.5 * (self.last_error + error) * dt
            derivative = (error - self.last_error) / dt
        self.last_error = error
        self.error_signal = error
        self.locked = abs(error) <= 1.0
        return (self.params.proportional_gain * error
                + self.params.integral_gain * self.integral_error
                + self.params.derivative_gain * derivative)

    def _open_loop_transfer(self):
        p = self.params
        controller_and_plant = control.tf(
            [p.derivative_gain, p.proportional_gain, p.integral_gain], [1, 0, 0],
        )
        return control.minreal(controller_and_plant, verbose=False)

    def frequency_response(self, frequencies: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """给出参考频率到测量频率的闭环幅相响应。"""
        closed_loop = control.feedback(self._open_loop_transfer())
        response = control.frequency_response(closed_loop, 2 * np.pi * frequencies)
        return 20 * np.log10(response.magnitude), np.degrees(response.phase)

    def step_response(self, time: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """给出单位参考频率阶跃响应。"""
        closed_loop = control.feedback(self._open_loop_transfer())
        response = control.step_response(closed_loop, T=time)
        return response.time, response.outputs

    def stability_margins(self) -> Dict[str, float]:
        """基于包含调频执行器的开环频响计算裕度。"""
        gm, pm, phase_crossing, gain_crossing = control.margin(self._open_loop_transfer())
        return {'gain_margin': gm, 'phase_margin': pm,
                'gain_crossover_freq': gain_crossing, 'phase_crossover_freq': phase_crossing}

    def simulate_lock_transient(
        self,
        freq_perturbation: float | np.ndarray,
        duration: float = 0.1,
        *,
        sample_rate: Optional[float] = None,
        target_frequency_hz: Optional[float] = None,
        lock_threshold_hz: float = 1.0,
        lock_hold_s: float = 0.01,
    ) -> Dict:
        """模拟恒定失谐或逐点给定的频率扰动。

        标量扰动使用 duration 和采样率生成时间轴。数组的每个元素对应一个采样点，
        运行时长由数组长度和采样率决定，采样间扰动保持恒定。控制量为样点间的调频速率。
        锁定时刻是通过持稳验证的区间起点，锁定状态从保持时间满足时开始生效。
        """
        rate = float(10 * self.params.bandwidth if sample_rate is None else sample_rate)
        target = float(self.cavity_freq if target_frequency_hz is None else target_frequency_hz)
        kp, ki, kd = self.params.proportional_gain, self.params.integral_gain, self.params.derivative_gain
        gains = np.array([kp, ki, kd], dtype=float)
        if not np.isfinite(rate) or rate <= 0 or not np.isfinite(target):
            raise ValueError("锁频采样率须为正且与目标频率同为有限数值")
        if not np.all(np.isfinite(gains)) or np.any(gains < 0):
            raise ValueError("锁频 PID 增益须为非负有限数值")
        if not np.isfinite(lock_threshold_hz) or lock_threshold_hz <= 0:
            raise ValueError("锁定门限须为正的有限数值")
        if not np.isfinite(lock_hold_s) or lock_hold_s < 0:
            raise ValueError("锁定保持时间须为非负有限数值")

        disturbance = np.asarray(freq_perturbation, dtype=float)
        if disturbance.ndim == 0:
            if not np.isfinite(duration) or duration < 0:
                raise ValueError("锁频仿真时长须为非负有限数值")
            sample_count = int(np.floor(np.nextafter(duration * rate, np.inf))) + 1
            disturbance = np.full(sample_count, disturbance.item())
        if disturbance.ndim != 1 or not len(disturbance) or not np.all(np.isfinite(disturbance)):
            raise ValueError("频率扰动须为有限标量或非空的一维数组")

        samples = np.arange(len(disturbance))
        time = samples / rate
        # e'=-u，z'=e，u=Kp·e+Ki·z+Kd·e'。采样间按恒定扰动精确传播。
        dynamics = np.array([[-kp / (1 + kd), -ki / (1 + kd)], [1.0, 0.0]])
        transition = expm(dynamics / rate)
        freq_error = np.empty_like(time)
        control_signal = np.empty_like(time)
        state = np.array([disturbance[0], 0.0])
        for index, change in enumerate(np.diff(disturbance, prepend=disturbance[0])):
            if index:
                state = transition @ state
                # 理想微分项对跳变的瞬时响应按 (1 + Kd) 缩放误差跳变量。
                state[0] += change / (1 + kd)
            freq_error[index] = state[0]
            control_signal[index] = -dynamics[0] @ state

        within_threshold = np.abs(freq_error) <= lock_threshold_hz
        last_outside = np.maximum.accumulate(np.where(within_threshold, -1, samples))
        elapsed_inside = samples - last_outside - 1
        required_samples = int(np.ceil(np.nextafter(lock_hold_s * rate, -np.inf)))
        locked = within_threshold & (elapsed_inside >= required_samples)
        lock_indices = np.flatnonzero(locked)
        first_confirmation = lock_indices[0] if lock_indices.size else None
        first_entry = last_outside[first_confirmation] + 1 if first_confirmation is not None else None

        self.error_signal = float(freq_error[-1])
        self.locked = bool(locked[-1])
        return {
            'time': time,
            'disturbance_hz': disturbance,
            'target_frequency_hz': target,
            'measured_frequency_hz': target + freq_error,
            'freq_error': freq_error,
            'control_signal': control_signal,
            'locked': locked,
            'sample_rate_hz': rate,
            'lock_threshold_hz': lock_threshold_hz,
            'lock_hold_s': lock_hold_s,
            'lock_time_s': float(time[first_entry]) if first_entry is not None else None,
            'lock_confirmed_time_s': float(time[first_confirmation]) if first_confirmation is not None else None,
            'settled': self.locked,
            'final_error_hz': self.error_signal,
            'peak_abs_error_hz': float(np.max(np.abs(freq_error))),
        }

class DitherControl(ControlLoop):
    """抖动波形和同步解调。低通使用离线零相位滤波。"""

    def __init__(self, params: LoopParameters, dither_freq: float = 500, *, modulation_type: str = "sine"):
        super().__init__(params)
        self.dither_freq = dither_freq
        self.dither_amplitude = 0.0
        self.modulation_type = modulation_type

    def generate_dither_signal(self, time: np.ndarray, amplitude: float) -> np.ndarray:
        """在给定时间点生成以零为中心、单位与幅值一致的抖动。"""
        if not np.isfinite(amplitude) or amplitude < 0:
            raise ValueError("抖动幅值必须为非负有限值")
        if not np.isfinite(self.dither_freq) or self.dither_freq <= 0:
            raise ValueError("抖动频率必须为正有限值")
        time = np.asarray(time, dtype=float)
        if self.modulation_type == "square":
            # A half-cycle boundary takes the new sign. One ULP covers rounding from the time grid.
            half_cycles = np.nextafter((2 * self.dither_freq) * time, np.inf)
            return np.where(np.remainder(half_cycles, 2) < 1, amplitude, -amplitude)
        phase = (2 * np.pi * self.dither_freq) * time
        if self.modulation_type in ("sine", "sinusoidal"):
            return amplitude * np.sin(phase)
        if self.modulation_type == "triangle":
            return amplitude * signal.sawtooth(phase, width=0.5)
        raise ValueError(f"未知的调制类型: {self.modulation_type}")

    def _check_dither_frequency(self, sample_rate: float) -> None:
        if not 0 < self.dither_freq < sample_rate / 2:
            raise ValueError("抖动频率必须低于奈奎斯特频率")

    def _lowpass(self, values: np.ndarray, sample_rate: float) -> np.ndarray:
        cutoff = float(np.mean(self.params.bandwidth))
        if not np.isfinite(sample_rate) or not 0 < cutoff < sample_rate / 2:
            raise ValueError("截止频率必须低于奈奎斯特频率，采样率和截止频率均须为正有限值")
        if values.shape[-1] <= 15:
            raise ValueError("四阶零相位低通滤波至少需要 16 个采样点")
        sections = signal.butter(4, cutoff, "low", fs=sample_rate, output="sos")
        return signal.sosfiltfilt(sections, values)

    def demodulate(self, input_signal: np.ndarray, dither_signal: np.ndarray, *, sample_rate: float) -> np.ndarray:
        """乘同步参考并低通，返回相关量。sample_rate 和截止频率均用 Hz。"""
        measured = np.asarray(input_signal, dtype=float)
        reference = np.asarray(dither_signal, dtype=float)
        if measured.ndim != 1 or measured.shape != reference.shape:
            raise ValueError("解调输入和参考信号必须是一维等长序列")
        return self._lowpass(measured * reference, sample_rate)

    def extract_error_signal(self, demodulated_signal: np.ndarray) -> float:
        """平均同步相关量，作为控制器误差输入。"""
        return float(np.mean(demodulated_signal))

    def simulate_dither_control(self, input_signal: np.ndarray, time: np.ndarray) -> Dict:
        """对等间隔的原始测量执行同步解调。关闭抖动时控制量为零。"""
        time = np.asarray(time, dtype=float)
        sample_rate = _uniform_sample_rate(time)
        if self.dither_amplitude == 0:
            dither_signal = np.zeros_like(time)
            demodulated = np.zeros_like(time)
            error = 0.0
        else:
            if sample_rate is None:
                raise ValueError("启用抖动时至少需要两个时间点")
            self._check_dither_frequency(sample_rate)
            dither_signal = self.generate_dither_signal(time, self.dither_amplitude)
            demodulated = self.demodulate(input_signal, dither_signal, sample_rate=sample_rate)
            error = self.extract_error_signal(demodulated)
        return {
            "time": time,
            "sample_rate": sample_rate,
            "dither_signal": dither_signal,
            "demodulated": demodulated,
            "error": error,
            "control_signal": self.params.proportional_gain * error,
        }

    def simulate_lock_in_demo(self, rotation: np.ndarray, time: np.ndarray, *, amplitude: float,
                              lock_in_threshold: float, noise: np.ndarray | float = 0.0) -> Dict:
        """同一静态锁区、同一读出噪声下，比较打开和关闭抖动的角速率。"""
        time = np.asarray(time, dtype=float)
        rotation = np.asarray(rotation, dtype=float)
        noise = np.asarray(noise, dtype=float)
        if rotation.shape != time.shape or not np.all(np.isfinite(rotation)):
            raise ValueError("真值角速率必须与时间轴等长且取有限值")
        if (noise.ndim != 0 and noise.shape != time.shape) or not np.all(np.isfinite(noise)):
            raise ValueError("读出噪声必须是有限标量或与时间轴等长的有限序列")
        if not np.isfinite(lock_in_threshold) or lock_in_threshold < 0:
            raise ValueError("锁区门限必须为非负有限值")
        sample_rate = _uniform_sample_rate(time)
        if sample_rate is None:
            raise ValueError("抖动演示至少需要两个时间点")
        if amplitude != 0:
            self._check_dither_frequency(sample_rate)
        dither_signal = self.generate_dither_signal(time, amplitude)
        driven_rate = rotation + dither_signal
        # 静态连续死区。读出噪声与抖动开关无关，已知的机械驱动量在读出后扣除。
        raw_no_dither = rotation - np.clip(rotation, -lock_in_threshold, lock_in_threshold) + noise
        raw_dithered = driven_rate - np.clip(driven_rate, -lock_in_threshold, lock_in_threshold) + noise
        no_dither, recovered, demodulated = self._lowpass(
            np.stack([raw_no_dither, raw_dithered - dither_signal, raw_dithered * dither_signal]), sample_rate)
        return {
            "time": time,
            "sample_rate": sample_rate,
            "rotation": rotation,
            "dither_signal": dither_signal,
            "raw_dithered": raw_dithered,
            "no_dither": no_dither,
            "recovered": recovered,
            "demodulated": demodulated,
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
        
    def simulate(self, disturbances: Dict[str, float | np.ndarray], time: np.ndarray) -> Dict:
        """仿真整个控制系统"""
        time = np.asarray(time, dtype=float)
        rate = _uniform_sample_rate(time)
        results = {}
        
        for name, loop in self.loops.items():
            if name in disturbances:
                if isinstance(loop, FrequencyLockLoop):
                    perturbation = np.asarray(disturbances[name], dtype=float)
                    if perturbation.ndim == 0:
                        perturbation = np.full(time.shape, perturbation.item())
                    if perturbation.shape != time.shape:
                        raise ValueError("频率扰动必须与时间轴等长")
                    results[name] = loop.simulate_lock_transient(perturbation, sample_rate=rate)
                    results[name]["time"] = time
                elif isinstance(loop, DitherControl):
                    results[name] = loop.simulate_dither_control(disturbances[name], time)
                    
        return results
