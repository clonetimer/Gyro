"""
跨阻放大器模型
==========

实现激光陀螺光电探测器的跨阻放大器模型。
包含：稳定性分析、噪声分析、带宽优化等。
"""

import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import warnings

from .opamp_models import BehavioralOpAmp, OpAmpParameters

@dataclass
class PhotodiodeParameters:
    """光电二极管参数"""
    responsivity: float = 0.5          # 响应度 (A/W)
    dark_current: float = 1e-9         # 暗电流 (A)
    capacitance: float = 10e-12        # 结电容 (F)
    shunt_resistance: float = 1e9      # 并联电阻 (Ω)
    series_resistance: float = 10      # 串联电阻 (Ω)
    area: float = 1e-6                 # 光敏面积 (m²)
    wavelength: float = 632.8e-9       # 峰值波长 (m)

class TransimpedanceAmplifier:
    """
    跨阻放大器设计器
    
    实现跨阻放大器的设计、分析和优化。
    包含：稳定性补偿、噪声优化、带宽计算等。
    """
    
    def __init__(self, 
                 opamp: BehavioralOpAmp,
                 Rf: float = 100e3,      # 反馈电阻 (Ω)
                 Cf: Optional[float] = None,  # 反馈电容 (F)
                 photodiode: Optional[PhotodiodeParameters] = None):
        """
        初始化跨阻放大器
        
        Args:
            opamp: 运放模型
            Rf: 反馈电阻
            Cf: 反馈电容（可选，自动计算如果为None）
            photodiode: 光电二极管参数
        """
        self.opamp = opamp
        self.Rf = Rf
        
        # 设置默认光电二极管参数
        self.photodiode = photodiode or PhotodiodeParameters()
        
        # 自动计算补偿电容
        if Cf is None:
            self.Cf = self._calculate_compensation_capacitance()
        else:
            self.Cf = Cf
            
        # 计算关键参数
        self._calculate_performance()
        
    def _calculate_compensation_capacitance(self) -> float:
        """计算稳定性补偿电容"""
        # 米勒补偿电容计算公式
        # Cf = sqrt(Cd / (2π * Rf * GBW))
        
        Cd = self.photodiode.capacitance
        GBW = self.opamp.params.GBW
        
        # 计算理论补偿电容
        Cf_theory = np.sqrt(Cd / (2 * np.pi * self.Rf * GBW))
        
        # 添加20%余量
        Cf = 1.2 * Cf_theory
        
        # 确保最小值
        Cf_min = 0.1e-12  # 0.1pF
        return max(Cf, Cf_min)
    
    def _calculate_performance(self):
        """计算性能参数"""
        # 跨阻增益
        self.transimpedance_gain = -self.Rf  # 负号表示反相
        
        # 带宽计算
        self._calculate_bandwidth()
        
        # 噪声计算
        self._calculate_noise()
        
        # 稳定性分析
        self._analyze_stability()
        
    def _calculate_bandwidth(self):
        """计算带宽"""
        # 主要极点频率
        fp1 = 1 / (2 * np.pi * self.Rf * self.Cf)
        
        # 运放带宽限制
        fp2 = self.opamp.params.GBW / (1 + self.Rf / 1e3)  # 简化模型
        
        # 总带宽（取较小的）
        self.bandwidth_3db = min(fp1, fp2)
        
        # 上升时间估计
        self.rise_time = 0.35 / self.bandwidth_3db if self.bandwidth_3db > 0 else 0
        
    def _calculate_noise(self):
        """计算噪声贡献"""
        # 反馈电阻热噪声
        k = 1.38e-23  # 玻尔兹曼常数
        T = 300       # 温度 (K)
        en_Rf = np.sqrt(4 * k * T * self.Rf)  # V/√Hz
        
        # 运放电压噪声（直接贡献）
        en_opamp = self.opamp.params.en
        
        # 运放电流噪声在反馈电阻上的贡献
        in_opamp = self.opamp.params.in_n
        en_in = in_opamp * self.Rf  # V/√Hz
        
        # 光电二极管噪声（散粒噪声）
        # 需要知道光电流，这里先设为0
        en_diode = 0
        
        # 总输入参考噪声电压
        self.input_noise_density = np.sqrt(
            en_Rf**2 + en_opamp**2 + en_in**2 + en_diode**2
        )
        
        # 总输出噪声电压（乘以跨阻增益）
        self.output_noise_density = self.input_noise_density * abs(self.transimpedance_gain)
        
        # 计算总RMS噪声（在带宽内积分）
        f = np.logspace(0, np.log10(self.bandwidth_3db), 1000)
        noise_psd = self.output_noise_density**2 * np.ones_like(f)
        total_noise_power = np.trapz(noise_psd, f)
        self.output_noise_rms = np.sqrt(total_noise_power)
        
    def _analyze_stability(self):
        """分析稳定性"""
        # 计算相位裕度
        f = np.logspace(1, 9, 1000)  # 10Hz到1GHz
        
        # 计算开环传递函数
        Aol = self.opamp.transfer_function(f)
        
        # 计算反馈网络传递函数
        Zf = self.Rf / (1 + 1j*2*np.pi*f*self.Rf*self.Cf)
        Zd = 1/(1j*2*np.pi*f*self.photodiode.capacitance)
        
        beta = Zd / (Zd + Zf)  # 反馈系数
        
        # 环路增益
        L = Aol * beta
        
        # 计算增益和相位裕度
        mag = 20 * np.log10(np.abs(L))
        phase = np.angle(L, deg=True)
        
        # 找增益交点
        idx_gc = np.argmin(np.abs(mag))  # 最接近0dB的点
        self.gain_crossover_freq = f[idx_gc]
        self.phase_margin = 180 + phase[idx_gc]
        
        # 稳定性判断
        self.is_stable = self.phase_margin > 45  # 45度相位裕度阈值
        
    def frequency_response(self, f: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        计算频率响应
        
        Args:
            f: 频率数组 (Hz)
            
        Returns:
            (magnitude, phase): 幅值和相位响应
        """
        # 反馈阻抗
        Zf = self.Rf / (1 + 1j*2*np.pi*f*self.Rf*self.Cf)
        
        # 光电二极管阻抗（简化）
        Zd = 1/(1j*2*np.pi*f*self.photodiode.capacitance)
        
        # 运放开环增益
        Aol = self.opamp.transfer_function(f)
        
        # 闭环增益
        Acl = -Zf / (1 + (Zf + Zd)/(Aol * Zd))
        
        # 转换为dB和度
        magnitude = 20 * np.log10(np.abs(Acl))
        phase = np.angle(Acl, deg=True)
        
        return magnitude, phase
    
    def noise_spectrum(self, f: np.ndarray) -> Dict[str, np.ndarray]:
        """
        计算噪声频谱
        
        Args:
            f: 频率数组 (Hz)
            
        Returns:
            noise_data: 各噪声源频谱
        """
        # 反馈电阻热噪声
        k = 1.38e-23
        T = 300
        en_Rf = np.sqrt(4 * k * T * self.Rf) * np.ones_like(f)
        
        # 运放电压噪声
        en_opamp = self.opamp.noise_spectrum(f)['voltage_psd']
        
        # 运放电流噪声
        in_opamp = self.opamp.noise_spectrum(f)['current_psd']
        en_in = in_opamp * self.Rf
        
        # 光电二极管噪声（散粒噪声，需要光电流信息）
        I_photo = 1e-6  # 假设1μA光电流
        q = 1.602e-19
        en_diode = np.sqrt(2 * q * I_photo) * self.Rf
        
        # 总噪声
        total_psd = en_Rf**2 + en_opamp + en_in**2 + en_diode**2
        
        return {
            'frequency': f,
            'resistor_noise': en_Rf,
            'opamp_voltage_noise': np.sqrt(en_opamp),
            'opamp_current_noise': en_in,
            'diode_noise': en_diode,
            'total_noise': np.sqrt(total_psd),
            'total_psd': total_psd
        }
    
    def optimize_for_bandwidth(self, 
                              target_bandwidth: float,
                              max_Rf: float = 10e6,
                              min_Cf: float = 0.1e-12) -> Dict:
        """
        优化参数以达到目标带宽
        
        Args:
            target_bandwidth: 目标带宽 (Hz)
            max_Rf: 最大反馈电阻 (Ω)
            min_Cf: 最小反馈电容 (F)
            
        Returns:
            optimization: 优化结果
        """
        # 简化优化算法
        # 1. 根据目标带宽计算所需GBW
        required_GBW = target_bandwidth * 10  # 10倍余量
        
        # 2. 计算最大可能的Rf
        Cd = self.photodiode.capacitance
        Rf_max = 1 / (2 * np.pi * target_bandwidth * Cd)
        Rf_opt = min(Rf_max, max_Rf)
        
        # 3. 计算补偿电容
        Cf_opt = np.sqrt(Cd / (2 * np.pi * Rf_opt * required_GBW))
        Cf_opt = max(Cf_opt, min_Cf)
        
        # 4. 检查运放是否满足要求
        opamp_adequate = self.opamp.params.GBW >= required_GBW
        
        return {
            'target_bandwidth': target_bandwidth,
            'achievable_bandwidth': min(target_bandwidth, 1/(2*np.pi*Rf_opt*Cd)),
            'Rf_optimized': Rf_opt,
            'Cf_optimized': Cf_opt,
            'required_GBW': required_GBW,
            'opamp_adequate': opamp_adequate,
            'transimpedance_gain': Rf_opt
        }
    
    def calculate_dynamic_range(self, 
                               max_photocurrent: float = 100e-6) -> Dict:
        """
        计算动态范围
        
        Args:
            max_photocurrent: 最大光电流 (A)
            
        Returns:
            dynamic_range: 动态范围参数
        """
        # 最小可检测信号（由噪声决定）
        BW = self.bandwidth_3db
        total_noise = self.output_noise_rms
        
        # NEP (Noise Equivalent Power)
        R = self.photodiode.responsivity
        NEP = total_noise / (R * self.Rf * np.sqrt(BW))
        
        # 最小可检测光电流
        I_min = total_noise / self.Rf
        
        # 最大输出摆幅
        Vout_max = min(self.opamp.params.Vout_max, 
                      self.opamp.Vcc - 0.5)
        I_max = Vout_max / self.Rf
        
        # 动态范围 (dB)
        DR_linear = I_max / I_min
        DR_dB = 20 * np.log10(DR_linear)
        
        return {
            'noise_floor_current': I_min,
            'max_current': I_max,
            'dynamic_range_linear': DR_linear,
            'dynamic_range_dB': DR_dB,
            'NEP': NEP,
            'output_voltage_range': [-Vout_max, Vout_max]
        }
    
    def simulate_transient_response(self, 
                                   photocurrent: np.ndarray,
                                   time: np.ndarray,
                                   add_noise: bool = True) -> Dict:
        """
        仿真瞬态响应
        
        Args:
            photocurrent: 光电流时间序列 (A)
            time: 时间序列 (s)
            add_noise: 是否添加噪声
            
        Returns:
            response: 瞬态响应数据
        """
        dt = time[1] - time[0]
        
        # 模拟运放的响应
        # 简化模型：一阶低通滤波器
        tau = 1 / (2 * np.pi * self.bandwidth_3db)
        
        # 计算理想输出电压
        Vout_ideal = -photocurrent * self.Rf
        
        # 应用带宽限制
        alpha = dt / (dt + tau)
        Vout_filtered = np.zeros_like(Vout_ideal)
        
        for i in range(1, len(Vout_ideal)):
            Vout_filtered[i] = (alpha * Vout_ideal[i] + 
                               (1 - alpha) * Vout_filtered[i-1])
        
        # 添加噪声
        if add_noise:
            noise = np.random.randn(len(time)) * self.output_noise_rms
            Vout_filtered += noise
            
        # 应用输出限幅
        Vout_limited = np.clip(Vout_filtered,
                              -self.opamp.params.Vout_max,
                              self.opamp.params.Vout_max)
        
        return {
            'time': time,
            'photocurrent': photocurrent,
            'Vout_ideal': Vout_ideal,
            'Vout_filtered': Vout_filtered,
            'Vout_limited': Vout_limited,
            'dt': dt,
            'bandwidth': self.bandwidth_3db
        }
    
    def design_summary(self) -> str:
        """生成设计摘要"""
        summary = "="*60 + "\n"
        summary += "跨阻放大器设计摘要\n"
        summary += "="*60 + "\n\n"
        
        summary += f"运放型号: {self.opamp.params.name}\n"
        summary += f"反馈电阻 Rf: {self.Rf:.2e} Ω\n"
        summary += f"反馈电容 Cf: {self.Cf:.2e} F\n"
        summary += f"跨阻增益: {self.transimpedance_gain:.2e} V/A\n\n"
        
        summary += f"带宽 (-3dB): {self.bandwidth_3db:.2e} Hz\n"
        summary += f"上升时间 (10%-90%): {self.rise_time:.2e} s\n"
        summary += f"相位裕度: {self.phase_margin:.1f}°\n"
        summary += f"稳定性: {'稳定' if self.is_stable else '不稳定'}\n\n"
        
        summary += f"输入噪声密度: {self.input_noise_density:.2e} V/√Hz\n"
        summary += f"输出噪声密度: {self.output_noise_density:.2e} V/√Hz\n"
        summary += f"总输出噪声 (RMS): {self.output_noise_rms:.2e} V\n"
        
        # 动态范围
        dr = self.calculate_dynamic_range()
        summary += f"\n动态范围: {dr['dynamic_range_dB']:.1f} dB\n"
        summary += f"最小可检测电流: {dr['noise_floor_current']:.2e} A\n"
        summary += f"NEP: {dr['NEP']:.2e} W/√Hz\n"
        
        return summary

class TiaDesigner:
    """跨阻放大器设计助手"""
    
    def __init__(self):
        self.designs = {}
        
    def design_for_bandwidth(self, 
                            target_bandwidth: float,
                            photodiode: PhotodiodeParameters,
                            opamp_candidates: Dict[str, BehavioralOpAmp]) -> Dict:
        """
        为特定带宽设计TIA
        
        Args:
            target_bandwidth: 目标带宽 (Hz)
            photodiode: 光电二极管参数
            opamp_candidates: 候选运放字典
            
        Returns:
            designs: 设计方案
        """
        designs = {}
        
        for name, opamp in opamp_candidates.items():
            try:
                # 创建初始TIA
                tia = TransimpedanceAmplifier(
                    opamp=opamp,
                    Rf=100e3,
                    photodiode=photodiode
                )
                
                # 优化参数
                optimization = tia.optimize_for_bandwidth(target_bandwidth)
                
                if optimization['opamp_adequate']:
                    # 使用优化参数重新创建TIA
                    tia_opt = TransimpedanceAmplifier(
                        opamp=opamp,
                        Rf=optimization['Rf_optimized'],
                        Cf=optimization['Cf_optimized'],
                        photodiode=photodiode
                    )
                    
                    # 性能评估
                    dr = tia_opt.calculate_dynamic_range()
                    
                    designs[name] = {
                        'tia': tia_opt,
                        'optimization': optimization,
                        'dynamic_range': dr,
                        'phase_margin': tia_opt.phase_margin,
                        'noise_rms': tia_opt.output_noise_rms
                    }
                    
            except Exception as e:
                print(f"运放 {name} 设计失败: {e}")
                
        return designs
    
    def compare_designs(self, designs: Dict[str, Dict]) -> Dict:
        """
        比较多个设计方案
        
        Args:
            designs: 设计方案字典
            
        Returns:
            comparison: 比较结果
        """
        comparison = {}
        
        for name, design in designs.items():
            tia = design['tia']
            
            comparison[name] = {
                'bandwidth': tia.bandwidth_3db,
                'gain': tia.transimpedance_gain,
                'phase_margin': tia.phase_margin,
                'output_noise': tia.output_noise_rms,
                'dynamic_range_db': design['dynamic_range']['dynamic_range_dB'],
                'Rf': tia.Rf,
                'Cf': tia.Cf,
                'opamp': tia.opamp.params.name,
                'opamp_price': tia.opamp.params.price
            }
            
        return comparison
    
    def select_best_design(self, 
                          designs: Dict[str, Dict],
                          weights: Optional[Dict[str, float]] = None) -> Tuple[str, Dict]:
        """
        选择最佳设计方案
        
        Args:
            designs: 设计方案
            weights: 权重分配
            
        Returns:
            (best_name, best_design): 最佳设计名称和方案
        """
        if weights is None:
            weights = {
                'bandwidth': 0.25,
                'noise': 0.25,
                'stability': 0.2,
                'dynamic_range': 0.2,
                'cost': 0.1
            }
            
        scores = {}
        
        for name, design in designs.items():
            tia = design['tia']
            
            # 归一化各项指标
            max_bandwidth = max(d['tia'].bandwidth_3db for d in designs.values())
            min_noise = min(d['tia'].output_noise_rms for d in designs.values())
            max_phase_margin = max(d['tia'].phase_margin for d in designs.values())
            max_dr = max(d['dynamic_range']['dynamic_range_dB'] for d in designs.values())
            min_price = min(d['tia'].opamp.params.price for d in designs.values())
            
            # 计算得分（越高越好）
            bandwidth_score = tia.bandwidth_3db / max_bandwidth if max_bandwidth > 0 else 0
            
            if min_noise > 0:
                noise_score = min_noise / tia.output_noise_rms
            else:
                noise_score = 1 if tia.output_noise_rms == 0 else 0
                
            stability_score = tia.phase_margin / max_phase_margin if max_phase_margin > 0 else 0
            
            dr_score = design['dynamic_range']['dynamic_range_dB'] / max_dr if max_dr > 0 else 0
            
            if tia.opamp.params.price > 0:
                cost_score = min_price / tia.opamp.params.price
            else:
                cost_score = 1
                
            # 加权总分
            total_score = (
                weights['bandwidth'] * bandwidth_score +
                weights['noise'] * noise_score +
                weights['stability'] * stability_score +
                weights['dynamic_range'] * dr_score +
                weights['cost'] * cost_score
            )
            
            scores[name] = {
                'total_score': total_score,
                'components': {
                    'bandwidth': bandwidth_score,
                    'noise': noise_score,
                    'stability': stability_score,
                    'dynamic_range': dr_score,
                    'cost': cost_score
                }
            }
            
        # 找到最佳设计
        best_name = max(scores.items(), key=lambda x: x[1]['total_score'])[0]
        
        return best_name, {
            'design': designs[best_name],
            'score': scores[best_name],
            'summary': designs[best_name]['tia'].design_summary()
        }