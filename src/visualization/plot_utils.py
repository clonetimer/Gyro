"""
绘图工具
=======

提供各种专业绘图功能，用于可视化仿真和分析结果。
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.axes import Axes
import matplotlib
from typing import Dict, List, Tuple, Optional, Union, Any
import warnings
from dataclasses import dataclass
from enum import Enum

# 设置美观的绘图样式
plt.style.use('seaborn-v0_8-darkgrid')
matplotlib.rcParams.update({
    'font.size': 10,
    'axes.titlesize': 12,
    'axes.labelsize': 11,
    'xtick.labelsize': 9,
    'ytick.labelsize': 9,
    'legend.fontsize': 9,
    'figure.titlesize': 14,
    'figure.dpi': 150,
    'savefig.dpi': 300,
    'savefig.bbox': 'tight'
})

class PlotType(Enum):
    """绘图类型枚举"""
    TIME_SERIES = "time_series"
    FREQUENCY_DOMAIN = "frequency_domain"
    BODE = "bode"
    NYQUIST = "nyquist"
    NOISE_SPECTRUM = "noise_spectrum"
    ALLAN_VARIANCE = "allan_variance"
    HISTOGRAM = "histogram"
    SCATTER = "scatter"
    PARETO_FRONT = "pareto_front"
    HEATMAP = "heatmap"
    CONTOUR = "contour"
    RESPONSE_SURFACE = "response_surface"

@dataclass
class PlotConfig:
    """绘图配置"""
    title: str = ""
    xlabel: str = ""
    ylabel: str = ""
    xscale: str = "linear"  # 'linear', 'log', 'symlog'
    yscale: str = "linear"
    grid: bool = True
    legend: bool = True
    tight_layout: bool = True
    figsize: Tuple[float, float] = (10, 6)
    colors: Optional[List[str]] = None
    line_styles: Optional[List[str]] = None
    markers: Optional[List[str]] = None
    alpha: float = 0.8
    show: bool = True
    save_path: Optional[str] = None
    dpi: int = 300

class PlotManager:
    """绘图管理器"""
    
    def __init__(self):
        self.figures = []
        self.current_figure = None
        
    def create_figure(self, config: PlotConfig) -> Tuple[Figure, Axes]:
        """创建图形"""
        fig, ax = plt.subplots(figsize=config.figsize)
        
        if config.title:
            ax.set_title(config.title)
        if config.xlabel:
            ax.set_xlabel(config.xlabel)
        if config.ylabel:
            ax.set_ylabel(config.ylabel)
            
        ax.set_xscale(config.xscale)
        ax.set_yscale(config.yscale)
        ax.grid(config.grid)
        
        self.current_figure = fig
        self.figures.append(fig)
        
        return fig, ax
    
    def save_figure(self, fig: Figure, path: str, dpi: int = 300):
        """保存图形"""
        fig.savefig(path, dpi=dpi, bbox_inches='tight')
        print(f"图形已保存至: {path}")
        
    def show_all(self):
        """显示所有图形"""
        plt.show()
        
    def close_all(self):
        """关闭所有图形"""
        plt.close('all')
        self.figures.clear()
        
    def export_to_pdf(self, filename: str):
        """导出为PDF"""
        from matplotlib.backends.backend_pdf import PdfPages
        
        with PdfPages(filename) as pdf:
            for fig in self.figures:
                pdf.savefig(fig, bbox_inches='tight')
                
        print(f"PDF已导出至: {filename}")

class TimeSeriesPlotter:
    """时域绘图器"""
    
    @staticmethod
    def plot_signals(time: np.ndarray, 
                    signals: Dict[str, np.ndarray],
                    config: Optional[PlotConfig] = None) -> Tuple[Figure, Axes]:
        """绘制多个信号"""
        if config is None:
            config = PlotConfig(
                title="时域信号",
                xlabel="时间 (s)",
                ylabel="幅度"
            )
            
        manager = PlotManager()
        fig, ax = manager.create_figure(config)
        
        colors = config.colors or plt.cm.tab10.colors
        line_styles = config.line_styles or ['-', '--', '-.', ':']
        
        for i, (name, signal) in enumerate(signals.items()):
            color = colors[i % len(colors)]
            line_style = line_styles[i % len(line_styles)]
            
            ax.plot(time, signal, label=name, 
                   color=color, linestyle=line_style,
                   alpha=config.alpha, linewidth=1.5)
            
        if config.legend:
            ax.legend()
            
        if config.tight_layout:
            fig.tight_layout()
            
        if config.save_path:
            manager.save_figure(fig, config.save_path, config.dpi)
            
        if config.show:
            plt.show()
            
        return fig, ax
    
    @staticmethod
    def plot_transient_response(time: np.ndarray,
                               response: np.ndarray,
                               reference: Optional[np.ndarray] = None,
                               settling_time: Optional[float] = None,
                               config: Optional[PlotConfig] = None) -> Tuple[Figure, Axes]:
        """绘制瞬态响应"""
        if config is None:
            config = PlotConfig(
                title="瞬态响应",
                xlabel="时间 (s)",
                ylabel="幅度"
            )
            
        manager = PlotManager()
        fig, ax = manager.create_figure(config)
        
        # 绘制响应
        ax.plot(time, response, 'b-', label='响应', linewidth=2, alpha=0.8)
        
        # 绘制参考信号（如果有）
        if reference is not None:
            ax.plot(time, reference, 'r--', label='参考', linewidth=1.5, alpha=0.6)
            
        # 标记稳定时间（如果有）
        if settling_time is not None:
            ax.axvline(x=settling_time, color='g', linestyle=':', 
                      linewidth=1.5, alpha=0.7, label=f'稳定时间: {settling_time:.3e}s')
            
        # 添加稳定带（±1%）
        if reference is not None:
            final_value = reference[-1] if len(reference) > 0 else response[-1]
            tolerance = 0.01 * abs(final_value)
            ax.axhspan(final_value - tolerance, final_value + tolerance, 
                      alpha=0.2, color='gray')
            
        ax.grid(True, alpha=0.3)
        ax.legend()
        
        if config.tight_layout:
            fig.tight_layout()
            
        if config.save_path:
            manager.save_figure(fig, config.save_path, config.dpi)
            
        if config.show:
            plt.show()
            
        return fig, ax
    
    @staticmethod
    def plot_multiple_responses(time: np.ndarray,
                               responses: Dict[str, np.ndarray],
                               config: Optional[PlotConfig] = None) -> Tuple[Figure, List[Axes]]:
        """绘制多个响应对比"""
        n_responses = len(responses)
        
        if config is None:
            config = PlotConfig(
                title="多响应对比",
                xlabel="时间 (s)",
                figsize=(12, 4 * n_responses)
            )
            
        fig, axes = plt.subplots(n_responses, 1, figsize=config.figsize, sharex=True)
        if n_responses == 1:
            axes = [axes]
            
        colors = config.colors or plt.cm.Set2.colors
        
        for i, (name, response) in enumerate(responses.items()):
            ax = axes[i]
            color = colors[i % len(colors)]
            
            ax.plot(time, response, color=color, linewidth=2, alpha=0.8)
            ax.set_ylabel(name)
            ax.grid(True, alpha=0.3)
            
            # 添加统计信息
            mean_val = np.mean(response)
            std_val = np.std(response)
            ax.axhline(y=mean_val, color='r', linestyle='--', alpha=0.5, linewidth=1)
            ax.fill_between(time, mean_val - std_val, mean_val + std_val, 
                           alpha=0.2, color='gray')
            
            # 添加文本标注
            ax.text(0.02, 0.95, f'均值: {mean_val:.3e}\n标准差: {std_val:.3e}',
                   transform=ax.transAxes, verticalalignment='top',
                   bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
            
        axes[-1].set_xlabel(config.xlabel)
        fig.suptitle(config.title, fontsize=14)
        fig.tight_layout()
        
        if config.save_path:
            manager = PlotManager()
            manager.save_figure(fig, config.save_path, config.dpi)
            
        if config.show:
            plt.show()
            
        return fig, axes

class FrequencyDomainPlotter:
    """频域绘图器"""
    
    @staticmethod
    def plot_bode(frequencies: np.ndarray,
                 magnitude: np.ndarray,
                 phase: np.ndarray,
                 config: Optional[PlotConfig] = None) -> Tuple[Figure, List[Axes]]:
        """绘制Bode图"""
        if config is None:
            config = PlotConfig(
                title="Bode图",
                xlabel="频率 (Hz)",
                xscale='log'
            )
            
        fig, axes = plt.subplots(2, 1, figsize=config.figsize, sharex=True)
        
        # 幅频特性
        ax1 = axes[0]
        ax1.semilogx(frequencies, magnitude, 'b-', linewidth=2)
        ax1.set_ylabel("幅度 (dB)")
        ax1.grid(True, which='both', alpha=0.3)
        
        # 标记-3dB点
        idx_3db = np.argmin(np.abs(magnitude + 3))
        if idx_3db < len(frequencies):
            f_3db = frequencies[idx_3db]
            ax1.axvline(x=f_3db, color='r', linestyle=':', alpha=0.7)
            ax1.axhline(y=-3, color='r', linestyle=':', alpha=0.7)
            ax1.plot(f_3db, -3, 'ro', markersize=8)
            ax1.text(f_3db, -3, f'  {f_3db:.2e} Hz', 
                    verticalalignment='bottom')
            
        # 相频特性
        ax2 = axes[1]
        ax2.semilogx(frequencies, phase, 'g-', linewidth=2)
        ax2.set_xlabel(config.xlabel)
        ax2.set_ylabel("相位 (°)")
        ax2.grid(True, which='both', alpha=0.3)
        
        # 标记-180°和相位裕度
        if np.any(phase <= -180):
            idx_180 = np.argmin(np.abs(phase + 180))
            f_180 = frequencies[idx_180]
            mag_at_180 = magnitude[idx_180]
            
            ax2.axvline(x=f_180, color='r', linestyle=':', alpha=0.7)
            ax2.axhline(y=-180, color='r', linestyle=':', alpha=0.7)
            
            # 在幅频图上标记增益裕度
            ax1.axhline(y=mag_at_180, color='orange', linestyle=':', alpha=0.7)
            gain_margin = -mag_at_180
            ax1.text(f_180, mag_at_180, f'  GM={gain_margin:.1f}dB',
                    verticalalignment='bottom')
                    
        fig.suptitle(config.title)
        fig.tight_layout()
        
        if config.save_path:
            manager = PlotManager()
            manager.save_figure(fig, config.save_path, config.dpi)
            
        if config.show:
            plt.show()
            
        return fig, axes
    
    @staticmethod
    def plot_nyquist(real_part: np.ndarray,
                    imag_part: np.ndarray,
                    config: Optional[PlotConfig] = None) -> Tuple[Figure, Axes]:
        """绘制Nyquist图"""
        if config is None:
            config = PlotConfig(
                title="Nyquist图",
                xlabel="实部",
                ylabel="虚部"
            )
            
        manager = PlotManager()
        fig, ax = manager.create_figure(config)
        
        # 绘制Nyquist曲线
        ax.plot(real_part, imag_part, 'b-', linewidth=2, alpha=0.8)
        ax.plot(real_part[0], imag_part[0], 'go', markersize=10, label='起点')
        ax.plot(real_part[-1], imag_part[-1], 'ro', markersize=10, label='终点')
        
        # 添加单位圆
        theta = np.linspace(0, 2*np.pi, 100)
        ax.plot(np.cos(theta), np.sin(theta), 'k--', alpha=0.3, linewidth=1)
        
        # 添加(-1,0)点
        ax.plot(-1, 0, 'rx', markersize=12, markeredgewidth=2, label='(-1,0)')
        
        # 设置等比例
        ax.set_aspect('equal', 'box')
        ax.grid(True, alpha=0.3)
        ax.legend()
        
        if config.tight_layout:
            fig.tight_layout()
            
        if config.save_path:
            manager.save_figure(fig, config.save_path, config.dpi)
            
        if config.show:
            plt.show()
            
        return fig, ax
    
    @staticmethod
    def plot_frequency_response(frequencies: np.ndarray,
                               responses: Dict[str, Union[np.ndarray, complex]],
                               plot_type: str = 'magnitude',
                               config: Optional[PlotConfig] = None) -> Tuple[Figure, Axes]:
        """绘制频率响应"""
        if config is None:
            config = PlotConfig(
                title="频率响应",
                xlabel="频率 (Hz)",
                xscale='log'
            )
            
        if plot_type == 'magnitude':
            config.ylabel = "幅度 (dB)"
        elif plot_type == 'phase':
            config.ylabel = "相位 (°)"
        elif plot_type == 'real':
            config.ylabel = "实部"
        elif plot_type == 'imag':
            config.ylabel = "虚部"
            
        manager = PlotManager()
        fig, ax = manager.create_figure(config)
        
        colors = config.colors or plt.cm.tab10.colors
        line_styles = config.line_styles or ['-', '--', '-.', ':']
        
        for i, (name, response) in enumerate(responses.items()):
            color = colors[i % len(colors)]
            line_style = line_styles[i % len(line_styles)]
            
            if isinstance(response, np.ndarray):
                data = response
            else:
                # 假设是传递函数
                data = response(frequencies)
                
            if plot_type == 'magnitude':
                if np.iscomplexobj(data):
                    plot_data = 20 * np.log10(np.abs(data))
                else:
                    plot_data = data
            elif plot_type == 'phase':
                if np.iscomplexobj(data):
                    plot_data = np.angle(data, deg=True)
                else:
                    plot_data = data
            elif plot_type == 'real':
                if np.iscomplexobj(data):
                    plot_data = np.real(data)
                else:
                    plot_data = data
            elif plot_type == 'imag':
                if np.iscomplexobj(data):
                    plot_data = np.imag(data)
                else:
                    plot_data = data
                    
            ax.semilogx(frequencies, plot_data, label=name,
                       color=color, linestyle=line_style,
                       linewidth=1.5, alpha=config.alpha)
            
        ax.grid(True, which='both', alpha=0.3)
        
        if config.legend:
            ax.legend()
            
        if config.tight_layout:
            fig.tight_layout()
            
        if config.save_path:
            manager.save_figure(fig, config.save_path, config.dpi)
            
        if config.show:
            plt.show()
            
        return fig, ax

class NoiseAnalysisPlotter:
    """噪声分析绘图器"""
    
    @staticmethod
    def plot_noise_spectrum(frequencies: np.ndarray,
                           noise_spectra: Dict[str, np.ndarray],
                           config: Optional[PlotConfig] = None) -> Tuple[Figure, Axes]:
        """绘制噪声频谱"""
        if config is None:
            config = PlotConfig(
                title="噪声功率谱密度",
                xlabel="频率 (Hz)",
                ylabel="噪声密度",
                xscale='log',
                yscale='log'
            )
            
        manager = PlotManager()
        fig, ax = manager.create_figure(config)
        
        colors = config.colors or plt.cm.Set2.colors
        
        # 绘制各噪声源
        for i, (name, spectrum) in enumerate(noise_spectra.items()):
            color = colors[i % len(colors)]
            
            # 检查是否是PSD还是密度
            if np.all(spectrum >= 0):
                # 可能是PSD，取平方根得到密度
                density = np.sqrt(spectrum)
            else:
                density = spectrum
                
            ax.loglog(frequencies, density, label=name,
                     color=color, linewidth=1.5, alpha=config.alpha)
            
        # 计算并绘制总噪声
        if len(noise_spectra) > 1:
            total_psd = np.sum([s**2 if np.all(s >= 0) else np.zeros_like(s) 
                               for s in noise_spectra.values()], axis=0)
            total_density = np.sqrt(total_psd)
            
            ax.loglog(frequencies, total_density, 'k--', 
                     label='总噪声', linewidth=2, alpha=0.8)
            
        ax.grid(True, which='both', alpha=0.3)
        
        if config.legend:
            ax.legend()
            
        if config.tight_layout:
            fig.tight_layout()
            
        if config.save_path:
            manager.save_figure(fig, config.save_path, config.dpi)
            
        if config.show:
            plt.show()
            
        return fig, ax
    
    @staticmethod
    def plot_allan_variance(tau: np.ndarray,
                           allan_deviation: np.ndarray,
                           config: Optional[PlotConfig] = None) -> Tuple[Figure, Axes]:
        """绘制Allan方差图"""
        if config is None:
            config = PlotConfig(
                title="Allan方差分析",
                xlabel="相关时间 τ (s)",
                ylabel="Allan标准差",
                xscale='log',
                yscale='log'
            )
            
        manager = PlotManager()
        fig, ax = manager.create_figure(config)
        
        # 绘制Allan标准差
        ax.loglog(tau, allan_deviation, 'b-', linewidth=2, alpha=0.8)
        
        # 添加斜率线参考
        # 白噪声斜率：-0.5
        # 随机游走斜率：0.5
        # 闪变噪声斜率：0
        
        if len(tau) > 2:
            # 自动检测斜率
            log_tau = np.log10(tau)
            log_sigma = np.log10(allan_deviation)
            
            # 线性拟合以估计斜率
            coeffs = np.polyfit(log_tau, log_sigma, 1)
            slope = coeffs[0]
            
            # 绘制拟合线
            fit_sigma = 10**(coeffs[1] + coeffs[0] * log_tau)
            ax.loglog(tau, fit_sigma, 'r--', alpha=0.6, 
                     label=f'斜率={slope:.2f}')
            
            # 添加斜率标识
            noise_types = {
                -0.5: '白噪声',
                0.5: '随机游走',
                0: '闪变噪声'
            }
            
            for target_slope, name in noise_types.items():
                if abs(slope - target_slope) < 0.1:
                    ax.text(tau[len(tau)//2], allan_deviation[len(tau)//2],
                           f' {name}', fontsize=9,
                           bbox=dict(boxstyle='round', facecolor='yellow', alpha=0.5))
                    
        ax.grid(True, which='both', alpha=0.3)
        
        if config.legend:
            ax.legend()
            
        if config.tight_layout:
            fig.tight_layout()
            
        if config.save_path:
            manager.save_figure(fig, config.save_path, config.dpi)
            
        if config.show:
            plt.show()
            
        return fig, ax
    
    @staticmethod
    def plot_noise_histogram(noise_data: np.ndarray,
                            bins: int = 50,
                            fit_gaussian: bool = True,
                            config: Optional[PlotConfig] = None) -> Tuple[Figure, Axes]:
        """绘制噪声直方图"""
        if config is None:
            config = PlotConfig(
                title="噪声分布直方图",
                xlabel="噪声幅度",
                ylabel="频率"
            )
            
        manager = PlotManager()
        fig, ax = manager.create_figure(config)
        
        # 绘制直方图
        n, bins, patches = ax.hist(noise_data, bins=bins, alpha=0.7, 
                                  edgecolor='black', linewidth=0.5)
        
        # 拟合高斯分布
        if fit_gaussian:
            from scipy.stats import norm
            
            mu, std = norm.fit(noise_data)
            x = np.linspace(np.min(noise_data), np.max(noise_data), 100)
            p = norm.pdf(x, mu, std)
            
            # 缩放PDF以匹配直方图
            scale = len(noise_data) * (bins[1] - bins[0])
            ax.plot(x, p * scale, 'r-', linewidth=2,
                   label=f'高斯拟合\nμ={mu:.3e}\nσ={std:.3e}')
            
            # 添加3σ线
            ax.axvline(x=mu, color='g', linestyle='-', alpha=0.5, linewidth=1)
            ax.axvline(x=mu + 3*std, color='g', linestyle=':', alpha=0.5, linewidth=1)
            ax.axvline(x=mu - 3*std, color='g', linestyle=':', alpha=0.5, linewidth=1)
            
        # 添加统计信息
        stats_text = (f'样本数: {len(noise_data)}\n'
                     f'均值: {np.mean(noise_data):.3e}\n'
                     f'标准差: {np.std(noise_data):.3e}\n'
                     f'峰度: {np.max(noise_data):.3e}\n'
                     f'最小值: {np.min(noise_data):.3e}')
        
        ax.text(0.02, 0.98, stats_text, transform=ax.transAxes,
               verticalalignment='top',
               bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        ax.grid(True, alpha=0.3)
        
        if config.legend:
            ax.legend()
            
        if config.tight_layout:
            fig.tight_layout()
            
        if config.save_path:
            manager.save_figure(fig, config.save_path, config.dpi)
            
        if config.show:
            plt.show()
            
        return fig, ax

class SensitivityPlotter:
    """灵敏度分析绘图器"""
    
    @staticmethod
    def plot_sensitivity_bars(sensitivities: Dict[str, Dict],
                             metric: str,
                             config: Optional[PlotConfig] = None) -> Tuple[Figure, Axes]:
        """绘制灵敏度条形图"""
        if config is None:
            config = PlotConfig(
                title=f"{metric}的灵敏度分析",
                xlabel="参数",
                ylabel="灵敏度",
                figsize=(10, 8)
            )
            
        manager = PlotManager()
        fig, ax = manager.create_figure(config)
        
        # 提取参数名和灵敏度值
        param_names = []
        sens_values = []
        
        for param_name, sens_data in sensitivities.items():
            param_names.append(param_name)
            
            # 根据数据结构提取灵敏度值
            if isinstance(sens_data, dict):
                # 尝试不同的键
                for key in ['sensitivity', 'normalized_sensitivity', 
                           'importance', 'mu_star', 'total_order']:
                    if key in sens_data:
                        sens_values.append(sens_data[key])
                        break
                else:
                    # 如果没有找到标准键，取第一个数值
                    for value in sens_data.values():
                        if isinstance(value, (int, float)):
                            sens_values.append(value)
                            break
                    else:
                        sens_values.append(0)
            else:
                sens_values.append(sens_data)
                
        # 排序
        sorted_indices = np.argsort(np.abs(sens_values))[::-1]  # 降序
        param_names = [param_names[i] for i in sorted_indices]
        sens_values = [sens_values[i] for i in sorted_indices]
        
        # 创建条形图
        y_pos = np.arange(len(param_names))
        bars = ax.barh(y_pos, sens_values, alpha=0.7)
        
        # 根据值着色
        cmap = plt.cm.RdYlGn_r
        norm = plt.Normalize(min(sens_values), max(sens_values))
        
        for bar, value in zip(bars, sens_values):
            bar.set_color(cmap(norm(value)))
            
        # 添加数值标签
        for i, (bar, value) in enumerate(zip(bars, sens_values)):
            width = bar.get_width()
            ax.text(width * 1.01, bar.get_y() + bar.get_height()/2,
                   f'{value:.3f}', va='center')
            
        ax.set_yticks(y_pos)
        ax.set_yticklabels(param_names)
        ax.invert_yaxis()  # 最高的在最上面
        ax.grid(True, alpha=0.3, axis='x')
        
        if config.tight_layout:
            fig.tight_layout()
            
        if config.save_path:
            manager.save_figure(fig, config.save_path, config.dpi)
            
        if config.show:
            plt.show()
            
        return fig, ax
    
    @staticmethod
    def plot_tornado_diagram(base_value: float,
                            sensitivities: Dict[str, Dict],
                            config: Optional[PlotConfig] = None) -> Tuple[Figure, Axes]:
        """绘制龙卷风图"""
        if config is None:
            config = PlotConfig(
                title="参数影响龙卷风图",
                xlabel="性能指标变化",
                ylabel="参数",
                figsize=(10, 8)
            )
            
        manager = PlotManager()
        fig, ax = manager.create_figure(config)
        
        # 计算每个参数的影响范围
        param_names = []
        lower_bounds = []
        upper_bounds = []
        
        for param_name, sens_data in sensitivities.items():
            param_names.append(param_name)
            
            if isinstance(sens_data, dict):
                # 尝试提取变化百分比
                if 'change_percent' in sens_data:
                    change = sens_data['change_percent']
                    lower = min(0, change)
                    upper = max(0, change)
                elif 'perturbed_value' in sens_data and 'base_value' in sens_data:
                    change = ((sens_data['perturbed_value'] - sens_data['base_value']) / 
                             sens_data['base_value'] * 100)
                    lower = min(0, change)
                    upper = max(0, change)
                else:
                    lower = -10
                    upper = 10
            else:
                lower = -10
                upper = 10
                
            lower_bounds.append(lower)
            upper_bounds.append(upper)
            
        # 按影响范围排序
        impacts = [abs(u - l) for u, l in zip(upper_bounds, lower_bounds)]
        sorted_indices = np.argsort(impacts)
        
        param_names = [param_names[i] for i in sorted_indices]
        lower_bounds = [lower_bounds[i] for i in sorted_indices]
        upper_bounds = [upper_bounds[i] for i in sorted_indices]
        
        # 绘制龙卷风图
        y_pos = np.arange(len(param_names))
        
        # 负向影响（蓝色）
        ax.barh(y_pos, [-lb if lb < 0 else 0 for lb in lower_bounds],
               left=0, color='lightcoral', alpha=0.7, label='负向影响')
        
        # 正向影响（红色）
        ax.barh(y_pos, upper_bounds, left=0, color='lightgreen', 
               alpha=0.7, label='正向影响')
        
        ax.axvline(x=0, color='black', linewidth=0.5)
        
        # 添加基线
        ax.axvline(x=base_value, color='blue', linestyle='--',
                  alpha=0.5, label=f'基线: {base_value:.2f}')
        
        ax.set_yticks(y_pos)
        ax.set_yticklabels(param_names)
        ax.invert_yaxis()
        ax.grid(True, alpha=0.3, axis='x')
        ax.legend()
        
        if config.tight_layout:
            fig.tight_layout()
            
        if config.save_path:
            manager.save_figure(fig, config.save_path, config.dpi)
            
        if config.show:
            plt.show()
            
        return fig, ax

class ParetoFrontPlotter:
    """Pareto前沿绘图器"""
    
    @staticmethod
    def plot_pareto_front(pareto_front: List[Dict],
                         objective1: str,
                         objective2: str,
                         config: Optional[PlotConfig] = None) -> Tuple[Figure, Axes]:
        """绘制Pareto前沿"""
        if config is None:
            config = PlotConfig(
                title="Pareto前沿",
                xlabel=objective1,
                ylabel=objective2
            )
            
        manager = PlotManager()
        fig, ax = manager.create_figure(config)
        
        # 提取目标值
        x_vals = []
        y_vals = []
        
        for solution in pareto_front:
            if (objective1 in solution.get('objectives', {}) and 
                objective2 in solution.get('objectives', {})):
                x_vals.append(solution['objectives'][objective1])
                y_vals.append(solution['objectives'][objective2])
            elif 'fitness' in solution:
                # 使用适应度值
                x_vals.append(solution['fitness'][0])
                y_vals.append(solution['fitness'][1])
                
        if not x_vals:
            raise ValueError("无法从Pareto前沿中提取目标值")
            
        # 绘制Pareto点
        scatter = ax.scatter(x_vals, y_vals, c='blue', s=100, 
                           alpha=0.7, edgecolors='black', linewidth=0.5)
        
        # 连接Pareto点（按x排序）
        sorted_indices = np.argsort(x_vals)
        x_sorted = np.array(x_vals)[sorted_indices]
        y_sorted = np.array(y_vals)[sorted_indices]
        
        ax.plot(x_sorted, y_sorted, 'r--', alpha=0.5, linewidth=1)
        
        # 标记最优解（理想点）
        ideal_x = min(x_vals)
        ideal_y = min(y_vals)
        ax.plot(ideal_x, ideal_y, 'g*', markersize=15, 
               label='理想点', markeredgecolor='black', markeredgewidth=1)
        
        # 添加注释
        for i, (x, y) in enumerate(zip(x_vals, y_vals)):
            ax.annotate(f'{i+1}', (x, y), xytext=(5, 5),
                       textcoords='offset points', fontsize=8)
            
        ax.grid(True, alpha=0.3)
        ax.legend()
        
        if config.tight_layout:
            fig.tight_layout()
            
        if config.save_path:
            manager.save_figure(fig, config.save_path, config.dpi)
            
        if config.show:
            plt.show()
            
        return fig, ax
    
    @staticmethod
    def plot_parallel_coordinates(pareto_front: List[Dict],
                                 objectives: List[str],
                                 config: Optional[PlotConfig] = None) -> Tuple[Figure, Axes]:
        """绘制平行坐标图"""
        if config is None:
            config = PlotConfig(
                title="平行坐标图 - Pareto解",
                xlabel="目标",
                ylabel="值",
                figsize=(12, 8)
            )
            
        manager = PlotManager()
        fig, ax = manager.create_figure(config)
        
        # 提取数据
        data = []
        for solution in pareto_front:
            row = []
            for obj in objectives:
                if obj in solution.get('objectives', {}):
                    row.append(solution['objectives'][obj])
                else:
                    row.append(np.nan)
            data.append(row)
            
        data = np.array(data)
        
        # 归一化数据
        data_norm = np.zeros_like(data)
        for i in range(data.shape[1]):
            col_data = data[:, i]
            if np.any(~np.isnan(col_data)):
                min_val = np.nanmin(col_data)
                max_val = np.nanmax(col_data)
                if max_val > min_val:
                    data_norm[:, i] = (col_data - min_val) / (max_val - min_val)
                else:
                    data_norm[:, i] = 0.5
                    
        # 绘制平行坐标
        x_pos = np.arange(len(objectives))
        
        for i in range(data.shape[0]):
            ax.plot(x_pos, data_norm[i, :], 'b-', alpha=0.3, linewidth=1)
            
        # 设置坐标轴
        ax.set_xticks(x_pos)
        ax.set_xticklabels(objectives, rotation=45, ha='right')
        
        # 添加次坐标轴显示实际值
        ax2 = ax.twinx()
        ax2.set_ylim(ax.get_ylim())
        
        # 创建刻度转换
        for i in range(len(objectives)):
            col_data = data[:, i]
            if np.any(~np.isnan(col_data)):
                min_val = np.nanmin(col_data)
                max_val = np.nanmax(col_data)
                
                # 添加右侧刻度标签
                if i == len(objectives) - 1:
                    ax2.set_yticks([0, 0.5, 1])
                    ax2.set_yticklabels([f'{min_val:.2e}', 
                                        f'{(min_val+max_val)/2:.2e}',
                                        f'{max_val:.2e}'])
                    
        ax.grid(True, alpha=0.3)
        
        if config.tight_layout:
            fig.tight_layout()
            
        if config.save_path:
            manager.save_figure(fig, config.save_path, config.dpi)
            
        if config.show:
            plt.show()
            
        return fig, ax