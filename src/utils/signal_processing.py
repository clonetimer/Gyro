"""
信号处理工具
=============

实现激光陀螺仿真所需的信号处理功能，包括滤波、频谱分析、调制解调等。
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from enum import Enum
from dataclasses import dataclass, field
import logging

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class FilterType(Enum):
    """滤波器类型枚举"""
    LOWPASS = "lowpass"        # 低通滤波器
    HIGHPASS = "highpass"      # 高通滤波器
    BANDPASS = "bandpass"      # 带通滤波器
    BANDSTOP = "bandstop"      # 带阻滤波器
    NOTCH = "notch"            # 陷波滤波器
    ALLPASS = "allpass"        # 全通滤波器

class WindowType(Enum):
    """窗函数类型枚举"""
    RECTANGULAR = "rectangular"  # 矩形窗
    HANNING = "hanning"          # 汉宁窗
    HAMMING = "hamming"          # 汉明窗
    BLACKMAN = "blackman"        # 布莱克曼窗
    KAISER = "kaiser"            # 凯撒窗
    BARTLETT = "bartlett"        # 巴特利特窗
    FLATTOP = "flattop"          # 平顶窗

class ModulationType(Enum):
    """调制类型枚举"""
    AM = "am"                    # 调幅
    FM = "fm"                    # 调频
    PM = "pm"                    # 调相
    QAM = "qam"                  # 正交振幅调制
    PAM = "pam"                  # 脉冲振幅调制
    FSK = "fsk"                  # 频移键控
    PSK = "psk"                  # 相移键控
    QPSK = "qpsk"                # 四相相移键控

@dataclass
class FilterCoefficients:
    """滤波器系数数据类"""
    b: np.ndarray  # 分子系数（FIR）或前向系数（IIR）
    a: np.ndarray = field(default_factory=lambda: np.array([1.0]))  # 分母系数（仅IIR），默认为1.0（FIR）
    filter_type: FilterType = FilterType.LOWPASS  # 滤波器类型
    cutoff_frequency: Optional[float] = None  # 截止频率
    sample_rate: Optional[float] = None  # 采样率
    description: str = ""  # 滤波器描述

@dataclass
class FFTResult:
    """FFT分析结果数据类"""
    frequencies: np.ndarray  # 频率数组
    magnitude: np.ndarray  # 幅度谱
    phase: np.ndarray  # 相位谱
    power: np.ndarray  # 功率谱
    sample_rate: float  # 采样率
    n_fft: int  # FFT点数

@dataclass
class TimeDomainSignal:
    """时域信号数据类"""
    time: np.ndarray  # 时间数组
    amplitude: np.ndarray  # 振幅数组
    sample_rate: float  # 采样率
    description: str = ""  # 信号描述

@dataclass
class FrequencyDomainSignal:
    """频域信号数据类"""
    frequency: np.ndarray  # 频率数组
    magnitude: np.ndarray  # 幅度数组
    phase: np.ndarray  # 相位数组
    sample_rate: float  # 采样率
    description: str = ""  # 信号描述

class SignalGenerator:
    """信号生成器类"""
    
    @staticmethod
    def sine_wave(frequency: float, amplitude: float = 1.0, phase: float = 0.0, 
                 sample_rate: float = 1000.0, duration: float = 1.0) -> TimeDomainSignal:
        """
        生成正弦波信号
        
        Args:
            frequency: 频率（Hz）
            amplitude: 振幅
            phase: 相位（弧度）
            sample_rate: 采样率（Hz）
            duration: 持续时间（秒）
            
        Returns:
            signal: 时域信号对象
        """
        # 计算采样点数
        n_samples = int(sample_rate * duration)
        
        # 生成时间数组
        time = np.linspace(0, duration, n_samples, endpoint=False)
        
        # 生成正弦波
        amplitude_array = amplitude * np.sin(2 * np.pi * frequency * time + phase)
        
        return TimeDomainSignal(
            time=time,
            amplitude=amplitude_array,
            sample_rate=sample_rate,
            description=f"正弦波，频率={frequency}Hz，振幅={amplitude}，相位={phase}rad"
        )
    
    @staticmethod
    def square_wave(frequency: float, amplitude: float = 1.0, duty_cycle: float = 0.5,
                   sample_rate: float = 1000.0, duration: float = 1.0) -> TimeDomainSignal:
        """
        生成方波信号
        
        Args:
            frequency: 频率（Hz）
            amplitude: 振幅
            duty_cycle: 占空比（0-1）
            sample_rate: 采样率（Hz）
            duration: 持续时间（秒）
            
        Returns:
            signal: 时域信号对象
        """
        # 计算采样点数
        n_samples = int(sample_rate * duration)
        
        # 生成时间数组
        time = np.linspace(0, duration, n_samples, endpoint=False)
        
        # 计算周期和占空比时间
        period = 1.0 / frequency
        on_time = duty_cycle * period
        
        # 生成方波
        amplitude_array = amplitude * np.where((time % period) < on_time, 1.0, -1.0)
        
        return TimeDomainSignal(
            time=time,
            amplitude=amplitude_array,
            sample_rate=sample_rate,
            description=f"方波，频率={frequency}Hz，振幅={amplitude}，占空比={duty_cycle}"
        )
    
    @staticmethod
    def triangle_wave(frequency: float, amplitude: float = 1.0,
                     sample_rate: float = 1000.0, duration: float = 1.0) -> TimeDomainSignal:
        """
        生成三角波信号
        
        Args:
            frequency: 频率（Hz）
            amplitude: 振幅
            sample_rate: 采样率（Hz）
            duration: 持续时间（秒）
            
        Returns:
            signal: 时域信号对象
        """
        # 计算采样点数
        n_samples = int(sample_rate * duration)
        
        # 生成时间数组
        time = np.linspace(0, duration, n_samples, endpoint=False)
        
        # 生成三角波
        t = time * frequency
        amplitude_array = amplitude * (2.0 * np.abs(2.0 * (t - np.floor(t + 0.5))) - 1.0)
        
        return TimeDomainSignal(
            time=time,
            amplitude=amplitude_array,
            sample_rate=sample_rate,
            description=f"三角波，频率={frequency}Hz，振幅={amplitude}"
        )
    
    @staticmethod
    def sawtooth_wave(frequency: float, amplitude: float = 1.0,
                    sample_rate: float = 1000.0, duration: float = 1.0) -> TimeDomainSignal:
        """
        生成锯齿波信号
        
        Args:
            frequency: 频率（Hz）
            amplitude: 振幅
            sample_rate: 采样率（Hz）
            duration: 持续时间（秒）
            
        Returns:
            signal: 时域信号对象
        """
        # 计算采样点数
        n_samples = int(sample_rate * duration)
        
        # 生成时间数组
        time = np.linspace(0, duration, n_samples, endpoint=False)
        
        # 生成锯齿波
        t = time * frequency
        amplitude_array = amplitude * (2.0 * (t - np.floor(t)) - 1.0)
        
        return TimeDomainSignal(
            time=time,
            amplitude=amplitude_array,
            sample_rate=sample_rate,
            description=f"锯齿波，频率={frequency}Hz，振幅={amplitude}"
        )
    
    @staticmethod
    def noise(amplitude: float = 1.0, sample_rate: float = 1000.0, 
             duration: float = 1.0, noise_type: str = "white") -> TimeDomainSignal:
        """
        生成噪声信号
        
        Args:
            amplitude: 振幅
            sample_rate: 采样率（Hz）
            duration: 持续时间（秒）
            noise_type: 噪声类型（white, pink, brown）
            
        Returns:
            signal: 时域信号对象
        """
        # 计算采样点数
        n_samples = int(sample_rate * duration)
        
        # 生成时间数组
        time = np.linspace(0, duration, n_samples, endpoint=False)
        
        # 生成噪声
        if noise_type == "white":
            # 白噪声：均匀分布
            amplitude_array = amplitude * np.random.randn(n_samples)
        elif noise_type == "pink":
            # 粉噪声：1/f噪声
            from scipy.signal import lfilter
            b = np.array([0.99886, -2.99553, 2.99553, -0.99886])
            a = np.array([1.0, -3.98336, 5.96653, -3.96958, 0.98661])
            amplitude_array = amplitude * lfilter(b, a, np.random.randn(n_samples))
        elif noise_type == "brown":
            # 棕噪声：1/f²噪声
            from scipy.signal import lfilter
            b = np.array([1.0])
            a = np.array([1.0, -0.999])
            amplitude_array = amplitude * lfilter(b, a, np.random.randn(n_samples))
        else:
            raise ValueError(f"不支持的噪声类型: {noise_type}")
        
        return TimeDomainSignal(
            time=time,
            amplitude=amplitude_array,
            sample_rate=sample_rate,
            description=f"{noise_type}噪声，振幅={amplitude}"
        )

class FFTAnalyzer:
    """FFT分析器类"""
    
    @staticmethod
    def compute_fft(signal: TimeDomainSignal, n_fft: Optional[int] = None, 
                   window: WindowType = WindowType.HANNING) -> FFTResult:
        """
        计算信号的FFT
        
        Args:
            signal: 时域信号对象
            n_fft: FFT点数，默认使用信号长度
            window: 窗函数类型
            
        Returns:
            fft_result: FFT分析结果
        """
        # 获取信号数据
        amplitude = signal.amplitude
        sample_rate = signal.sample_rate
        
        # 设置FFT点数
        if n_fft is None:
            n_fft = len(amplitude)
        else:
            n_fft = max(n_fft, len(amplitude))
        
        # 应用窗函数
        window_func = FFTAnalyzer._get_window(window, len(amplitude))
        windowed_signal = amplitude * window_func
        
        # 计算FFT
        fft_result = np.fft.fft(windowed_signal, n_fft)
        
        # 计算频率轴
        frequencies = np.fft.fftfreq(n_fft, 1.0 / sample_rate)
        
        # 只保留正频率部分
        positive_freqs = frequencies[:n_fft // 2]
        fft_positive = fft_result[:n_fft // 2]
        
        # 计算幅度谱（归一化）
        magnitude = np.abs(fft_positive) / n_fft
        # 对于非矩形窗，需要进行窗函数能量校正
        magnitude *= 2.0 / np.sum(window_func) * len(window_func)
        
        # 计算相位谱（弧度）
        phase = np.angle(fft_positive)
        
        # 计算功率谱
        power = magnitude ** 2
        
        return FFTResult(
            frequencies=positive_freqs,
            magnitude=magnitude,
            phase=phase,
            power=power,
            sample_rate=sample_rate,
            n_fft=n_fft
        )
    
    @staticmethod
    def _get_window(window_type: WindowType, n: int) -> np.ndarray:
        """
        获取窗函数
        
        Args:
            window_type: 窗函数类型
            n: 窗函数长度
            
        Returns:
            window: 窗函数数组
        """
        if window_type == WindowType.RECTANGULAR:
            return np.ones(n)
        elif window_type == WindowType.HANNING:
            return np.hanning(n)
        elif window_type == WindowType.HAMMING:
            return np.hamming(n)
        elif window_type == WindowType.BLACKMAN:
            return np.blackman(n)
        elif window_type == WindowType.KAISER:
            # 默认β=6的凯撒窗
            return np.kaiser(n, 6)
        elif window_type == WindowType.BARTLETT:
            return np.bartlett(n)
        elif window_type == WindowType.FLATTOP:
            return np.flattop(n)
        else:
            raise ValueError(f"不支持的窗函数类型: {window_type}")
    
    @staticmethod
    def compute_psd(signal: TimeDomainSignal, nperseg: Optional[int] = None, 
                   window: WindowType = WindowType.HANNING) -> Tuple[np.ndarray, np.ndarray]:
        """
        计算功率谱密度（PSD）
        
        Args:
            signal: 时域信号对象
            nperseg: 每段的长度
            window: 窗函数类型
            
        Returns:
            frequencies, psd: 频率数组和功率谱密度数组
        """
        from scipy.signal import welch
        
        # 设置每段长度
        if nperseg is None:
            nperseg = min(len(signal.amplitude), 256)
        
        # 获取窗函数
        window_func = FFTAnalyzer._get_window(window, nperseg)
        
        # 计算PSD
        frequencies, psd = welch(
            signal.amplitude,
            fs=signal.sample_rate,
            nperseg=nperseg,
            window=window_func,
            scaling='density'
        )
        
        return frequencies, psd

class FilterDesigner:
    """滤波器设计器类"""
    
    @staticmethod
    def butterworth_filter(filter_type: FilterType, cutoff_frequency: float, 
                          sample_rate: float, order: int = 4, 
                          center_frequency: Optional[float] = None, 
                          bandwidth: Optional[float] = None) -> FilterCoefficients:
        """
        设计巴特沃斯滤波器
        
        Args:
            filter_type: 滤波器类型
            cutoff_frequency: 截止频率（Hz）
            sample_rate: 采样率（Hz）
            order: 滤波器阶数
            center_frequency: 中心频率（仅带通/带阻滤波器）
            bandwidth: 带宽（仅带通/带阻滤波器）
            
        Returns:
            coeffs: 滤波器系数对象
        """
        from scipy.signal import butter
        
        # 归一化频率
        nyquist = 0.5 * sample_rate
        
        if filter_type in [FilterType.LOWPASS, FilterType.HIGHPASS]:
            # 低通或高通滤波器
            normalized_cutoff = cutoff_frequency / nyquist
            b, a = butter(order, normalized_cutoff, btype=filter_type.value)
        elif filter_type in [FilterType.BANDPASS, FilterType.BANDSTOP, FilterType.NOTCH]:
            # 带通、带阻或陷波滤波器
            if center_frequency is None or bandwidth is None:
                raise ValueError("带通/带阻/陷波滤波器需要指定中心频率和带宽")
            
            # 计算带通/带阻的截止频率
            low_cutoff = center_frequency - bandwidth / 2
            high_cutoff = center_frequency + bandwidth / 2
            
            # 检查频率范围
            if low_cutoff <= 0 or high_cutoff >= nyquist:
                raise ValueError(f"截止频率超出奈奎斯特频率范围（0, {nyquist}）")
            
            normalized_cutoffs = [low_cutoff / nyquist, high_cutoff / nyquist]
            b, a = butter(order, normalized_cutoffs, btype=filter_type.value)
        else:
            raise ValueError(f"不支持的滤波器类型: {filter_type}")
        
        return FilterCoefficients(
            b=b,
            a=a,
            filter_type=filter_type,
            cutoff_frequency=cutoff_frequency,
            sample_rate=sample_rate,
            description=f"巴特沃斯{filter_type.value}滤波器，阶数={order}"
        )
    
    @staticmethod
    def chebyshev1_filter(filter_type: FilterType, cutoff_frequency: float, 
                         sample_rate: float, order: int = 4, 
                         ripple: float = 1.0, 
                         center_frequency: Optional[float] = None, 
                         bandwidth: Optional[float] = None) -> FilterCoefficients:
        """
        设计切比雪夫I型滤波器
        
        Args:
            filter_type: 滤波器类型
            cutoff_frequency: 截止频率（Hz）
            sample_rate: 采样率（Hz）
            order: 滤波器阶数
            ripple: 通带波纹（dB）
            center_frequency: 中心频率（仅带通/带阻滤波器）
            bandwidth: 带宽（仅带通/带阻滤波器）
            
        Returns:
            coeffs: 滤波器系数对象
        """
        from scipy.signal import cheby1
        
        # 归一化频率
        nyquist = 0.5 * sample_rate
        
        if filter_type in [FilterType.LOWPASS, FilterType.HIGHPASS]:
            # 低通或高通滤波器
            normalized_cutoff = cutoff_frequency / nyquist
            b, a = cheby1(order, ripple, normalized_cutoff, btype=filter_type.value)
        elif filter_type in [FilterType.BANDPASS, FilterType.BANDSTOP]:
            # 带通或带阻滤波器
            if center_frequency is None or bandwidth is None:
                raise ValueError("带通/带阻滤波器需要指定中心频率和带宽")
            
            # 计算带通/带阻的截止频率
            low_cutoff = center_frequency - bandwidth / 2
            high_cutoff = center_frequency + bandwidth / 2
            
            # 检查频率范围
            if low_cutoff <= 0 or high_cutoff >= nyquist:
                raise ValueError(f"截止频率超出奈奎斯特频率范围（0, {nyquist}）")
            
            normalized_cutoffs = [low_cutoff / nyquist, high_cutoff / nyquist]
            b, a = cheby1(order, ripple, normalized_cutoffs, btype=filter_type.value)
        else:
            raise ValueError(f"不支持的滤波器类型: {filter_type}")
        
        return FilterCoefficients(
            b=b,
            a=a,
            filter_type=filter_type,
            cutoff_frequency=cutoff_frequency,
            sample_rate=sample_rate,
            description=f"切比雪夫I型{filter_type.value}滤波器，阶数={order}，通带波纹={ripple}dB"
        )
    
    @staticmethod
    def fir_filter(filter_type: FilterType, cutoff_frequency: float, 
                 sample_rate: float, num_taps: int = 51, 
                 window: WindowType = WindowType.HANNING, 
                 center_frequency: Optional[float] = None, 
                 bandwidth: Optional[float] = None) -> FilterCoefficients:
        """
        设计FIR滤波器
        
        Args:
            filter_type: 滤波器类型
            cutoff_frequency: 截止频率（Hz）
            sample_rate: 采样率（Hz）
            num_taps: 滤波器抽头数
            window: 窗函数类型
            center_frequency: 中心频率（仅带通/带阻滤波器）
            bandwidth: 带宽（仅带通/带阻滤波器）
            
        Returns:
            coeffs: 滤波器系数对象
        """
        from scipy.signal import firwin
        
        # 归一化频率
        nyquist = 0.5 * sample_rate
        
        if filter_type == FilterType.LOWPASS:
            # 低通滤波器
            cutoff = cutoff_frequency / nyquist
            b = firwin(num_taps, cutoff, window=window.value)
        elif filter_type == FilterType.HIGHPASS:
            # 高通滤波器
            cutoff = cutoff_frequency / nyquist
            b = firwin(num_taps, cutoff, pass_zero=False, window=window.value)
        elif filter_type in [FilterType.BANDPASS, FilterType.BANDSTOP]:
            # 带通或带阻滤波器
            if center_frequency is None or bandwidth is None:
                raise ValueError("带通/带阻滤波器需要指定中心频率和带宽")
            
            # 计算带通/带阻的截止频率
            low_cutoff = (center_frequency - bandwidth / 2) / nyquist
            high_cutoff = (center_frequency + bandwidth / 2) / nyquist
            
            # 检查频率范围
            if low_cutoff <= 0 or high_cutoff >= 1:
                raise ValueError(f"截止频率超出归一化频率范围（0, 1）")
            
            if filter_type == FilterType.BANDPASS:
                b = firwin(num_taps, [low_cutoff, high_cutoff], pass_zero=False, window=window.value)
            else:  # BANDSTOP
                b = firwin(num_taps, [low_cutoff, high_cutoff], window=window.value)
        else:
            raise ValueError(f"不支持的滤波器类型: {filter_type}")
        
        return FilterCoefficients(
            b=b,
            a=np.array([1.0]),  # FIR滤波器，分母系数为1
            filter_type=filter_type,
            cutoff_frequency=cutoff_frequency,
            sample_rate=sample_rate,
            description=f"FIR{filter_type.value}滤波器，抽头数={num_taps}，窗函数={window.value}"
        )
    
    @staticmethod
    def moving_average_filter(window_size: int) -> FilterCoefficients:
        """
        设计移动平均滤波器
        
        Args:
            window_size: 窗口大小
            
        Returns:
            coeffs: 滤波器系数对象
        """
        b = np.ones(window_size) / window_size
        a = np.array([1.0])
        
        return FilterCoefficients(
            b=b,
            a=a,
            filter_type=FilterType.LOWPASS,
            description=f"移动平均滤波器，窗口大小={window_size}"
        )

class SignalProcessor:
    """信号处理器类"""
    
    @staticmethod
    def filter_signal(signal: TimeDomainSignal, coeffs: FilterCoefficients) -> TimeDomainSignal:
        """
        对信号进行滤波
        
        Args:
            signal: 时域信号对象
            coeffs: 滤波器系数对象
            
        Returns:
            filtered_signal: 滤波后的时域信号对象
        """
        from scipy.signal import lfilter
        
        # 检查采样率匹配
        if coeffs.sample_rate is not None and abs(coeffs.sample_rate - signal.sample_rate) > 0.1:
            logger.warning(f"滤波器采样率({coeffs.sample_rate}Hz)与信号采样率({signal.sample_rate}Hz)不匹配")
        
        # 应用滤波
        filtered_amplitude = lfilter(coeffs.b, coeffs.a, signal.amplitude)
        
        return TimeDomainSignal(
            time=signal.time,
            amplitude=filtered_amplitude,
            sample_rate=signal.sample_rate,
            description=f"滤波后信号: {coeffs.description}"
        )
    
    @staticmethod
    def convolve(signal1: TimeDomainSignal, signal2: TimeDomainSignal) -> TimeDomainSignal:
        """
        信号卷积
        
        Args:
            signal1: 第一个时域信号对象
            signal2: 第二个时域信号对象
            
        Returns:
            convolved_signal: 卷积后的时域信号对象
        """
        # 检查采样率匹配
        if abs(signal1.sample_rate - signal2.sample_rate) > 0.1:
            raise ValueError("两个信号的采样率必须匹配")
        
        # 计算卷积
        convolved_amplitude = np.convolve(signal1.amplitude, signal2.amplitude, mode='same')
        
        return TimeDomainSignal(
            time=signal1.time,
            amplitude=convolved_amplitude,
            sample_rate=signal1.sample_rate,
            description="卷积后的信号"
        )
    
    @staticmethod
    def correlate(signal1: TimeDomainSignal, signal2: TimeDomainSignal) -> Tuple[np.ndarray, np.ndarray]:
        """
        信号互相关
        
        Args:
            signal1: 第一个时域信号对象
            signal2: 第二个时域信号对象
            
        Returns:
            lags, correlation: 延迟数组和互相关系数数组
        """
        # 检查采样率匹配
        if abs(signal1.sample_rate - signal2.sample_rate) > 0.1:
            raise ValueError("两个信号的采样率必须匹配")
        
        # 计算互相关
        correlation = np.correlate(signal1.amplitude, signal2.amplitude, mode='full')
        
        # 计算延迟数组
        lags = np.arange(-len(signal2.amplitude) + 1, len(signal1.amplitude)) / signal1.sample_rate
        
        return lags, correlation
    
    @staticmethod
    def resample(signal: TimeDomainSignal, new_sample_rate: float) -> TimeDomainSignal:
        """
        信号重采样
        
        Args:
            signal: 时域信号对象
            new_sample_rate: 新采样率（Hz）
            
        Returns:
            resampled_signal: 重采样后的时域信号对象
        """
        from scipy.signal import resample
        
        # 计算新的采样点数
        duration = signal.time[-1] - signal.time[0] + 1.0 / signal.sample_rate
        new_n_samples = int(duration * new_sample_rate)
        
        # 重采样
        resampled_amplitude = resample(signal.amplitude, new_n_samples)
        
        # 生成新的时间数组
        new_time = np.linspace(0, duration, new_n_samples, endpoint=False)
        
        return TimeDomainSignal(
            time=new_time,
            amplitude=resampled_amplitude,
            sample_rate=new_sample_rate,
            description=f"重采样后的信号，采样率={new_sample_rate}Hz"
        )
    
    @staticmethod
    def normalize(signal: TimeDomainSignal, target_amplitude: float = 1.0) -> TimeDomainSignal:
        """
        信号归一化
        
        Args:
            signal: 时域信号对象
            target_amplitude: 目标振幅
            
        Returns:
            normalized_signal: 归一化后的时域信号对象
        """
        # 计算当前最大振幅
        current_max = np.max(np.abs(signal.amplitude))
        
        if current_max == 0:
            return signal
        
        # 归一化
        normalized_amplitude = signal.amplitude * target_amplitude / current_max
        
        return TimeDomainSignal(
            time=signal.time,
            amplitude=normalized_amplitude,
            sample_rate=signal.sample_rate,
            description=f"归一化后的信号，目标振幅={target_amplitude}"
        )
    
    @staticmethod
    def peak_detection(signal: TimeDomainSignal, threshold: float = 0.5, 
                      min_distance: float = 0.01) -> List[Tuple[float, float]]:
        """
        峰值检测
        
        Args:
            signal: 时域信号对象
            threshold: 峰值阈值（相对最大振幅的比例）
            min_distance: 最小峰值间距（秒）
            
        Returns:
            peaks: 峰值列表，每个元素为（时间，振幅）
        """
        from scipy.signal import find_peaks
        
        # 计算阈值（绝对值）
        abs_threshold = threshold * np.max(np.abs(signal.amplitude))
        
        # 计算最小峰值间距的采样点数
        min_samples = int(min_distance * signal.sample_rate)
        
        # 检测峰值
        peak_indices, _ = find_peaks(signal.amplitude, height=abs_threshold, distance=min_samples)
        
        # 转换为时间和振幅
        peaks = [(signal.time[i], signal.amplitude[i]) for i in peak_indices]
        
        return peaks
    
    @staticmethod
    def calculate_snr(signal: TimeDomainSignal, noise_bandwidth: Tuple[float, float]) -> float:
        """
        计算信号信噪比（SNR）
        
        Args:
            signal: 时域信号对象
            noise_bandwidth: 噪声带宽范围（Hz）
            
        Returns:
            snr: 信噪比（dB）
        """
        # 计算FFT
        fft_result = FFTAnalyzer.compute_fft(signal)
        
        # 分离信号和噪声频率
        signal_mask = (fft_result.frequencies < noise_bandwidth[0]) | (fft_result.frequencies > noise_bandwidth[1])
        noise_mask = (fft_result.frequencies >= noise_bandwidth[0]) & (fft_result.frequencies <= noise_bandwidth[1])
        
        # 计算信号功率
        signal_power = np.sum(fft_result.power[signal_mask])
        
        # 计算噪声功率
        noise_power = np.sum(fft_result.power[noise_mask])
        
        if noise_power == 0:
            return np.inf
        
        # 计算SNR（dB）
        snr = 10 * np.log10(signal_power / noise_power)
        
        return snr

class Modulator:
    """调制器类"""
    
    @staticmethod
    def am_modulate(carrier_freq: float, modulation_signal: TimeDomainSignal, 
                  modulation_index: float = 0.5) -> TimeDomainSignal:
        """
        调幅调制（AM）
        
        Args:
            carrier_freq: 载波频率（Hz）
            modulation_signal: 调制信号
            modulation_index: 调制指数（0-1）
            
        Returns:
            modulated_signal: 调制后的信号
        """
        # 生成载波
        carrier = np.cos(2 * np.pi * carrier_freq * modulation_signal.time)
        
        # AM调制：s(t) = (1 + m * m(t)) * cos(2πf_c t)
        modulated_amplitude = (1 + modulation_index * modulation_signal.amplitude) * carrier
        
        return TimeDomainSignal(
            time=modulation_signal.time,
            amplitude=modulated_amplitude,
            sample_rate=modulation_signal.sample_rate,
            description=f"AM调制信号，载波频率={carrier_freq}Hz，调制指数={modulation_index}"
        )
    
    @staticmethod
    def fm_modulate(carrier_freq: float, modulation_signal: TimeDomainSignal, 
                  modulation_index: float = 5.0) -> TimeDomainSignal:
        """
        调频调制（FM）
        
        Args:
            carrier_freq: 载波频率（Hz）
            modulation_signal: 调制信号
            modulation_index: 调制指数
            
        Returns:
            modulated_signal: 调制后的信号
        """
        # 计算积分
        integral = np.cumsum(modulation_signal.amplitude) / modulation_signal.sample_rate
        
        # FM调制：s(t) = cos(2πf_c t + β ∫m(τ)dτ)
        modulated_amplitude = np.cos(2 * np.pi * carrier_freq * modulation_signal.time + modulation_index * integral)
        
        return TimeDomainSignal(
            time=modulation_signal.time,
            amplitude=modulated_amplitude,
            sample_rate=modulation_signal.sample_rate,
            description=f"FM调制信号，载波频率={carrier_freq}Hz，调制指数={modulation_index}"
        )
    
    @staticmethod
    def pm_modulate(carrier_freq: float, modulation_signal: TimeDomainSignal, 
                  modulation_index: float = 1.0) -> TimeDomainSignal:
        """
        调相调制（PM）
        
        Args:
            carrier_freq: 载波频率（Hz）
            modulation_signal: 调制信号
            modulation_index: 调制指数
            
        Returns:
            modulated_signal: 调制后的信号
        """
        # PM调制：s(t) = cos(2πf_c t + β m(t))
        modulated_amplitude = np.cos(2 * np.pi * carrier_freq * modulation_signal.time + modulation_index * modulation_signal.amplitude)
        
        return TimeDomainSignal(
            time=modulation_signal.time,
            amplitude=modulated_amplitude,
            sample_rate=modulation_signal.sample_rate,
            description=f"PM调制信号，载波频率={carrier_freq}Hz，调制指数={modulation_index}"
        )

class Demodulator:
    """解调器类"""
    
    @staticmethod
    def am_demodulate(modulated_signal: TimeDomainSignal, carrier_freq: float) -> TimeDomainSignal:
        """
        调幅解调（AM）
        
        Args:
            modulated_signal: 调制后的信号
            carrier_freq: 载波频率（Hz）
            
        Returns:
            demodulated_signal: 解调后的信号
        """
        # 生成参考载波
        reference_carrier = np.cos(2 * np.pi * carrier_freq * modulated_signal.time)
        
        # 相乘
        product = modulated_signal.amplitude * reference_carrier
        
        # 低通滤波
        # 设计低通滤波器，截止频率为载波频率的1/10
        cutoff_freq = carrier_freq / 10
        coeffs = FilterDesigner.butterworth_filter(
            FilterType.LOWPASS,
            cutoff_freq,
            modulated_signal.sample_rate,
            order=4
        )
        
        # 滤波
        from scipy.signal import lfilter
        demodulated_amplitude = lfilter(coeffs.b, coeffs.a, product)
        
        # 去除直流分量
        demodulated_amplitude -= np.mean(demodulated_amplitude)
        
        return TimeDomainSignal(
            time=modulated_signal.time,
            amplitude=demodulated_amplitude,
            sample_rate=modulated_signal.sample_rate,
            description=f"AM解调信号，载波频率={carrier_freq}Hz"
        )
    
    @staticmethod
    def fm_demodulate(modulated_signal: TimeDomainSignal, carrier_freq: float) -> TimeDomainSignal:
        """
        调频解调（FM）
        
        Args:
            modulated_signal: 调制后的信号
            carrier_freq: 载波频率（Hz）
            
        Returns:
            demodulated_signal: 解调后的信号
        """
        # FM解调使用希尔伯特变换
        from scipy.signal import hilbert
        
        # 希尔伯特变换得到解析信号
        analytic_signal = hilbert(modulated_signal.amplitude)
        
        # 计算瞬时相位
        instantaneous_phase = np.unwrap(np.angle(analytic_signal))
        
        # 计算瞬时频率（相位的导数）
        instantaneous_freq = np.diff(instantaneous_phase) * modulated_signal.sample_rate / (2 * np.pi)
        
        # 计算载波频率偏差
        freq_deviation = instantaneous_freq - carrier_freq
        
        # 补全长度（diff会丢失一个点）
        freq_deviation = np.append(freq_deviation, freq_deviation[-1])
        
        return TimeDomainSignal(
            time=modulated_signal.time,
            amplitude=freq_deviation,
            sample_rate=modulated_signal.sample_rate,
            description=f"FM解调信号，载波频率={carrier_freq}Hz"
        )

# 示例用法
if __name__ == "__main__":
    print("信号处理工具示例")
    
    # 生成测试信号
    sample_rate = 1000.0  # 1kHz采样率
    duration = 1.0       # 1秒持续时间
    
    # 生成100Hz正弦波 + 噪声
    signal_gen = SignalGenerator()
    sine_signal = signal_gen.sine_wave(frequency=100.0, sample_rate=sample_rate, duration=duration)
    noise_signal = signal_gen.noise(amplitude=0.5, sample_rate=sample_rate, duration=duration, noise_type="white")
    
    # 混合信号
    mixed_signal = TimeDomainSignal(
        time=sine_signal.time,
        amplitude=sine_signal.amplitude + noise_signal.amplitude,
        sample_rate=sample_rate,
        description="100Hz正弦波 + 白噪声"
    )
    
    print(f"生成的混合信号：{mixed_signal.description}")
    print(f"信号长度：{len(mixed_signal.amplitude)} 采样点")
    print(f"信号均值：{np.mean(mixed_signal.amplitude):.4f}")
    print(f"信号最大值：{np.max(np.abs(mixed_signal.amplitude)):.4f}")
    
    # FFT分析
    fft_analyzer = FFTAnalyzer()
    fft_result = fft_analyzer.compute_fft(mixed_signal, n_fft=1024, window=WindowType.HANNING)
    
    print(f"\nFFT分析结果：")
    print(f"FFT点数：{fft_result.n_fft}")
    print(f"频率分辨率：{fft_result.frequencies[1] - fft_result.frequencies[0]:.4f} Hz")
    print(f"主要频率成分：{fft_result.frequencies[np.argmax(fft_result.magnitude)]:.4f} Hz")
    
    # 设计低通滤波器
    filter_designer = FilterDesigner()
    cutoff_freq = 200.0  # 200Hz截止频率
    coeffs = filter_designer.butterworth_filter(
        FilterType.LOWPASS,
        cutoff_freq,
        sample_rate,
        order=4
    )
    
    print(f"\n设计的滤波器：{coeffs.description}")
    print(f"分子系数长度：{len(coeffs.b)}")
    print(f"分母系数长度：{len(coeffs.a)}")
    
    # 滤波信号
    processor = SignalProcessor()
    filtered_signal = processor.filter_signal(mixed_signal, coeffs)
    
    print(f"\n滤波后的信号：{filtered_signal.description}")
    print(f"滤波后信号最大值：{np.max(np.abs(filtered_signal.amplitude)):.4f}")
    
    # 计算滤波前后的SNR
    noise_bandwidth = (500.0, 1000.0)  # 噪声带宽
    snr_before = processor.calculate_snr(mixed_signal, noise_bandwidth)
    snr_after = processor.calculate_snr(filtered_signal, noise_bandwidth)
    
    print(f"\nSNR计算结果：")
    print(f"滤波前SNR：{snr_before:.2f} dB")
    print(f"滤波后SNR：{snr_after:.2f} dB")
    print(f"SNR改善：{snr_after - snr_before:.2f} dB")
    
    # 峰值检测
    peaks = processor.peak_detection(filtered_signal, threshold=0.5, min_distance=0.01)
    print(f"\n检测到的峰值数量：{len(peaks)}")
    if peaks:
        print(f"第一个峰值：时间={peaks[0][0]:.4f}s，振幅={peaks[0][1]:.4f}")
    
    print("\n信号处理工具示例结束")
