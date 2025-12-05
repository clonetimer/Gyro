"""
萨格纳克效应模型
==============

实现激光陀螺的萨格纳克效应物理模型。
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, Tuple

@dataclass
class CavityParameters:
    """谐振腔参数"""
    length: float  # 腔长, m
    perimeter: float  # 周长, m
    area: float  # 面积, m²
    wavelength: float = 632.8e-9  # 波长, m
    refractive_index: float = 1.0  # 折射率
    finesse: float = 1000  # 精细度

class SagnacEffect:
    """萨格纳克效应计算器"""
    
    def __init__(self, cavity_params: CavityParameters):
        """
        初始化萨格纳克效应模型
        
        Args:
            cavity_params: 谐振腔参数
        """
        self.cavity = cavity_params
        self.c = 299792458  # 光速, m/s
        
    def frequency_shift(self, rotation_rate: np.ndarray) -> np.ndarray:
        """
        计算萨格纳克频移
        
        Args:
            rotation_rate: 旋转角速度, rad/s
            
        Returns:
            频移, Hz
        """
        # 萨格纳克效应公式: Δf = (4A/λP) * Ω
        A = self.cavity.area
        λ = self.cavity.wavelength
        P = self.cavity.perimeter
        
        Δf = (4 * A) / (λ * P) * rotation_rate
        return Δf
    
    def phase_shift(self, rotation_rate: np.ndarray, integration_time: float = 1.0) -> np.ndarray:
        """
        计算积分相位差
        
        Args:
            rotation_rate: 旋转角速度, rad/s
            integration_time: 积分时间, s
            
        Returns:
            相位差, rad
        """
        Δf = self.frequency_shift(rotation_rate)
        Δφ = 2 * np.pi * Δf * integration_time
        return Δφ
    
    def scale_factor(self) -> float:
        """
        计算标度因数
        
        Returns:
            标度因数, Hz/(rad/s)
        """
        A = self.cavity.area
        λ = self.cavity.wavelength
        P = self.cavity.perimeter
        
        K = (4 * A) / (λ * P)
        return K
    
    def lock_in_threshold(self, linewidth: float) -> float:
        """
        计算闭锁阈值
        
        Args:
            linewidth: 激光线宽, Hz
            
        Returns:
            闭锁阈值, rad/s
        """
        K = self.scale_factor()
        Ω_lock = linewidth / K
        return Ω_lock
    
    def sensitivity(self, shot_noise_limit: bool = True, power: float = 1e-3) -> float:
        """
        计算理论灵敏度
        
        Args:
            shot_noise_limit: 是否计算散粒噪声极限
            power: 激光功率, W
            
        Returns:
            灵敏度, rad/s/√Hz
        """
        K = self.scale_factor()
        
        if shot_noise_limit:
            # 散粒噪声极限灵敏度
            h = 6.62607015e-34  # 普朗克常数
            ν = self.c / self.cavity.wavelength  # 激光频率
            
            ΔΩ_shot = (1 / K) * np.sqrt(h * ν / (2 * power))
            return ΔΩ_shot
        else:
            # 基于精细度的灵敏度
            F = self.cavity.finesse
            τ = self.cavity.perimeter / (self.c * F)  # 光子寿命
            ΔΩ = 1 / (K * np.sqrt(2 * τ))
            return ΔΩ
    
    def beat_frequency(self, rotation_rate: np.ndarray, bias_frequency: float = 100e3) -> np.ndarray:
        """
        计算拍频信号
        
        Args:
            rotation_rate: 旋转角速度, rad/s
            bias_frequency: 偏置频率, Hz
            
        Returns:
            拍频, Hz
        """
        Δf = self.frequency_shift(rotation_rate)
        f_beat = bias_frequency + Δf
        return f_beat
    
    def simulate_output(
        self, 
        rotation_rate: np.ndarray,
        time: np.ndarray,
        bias_frequency: float = 100e3,
        noise_level: float = 1e-3
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        模拟陀螺输出信号
        
        Args:
            rotation_rate: 旋转角速度时间序列, rad/s
            time: 时间序列, s
            bias_frequency: 偏置频率, Hz
            noise_level: 噪声水平
            
        Returns:
            (f_beat, phase): 拍频和相位时间序列
        """
        # 计算拍频
        f_beat = self.beat_frequency(rotation_rate, bias_frequency)
        
        # 积分得到相位
        phase = np.cumsum(2 * np.pi * f_beat) * (time[1] - time[0])
        
        # 添加噪声
        if noise_level > 0:
            phase_noise = np.random.normal(0, noise_level, len(phase))
            phase += phase_noise
            
        return f_beat, phase