#!/usr/bin/env python3
"""
激光陀螺可视化工具
用于对激光陀螺仿真结果进行可视化，支持多种可视化类型和交互式操作。
"""

import numpy as np
import matplotlib.pyplot as plt
import argparse
import os
import json
from dataclasses import dataclass
from typing import Dict, Optional, List, Tuple
from matplotlib.widgets import Slider, Button, CheckButtons

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
import sys
sys.path.append(project_root)


@dataclass
class VisualizerConfig:
    """
    可视化工具配置
    """
    input_path: str = None  # 输入文件路径
    output_dir: str = None  # 输出目录
    plot_type: str = "time_series"  # 绘图类型
    variables: List[str] = None  # 要绘制的变量
    interactive: bool = True  # 是否启用交互式操作
    save_fig: bool = False  # 是否保存图像
    fig_size: Tuple[float, float] = (15, 10)  # 图像大小
    dpi: int = 300  # 图像分辨率


class LaserGyroVisualizer:
    """
    激光陀螺可视化工具
    """
    
    def __init__(self, config: VisualizerConfig = None):
        """
        初始化可视化工具
        config: 可视化工具配置
        """
        self.config = config or VisualizerConfig()
        self.data = None
        self.fig = None
        self.axes = None
        
        # 默认要绘制的变量
        if self.config.variables is None:
            self.config.variables = ["rotation_rate", "beat_frequency", "accumulated_phase"]
        
        # 默认输出目录
        if self.config.output_dir is None:
            self.config.output_dir = os.path.join(project_root, 'results')
        os.makedirs(self.config.output_dir, exist_ok=True)
        
        # 支持的绘图类型
        self.supported_plot_types = [
            "time_series",    # 时域波形
            "frequency",      # 频率响应
            "histogram",      # 直方图
            "scatter",        # 散点图
            "phase_space",    # 相空间图
            "all_in_one"       # 所有类型一起显示
        ]
    
    def load_data(self, input_path: Optional[str] = None):
        """
        从文件加载数据
        input_path: 输入文件路径，None表示使用配置中的路径
        """
        # 使用配置中的输入路径，如果没有则使用默认路径
        if input_path is None:
            input_path = self.config.input_path
        
        if input_path is None:
            # 默认输入路径
            input_path = os.path.join(project_root, 'results', 'gyro_data.npz')
        
        print(f"正在加载数据: {input_path}")
        
        # 检查文件是否存在
        if not os.path.exists(input_path):
            print(f"错误: 文件不存在: {input_path}")
            sys.exit(1)
        
        # 加载数据
        if input_path.endswith('.npz'):
            # 从numpy文件加载
            self.data = dict(np.load(input_path))
        elif input_path.endswith('.json'):
            # 从JSON文件加载
            with open(input_path, 'r') as f:
                self.data = json.load(f)
        elif input_path.endswith('.csv'):
            # 从CSV文件加载
            import pandas as pd
            df = pd.read_csv(input_path)
            self.data = df.to_dict('list')
            # 转换为numpy数组
            for key, value in self.data.items():
                self.data[key] = np.array(value)
        else:
            print(f"错误: 不支持的文件格式: {input_path}")
            sys.exit(1)
        
        print(f"数据加载成功，包含 {len(self.data)} 个字段")
        print(f"字段列表: {list(self.data.keys())}")
        
        # 检查必要的数据字段
        if 'time' not in self.data:
            print("警告: 缺少'time'字段")
    
    def plot_time_series(self, variables: List[str] = None):
        """
        绘制时域波形图
        variables: 要绘制的变量列表，None表示使用配置中的变量
        """
        if variables is None:
            variables = self.config.variables
        
        # 检查数据是否加载
        if self.data is None:
            print("错误: 没有加载数据")
            return
        
        # 提取时间数据
        time = self.data.get('time', np.array([]))
        if len(time) == 0:
            print("错误: 没有时间数据")
            return
        
        # 创建图形
        self.fig, self.axes = plt.subplots(len(variables), 1, figsize=self.config.fig_size, sharex=True)
        if len(variables) == 1:
            self.axes = [self.axes]
        
        # 绘制每个变量
        for i, var_name in enumerate(variables):
            if var_name in self.data:
                data = self.data[var_name]
                self.axes[i].plot(time, data)
                self.axes[i].set_ylabel(var_name)
                self.axes[i].grid(True, alpha=0.3)
            else:
                print(f"警告: 变量 '{var_name}' 不在数据中")
        
        self.axes[-1].set_xlabel('时间 (s)')
        self.fig.suptitle('激光陀螺时域波形', fontsize=14)
        plt.tight_layout(rect=[0, 0, 1, 0.98])
        
        # 添加交互式控件
        if self.config.interactive:
            self._add_interactive_controls()
        
        if self.config.save_fig:
            self.save_figure("time_series")
    
    def plot_frequency(self, variables: List[str] = None, log_scale: bool = True):
        """
        绘制频率响应图
        variables: 要绘制的变量列表，None表示使用配置中的变量
        log_scale: 是否使用对数坐标
        """
        if variables is None:
            variables = self.config.variables
        
        # 检查数据是否加载
        if self.data is None:
            print("错误: 没有加载数据")
            return
        
        # 提取时间数据
        time = self.data.get('time', np.array([]))
        if len(time) < 2:
            print("错误: 没有足够的时间数据")
            return
        
        # 计算采样率
        sample_rate = 1.0 / (time[1] - time[0])
        
        # 创建图形
        self.fig, self.axes = plt.subplots(len(variables), 1, figsize=self.config.fig_size, sharex=True)
        if len(variables) == 1:
            self.axes = [self.axes]
        
        # 绘制每个变量的频率响应
        for i, var_name in enumerate(variables):
            if var_name in self.data:
                data = self.data[var_name]
                f, Pxx = np.fft.fftfreq(len(data), 1/sample_rate), np.abs(np.fft.fft(data))**2
                
                # 只显示正频率
                f_positive = f[:len(f)//2]
                Pxx_positive = Pxx[:len(Pxx)//2]
                
                if log_scale:
                    self.axes[i].semilogx(f_positive, 10*np.log10(Pxx_positive))
                    self.axes[i].set_ylabel(f'功率 (dB)')
                else:
                    self.axes[i].plot(f_positive, Pxx_positive)
                    self.axes[i].set_ylabel(f'功率')
                
                self.axes[i].set_title(f'{var_name} 频率响应')
                self.axes[i].grid(True, alpha=0.3)
            else:
                print(f"警告: 变量 '{var_name}' 不在数据中")
        
        self.axes[-1].set_xlabel('频率 (Hz)')
        self.fig.suptitle('激光陀螺频率响应', fontsize=14)
        plt.tight_layout(rect=[0, 0, 1, 0.98])
        
        if self.config.save_fig:
            self.save_figure("frequency_response")
    
    def plot_histogram(self, variables: List[str] = None, bins: int = 50):
        """
        绘制直方图
        variables: 要绘制的变量列表，None表示使用配置中的变量
        bins: 直方图的箱数
        """
        if variables is None:
            variables = self.config.variables
        
        # 检查数据是否加载
        if self.data is None:
            print("错误: 没有加载数据")
            return
        
        # 创建图形
        self.fig, self.axes = plt.subplots(1, len(variables), figsize=self.config.fig_size, sharey=True)
        if len(variables) == 1:
            self.axes = [self.axes]
        
        # 绘制每个变量的直方图
        for i, var_name in enumerate(variables):
            if var_name in self.data:
                data = self.data[var_name]
                self.axes[i].hist(data, bins=bins, alpha=0.7, edgecolor='black')
                self.axes[i].set_title(f'{var_name} 直方图')
                self.axes[i].set_xlabel(var_name)
                self.axes[i].set_ylabel('频率')
                self.axes[i].grid(True, alpha=0.3)
            else:
                print(f"警告: 变量 '{var_name}' 不在数据中")
        
        self.fig.suptitle('激光陀螺数据直方图', fontsize=14)
        plt.tight_layout(rect=[0, 0, 1, 0.98])
        
        if self.config.save_fig:
            self.save_figure("histogram")
    
    def plot_scatter(self, var_pairs: List[Tuple[str, str]] = None):
        """
        绘制散点图
        var_pairs: 要绘制的变量对列表，None表示使用默认变量对
        """
        if var_pairs is None:
            # 默认变量对
            var_pairs = [
                ("rotation_rate", "beat_frequency"),
                ("rotation_rate", "accumulated_phase"),
                ("beat_frequency", "accumulated_phase")
            ]
        
        # 检查数据是否加载
        if self.data is None:
            print("错误: 没有加载数据")
            return
        
        # 创建图形
        self.fig, self.axes = plt.subplots(1, len(var_pairs), figsize=self.config.fig_size)
        if len(var_pairs) == 1:
            self.axes = [self.axes]
        
        # 绘制每个变量对的散点图
        for i, (x_var, y_var) in enumerate(var_pairs):
            if x_var in self.data and y_var in self.data:
                x_data = self.data[x_var]
                y_data = self.data[y_var]
                self.axes[i].scatter(x_data, y_data, s=10, alpha=0.5)
                self.axes[i].set_title(f'{x_var} vs {y_var}')
                self.axes[i].set_xlabel(x_var)
                self.axes[i].set_ylabel(y_var)
                self.axes[i].grid(True, alpha=0.3)
            else:
                print(f"警告: 变量 '{x_var}' 或 '{y_var}' 不在数据中")
        
        self.fig.suptitle('激光陀螺散点图', fontsize=14)
        plt.tight_layout(rect=[0, 0, 1, 0.98])
        
        if self.config.save_fig:
            self.save_figure("scatter")
    
    def plot_phase_space(self, var_pairs: List[Tuple[str, str]] = None):
        """
        绘制相空间图
        var_pairs: 要绘制的变量对列表，None表示使用默认变量对
        """
        if var_pairs is None:
            # 默认变量对
            var_pairs = [
                ("rotation_rate", "beat_frequency"),
                ("rotation_rate", "accumulated_phase")
            ]
        
        # 检查数据是否加载
        if self.data is None:
            print("错误: 没有加载数据")
            return
        
        # 创建图形
        self.fig, self.axes = plt.subplots(1, len(var_pairs), figsize=self.config.fig_size)
        if len(var_pairs) == 1:
            self.axes = [self.axes]
        
        # 绘制每个变量对的相空间图
        for i, (x_var, y_var) in enumerate(var_pairs):
            if x_var in self.data and y_var in self.data:
                x_data = self.data[x_var]
                y_data = self.data[y_var]
                self.axes[i].plot(x_data, y_data, linewidth=0.5)
                self.axes[i].set_title(f'{x_var} vs {y_var} 相空间图')
                self.axes[i].set_xlabel(x_var)
                self.axes[i].set_ylabel(y_var)
                self.axes[i].grid(True, alpha=0.3)
            else:
                print(f"警告: 变量 '{x_var}' 或 '{y_var}' 不在数据中")
        
        self.fig.suptitle('激光陀螺相空间图', fontsize=14)
        plt.tight_layout(rect=[0, 0, 1, 0.98])
        
        if self.config.save_fig:
            self.save_figure("phase_space")
    
    def plot_all_in_one(self):
        """
        绘制所有类型的图
        """
        # 检查数据是否加载
        if self.data is None:
            print("错误: 没有加载数据")
            return
        
        # 创建一个大的图形，包含多个子图
        self.fig = plt.figure(figsize=(16, 14))
        
        # 提取必要的数据
        time = self.data.get('time', np.array([]))
        rotation = self.data.get('rotation_rate', np.array([]))
        beat_freq = self.data.get('beat_frequency', np.array([]))
        accumulated_phase = self.data.get('accumulated_phase', np.array([]))
        
        # 1. 时域波形 (3个子图)
        ax1 = self.fig.add_subplot(3, 2, 1)
        ax1.plot(time, rotation)
        ax1.set_title('旋转速率')
        ax1.set_ylabel('rad/s')
        ax1.grid(True, alpha=0.3)
        
        ax2 = self.fig.add_subplot(3, 2, 3, sharex=ax1)
        ax2.plot(time, beat_freq)
        ax2.set_title('拍频信号')
        ax2.set_ylabel('Hz')
        ax2.grid(True, alpha=0.3)
        
        ax3 = self.fig.add_subplot(3, 2, 5, sharex=ax1)
        ax3.plot(time, accumulated_phase)
        ax3.set_title('累积相位')
        ax3.set_xlabel('时间 (s)')
        ax3.set_ylabel('rad')
        ax3.grid(True, alpha=0.3)
        
        # 2. 频率响应
        ax4 = self.fig.add_subplot(3, 2, 2)
        if len(time) >= 2:
            sample_rate = 1.0 / (time[1] - time[0])
            f, Pxx = np.fft.fftfreq(len(rotation), 1/sample_rate), np.abs(np.fft.fft(rotation))**2
            f_positive = f[:len(f)//2]
            Pxx_positive = Pxx[:len(Pxx)//2]
            ax4.semilogx(f_positive, 10*np.log10(Pxx_positive))
            ax4.set_title('旋转速率频率响应')
            ax4.set_ylabel('功率 (dB)')
            ax4.grid(True, alpha=0.3)
        
        # 3. 散点图
        ax5 = self.fig.add_subplot(3, 2, 4)
        ax5.scatter(rotation, beat_freq, s=10, alpha=0.5)
        ax5.set_title('旋转速率 vs 拍频信号')
        ax5.set_xlabel('旋转速率 (rad/s)')
        ax5.set_ylabel('拍频 (Hz)')
        ax5.grid(True, alpha=0.3)
        
        # 4. 相空间图
        ax6 = self.fig.add_subplot(3, 2, 6)
        ax6.plot(rotation, accumulated_phase, linewidth=0.5)
        ax6.set_title('旋转速率 vs 累积相位')
        ax6.set_xlabel('旋转速率 (rad/s)')
        ax6.set_ylabel('累积相位 (rad)')
        ax6.grid(True, alpha=0.3)
        
        self.fig.suptitle('激光陀螺完整可视化', fontsize=16)
        plt.tight_layout(rect=[0, 0, 1, 0.98])
        
        if self.config.save_fig:
            self.save_figure("all_in_one")
    
    def _add_interactive_controls(self):
        """
        添加交互式控件
        """
        # 只在交互式模式下添加控件
        if not self.config.interactive:
            return
        
        # 提取时间数据
        time = self.data.get('time', np.array([]))
        if len(time) < 2:
            return
        
        # 添加时间范围滑块
        ax_slider = plt.axes([0.25, 0.01, 0.5, 0.03])
        slider = Slider(
            ax=ax_slider,
            label='时间范围',
            valmin=0,
            valmax=len(time)-1,
            valinit=len(time)-1,
            valstep=100
        )
        
        # 滑块更新函数
        def update(val):
            time_end_idx = int(slider.val)
            time_end = time[time_end_idx]
            for ax in self.axes:
                ax.set_xlim(0, time_end)
            self.fig.canvas.draw_idle()
        
        # 连接滑块事件
        slider.on_changed(update)
        
        # 添加重置按钮
        ax_button = plt.axes([0.8, 0.005, 0.1, 0.04])
        button = Button(ax_button, '重置')
        
        def reset(event):
            slider.reset()
        
        button.on_clicked(reset)
    
    def save_figure(self, fig_name: str):
        """
        保存图形到文件
        fig_name: 图形名称
        """
        # 构建保存路径
        save_path = os.path.join(self.config.output_dir, f'gyro_visualization_{fig_name}.png')
        
        # 保存图形
        plt.savefig(save_path, dpi=self.config.dpi, bbox_inches='tight')
        print(f"图形已保存: {save_path}")
    
    def run_visualization(self):
        """
        运行可视化
        """
        # 检查数据是否加载
        if self.data is None:
            self.load_data()
        
        print(f"开始可视化，绘图类型: {self.config.plot_type}")
        
        # 根据绘图类型绘制
        if self.config.plot_type == "time_series":
            self.plot_time_series()
        
        elif self.config.plot_type == "frequency":
            self.plot_frequency()
        
        elif self.config.plot_type == "histogram":
            self.plot_histogram()
        
        elif self.config.plot_type == "scatter":
            self.plot_scatter()
        
        elif self.config.plot_type == "phase_space":
            self.plot_phase_space()
        
        elif self.config.plot_type == "all_in_one":
            self.plot_all_in_one()
        
        else:
            print(f"错误: 不支持的绘图类型: {self.config.plot_type}")
            print(f"支持的绘图类型: {self.supported_plot_types}")
            sys.exit(1)
        
        # 显示图形
        plt.show()
        
        print("可视化完成")


def main():
    """
    主函数
    """
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="激光陀螺可视化工具")
    
    # 输入输出参数
    parser.add_argument('--input', type=str, default=None, help="输入数据文件路径")
    parser.add_argument('--output-dir', type=str, default=None, help="输出目录")
    parser.add_argument('--save-fig', action='store_true', help="保存图像")
    parser.add_argument('--no-interactive', action='store_true', help="不启用交互式操作")
    
    # 可视化参数
    parser.add_argument('--plot-type', type=str, default="time_series", 
                        choices=["time_series", "frequency", "histogram", "scatter", "phase_space", "all_in_one"],
                        help="绘图类型")
    parser.add_argument('--variables', type=str, nargs='+', default=None, 
                        help="要绘制的变量")
    parser.add_argument('--fig-size', type=float, nargs=2, default=[15, 10], 
                        help="图像大小 (宽 高)")
    parser.add_argument('--dpi', type=int, default=300, help="图像分辨率")
    
    args = parser.parse_args()
    
    # 创建配置
    config = VisualizerConfig(
        input_path=args.input,
        output_dir=args.output_dir,
        plot_type=args.plot_type,
        variables=args.variables,
        interactive=not args.no_interactive,
        save_fig=args.save_fig,
        fig_size=tuple(args.fig_size),
        dpi=args.dpi
    )
    
    # 创建可视化工具
    visualizer = LaserGyroVisualizer(config)
    
    # 运行可视化
    visualizer.run_visualization()


if __name__ == "__main__":
    main()
    
    print("\n使用示例:")
    print("   绘制时域波形:")
    print("   python tools_visualizer.py --plot-type time_series")
    print("   ")
    print("   绘制频率响应:")
    print("   python tools_visualizer.py --plot-type frequency")
    print("   ")
    print("   绘制散点图:")
    print("   python tools_visualizer.py --plot-type scatter")
    print("   ")
    print("   绘制所有类型:")
    print("   python tools_visualizer.py --plot-type all_in_one")
    print("   ")
    print("   自定义绘制变量:")
    print("   python tools_visualizer.py --variables rotation_rate beat_frequency")
    print("   ")
    print("   保存图像:")
    print("   python tools_visualizer.py --save-fig")
    print("   ")
    print("   非交互式模式:")
    print("   python tools_visualizer.py --no-interactive")
