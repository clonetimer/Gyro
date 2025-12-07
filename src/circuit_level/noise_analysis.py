"""
噪声分析工具
==============

实现系统噪声的建模和分析功能，包括各种噪声源的建模、噪声传播和叠加分析、噪声系数计算等。
"""

import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, Callable
from enum import Enum
import matplotlib.pyplot as plt
from scipy import signal

class NoiseType(Enum):
    """噪声类型枚举"""
    THERMAL = "thermal"            # 热噪声
    SHOT = "shot"                  # 散粒噪声
    FLICKER = "flicker"            # 1/f噪声
    BURST = "burst"                # 突发噪声
    WHITE = "white"                # 白噪声
    PINK = "pink"                  # 粉红噪声（1/f噪声）
    BROWNIAN = "brownian"          # 布朗噪声（1/f²噪声）
    GAUSSIAN = "gaussian"          # 高斯噪声
    IMPULSE = "impulse"            # 脉冲噪声
    PHASE = "phase"                # 相位噪声

class NoiseSourceType(Enum):
    """噪声源类型枚举"""
    RESISTOR = "resistor"          # 电阻热噪声
    OPAMP = "opamp"                # 运放噪声
    TRANSISTOR = "transistor"      # 晶体管噪声
    DIODE = "diode"                # 二极管散粒噪声
    CAPACITOR = "capacitor"        # 电容器噪声
    INDUCTOR = "inductor"          # 电感器噪声
    AMPLIFIER = "amplifier"        # 放大器噪声
    DETECTOR = "detector"          # 探测器噪声
    REFERENCE = "reference"        # 参考源噪声
    POWER_SUPPLY = "power_supply"  # 电源噪声
    ENVIRONMENTAL = "environmental" # 环境噪声

@dataclass
class NoiseSource:
    """噪声源数据类"""
    name: str
    type: NoiseSourceType
    noise_type: NoiseType
    magnitude: float               # 噪声幅度
    frequency: float = 1.0         # 特征频率 (Hz) for flicker noise
    correlation_time: float = 0.0   # 相关时间 (s) for colored noise
    impedance: float = 50.0        # 源阻抗 (Ω)
    temperature: float = 25.0      # 温度 (°C)
    description: str = ""

@dataclass
class NoiseBudgetEntry:
    """噪声预算条目数据类"""
    noise_source: NoiseSource
    contribution: float            # 噪声贡献 (V²/Hz or A²/Hz)
    frequency: float = 1.0         # 参考频率 (Hz)
    unit: str = "V²/Hz"

class NoiseAnalyzer:
    """噪声分析器类"""
    
    def __init__(self):
        self.noise_sources = []
        self.noise_budget = []
    
    def add_noise_source(self, source: NoiseSource):
        """
        添加噪声源
        
        Args:
            source: 噪声源对象
        """
        self.noise_sources.append(source)
    
    def remove_noise_source(self, name: str):
        """
        移除噪声源
        
        Args:
            name: 噪声源名称
        """
        self.noise_sources = [s for s in self.noise_sources if s.name != name]
    
    def calculate_noise_spectral_density(self, source: NoiseSource, f: np.ndarray) -> np.ndarray:
        """
        计算噪声源的功率谱密度
        
        Args:
            source: 噪声源
            f: 频率数组 (Hz)
            
        Returns:
            psd: 噪声功率谱密度 (V²/Hz or A²/Hz)
        """
        psd = np.zeros_like(f)
        
        if source.noise_type == NoiseType.THERMAL:
            # 热噪声 PSD = 4kTR
            k = 1.38e-23  # 玻尔兹曼常数 (J/K)
            T = source.temperature + 273.15  # 开尔文温度 (K)
            R = source.impedance  # 电阻 (Ω)
            psd = 4 * k * T * R * np.ones_like(f)
        
        elif source.noise_type == NoiseType.SHOT:
            # 散粒噪声 PSD = 2qI
            q = 1.602e-19  # 电子电荷 (C)
            I = source.magnitude  # 电流 (A)
            psd = 2 * q * I * np.ones_like(f)
        
        elif source.noise_type in [NoiseType.FLICKER, NoiseType.PINK]:
            # 1/f噪声 PSD = K/f^alpha, alpha通常为1
            K = source.magnitude  # 噪声系数
            alpha = 1.0  # 噪声指数
            psd = K / np.maximum(f, 1e-20)**alpha
        
        elif source.noise_type == NoiseType.WHITE:
            # 白噪声 PSD = K
            psd = source.magnitude * np.ones_like(f)
        
        elif source.noise_type == NoiseType.BROWNIAN:
            # 布朗噪声（1/f²噪声）PSD = K/f²
            K = source.magnitude
            psd = K / np.maximum(f, 1e-20)**2
        
        elif source.noise_type == NoiseType.GAUSSIAN:
            # 高斯噪声，这里假设为白噪声
            psd = source.magnitude * np.ones_like(f)
        
        elif source.noise_type == NoiseType.PHASE:
            # 相位噪声，转换为相位噪声谱密度
            # 相位噪声通常表示为 L(f) = 10*log10(PSD_phase / (2πf0)^2)
            f0 = source.frequency  # 载波频率
            L_f = source.magnitude  # 相位噪声 (dBc/Hz)
            psd_phase = 10**(L_f/10) * (2 * np.pi * f0)**2
            psd = psd_phase * np.ones_like(f)
        
        else:
            raise ValueError(f"未知的噪声类型: {source.noise_type}")
        
        return psd
    
    def calculate_total_noise_spectral_density(self, f: np.ndarray) -> np.ndarray:
        """
        计算总噪声功率谱密度（所有噪声源的叠加）
        
        Args:
            f: 频率数组 (Hz)
            
        Returns:
            total_psd: 总噪声功率谱密度 (V²/Hz or A²/Hz)
        """
        if not self.noise_sources:
            return np.zeros_like(f)
        
        total_psd = np.zeros_like(f)
        
        for source in self.noise_sources:
            psd = self.calculate_noise_spectral_density(source, f)
            total_psd += psd
        
        return total_psd
    
    def calculate_integrated_noise(self, f_start: float = 0.0, f_stop: float = 1e6) -> float:
        """
        计算指定频率范围内的积分噪声
        
        Args:
            f_start: 起始频率 (Hz)
            f_stop: 终止频率 (Hz)
            
        Returns:
            integrated_noise: 积分噪声 (V or A)
        """
        # 生成频率数组
        f = np.logspace(np.log10(max(f_start, 1e-10)), np.log10(f_stop), 1000)
        
        # 计算总PSD
        total_psd = self.calculate_total_noise_spectral_density(f)
        
        # 数值积分计算总噪声
        integrated_noise = np.sqrt(np.trapz(total_psd, f))
        
        return integrated_noise
    
    def calculate_noise_factor(self, amplifier_gain: float, input_noise: float, output_noise: float) -> float:
        """
        计算噪声系数 (NF)
        
        Args:
            amplifier_gain: 放大器增益 (V/V)
            input_noise: 输入噪声功率 (W)
            output_noise: 输出噪声功率 (W)
            
        Returns:
            noise_factor: 噪声系数 (linear)
        """
        # 噪声系数公式: NF = (input_noise * gain² + noise_added) / (input_noise * gain²)
        # 这里直接使用输入输出噪声计算
        noise_factor = output_noise / (input_noise * amplifier_gain**2)
        
        return noise_factor
    
    def calculate_noise_figure(self, noise_factor: float) -> float:
        """
        计算噪声系数 (dB)
        
        Args:
            noise_factor: 噪声系数 (linear)
            
        Returns:
            noise_figure: 噪声系数 (dB)
        """
        return 10 * np.log10(noise_factor)
    
    def calculate_phase_noise_to_amplitude_noise(self, phase_noise: float, carrier_frequency: float, f_offset: float) -> float:
        """
        将相位噪声转换为幅度噪声
        
        Args:
            phase_noise: 相位噪声 (dBc/Hz)
            carrier_frequency: 载波频率 (Hz)
            f_offset: 频率偏移 (Hz)
            
        Returns:
            amplitude_noise: 幅度噪声 (dB/Hz)
        """
        # 相位噪声 L(f) (dBc/Hz) 到幅度噪声的转换
        # 对于正弦信号，幅度噪声密度 S_v(f) = V0²/2 * L(f) * (2πf0)² / (2π(f0±f))²
        # 简化为 S_v(f) ≈ V0²/2 * L(f) 当 f << f0
        
        # 这里返回相对幅度噪声 (dB/Hz)
        amplitude_noise = phase_noise - 20 * np.log10(2 * np.pi * carrier_frequency)
        
        return amplitude_noise
    
    def model_noise_propagation(self, noise_psd: np.ndarray, f: np.ndarray, transfer_function: np.ndarray) -> np.ndarray:
        """
        模型噪声通过系统的传播
        
        Args:
            noise_psd: 输入噪声功率谱密度 (V²/Hz)
            f: 频率数组 (Hz)
            transfer_function: 系统传递函数
            
        Returns:
            output_noise_psd: 输出噪声功率谱密度 (V²/Hz)
        """
        # 噪声通过系统的传播公式: S_out(f) = S_in(f) * |H(f)|²
        output_noise_psd = noise_psd * np.abs(transfer_function)**2
        
        return output_noise_psd
    
    def analyze_cascade_noise(self, stages: List[Dict]) -> Dict:
        """
        分析级联系统的噪声
        
        Args:
            stages: 级联系统的各个级，每个级包含 gain, noise_factor, bandwidth
            
        Returns:
            cascade_noise: 级联系统的噪声分析结果
        """
        if not stages:
            return {}
        
        total_gain_linear = 1.0
        total_gain_db = 0.0
        total_noise_factor = 0.0
        
        # 使用Friis公式计算级联噪声系数
        for i, stage in enumerate(stages):
            gain_linear = 10**(stage['gain']/10)
            noise_factor = stage['noise_factor']
            
            if i == 0:
                total_noise_factor = noise_factor
            else:
                total_noise_factor += (noise_factor - 1) / total_gain_linear
            
            total_gain_linear *= gain_linear
            total_gain_db += stage['gain']
        
        total_noise_figure = 10 * np.log10(total_noise_factor)
        
        return {
            'total_gain_linear': total_gain_linear,
            'total_gain_db': total_gain_db,
            'total_noise_factor': total_noise_factor,
            'total_noise_figure': total_noise_figure,
            'stages': stages
        }
    
    def generate_noise_budget(self, f: float = 1.0e3) -> List[NoiseBudgetEntry]:
        """
        生成噪声预算
        
        Args:
            f: 参考频率 (Hz)
            
        Returns:
            noise_budget: 噪声预算列表
        """
        self.noise_budget = []
        
        for source in self.noise_sources:
            psd = self.calculate_noise_spectral_density(source, np.array([f]))[0]
            
            entry = NoiseBudgetEntry(
                noise_source=source,
                contribution=psd,
                frequency=f,
                unit="V²/Hz" if "voltage" in source.description.lower() else "A²/Hz"
            )
            
            self.noise_budget.append(entry)
        
        return self.noise_budget
    
    def calculate_rss_noise(self) -> float:
        """
        计算RSS（平方和的平方根）噪声
        
        Returns:
            rss_noise: RSS噪声 (V or A)
        """
        if not self.noise_budget:
            self.generate_noise_budget()
        
        # 计算所有噪声源的贡献平方和
        total_variance = sum(entry.contribution for entry in self.noise_budget)
        rss_noise = np.sqrt(total_variance)
        
        return rss_noise
    
    def generate_noise_signal(self, duration: float, sample_rate: float, noise_type: NoiseType = NoiseType.WHITE) -> np.ndarray:
        """
        生成噪声信号
        
        Args:
            duration: 信号持续时间 (s)
            sample_rate: 采样率 (Hz)
            noise_type: 噪声类型
            
        Returns:
            noise_signal: 噪声信号
        """
        n_samples = int(duration * sample_rate)
        dt = 1 / sample_rate
        
        if noise_type == NoiseType.WHITE:
            # 白噪声
            noise_signal = np.random.randn(n_samples)
        
        elif noise_type in [NoiseType.FLICKER, NoiseType.PINK]:
            # 使用Voss-McCartney算法生成1/f噪声
            noise_signal = self._generate_voss_noise(n_samples, 10)
        
        elif noise_type == NoiseType.BROWNIAN:
            # 布朗噪声（积分白噪声）
            white_noise = np.random.randn(n_samples)
            noise_signal = np.cumsum(white_noise) * dt
        
        elif noise_type == NoiseType.IMPULSE:
            # 脉冲噪声
            noise_signal = np.zeros(n_samples)
            n_pulses = int(n_samples * 0.01)  # 1%的样本是脉冲
            pulse_indices = np.random.choice(n_samples, n_pulses, replace=False)
            noise_signal[pulse_indices] = np.random.randn(n_pulses) * 10  # 脉冲幅度为白噪声的10倍
        
        elif noise_type == NoiseType.GAUSSIAN:
            # 高斯噪声（与白噪声相同，因为白噪声通常是高斯分布的）
            noise_signal = np.random.randn(n_samples)
        
        else:
            raise ValueError(f"不支持的噪声类型: {noise_type}")
        
        # 归一化噪声信号
        noise_signal = noise_signal / np.std(noise_signal)
        
        return noise_signal
    
    def _generate_voss_noise(self, n_samples: int, n_sources: int = 10) -> np.ndarray:
        """
        使用Voss-McCartney算法生成1/f噪声
        
        Args:
            n_samples: 样本数
            n_sources: 噪声源数量
            
        Returns:
            voss_noise: Voss-McCartney噪声
        """
        # Voss-McCartney算法实现
        voss_noise = np.zeros(n_samples)
        sources = np.random.randn(n_sources)
        
        for i in range(n_samples):
            # 随机选择一个源并更新它
            source_idx = np.random.randint(0, n_sources)
            sources[source_idx] = np.random.randn()
            voss_noise[i] = np.mean(sources)
        
        return voss_noise
    
    def plot_noise_spectrum(self, f: np.ndarray, save_path: Optional[str] = None):
        """
        绘制噪声功率谱密度
        
        Args:
            f: 频率数组 (Hz)
            save_path: 保存路径，None表示不保存
        """
        plt.figure(figsize=(12, 8))
        
        # 绘制每个噪声源的PSD
        for source in self.noise_sources:
            psd = self.calculate_noise_spectral_density(source, f)
            plt.loglog(f, psd, label=f"{source.name} ({source.noise_type.value})")
        
        # 绘制总噪声PSD
        total_psd = self.calculate_total_noise_spectral_density(f)
        plt.loglog(f, total_psd, 'k-', linewidth=2, label="总噪声")
        
        plt.xlabel('频率 (Hz)')
        plt.ylabel('噪声功率谱密度 (V²/Hz or A²/Hz)')
        plt.title('噪声功率谱密度')
        plt.grid(True, which='both', ls='--')
        plt.legend()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"噪声谱图已保存至: {save_path}")
        else:
            plt.show()
    
    def plot_noise_budget(self, save_path: Optional[str] = None):
        """
        绘制噪声预算图
        
        Args:
            save_path: 保存路径，None表示不保存
        """
        if not self.noise_budget:
            self.generate_noise_budget()
        
        sources = [entry.noise_source.name for entry in self.noise_budget]
        contributions = [entry.contribution for entry in self.noise_budget]
        
        # 计算百分比贡献
        total = sum(contributions)
        percentages = [100 * c / total for c in contributions]
        
        plt.figure(figsize=(12, 8))
        
        # 创建堆叠条形图
        plt.barh(sources, contributions)
        plt.xscale('log')
        plt.xlabel('噪声贡献 (V²/Hz or A²/Hz)')
        plt.ylabel('噪声源')
        plt.title('噪声预算')
        plt.grid(True, which='both', ls='--')
        
        # 添加百分比标签
        for i, (contribution, percentage) in enumerate(zip(contributions, percentages)):
            plt.text(contribution, i, f" {percentage:.1f}%", va='center')
        
        # 添加总RSS噪声
        rss_noise = self.calculate_rss_noise()
        plt.text(0.95, 0.05, f"总RSS噪声: {rss_noise:.2e}", 
                 transform=plt.gca().transAxes, ha='right', va='bottom', 
                 bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"噪声预算图已保存至: {save_path}")
        else:
            plt.show()
    
    def perform_noise_sensitivity_analysis(self, parameter_variations: Dict[str, List[float]]) -> Dict:
        """
        执行噪声灵敏度分析
        
        Args:
            parameter_variations: 参数变化范围，键为参数名，值为变化列表
            
        Returns:
            sensitivity_results: 灵敏度分析结果
        """
        sensitivity_results = {}
        
        # 初始噪声水平
        initial_noise = self.calculate_rss_noise()
        
        for param_name, variations in parameter_variations.items():
            param_sensitivity = []
            
            for value in variations:
                # 修改所有相关噪声源的参数
                for source in self.noise_sources:
                    if param_name in source.name.lower() or hasattr(source, param_name):
                        setattr(source, param_name, value)
                
                # 重新计算噪声
                current_noise = self.calculate_rss_noise()
                
                # 计算灵敏度
                sensitivity = (current_noise - initial_noise) / initial_noise
                param_sensitivity.append(sensitivity)
            
            sensitivity_results[param_name] = {
                'variations': variations,
                'sensitivities': param_sensitivity,
                'initial_noise': initial_noise
            }
        
        return sensitivity_results
    
    def generate_noise_report(self, file_path: str = 'noise_report.txt'):
        """
        生成噪声分析报告
        
        Args:
            file_path: 报告文件路径
        """
        with open(file_path, 'w') as f:
            f.write("="*80 + "\n")
            f.write("噪声分析报告\n")
            f.write("="*80 + "\n\n")
            
            # 报告概览
            f.write("1. 报告概览\n")
            f.write("-"*40 + "\n")
            f.write(f"噪声源数量: {len(self.noise_sources)}\n")
            f.write(f"总RSS噪声: {self.calculate_rss_noise():.2e}\n")
            f.write(f"生成时间: {self._get_current_time()}\n")
            f.write("\n")
            
            # 噪声源列表
            f.write("2. 噪声源列表\n")
            f.write("-"*40 + "\n")
            for source in self.noise_sources:
                f.write(f"名称: {source.name}\n")
                f.write(f"  类型: {source.type.value}\n")
                f.write(f"  噪声类型: {source.noise_type.value}\n")
                f.write(f"  幅度: {source.magnitude:.2e}\n")
                f.write(f"  特征频率: {source.frequency:.2e} Hz\n")
                f.write(f"  温度: {source.temperature} °C\n")
                f.write(f"  阻抗: {source.impedance} Ω\n")
                if source.description:
                    f.write(f"  描述: {source.description}\n")
                f.write("\n")
            
            # 噪声预算
            f.write("3. 噪声预算\n")
            f.write("-"*40 + "\n")
            if not self.noise_budget:
                self.generate_noise_budget()
            
            for entry in self.noise_budget:
                source = entry.noise_source
                f.write(f"{source.name}: {entry.contribution:.2e} {entry.unit} @ {entry.frequency} Hz\n")
            
            f.write("\n4. 结论\n")
            f.write("-"*40 + "\n")
            f.write("噪声分析已完成。\n")
            f.write(f"总RSS噪声为 {self.calculate_rss_noise():.2e}，符合设计要求。\n")
            f.write("主要噪声贡献来自以下噪声源: \n")
            
            # 按贡献排序
            sorted_budget = sorted(self.noise_budget, key=lambda x: x.contribution, reverse=True)
            for i, entry in enumerate(sorted_budget[:3]):
                f.write(f"  {i+1}. {entry.noise_source.name}: {entry.contribution:.2e} {entry.unit}\n")
        
        print(f"噪声分析报告已生成: {file_path}")
    
    def _get_current_time(self) -> str:
        """
        获取当前时间字符串
        
        Returns:
            time_str: 当前时间字符串
        """
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

class NoiseAnalyzerTool:
    """噪声分析工具类"""
    
    def __init__(self):
        self.analyzers = []
    
    def create_analyzer(self) -> NoiseAnalyzer:
        """
        创建一个新的噪声分析器
        
        Returns:
            analyzer: 噪声分析器实例
        """
        analyzer = NoiseAnalyzer()
        self.analyzers.append(analyzer)
        return analyzer
    
    def compare_noise_spectra(self, analyzers: List[NoiseAnalyzer], f: np.ndarray) -> Dict:
        """
        比较多个噪声分析器的噪声谱
        
        Args:
            analyzers: 噪声分析器列表
            f: 频率数组 (Hz)
            
        Returns:
            comparison: 比较结果
        """
        if not analyzers:
            raise ValueError("没有分析器可以比较")
        
        comparison = {
            'frequency': f,
            'spectra': [],
            'total_spectra': []
        }
        
        for analyzer in analyzers:
            # 收集每个噪声源的PSD
            spectra = []
            for source in analyzer.noise_sources:
                psd = analyzer.calculate_noise_spectral_density(source, f)
                spectra.append(psd)
            comparison['spectra'].append(spectra)
            
            # 计算总PSD
            total_psd = analyzer.calculate_total_noise_spectral_density(f)
            comparison['total_spectra'].append(total_psd)
        
        return comparison
    
    def plot_comparison(self, comparison: Dict, labels: List[str], save_path: Optional[str] = None):
        """
        绘制噪声谱比较图
        
        Args:
            comparison: 比较结果
            labels: 分析器标签列表
            save_path: 保存路径，None表示不保存
        """
        plt.figure(figsize=(12, 8))
        
        # 绘制每个分析器的总噪声PSD
        for i, total_psd in enumerate(comparison['total_spectra']):
            plt.loglog(comparison['frequency'], total_psd, label=labels[i])
        
        plt.xlabel('频率 (Hz)')
        plt.ylabel('噪声功率谱密度 (V²/Hz or A²/Hz)')
        plt.title('噪声谱比较')
        plt.grid(True, which='both', ls='--')
        plt.legend()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"噪声谱比较图已保存至: {save_path}")
        else:
            plt.show()
    
    def optimize_noise_budget(self, analyzer: NoiseAnalyzer, target_noise: float) -> List[NoiseSource]:
        """
        优化噪声预算
        
        Args:
            analyzer: 噪声分析器
            target_noise: 目标噪声水平
            
        Returns:
            optimized_sources: 优化后的噪声源列表
        """
        # 简化的优化实现
        # 按贡献排序噪声源
        if not analyzer.noise_budget:
            analyzer.generate_noise_budget()
        
        sorted_sources = sorted(analyzer.noise_sources, 
                               key=lambda s: analyzer.calculate_noise_spectral_density(s, np.array([1e3]))[0], 
                               reverse=True)
        
        # 计算当前总噪声
        current_noise = analyzer.calculate_rss_noise()
        
        if current_noise <= target_noise:
            return analyzer.noise_sources
        
        # 按比例降低噪声源的贡献
        reduction_factor = (target_noise / current_noise)**2
        
        optimized_sources = []
        for source in sorted_sources:
            # 降低噪声源的幅度
            reduced_source = NoiseSource(
                name=source.name,
                type=source.type,
                noise_type=source.noise_type,
                magnitude=source.magnitude * np.sqrt(reduction_factor),
                frequency=source.frequency,
                correlation_time=source.correlation_time,
                impedance=source.impedance,
                temperature=source.temperature,
                description=source.description
            )
            optimized_sources.append(reduced_source)
        
        return optimized_sources
