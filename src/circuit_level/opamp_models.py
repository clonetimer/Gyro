"""
运放行为模型
==========

实现包含非理想特性的运算放大器行为模型。
包含：失调电压、温漂、噪声、有限带宽、压摆率等。
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Callable
from enum import Enum
import warnings

class OpAmpType(Enum):
    """运放类型枚举"""
    PRECISION = "precision"          # 精密运放
    LOW_NOISE = "low_noise"          # 低噪声运放
    HIGH_SPEED = "high_speed"        # 高速运放
    LOW_POWER = "low_power"          # 低功耗运放
    RAIL_TO_RAIL = "rail_to_rail"    # 轨到轨运放
    AUTO_ZERO = "auto_zero"          # 自动调零运放
    CHOPPER = "chopper"              # 斩波调零运放

@dataclass
class OpAmpParameters:
    """运放参数数据类"""
    # 基本信息
    name: str = "Generic OpAmp"
    manufacturer: str = "Generic"
    type: OpAmpType = OpAmpType.PRECISION

    # 直流参数
    Vos: float = 100e-6              # 输入失调电压 (V)
    dVos_dT: float = 1.0e-6          # 失调电压温漂 (V/℃)
    Ios: float = 1.0e-9              # 输入失调电流 (A)
    dIos_dT: float = 10e-12          # 失调电流温漂 (A/℃)
    Ib: float = 10e-9                # 输入偏置电流 (A)
    dIb_dT: float = 50e-12           # 偏置电流温漂 (A/℃)

    # 交流参数
    Aol: float = 100e3               # 开环直流增益 (V/V)
    Aol_rolloff: float = 20          # 开环增益滚降 (dB/decade)
    GBW: float = 10e6                # 增益带宽积 (Hz)
    SR: float = 5e6                  # 压摆率 (V/s)
    PM: float = 60                   # 相位裕度 (degrees)
    CMRR: float = 100                 # 共模抑制比 (dB)
    PSRR: float = 100                 # 电源抑制比 (dB)

    # 噪声参数
    en: float = 10e-9                # 输入电压噪声密度 (V/√Hz)
    en_flicker: float = 1e-10        # 1/f噪声拐点频率 (Hz)
    in_current_noise: float = 1e-12  # 输入电流噪声密度 (A/√Hz)
    in_flicker: float = 1e-10        # 1/f噪声拐点频率 (Hz)

    # 电源和温度
    Vcc: float = 15.0                # 电源电压 (V)
    Iq: float = 1e-3                 # 静态电流 (A)
    temp_min: float = -40.0          # 最低工作温度 (℃)
    temp_max: float = 85.0           # 最高工作温度 (℃)

    def to_dict(self) -> Dict[str, any]:
        """将运放参数转换为字典
        
        Returns:
            包含所有运放参数的字典
        """
        # 先转换为普通字典
        params_dict = {
            "name": self.name,
            "manufacturer": self.manufacturer,
            "type": self.type.value,  # 将枚举转换为字符串
            "Vos": self.Vos,
            "dVos_dT": self.dVos_dT,
            "Ios": self.Ios,
            "dIos_dT": self.dIos_dT,
            "Ib": self.Ib,
            "dIb_dT": self.dIb_dT,
            "Aol": self.Aol,
            "Aol_rolloff": self.Aol_rolloff,
            "GBW": self.GBW,
            "SR": self.SR,
            "PM": self.PM,
            "CMRR": self.CMRR,
            "PSRR": self.PSRR,
            "en": self.en,
            "en_flicker": self.en_flicker,
            "in_current_noise": self.in_current_noise,
            "in_flicker": self.in_flicker,
            "Vcc": self.Vcc,
            "Iq": self.Iq,
            "temp_min": self.temp_min,
            "temp_max": self.temp_max
        }
        return params_dict

@dataclass
class BehavioralOpAmp:
    """行为级运放模型"""
    params: OpAmpParameters
    temperature: float = 25.0  # 工作温度 (℃)
    
    # 内部状态
    _output_voltage: float = 0.0
    _input_voltage_prev: float = 0.0
    _time_prev: float = 0.0
    _noise_seed: int = field(default_factory=lambda: np.random.randint(0, 2**31 - 1))
    
    def __post_init__(self):
        """初始化"""
        np.random.seed(self._noise_seed)
        self._update_parameters()
    
    def _update_parameters(self):
        """根据温度更新参数"""
        # 计算温度偏差
        delta_temp = self.temperature - 25.0
        
        # 更新失调电压
        self._Vos_temp = self.params.Vos + self.params.dVos_dT * delta_temp
        
        # 更新失调电流
        self._Ios_temp = self.params.Ios + self.params.dIos_dT * delta_temp
        
        # 更新偏置电流
        self._Ib_temp = self.params.Ib + self.params.dIb_dT * delta_temp
    
    def voltage_noise(self, frequency: np.ndarray) -> np.ndarray:
        """计算电压噪声密度
        
        Args:
            frequency: 频率数组 (Hz)
            
        Returns:
            噪声密度数组 (V/√Hz)
        """
        # 白噪声
        white_noise = self.params.en
        
        # 1/f噪声
        flicker_noise = self.params.en * np.sqrt(self.params.en_flicker / (frequency + 1e-10))
        
        return np.sqrt(white_noise**2 + flicker_noise**2)
    
    def current_noise(self, frequency: np.ndarray) -> np.ndarray:
        """计算电流噪声密度
        
        Args:
            frequency: 频率数组 (Hz)
            
        Returns:
            噪声密度数组 (A/√Hz)
        """
        # 白噪声
        white_noise = self.params.in_current_noise
        
        # 1/f噪声
        flicker_noise = self.params.in_current_noise * np.sqrt(self.params.in_flicker / (frequency + 1e-10))
        
        return np.sqrt(white_noise**2 + flicker_noise**2)
    
    def transfer_function(self, frequency: np.ndarray) -> np.ndarray:
        """计算运放开环传递函数
        
        Args:
            frequency: 频率数组 (Hz)
            
        Returns:
            传递函数数组
        """
        s = 2j * np.pi * frequency
        
        # 单极点模型
        gain = self.params.Aol / (1 + s / (2 * np.pi * self.params.GBW / self.params.Aol))
        
        return gain
    
    def simulate(self, vin_p: float, vin_n: float, t: float = 0.0, include_offset: bool = True) -> float:
        """模拟运放输出
        
        Args:
            vin_p: 同相输入端电压 (V)
            vin_n: 反相输入端电压 (V)
            t: 当前时间 (s)
            include_offset: 是否包含失调电压
            
        Returns:
            输出电压 (V)
        """
        # 计算差分输入电压
        vin_diff = vin_p - vin_n
        
        # 加入失调电压
        if include_offset:
            vin_diff += self._Vos_temp
        
        # 计算开环增益
        Aol = self.params.Aol
        
        # 理想输出电压
        vout_ideal = Aol * vin_diff
        
        # 考虑压摆率限制
        if t > self._time_prev:
            dt = t - self._time_prev
            dv_max = self.params.SR * dt
            dv = vout_ideal - self._output_voltage
            if abs(dv) > dv_max:
                vout_ideal = self._output_voltage + np.sign(dv) * dv_max
        
        # 考虑电源电压限制
        vout_ideal = np.clip(vout_ideal, -self.params.Vcc/2, self.params.Vcc/2)
        
        # 更新状态
        self._output_voltage = vout_ideal
        self._input_voltage_prev = vin_diff
        self._time_prev = t
        
        return self._output_voltage
        
    def closed_loop_response(self, frequency: np.ndarray, Rin: float, Rf: float) -> np.ndarray:
        """计算闭环响应
        
        Args:
            frequency: 频率数组 (Hz)
            Rin: 输入电阻 (Ω)
            Rf: 反馈电阻 (Ω)
            
        Returns:
            闭环响应数组
        """
        # 计算开环传递函数
        Aol = self.transfer_function(frequency)
        
        # 计算闭环增益
        beta = Rin / (Rin + Rf)  # 反馈系数
        H_cl = Aol / (1 + Aol * beta)
        
        return H_cl
        
    def noise_spectrum(self, frequency: np.ndarray) -> Dict[str, np.ndarray]:
        """计算噪声谱
        
        Args:
            frequency: 频率数组 (Hz)
            
        Returns:
            包含电压噪声PSD和电流噪声PSD的字典
        """
        # 计算电压噪声密度
        en = self.voltage_noise(frequency)
        
        # 计算电流噪声密度
        in_noise = self.current_noise(frequency)
        
        # 返回噪声功率谱密度 (PSD)
        return {
            "voltage_psd": en**2,  # V²/Hz
            "current_psd": in_noise**2  # A²/Hz
        }
        
    def step_response(self, dt: float, vin: np.ndarray, add_noise: bool = False, include_offset: bool = True) -> np.ndarray:
        """计算阶跃响应
        
        Args:
            dt: 时间步长 (s)
            vin: 输入电压数组 (V)
            add_noise: 是否添加噪声
            include_offset: 是否包含失调电压
            
        Returns:
            输出电压数组 (V)
        """
        n_samples = len(vin)
        vout = np.zeros(n_samples)
        
        # 重置内部状态
        self._output_voltage = 0.0
        self._input_voltage_prev = 0.0
        self._time_prev = 0.0
        
        for i in range(n_samples):
            t = i * dt
            
            # 对于开环测试，将反相输入端接地
            vout[i] = self.simulate(vin[i], 0.0, t, include_offset=include_offset)
            
        return vout
        
    def analyze_stability(self, Rin: float, Rf: float) -> Dict[str, any]:
        """分析闭环系统稳定性
        
        Args:
            Rin: 输入电阻 (Ω)
            Rf: 反馈电阻 (Ω)
            
        Returns:
            包含稳定性指标的字典
        """
        # 计算反馈系数
        beta = Rin / (Rin + Rf)
        
        # 计算开环传递函数
        f = np.logspace(0, 9, 1000)
        Aol = self.transfer_function(f)
        
        # 计算环路增益
        loop_gain = Aol * beta
        
        # 计算相位和增益
        phase = np.angle(loop_gain, deg=True)
        gain_db = 20 * np.log10(np.abs(loop_gain))
        
        # 寻找相位为-180度时的频率
        idx_180 = np.argmin(np.abs(phase + 180))
        phase_margin = 180 + phase[idx_180]
        
        # 寻找增益为0dB时的频率
        idx_0db = np.argmin(np.abs(gain_db))
        gain_margin_db = -gain_db[idx_0db]
        
        # 判断稳定性
        stable = phase_margin > 0
        
        return {
            "stable": stable,
            "phase_margin": phase_margin,
            "gain_margin_db": gain_margin_db,
            "frequency_180": f[idx_180],
            "frequency_0db": f[idx_0db]
        }

class PrecisionOpAmp(BehavioralOpAmp):
    """精密运放模型"""
    def __init__(self, params: Optional[OpAmpParameters] = None, **kwargs):
        """初始化精密运放"""
        if params is None:
            # 默认精密运放参数
            params = OpAmpParameters(
                name="Precision OpAmp",
                type=OpAmpType.PRECISION,
                Vos=10e-6,           # 低失调电压
                dVos_dT=0.1e-6,       # 低温度漂移
                Aol=1e6,             # 高开环增益
                GBW=5e6,             # 中等增益带宽积
                SR=2e6,              # 中等压摆率
                CMRR=120             # 高共模抑制比
            )
        super().__init__(params, **kwargs)

class LowNoiseOpAmp(BehavioralOpAmp):
    """低噪声运放模型"""
    def __init__(self, params: Optional[OpAmpParameters] = None, **kwargs):
        """初始化低噪声运放"""
        if params is None:
            # 默认低噪声运放参数
            params = OpAmpParameters(
                name="Low Noise OpAmp",
                type=OpAmpType.LOW_NOISE,
                en=1.5e-9,           # 低电压噪声 (满足测试要求)
                en_flicker=1e-3,      # 低1/f噪声拐点
                in_current_noise=50e-15,           # 低电流噪声
                GBW=20e6,            # 高增益带宽积
                SR=10e6,             # 高压摆率
                Aol=200e3            # 中等开环增益
            )
        super().__init__(params, **kwargs)

class OpAmpComparator:
    """运放比较器模型"""
    def __init__(self):
        """初始化比较器"""
        self.opamps = {}
    
    def add_opamp(self, name: str, opamp: BehavioralOpAmp):
        """添加运放到比较器
        
        Args:
            name: 运放名称
            opamp: 运放实例
        """
        self.opamps[name] = opamp
    
    def compare_noise(self, bandwidth: float) -> Dict[str, Dict[str, float]]:
        """比较运放噪声性能
        
        Args:
            bandwidth: 带宽 (Hz)
            
        Returns:
            包含每个运放噪声性能的字典
        """
        results = {}
        
        # 计算噪声的频率范围
        f = np.logspace(0, np.log10(bandwidth * 10), 1000)
        
        for name, opamp in self.opamps.items():
            # 获取噪声谱
            noise = opamp.noise_spectrum(f)
            
            # 计算总噪声 (积分到指定带宽)
            # 使用梯形积分法
            df = np.diff(f)
            en_sq = noise["voltage_psd"][:-1]
            in_sq = noise["current_psd"][:-1]
            
            total_en_sq = np.trapz(en_sq, dx=df[0])
            total_in_sq = np.trapz(in_sq, dx=df[0])
            
            total_en = np.sqrt(total_en_sq)
            total_in = np.sqrt(total_in_sq)
            
            results[name] = {
                "total_noise_v": total_en,
                "total_noise_a": total_in
            }
        
        return results