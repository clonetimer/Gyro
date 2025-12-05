"""
跨阻放大器模型
==============

实现跨阻放大器的行为模型，包括带宽、噪声、稳定性分析等非理想特性。
"""

import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from .opamp_models import BehavioralOpAmp, OpAmpParameters
import matplotlib.pyplot as plt

@dataclass
class PhotodiodeModel:
    """光电二极管模型"""
    # 核心参数
    responsivity: float = 0.5        # 响应度 (A/W)
    dark_current: float = 1e-9       # 暗电流 (A)
    capacitance: float = 10e-12      # 结电容 (F)
    bandwidth: float = 100e6         # 3dB带宽 (Hz)
    shunt_resistance: float = 1e8    # 分流电阻 (Ω)
    series_resistance: float = 50    # 串联电阻 (Ω)
    noise_equivalent_power: float = 3e-15  # 噪声等效功率 (W/√Hz)
    
    def __post_init__(self):
        """参数验证"""
        if self.responsivity < 0:
            raise ValueError("响应度不能为负")
        if self.dark_current < 0:
            raise ValueError("暗电流不能为负")
        if self.capacitance < 0:
            raise ValueError("电容不能为负")
    
    def current_from_power(self, optical_power: float) -> float:
        """
        从光功率计算输出电流
        
        Args:
            optical_power: 输入光功率 (W)
            
        Returns:
            I_out: 输出电流 (A)
        """
        return self.responsivity * optical_power + self.dark_current
    
    def noise_spectrum(self, f: np.ndarray, temperature: float = 25.0) -> np.ndarray:
        """
        计算光电二极管的噪声功率谱密度
        
        Args:
            f: 频率数组 (Hz)
            temperature: 温度 (°C)
            
        Returns:
            noise_psd: 噪声功率谱密度 (A²/Hz)
        """
        k = 1.38e-23  # 玻尔兹曼常数
        T = 273 + temperature  # 开尔文温度
        
        # 热噪声
        thermal_noise = 4 * k * T / self.shunt_resistance
        
        # 散粒噪声（暗电流）
        shot_noise = 2 * 1.6e-19 * self.dark_current
        
        # 1/f噪声（简化模型）
        flicker_noise = 1e-28 / (f + 1e-10)  # 假设1/f噪声密度
        
        return thermal_noise + shot_noise + flicker_noise

@dataclass
class TransimpedanceAmpParameters:
    """跨阻放大器参数数据类"""
    # 核心参数
    Rf: float = 1e6              # 反馈电阻 (Ω)
    Cf: float = 10e-12           # 反馈电容 (F)
    Cin: float = 10e-12          # 输入电容 (F)
    Rin: float = 1e12            # 输入电阻 (Ω)
    
    # 运放参数
    opamp_params: Optional[OpAmpParameters] = None
    
    # 光电二极管参数
    photodiode: Optional[PhotodiodeModel] = None
    
    # 电源参数
    Vcc: float = 15.0            # 电源电压 (V)
    
    # 温度参数
    temperature: float = 25.0    # 温度 (°C)
    
    def __post_init__(self):
        """参数验证和初始化"""
        if self.Rf <= 0:
            raise ValueError("反馈电阻必须大于0")
        if self.Cf < 0:
            raise ValueError("反馈电容不能为负")
        if self.Cin < 0:
            raise ValueError("输入电容不能为负")
        if self.Rin <= 0:
            raise ValueError("输入电阻必须大于0")
        
        # 如果提供了光电二极管模型，使用其电容
        if self.photodiode is not None:
            self.Cin = self.photodiode.capacitance

class TransimpedanceAmplifier:
    """跨阻放大器行为模型"""
    
    def __init__(self, params: TransimpedanceAmpParameters):
        """
        初始化跨阻放大器模型
        
        Args:
            params: 跨阻放大器参数
        """
        self.params = params
        
        # 初始化运放模型
        if params.opamp_params is not None:
            self.opamp = BehavioralOpAmp(params.opamp_params, params.temperature, params.Vcc)
        else:
            self.opamp = BehavioralOpAmp(OpAmpParameters(), params.temperature, params.Vcc)
        
        # 计算派生参数
        self._calculate_derived_params()
    
    def _calculate_derived_params(self):
        """计算派生参数"""
        # 计算输入节点总电容
        self.C_total = self.params.Cin + self.opamp.params.Cin if hasattr(self.opamp.params, 'Cin') else self.params.Cin
        
        # 计算增益带宽积限制
        self.GBW_limit = self.opamp.params.GBW
        
        # 计算反馈网络的极点频率
        self.f_pole_feedback = 1 / (2 * np.pi * self.params.Rf * (self.params.Cf + self.C_total))
        
        # 计算开环增益
        self.Aol = self.opamp.params.Aol
    
    def transfer_function(self, f: np.ndarray) -> np.ndarray:
        """
        计算跨阻放大器的频率响应
        
        Args:
            f: 频率数组 (Hz)
            
        Returns:
            Zt: 跨阻增益 (Ω)
        """
        s = 1j * 2 * np.pi * f
        
        # 运放开环传递函数
        A_ol = self.opamp.transfer_function(f)
        
        # 反馈网络阻抗
        Zf = 1 / (1/self.params.Rf + s*self.params.Cf)
        Zin = 1 / (1/self.params.Rin + s*self.C_total)
        
        # 反馈系数
        beta = Zin / (Zin + Zf)
        
        # 闭环跨阻增益
        Zt = Zf / (1 + 1/(A_ol * beta))
        
        return Zt
    
    def noise_spectrum(self, f: np.ndarray) -> Dict[str, np.ndarray]:
        """
        计算跨阻放大器的噪声功率谱密度
        
        Args:
            f: 频率数组 (Hz)
            
        Returns:
            noise_psd: 噪声PSD字典，包含电压噪声和电流噪声
        """
        # 运放噪声
        en_opamp = self.opamp.voltage_noise(f)
        in_opamp = self.opamp.current_noise(f)
        
        # 反馈电阻热噪声
        k = 1.38e-23  # 玻尔兹曼常数
        T = 273 + self.params.temperature  # 开尔文温度
        en_Rf = np.sqrt(4 * k * T * self.params.Rf)
        
        # 输入电阻热噪声
        en_Rin = np.sqrt(4 * k * T * self.params.Rin)
        
        # 计算总电压噪声
        Zt = self.transfer_function(f)
        
        # 转换为输出噪声
        en_total = np.sqrt(
            (en_opamp * (1 + self.params.Rf/(self.params.Rin + 1/(1j*2*np.pi*f*self.C_total))))**2 +
            (in_opamp * self.params.Rf)**2 +
            (en_Rf)**2 +
            (en_Rin * self.params.Rf/self.params.Rin)**2
        )
        
        # 转换为电流噪声（输入参考）
        in_total = en_total / np.abs(Zt)
        
        return {
            'voltage_psd': np.abs(en_total)**2,
            'current_psd': np.abs(in_total)**2,
            'frequency': f
        }
    
    def calculate_bandwidth(self) -> float:
        """
        计算跨阻放大器的-3dB带宽
        
        Returns:
            bandwidth: -3dB带宽 (Hz)
        """
        # 生成频率数组
        f = np.logspace(0, 9, 1000)
        Zt = self.transfer_function(f)
        
        # 计算增益
        gain = 20 * np.log10(np.abs(Zt) / np.abs(Zt[0]))
        
        # 找到-3dB点
        idx = np.where(gain <= -3)[0]
        if len(idx) > 0:
            return f[idx[0]]
        else:
            return f[-1]
    
    def calculate_transimpedance(self, f: float = 1000) -> float:
        """
        计算指定频率下的跨阻增益
        
        Args:
            f: 频率 (Hz)
            
        Returns:
            Zt: 跨阻增益 (Ω)
        """
        return np.abs(self.transfer_function(np.array([f]))[0])
    
    def stability_analysis(self) -> Dict[str, float]:
        """
        分析跨阻放大器的稳定性
        
        Returns:
            stability: 稳定性分析结果，包含相位裕度和增益裕度
        """
        # 生成频率数组
        f = np.logspace(0, 9, 1000)
        
        # 计算环路增益
        A_ol = self.opamp.transfer_function(f)
        Zf = 1 / (1/self.params.Rf + 1j*2*np.pi*f*self.params.Cf)
        Zin = 1 / (1/self.params.Rin + 1j*2*np.pi*f*self.C_total)
        beta = Zin / (Zin + Zf)
        loop_gain = A_ol * beta
        
        # 计算幅值和相位
        mag = 20 * np.log10(np.abs(loop_gain))
        phase = np.angle(loop_gain, deg=True)
        
        # 找增益交点频率（|loop_gain|=1或0dB）
        idx_gc = np.argmin(np.abs(mag))  # 最接近0dB的点
        f_gc = f[idx_gc]
        phase_margin = 180 + phase[idx_gc]
        
        # 找相位交点频率（相位=-180°）
        idx_pc = np.argmin(np.abs(phase + 180))
        f_pc = f[idx_pc]
        gain_margin = -mag[idx_pc]  # 在相位交点处的增益裕度
        
        return {
            'frequency': f,
            'loop_gain': loop_gain,
            'magnitude': mag,
            'phase': phase,
            'gain_crossover_freq': f_gc,
            'phase_margin': phase_margin,
            'phase_crossover_freq': f_pc,
            'gain_margin': gain_margin,
            'stable': bool(phase_margin > 0 and gain_margin > 0)
        }
    
    def step_response(self, dt: float, duration: float, Iin: float) -> Dict[str, np.ndarray]:
        """
        仿真跨阻放大器的阶跃响应
        
        Args:
            dt: 时间步长 (s)
            duration: 仿真时长 (s)
            Iin: 输入电流阶跃幅度 (A)
            
        Returns:
            response: 阶跃响应结果，包含时间和输出电压
        """
        # 生成时间数组
        time = np.arange(0, duration, dt)
        
        # 生成输入电流阶跃
        Iin_step = np.ones_like(time) * Iin
        
        # 计算输出电压（简化模型，基于频率响应的逆傅里叶变换）
        # 这里使用一阶近似
        f3db = self.calculate_bandwidth()
        tau = 1 / (2 * np.pi * f3db)
        Vout = Iin * self.params.Rf * (1 - np.exp(-time/tau))
        
        return {
            'time': time,
            'input_current': Iin_step,
            'output_voltage': Vout
        }
    
    def calculate_rise_time(self) -> float:
        """
        计算跨阻放大器的上升时间
        
        Returns:
            tr: 上升时间 (s)
        """
        f3db = self.calculate_bandwidth()
        if f3db > 0:
            return 0.35 / f3db  # 近似公式：上升时间 ≈ 0.35 / 带宽
        else:
            return np.inf
    
    def optimize_feedback_network(self, target_bandwidth: float) -> Dict[str, float]:
        """
        优化反馈网络参数以达到目标带宽
        
        Args:
            target_bandwidth: 目标带宽 (Hz)
            
        Returns:
            optimized: 优化后的参数
        """
        # 计算所需的反馈电容
        Cf_optimized = 1 / (2 * np.pi * target_bandwidth * self.params.Rf) - self.C_total
        
        if Cf_optimized < 0:
            Cf_optimized = 0
            # 如果反馈电容为负，需要减小反馈电阻
            Rf_optimized = 1 / (2 * np.pi * target_bandwidth * (self.params.Cf + self.C_total))
        else:
            Rf_optimized = self.params.Rf
        
        return {
            'Rf_optimized': Rf_optimized,
            'Cf_optimized': Cf_optimized,
            'expected_bandwidth': target_bandwidth
        }
    
    def plot_frequency_response(self, f_min: float = 1, f_max: float = 1e7, save_path: Optional[str] = None):
        """
        绘制频率响应曲线
        
        Args:
            f_min: 起始频率 (Hz)
            f_max: 终止频率 (Hz)
            save_path: 保存路径，None表示不保存
        """
        f = np.logspace(np.log10(f_min), np.log10(f_max), 1000)
        Zt = self.transfer_function(f)
        
        plt.figure(figsize=(10, 6))
        
        # 绘制幅值响应
        plt.subplot(2, 1, 1)
        plt.semilogx(f, 20 * np.log10(np.abs(Zt)))
        plt.grid(True, which='both', ls='--')
        plt.ylabel('幅值 (dBΩ)')
        plt.title('跨阻放大器频率响应')
        plt.ylim([-20, 20 * np.log10(self.params.Rf) + 10])
        
        # 绘制相位响应
        plt.subplot(2, 1, 2)
        plt.semilogx(f, np.angle(Zt, deg=True))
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
    
    def plot_noise_spectrum(self, f_min: float = 1, f_max: float = 1e7, save_path: Optional[str] = None):
        """
        绘制噪声功率谱密度曲线
        
        Args:
            f_min: 起始频率 (Hz)
            f_max: 终止频率 (Hz)
            save_path: 保存路径，None表示不保存
        """
        f = np.logspace(np.log10(f_min), np.log10(f_max), 1000)
        noise = self.noise_spectrum(f)
        
        plt.figure(figsize=(10, 6))
        
        # 绘制电压噪声
        plt.subplot(2, 1, 1)
        plt.loglog(f, np.sqrt(noise['voltage_psd']))
        plt.grid(True, which='both', ls='--')
        plt.ylabel('输出电压噪声密度 (V/√Hz)')
        plt.title('跨阻放大器噪声谱')
        
        # 绘制电流噪声（输入参考）
        plt.subplot(2, 1, 2)
        plt.loglog(f, np.sqrt(noise['current_psd']))
        plt.grid(True, which='both', ls='--')
        plt.xlabel('频率 (Hz)')
        plt.ylabel('输入电流噪声密度 (A/√Hz)')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"噪声谱图已保存至: {save_path}")
        else:
            plt.show()

class TransimpedanceAmpDesigner:
    """跨阻放大器设计工具"""
    
    def __init__(self):
        self.designs = []
    
    def create_design(self, params: TransimpedanceAmpParameters) -> TransimpedanceAmplifier:
        """
        创建跨阻放大器设计
        
        Args:
            params: 跨阻放大器参数
            
        Returns:
            tia: 跨阻放大器实例
        """
        tia = TransimpedanceAmplifier(params)
        self.designs.append(tia)
        return tia
    
    def compare_designs(self, f: np.ndarray) -> Dict[str, List[np.ndarray]]:
        """
        比较多个跨阻放大器设计
        
        Args:
            f: 频率数组 (Hz)
            
        Returns:
            comparison: 比较结果
        """
        if not self.designs:
            raise ValueError("没有设计可以比较")
        
        results = {
            'frequency': f,
            'gain': [],
            'phase': [],
            'bandwidth': [],
            'noise': []
        }
        
        for tia in self.designs:
            Zt = tia.transfer_function(f)
            results['gain'].append(20 * np.log10(np.abs(Zt)))
            results['phase'].append(np.angle(Zt, deg=True))
            results['bandwidth'].append(tia.calculate_bandwidth())
            
            noise = tia.noise_spectrum(f)
            results['noise'].append(np.sqrt(noise['voltage_psd']))
        
        return results
    
    def find_optimal_design(self, target_bandwidth: float, target_noise: float) -> TransimpedanceAmplifier:
        """
        找到最优设计
        
        Args:
            target_bandwidth: 目标带宽 (Hz)
            target_noise: 目标噪声 (V/√Hz)
            
        Returns:
            optimal_tia: 最优跨阻放大器设计
        """
        if not self.designs:
            raise ValueError("没有设计可以比较")
        
        best_score = np.inf
        optimal_tia = None
        
        for tia in self.designs:
            bw = tia.calculate_bandwidth()
            noise = np.mean(tia.noise_spectrum(np.array([1e3, 1e4, 1e5]))['voltage_psd'])
            
            # 计算得分（带宽和噪声的加权和）
            score = abs(bw - target_bandwidth)/target_bandwidth + abs(noise - target_noise)/target_noise
            
            if score < best_score:
                best_score = score
                optimal_tia = tia
        
        return optimal_tia

class TiaDesigner(TransimpedanceAmpDesigner):
    """跨阻放大器设计工具（别名，向后兼容）"""
    pass
