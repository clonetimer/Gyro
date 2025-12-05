"""
滤波器设计工具
==============

实现各种滤波器（低通、高通、带通、带阻）的设计、分析和可视化功能。
"""

import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, Callable
from enum import Enum
import matplotlib.pyplot as plt
from scipy import signal

class FilterType(Enum):
    """滤波器类型枚举"""
    LOWPASS = "lowpass"        # 低通滤波器
    HIGHPASS = "highpass"      # 高通滤波器
    BANDPASS = "bandpass"      # 带通滤波器
    BANDSTOP = "bandstop"      # 带阻滤波器
    ALLPASS = "allpass"        # 全通滤波器

class FilterDesignMethod(Enum):
    """滤波器设计方法枚举"""
    BUTTERWORTH = "butterworth"  # 巴特沃斯滤波器
    CHEBYSHEV1 = "chebyshev1"    # 切比雪夫I型滤波器
    CHEBYSHEV2 = "chebyshev2"    # 切比雪夫II型滤波器
    ELLIPTIC = "elliptic"        # 椭圆滤波器
    BESSEL = "bessel"            # 贝塞尔滤波器
    FIR_WINDOW = "fir_window"    # FIR窗口设计法
    FIR_KAISER = "fir_kaiser"    # FIR凯撒窗口设计法

class WindowType(Enum):
    """窗口类型枚举"""
    HAMMING = "hamming"          # 汉明窗
    HANNING = "hanning"          # 汉宁窗
    BLACKMAN = "blackman"        # 布莱克曼窗
    BARTLETT = "bartlett"        # 巴特利特窗
    KAISER = "kaiser"            # 凯撒窗
    RECTANGULAR = "rectangular"  # 矩形窗

@dataclass
class FilterSpecifications:
    """滤波器规格数据类"""
    type: FilterType = FilterType.LOWPASS
    method: FilterDesignMethod = FilterDesignMethod.BUTTERWORTH
    window: WindowType = WindowType.HAMMING
    
    # 频率参数
    fs: float = 1.0                 # 采样频率 (Hz)
    fp: float = 0.1                 # 通带截止频率 (Hz) or (Hz, Hz) for bandpass/bandstop
    fs_stop: float = 0.2             # 阻带截止频率 (Hz) or (Hz, Hz) for bandpass/bandstop
    
    # 衰减参数
    rp: float = 1.0                  # 通带最大衰减 (dB)
    rs: float = 40.0                 # 阻带最小衰减 (dB)
    
    # 阶数参数
    order: Optional[int] = None      # 滤波器阶数，None表示自动计算
    
    # FIR滤波器参数
    fir_window_beta: float = 6.76     # FIR窗口参数
    fir_delay: float = 0.0            # FIR延迟 (samples)

@dataclass
class FilterCoefficients:
    """滤波器系数数据类"""
    b: np.ndarray                    # 分子系数
    a: np.ndarray                    # 分母系数
    order: int                       # 滤波器阶数
    type: FilterType                 # 滤波器类型
    method: FilterDesignMethod       # 设计方法
    is_fir: bool = False             # 是否为FIR滤波器

class FilterDesigner:
    """滤波器设计器类"""
    
    def __init__(self):
        self.filter_coeffs = None
        self.specs = None
    
    def design_filter(self, specs: FilterSpecifications) -> FilterCoefficients:
        """
        设计滤波器
        
        Args:
            specs: 滤波器规格
            
        Returns:
            coeffs: 滤波器系数
        """
        self.specs = specs
        
        # 将频率转换为归一化频率（相对于奈奎斯特频率）
        nyq = 0.5 * specs.fs
        
        # 处理单频率和双频率情况
        if isinstance(specs.fp, tuple) and len(specs.fp) == 2:
            wp = np.array(specs.fp) / nyq
            ws = np.array(specs.fs_stop) / nyq
        else:
            wp = specs.fp / nyq
            ws = specs.fs_stop / nyq
        
        # 设计IIR滤波器
        if specs.method in [FilterDesignMethod.BUTTERWORTH, 
                          FilterDesignMethod.CHEBYSHEV1, 
                          FilterDesignMethod.CHEBYSHEV2, 
                          FilterDesignMethod.ELLIPTIC, 
                          FilterDesignMethod.BESSEL]:
            coeffs = self._design_iir_filter(wp, ws, specs)
        
        # 设计FIR滤波器
        else:
            coeffs = self._design_fir_filter(wp, ws, specs)
        
        self.filter_coeffs = coeffs
        return coeffs
    
    def _design_iir_filter(self, wp: float, ws: float, specs: FilterSpecifications) -> FilterCoefficients:
        """
        设计IIR滤波器
        
        Args:
            wp: 归一化通带截止频率
            ws: 归一化阻带截止频率
            specs: 滤波器规格
            
        Returns:
            coeffs: 滤波器系数
        """
        if specs.order is None:
            # 计算所需的滤波器阶数
            if specs.method == FilterDesignMethod.BUTTERWORTH:
                order, wp_n = signal.buttord(wp, ws, specs.rp, specs.rs)
            elif specs.method == FilterDesignMethod.CHEBYSHEV1:
                order, wp_n = signal.cheb1ord(wp, ws, specs.rp, specs.rs)
            elif specs.method == FilterDesignMethod.CHEBYSHEV2:
                order, wp_n = signal.cheb2ord(wp, ws, specs.rp, specs.rs)
            elif specs.method == FilterDesignMethod.ELLIPTIC:
                order, wp_n = signal.ellipord(wp, ws, specs.rp, specs.rs)
            elif specs.method == FilterDesignMethod.BESSEL:
                # 贝塞尔滤波器没有ord函数，使用近似方法
                order = int(specs.fs / (2 * np.pi * specs.fp) * 0.5) + 1
                wp_n = wp
            else:
                raise ValueError(f"未知的IIR滤波器设计方法: {specs.method}")
        else:
            order = specs.order
            wp_n = wp
        
        # 设计滤波器
        if specs.method == FilterDesignMethod.BUTTERWORTH:
            b, a = signal.butter(order, wp_n, btype=specs.type.value, analog=False, fs=specs.fs)
        elif specs.method == FilterDesignMethod.CHEBYSHEV1:
            b, a = signal.cheby1(order, specs.rp, wp_n, btype=specs.type.value, analog=False, fs=specs.fs)
        elif specs.method == FilterDesignMethod.CHEBYSHEV2:
            b, a = signal.cheby2(order, specs.rs, wp_n, btype=specs.type.value, analog=False, fs=specs.fs)
        elif specs.method == FilterDesignMethod.ELLIPTIC:
            b, a = signal.ellip(order, specs.rp, specs.rs, wp_n, btype=specs.type.value, analog=False, fs=specs.fs)
        elif specs.method == FilterDesignMethod.BESSEL:
            b, a = signal.bessel(order, wp_n, btype=specs.type.value, analog=False, norm='phase', fs=specs.fs)
        else:
            raise ValueError(f"未知的IIR滤波器设计方法: {specs.method}")
        
        return FilterCoefficients(
            b=b,
            a=a,
            order=order,
            type=specs.type,
            method=specs.method,
            is_fir=False
        )
    
    def _design_fir_filter(self, wp: float, ws: float, specs: FilterSpecifications) -> FilterCoefficients:
        """
        设计FIR滤波器
        
        Args:
            wp: 归一化通带截止频率
            ws: 归一化阻带截止频率
            specs: 滤波器规格
            
        Returns:
            coeffs: 滤波器系数
        """
        # 计算所需的滤波器阶数
        if specs.order is None:
            # 使用Kaiser公式计算FIR滤波器阶数
            delta_f = np.abs(ws - wp)
            if isinstance(delta_f, np.ndarray):
                delta_f = np.min(delta_f)
            
            order = int(np.ceil((specs.rs - 7.95) / (2.285 * np.pi * delta_f * specs.fs / specs.fs)))
            if specs.method == FilterDesignMethod.FIR_KAISER:
                # 使用更精确的Kaiser公式
                if specs.rs < 21:
                    beta = 0.0
                elif specs.rs <= 50:
                    beta = 0.5842 * (specs.rs - 21)**0.4 + 0.07886 * (specs.rs - 21)
                else:
                    beta = 0.1102 * (specs.rs - 8.7)
                specs.fir_window_beta = beta
        else:
            order = specs.order
        
        # 获取窗口函数
        window_func = self._get_window_function(specs.window, specs.fir_window_beta)
        
        # 设计FIR滤波器
        if specs.method in [FilterDesignMethod.FIR_WINDOW, FilterDesignMethod.FIR_KAISER]:
            b = signal.firwin(order + 1, wp, window=window_func, pass_zero=specs.type.value, fs=specs.fs)
            a = np.array([1.0])
        else:
            raise ValueError(f"未知的FIR滤波器设计方法: {specs.method}")
        
        return FilterCoefficients(
            b=b,
            a=a,
            order=order,
            type=specs.type,
            method=specs.method,
            is_fir=True
        )
    
    def _get_window_function(self, window_type: WindowType, beta: float = 6.76) -> str:
        """
        获取窗口函数名称
        
        Args:
            window_type: 窗口类型
            beta: 窗口参数（仅用于凯撒窗）
            
        Returns:
            window_name: 窗口函数名称
        """
        if window_type == WindowType.KAISER:
            return ('kaiser', beta)
        else:
            return window_type.value
    
    def analyze_filter(self, coeffs: Optional[FilterCoefficients] = None) -> Dict:
        """
        分析滤波器性能
        
        Args:
            coeffs: 滤波器系数，None表示使用当前设计的滤波器
            
        Returns:
            analysis: 分析结果
        """
        if coeffs is None:
            if self.filter_coeffs is None:
                raise ValueError("没有设计好的滤波器可以分析")
            coeffs = self.filter_coeffs
        
        # 计算频率响应
        w, h = signal.freqz(coeffs.b, coeffs.a, fs=self.specs.fs)
        
        # 计算幅频响应 (dB)
        mag_db = 20 * np.log10(np.abs(h))
        
        # 计算相频响应 (degrees)
        phase_deg = np.angle(h, deg=True)
        
        # 计算群延迟
        group_delay = -np.diff(phase_deg) / np.diff(w) * self.specs.fs / (2 * np.pi)
        
        # 计算滤波器指标
        metrics = self._calculate_filter_metrics(w, mag_db)
        
        # 计算阶跃响应
        t, step_response = signal.step((coeffs.b, coeffs.a), T=np.linspace(0, 100/self.specs.fp, 1000), fs=self.specs.fs)
        
        # 计算脉冲响应
        t_imp, impulse_response = signal.impulse((coeffs.b, coeffs.a), T=np.linspace(0, 100/self.specs.fp, 1000), fs=self.specs.fs)
        
        analysis = {
            'frequency': w,
            'magnitude': mag_db,
            'phase': phase_deg,
            'group_delay': group_delay,
            'step_response': step_response,
            'step_time': t,
            'impulse_response': impulse_response,
            'impulse_time': t_imp,
            'metrics': metrics,
            'coeffs': coeffs
        }
        
        return analysis
    
    def _calculate_filter_metrics(self, w: np.ndarray, mag_db: np.ndarray) -> Dict[str, float]:
        """
        计算滤波器指标
        
        Args:
            w: 频率数组 (Hz)
            mag_db: 幅频响应 (dB)
            
        Returns:
            metrics: 滤波器指标
        """
        # 计算通带波动
        if isinstance(self.specs.fp, tuple):
            # 带通/带阻滤波器
            fp_low, fp_high = self.specs.fp
            passband_mask = (w >= fp_low) & (w <= fp_high)
        else:
            # 低通/高通滤波器
            if self.specs.type == FilterType.LOWPASS:
                passband_mask = w <= self.specs.fp
            else:
                passband_mask = w >= self.specs.fp
        
        passband_mag = mag_db[passband_mask]
        passband_ripple = np.max(passband_mag) - np.min(passband_mag)
        
        # 计算阻带衰减
        if isinstance(self.specs.fs_stop, tuple):
            # 带通/带阻滤波器
            fs_low, fs_high = self.specs.fs_stop
            stopband_mask = (w <= fs_low) | (w >= fs_high)
        else:
            # 低通/高通滤波器
            if self.specs.type == FilterType.LOWPASS:
                stopband_mask = w >= self.specs.fs_stop
            else:
                stopband_mask = w <= self.specs.fs_stop
        
        stopband_mag = mag_db[stopband_mask]
        stopband_attenuation = np.min(stopband_mag)
        
        # 计算-3dB截止频率
        idx_3db = np.where(mag_db <= np.max(mag_db) - 3)[0]
        if len(idx_3db) > 0:
            f_3db = w[idx_3db[0]]
        else:
            f_3db = np.nan
        
        metrics = {
            'passband_ripple': passband_ripple,
            'stopband_attenuation': stopband_attenuation,
            'cutoff_frequency': f_3db,
            'order': self.filter_coeffs.order,
            'is_stable': self._is_stable(self.filter_coeffs),
            'phase_margin': self._calculate_phase_margin()
        }
        
        return metrics
    
    def _is_stable(self, coeffs: FilterCoefficients) -> bool:
        """
        检查滤波器是否稳定
        
        Args:
            coeffs: 滤波器系数
            
        Returns:
            is_stable: 滤波器是否稳定
        """
        if coeffs.is_fir:
            return True  # FIR滤波器总是稳定的
        
        # 计算极点
        poles = np.roots(coeffs.a)
        
        # 检查所有极点是否在单位圆内
        return np.all(np.abs(poles) < 1.0)
    
    def _calculate_phase_margin(self) -> float:
        """
        计算相位裕度
        
        Returns:
            phase_margin: 相位裕度 (degrees)
        """
        if self.filter_coeffs.is_fir:
            return np.inf  # FIR滤波器没有相位裕度概念
        
        # 计算开环传递函数的相位裕度
        # 这里简化处理，仅计算闭环相位裕度
        w, h = signal.freqz(self.filter_coeffs.b, self.filter_coeffs.a, fs=self.specs.fs)
        
        # 找到增益为0dB的频率点
        idx_0db = np.argmin(np.abs(20 * np.log10(np.abs(h))))
        phase_at_0db = np.angle(h[idx_0db], deg=True)
        
        # 相位裕度 = 180度 + 相位
        phase_margin = 180 + phase_at_0db
        
        return phase_margin
    
    def filter_signal(self, signal_in: np.ndarray, coeffs: Optional[FilterCoefficients] = None) -> np.ndarray:
        """
        使用设计好的滤波器滤波信号
        
        Args:
            signal_in: 输入信号
            coeffs: 滤波器系数，None表示使用当前设计的滤波器
            
        Returns:
            signal_out: 滤波后的信号
        """
        if coeffs is None:
            if self.filter_coeffs is None:
                raise ValueError("没有设计好的滤波器可以使用")
            coeffs = self.filter_coeffs
        
        # 使用lfilter函数滤波
        signal_out = signal.lfilter(coeffs.b, coeffs.a, signal_in)
        
        return signal_out
    
    def plot_frequency_response(self, analysis: Optional[Dict] = None, save_path: Optional[str] = None):
        """
        绘制滤波器频率响应
        
        Args:
            analysis: 分析结果，None表示使用当前分析结果
            save_path: 保存路径，None表示不保存
        """
        if analysis is None:
            analysis = self.analyze_filter()
        
        fig, axes = plt.subplots(2, 1, figsize=(12, 8))
        
        # 幅频响应
        ax = axes[0]
        ax.plot(analysis['frequency'], analysis['magnitude'])
        ax.set_xlabel('频率 (Hz)')
        ax.set_ylabel('幅值 (dB)')
        ax.set_title('滤波器频率响应')
        ax.grid(True, which='both', ls='--')
        
        # 添加规格线
        if isinstance(self.specs.fp, tuple):
            # 带通/带阻滤波器
            ax.axvline(self.specs.fp[0], color='r', linestyle='--', label='通带下限')
            ax.axvline(self.specs.fp[1], color='r', linestyle='--', label='通带上限')
        else:
            ax.axvline(self.specs.fp, color='r', linestyle='--', label='通带截止频率')
        
        if isinstance(self.specs.fs_stop, tuple):
            ax.axvline(self.specs.fs_stop[0], color='g', linestyle='--', label='阻带下限')
            ax.axvline(self.specs.fs_stop[1], color='g', linestyle='--', label='阻带上限')
        else:
            ax.axvline(self.specs.fs_stop, color='g', linestyle='--', label='阻带截止频率')
        
        ax.axhline(-self.specs.rp, color='b', linestyle='--', label=f'通带最大衰减 ({self.specs.rp} dB)')
        ax.axhline(-self.specs.rs, color='m', linestyle='--', label=f'阻带最小衰减 ({self.specs.rs} dB)')
        
        ax.legend()
        
        # 相频响应
        ax = axes[1]
        ax.plot(analysis['frequency'], analysis['phase'])
        ax.set_xlabel('频率 (Hz)')
        ax.set_ylabel('相位 (°)')
        ax.grid(True, which='both', ls='--')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"频率响应图已保存至: {save_path}")
        else:
            plt.show()
    
    def plot_time_responses(self, analysis: Optional[Dict] = None, save_path: Optional[str] = None):
        """
        绘制滤波器的时域响应
        
        Args:
            analysis: 分析结果，None表示使用当前分析结果
            save_path: 保存路径，None表示不保存
        """
        if analysis is None:
            analysis = self.analyze_filter()
        
        fig, axes = plt.subplots(2, 1, figsize=(12, 8))
        
        # 脉冲响应
        ax = axes[0]
        ax.plot(analysis['impulse_time'], analysis['impulse_response'])
        ax.set_xlabel('时间 (s)')
        ax.set_ylabel('幅值')
        ax.set_title('脉冲响应')
        ax.grid(True)
        
        # 阶跃响应
        ax = axes[1]
        ax.plot(analysis['step_time'], analysis['step_response'])
        ax.set_xlabel('时间 (s)')
        ax.set_ylabel('幅值')
        ax.set_title('阶跃响应')
        ax.grid(True)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"时域响应图已保存至: {save_path}")
        else:
            plt.show()
    
    def export_filter_coefficients(self, coeffs: Optional[FilterCoefficients] = None, file_path: str = 'filter_coeffs.txt'):
        """
        导出滤波器系数到文件
        
        Args:
            coeffs: 滤波器系数，None表示使用当前设计的滤波器
            file_path: 输出文件路径
        """
        if coeffs is None:
            if self.filter_coeffs is None:
                raise ValueError("没有设计好的滤波器可以导出")
            coeffs = self.filter_coeffs
        
        with open(file_path, 'w') as f:
            f.write("滤波器系数导出\n")
            f.write(f"类型: {coeffs.type.value}\n")
            f.write(f"设计方法: {coeffs.method.value}\n")
            f.write(f"阶数: {coeffs.order}\n")
            f.write(f"是否FIR: {coeffs.is_fir}\n")
            f.write("\n分子系数 (b):\n")
            for b in coeffs.b:
                f.write(f"{b:.10f}\n")
            f.write("\n分母系数 (a):\n")
            for a in coeffs.a:
                f.write(f"{a:.10f}\n")
    
    def import_filter_coefficients(self, file_path: str) -> FilterCoefficients:
        """
        从文件导入滤波器系数
        
        Args:
            file_path: 输入文件路径
            
        Returns:
            coeffs: 导入的滤波器系数
        """
        with open(file_path, 'r') as f:
            lines = f.readlines()
        
        # 解析文件
        b = []
        a = []
        type_str = "lowpass"
        method_str = "butterworth"
        order = 0
        is_fir = False
        
        section = None
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            if ':' in line:
                key, value = line.split(':', 1)
                key = key.strip()
                value = value.strip()
                
                if key == '类型':
                    type_str = value
                elif key == '设计方法':
                    method_str = value
                elif key == '阶数':
                    order = int(value)
                elif key == '是否FIR':
                    is_fir = value.lower() in ['true', 'yes', '1']
                continue
            
            if line == '分子系数 (b):':
                section = 'b'
                continue
            elif line == '分母系数 (a):':
                section = 'a'
                continue
            
            if section == 'b':
                b.append(float(line))
            elif section == 'a':
                a.append(float(line))
        
        coeffs = FilterCoefficients(
            b=np.array(b),
            a=np.array(a),
            order=order,
            type=FilterType(type_str),
            method=FilterDesignMethod(method_str),
            is_fir=is_fir
        )
        
        self.filter_coeffs = coeffs
        return coeffs
    
    def compare_filters(self, coeffs_list: List[FilterCoefficients], f: np.ndarray) -> Dict:
        """
        比较多个滤波器
        
        Args:
            coeffs_list: 滤波器系数列表
            f: 频率数组 (Hz)
            
        Returns:
            comparison: 比较结果
        """
        comparison = {
            'frequency': f,
            'magnitude': [],
            'phase': [],
            'group_delay': [],
            'passband_ripple': [],
            'stopband_attenuation': [],
            'cutoff_frequency': []
        }
        
        for coeffs in coeffs_list:
            # 计算频率响应
            w, h = signal.freqz(coeffs.b, coeffs.a, worN=f, fs=self.specs.fs)
            
            # 计算幅频响应 (dB)
            mag_db = 20 * np.log10(np.abs(h))
            comparison['magnitude'].append(mag_db)
            
            # 计算相频响应 (degrees)
            phase_deg = np.angle(h, deg=True)
            comparison['phase'].append(phase_deg)
            
            # 计算群延迟
            group_delay = -np.diff(phase_deg) / np.diff(w) * self.specs.fs / (2 * np.pi)
            comparison['group_delay'].append(np.mean(group_delay))
            
            # 计算滤波器指标
            metrics = self._calculate_filter_metrics(w, mag_db)
            comparison['passband_ripple'].append(metrics['passband_ripple'])
            comparison['stopband_attenuation'].append(metrics['stopband_attenuation'])
            comparison['cutoff_frequency'].append(metrics['cutoff_frequency'])
        
        return comparison

class FilterDesignTool:
    """滤波器设计工具类"""
    
    def __init__(self):
        self.designers = []
    
    def create_designer(self) -> FilterDesigner:
        """
        创建一个新的滤波器设计器
        
        Returns:
            designer: 滤波器设计器实例
        """
        designer = FilterDesigner()
        self.designers.append(designer)
        return designer
    
    def design_standard_filter(self, filter_type: FilterType, fs: float, fp: float, fs_stop: float) -> FilterCoefficients:
        """
        设计标准滤波器
        
        Args:
            filter_type: 滤波器类型
            fs: 采样频率 (Hz)
            fp: 通带截止频率 (Hz) or (Hz, Hz) for bandpass/bandstop
            fs_stop: 阻带截止频率 (Hz) or (Hz, Hz) for bandpass/bandstop
            
        Returns:
            coeffs: 滤波器系数
        """
        designer = self.create_designer()
        
        specs = FilterSpecifications(
            type=filter_type,
            fs=fs,
            fp=fp,
            fs_stop=fs_stop
        )
        
        coeffs = designer.design_filter(specs)
        return coeffs
    
    def batch_design_filters(self, specs_list: List[FilterSpecifications]) -> List[FilterCoefficients]:
        """
        批量设计滤波器
        
        Args:
            specs_list: 滤波器规格列表
            
        Returns:
            coeffs_list: 滤波器系数列表
        """
        coeffs_list = []
        
        for specs in specs_list:
            designer = self.create_designer()
            coeffs = designer.design_filter(specs)
            coeffs_list.append(coeffs)
        
        return coeffs_list
    
    def optimize_filter(self, specs: FilterSpecifications, target_metric: str = 'phase_margin') -> FilterCoefficients:
        """
        优化滤波器设计
        
        Args:
            specs: 滤波器规格
            target_metric: 优化目标指标
            
        Returns:
            optimized_coeffs: 优化后的滤波器系数
        """
        # 简化的优化实现
        # 尝试不同的设计方法，找到最优的滤波器
        best_score = -np.inf
        best_coeffs = None
        
        methods_to_try = [
            FilterDesignMethod.BUTTERWORTH,
            FilterDesignMethod.CHEBYSHEV1,
            FilterDesignMethod.CHEBYSHEV2,
            FilterDesignMethod.ELLIPTIC
        ]
        
        for method in methods_to_try:
            specs.method = method
            designer = self.create_designer()
            coeffs = designer.design_filter(specs)
            analysis = designer.analyze_filter(coeffs)
            
            if target_metric == 'phase_margin':
                score = analysis['metrics']['phase_margin']
            elif target_metric == 'stopband_attenuation':
                score = -analysis['metrics']['stopband_attenuation']  # 衰减越小越好
            elif target_metric == 'passband_ripple':
                score = -analysis['metrics']['passband_ripple']  # 波动越小越好
            else:
                raise ValueError(f"未知的优化目标指标: {target_metric}")
            
            if score > best_score:
                best_score = score
                best_coeffs = coeffs
        
        return best_coeffs
    
    def generate_filter_report(self, designer: FilterDesigner, file_path: str = 'filter_report.txt'):
        """
        生成滤波器设计报告
        
        Args:
            designer: 滤波器设计器实例
            file_path: 报告文件路径
        """
        analysis = designer.analyze_filter()
        coeffs = designer.filter_coeffs
        specs = designer.specs
        
        with open(file_path, 'w') as f:
            f.write("="*80 + "\n")
            f.write("滤波器设计报告\n")
            f.write("="*80 + "\n\n")
            
            # 设计规格
            f.write("1. 设计规格\n")
            f.write("-"*40 + "\n")
            f.write(f"类型: {specs.type.value}\n")
            f.write(f"设计方法: {specs.method.value}\n")
            f.write(f"采样频率: {specs.fs} Hz\n")
            f.write(f"通带截止频率: {specs.fp} Hz\n")
            f.write(f"阻带截止频率: {specs.fs_stop} Hz\n")
            f.write(f"通带最大衰减: {specs.rp} dB\n")
            f.write(f"阻带最小衰减: {specs.rs} dB\n")
            
            # 设计结果
            f.write("\n2. 设计结果\n")
            f.write("-"*40 + "\n")
            f.write(f"滤波器阶数: {coeffs.order}\n")
            f.write(f"是否FIR: {coeffs.is_fir}\n")
            f.write(f"是否稳定: {analysis['metrics']['is_stable']}\n")
            
            # 性能指标
            f.write("\n3. 性能指标\n")
            f.write("-"*40 + "\n")
            f.write(f"通带波动: {analysis['metrics']['passband_ripple']:.2f} dB\n")
            f.write(f"阻带衰减: {analysis['metrics']['stopband_attenuation']:.2f} dB\n")
            f.write(f"-3dB截止频率: {analysis['metrics']['cutoff_frequency']:.2f} Hz\n")
            f.write(f"相位裕度: {analysis['metrics']['phase_margin']:.2f} 度\n")
            
            # 系数摘要
            f.write("\n4. 系数摘要\n")
            f.write("-"*40 + "\n")
            f.write(f"分子系数数量: {len(coeffs.b)}\n")
            f.write(f"分母系数数量: {len(coeffs.a)}\n")
            f.write(f"分子系数和: {np.sum(coeffs.b):.6f}\n")
            f.write(f"分母系数和: {np.sum(coeffs.a):.6f}\n")
            
            # 结论
            f.write("\n5. 结论\n")
            f.write("-"*40 + "\n")
            if analysis['metrics']['is_stable']:
                f.write("滤波器设计稳定。\n")
            else:
                f.write("警告: 滤波器设计不稳定！\n")
            
            if analysis['metrics']['passband_ripple'] <= specs.rp:
                f.write("通带波动满足要求。\n")
            else:
                f.write(f"警告: 通带波动 {analysis['metrics']['passband_ripple']:.2f} dB 超过要求的 {specs.rp} dB！\n")
            
            if analysis['metrics']['stopband_attenuation'] <= -specs.rs:
                f.write("阻带衰减满足要求。\n")
            else:
                f.write(f"警告: 阻带衰减 {analysis['metrics']['stopband_attenuation']:.2f} dB 未达到要求的 {specs.rs} dB！\n")
        
        print(f"滤波器设计报告已生成: {file_path}")
