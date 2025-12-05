#!/usr/bin/env python3
"""
激光陀螺结果分析工具
用于分析激光陀螺仿真结果，计算性能指标，生成可视化图表和分析报告。
"""

import numpy as np
import matplotlib.pyplot as plt
import argparse
import os
import json
from dataclasses import dataclass
from typing import Dict, Optional, List
from scipy import signal, stats

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
import sys
sys.path.append(project_root)


@dataclass
class ResultAnalyzerConfig:
    """
    结果分析器配置
    """
    input_path: str = None  # 输入文件路径
    output_dir: str = None  # 输出目录
    visualize: bool = True  # 是否可视化
    generate_report: bool = True  # 是否生成报告
    metrics_to_calculate: List[str] = None  # 要计算的性能指标


class LaserGyroResultAnalyzer:
    """
    激光陀螺结果分析器
    """
    
    def __init__(self, config: ResultAnalyzerConfig = None):
        """
        初始化结果分析器
        config: 分析器配置
        """
        self.config = config or ResultAnalyzerConfig()
        self.data = None
        
        # 默认要计算的性能指标
        if self.config.metrics_to_calculate is None:
            self.config.metrics_to_calculate = [
                "bias_stability",
                "angle_random_walk",
                "scale_factor",
                "bandwidth",
                "noise_floor",
                "dynamic_range",
                "linearity_error"
            ]
        
        # 默认输出目录
        if self.config.output_dir is None:
            self.config.output_dir = os.path.join(project_root, 'results')
        os.makedirs(self.config.output_dir, exist_ok=True)
    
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
    
    def calculate_performance_metrics(self) -> Dict:
        """
        计算性能指标
        returns: 性能指标字典
        """
        if self.data is None:
            print("错误: 没有加载数据")
            return {}
        
        metrics = {}
        
        # 检查必要的数据字段
        required_fields = ['time', 'rotation_rate', 'beat_frequency', 'accumulated_phase']
        for field in required_fields:
            if field not in self.data:
                print(f"警告: 缺少必要字段: {field}")
        
        # 提取基本数据
        time = self.data.get('time', np.array([]))
        rotation = self.data.get('rotation_rate', np.array([]))
        beat_freq = self.data.get('beat_frequency', np.array([]))
        accumulated_phase = self.data.get('accumulated_phase', np.array([]))
        
        # 计算采样率
        if len(time) >= 2:
            sample_rate = 1.0 / (time[1] - time[0])
        else:
            sample_rate = 1000.0  # 默认值
        
        # 计算各个性能指标
        if "bias_stability" in self.config.metrics_to_calculate and len(rotation) > 0:
            metrics['bias_stability'] = self._calculate_allan_variance(rotation, time)
        
        if "angle_random_walk" in self.config.metrics_to_calculate and len(rotation) > 0:
            metrics['angle_random_walk'] = self._calculate_angle_random_walk(rotation, time)
        
        if "scale_factor" in self.config.metrics_to_calculate and len(rotation) > 0 and len(beat_freq) > 0:
            metrics['scale_factor'] = self._calculate_scale_factor(rotation, beat_freq)
        
        if "bandwidth" in self.config.metrics_to_calculate and len(rotation) > 0 and len(accumulated_phase) > 0:
            metrics['bandwidth'] = self._estimate_bandwidth(rotation, accumulated_phase, sample_rate)
        
        if "noise_floor" in self.config.metrics_to_calculate and len(rotation) > 0:
            metrics['noise_floor'] = self._estimate_noise_floor(rotation)
        
        if "dynamic_range" in self.config.metrics_to_calculate and len(rotation) > 0:
            metrics['dynamic_range'] = self._calculate_dynamic_range(rotation)
        
        if "linearity_error" in self.config.metrics_to_calculate and len(rotation) > 0:
            metrics['linearity_error'] = self._calculate_linearity_error(rotation, time)
        
        return metrics
    
    def _calculate_allan_variance(self, signal: np.ndarray, time: np.ndarray) -> float:
        """
        计算Allan方差，用于评估零偏稳定性
        signal: 信号数组
        time: 时间数组
        returns: 最小Allan方差值
        """
        # 简化实现
        tau = np.logspace(-3, 0, 50)  # 相关时间
        allan_var = np.zeros_like(tau)
        dt = time[1] - time[0] if len(time) >= 2 else 1.0
        
        for i, t in enumerate(tau):
            n_avg = int(t / dt)
            if n_avg > len(signal) // 2:
                allan_var[i] = np.nan
                continue
                
            # 分段平均
            n_segments = len(signal) // n_avg
            segments = signal[:n_segments * n_avg].reshape(n_segments, n_avg)
            means = np.mean(segments, axis=1)
            
            # 计算Allan方差
            if len(means) > 1:
                allan_var[i] = 0.5 * np.mean((means[1:] - means[:-1])**2)
            else:
                allan_var[i] = np.nan
        
        return np.nanmin(np.sqrt(allan_var))
    
    def _calculate_angle_random_walk(self, signal: np.ndarray, time: np.ndarray) -> float:
        """
        计算角度随机游走
        signal: 信号数组
        time: 时间数组
        returns: 角度随机游走值
        """
        # 简化实现：计算噪声功率谱密度在高频段的斜率
        dt = time[1] - time[0] if len(time) >= 2 else 1.0
        f, Pxx = signal.welch(signal, fs=1/dt)
        
        # 找到高频段（忽略1/f噪声区域）
        high_freq_idx = np.where(f > 10)[0]  # 只考虑10Hz以上的频率
        if len(high_freq_idx) < 2:
            return 0.0
        
        f_high = f[high_freq_idx]
        Pxx_high = Pxx[high_freq_idx]
        
        # 对数拟合
        log_f = np.log(f_high)
        log_Pxx = np.log(Pxx_high)
        coeffs = np.polyfit(log_f, log_Pxx, 1)
        
        # 角度随机游走与噪声功率谱密度的关系：ARW = sqrt(Pxx * f) 当f→∞
        return np.sqrt(np.exp(coeffs[1]))
    
    def _calculate_scale_factor(self, rotation: np.ndarray, beat_freq: np.ndarray) -> float:
        """
        计算标度因数
        rotation: 旋转速率数组
        beat_freq: 拍频信号数组
        returns: 标度因数值
        """
        # 使用线性拟合计算标度因数
        coeffs = np.polyfit(rotation, beat_freq, 1)
        return coeffs[0]  # 斜率即为标度因数
    
    def _estimate_bandwidth(self, input_signal: np.ndarray, output_signal: np.ndarray, sample_rate: float) -> float:
        """
        估计系统带宽
        input_signal: 输入信号数组
        output_signal: 输出信号数组
        sample_rate: 采样率
        returns: 带宽值
        """
        # 计算频率响应
        f, Pxx = signal.welch(input_signal, fs=sample_rate)
        _, Pyy = signal.welch(output_signal, fs=sample_rate)
        
        # 计算相干性
        coherence = np.sqrt(Pyy / (Pxx + 1e-12))
        
        # 找到-3dB点
        idx_3db = np.where(coherence < np.max(coherence) / np.sqrt(2))[0]
        if len(idx_3db) > 0:
            bandwidth = f[idx_3db[0]]
        else:
            bandwidth = f[-1]
        
        return bandwidth
    
    def _estimate_noise_floor(self, signal: np.ndarray) -> float:
        """
        估计噪声基底
        signal: 信号数组
        returns: 噪声基底值
        """
        # 使用信号的标准差作为噪声基底估计
        return np.std(signal)
    
    def _calculate_dynamic_range(self, signal: np.ndarray) -> float:
        """
        计算动态范围
        signal: 信号数组
        returns: 动态范围值（dB）
        """
        # 动态范围 = 20 * log10(峰值/噪声基底)
        peak = np.max(np.abs(signal))
        noise_floor = self._estimate_noise_floor(signal)
        if noise_floor < 1e-12:
            return 0.0
        return 20 * np.log10(peak / noise_floor)
    
    def _calculate_linearity_error(self, signal: np.ndarray, time: np.ndarray) -> float:
        """
        计算线性度误差
        signal: 信号数组
        time: 时间数组
        returns: 线性度误差值
        """
        # 线性拟合
        coeffs = np.polyfit(time, signal, 1)
        predicted = np.polyval(coeffs, time)
        residuals = signal - predicted
        
        # 非线性度（最大相对误差）
        max_error = np.max(np.abs(residuals))
        signal_range = np.max(signal) - np.min(signal)
        if signal_range < 1e-12:
            return 0.0
        return (max_error / signal_range) * 100  # 百分比
    
    def visualize_results(self, metrics: Dict = None):
        """
        可视化结果
        metrics: 性能指标字典，None表示不显示指标
        """
        if not self.config.visualize:
            return
        
        # 检查数据是否加载
        if self.data is None:
            print("错误: 没有加载数据")
            return
        
        # 提取基本数据
        time = self.data.get('time', np.array([]))
        rotation = self.data.get('rotation_rate', np.array([]))
        beat_freq = self.data.get('beat_frequency', np.array([]))
        accumulated_phase = self.data.get('accumulated_phase', np.array([]))
        
        # 创建多个子图
        plt.figure(figsize=(15, 12))
        
        # 旋转速率
        plt.subplot(3, 2, 1)
        plt.plot(time, rotation)
        plt.title('旋转速率')
        plt.xlabel('时间 (s)')
        plt.ylabel('旋转速率 (rad/s)')
        plt.grid(True, alpha=0.3)
        
        # 拍频信号
        plt.subplot(3, 2, 2)
        plt.plot(time, beat_freq)
        plt.title('拍频信号')
        plt.xlabel('时间 (s)')
        plt.ylabel('拍频 (Hz)')
        plt.grid(True, alpha=0.3)
        
        # 累积相位
        plt.subplot(3, 2, 3)
        plt.plot(time, accumulated_phase)
        plt.title('累积相位')
        plt.xlabel('时间 (s)')
        plt.ylabel('累积相位 (rad)')
        plt.grid(True, alpha=0.3)
        
        # 功率谱密度
        plt.subplot(3, 2, 4)
        if len(rotation) > 0:
            dt = time[1] - time[0] if len(time) >= 2 else 1.0
            f, Pxx = signal.welch(rotation, fs=1/dt)
            plt.loglog(f, Pxx)
            plt.title('旋转速率功率谱密度')
            plt.xlabel('频率 (Hz)')
            plt.ylabel('功率谱密度 (V²/Hz)')
            plt.grid(True, which="both", alpha=0.3)
        
        # 拍频 vs 旋转速率（标度因数）
        plt.subplot(3, 2, 5)
        if len(rotation) > 0 and len(beat_freq) > 0:
            plt.scatter(rotation, beat_freq, s=10, alpha=0.5)
            plt.title('拍频 vs 旋转速率（标度因数）')
            plt.xlabel('旋转速率 (rad/s)')
            plt.ylabel('拍频 (Hz)')
            plt.grid(True, alpha=0.3)
            
            # 添加拟合线
            if len(rotation) > 1:
                coeffs = np.polyfit(rotation, beat_freq, 1)
                x_fit = np.linspace(np.min(rotation), np.max(rotation), 100)
                y_fit = np.polyval(coeffs, x_fit)
                plt.plot(x_fit, y_fit, 'r-', label=f'标度因数: {coeffs[0]:.2f} Hz/(rad/s)')
                plt.legend()
        
        # 性能指标
        plt.subplot(3, 2, 6)
        if metrics is not None and len(metrics) > 0:
            metric_names = list(metrics.keys())
            metric_values = list(metrics.values())
            
            plt.bar(range(len(metrics)), metric_values)
            plt.xticks(range(len(metrics)), metric_names, rotation=45)
            plt.title('性能指标')
            plt.ylabel('归一化值')
            plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        # 保存图像
        image_path = os.path.join(self.config.output_dir, 'gyro_result_analysis.png')
        plt.savefig(image_path, dpi=300, bbox_inches='tight')
        print(f"可视化结果已保存: {image_path}")
        
        plt.show()
    
    def generate_analysis_report(self, metrics: Dict) -> Dict:
        """
        生成分析报告
        metrics: 性能指标字典
        returns: 报告字典
        """
        if not self.config.generate_report:
            return {}
        
        # 创建报告
        report = {
            "report_name": "激光陀螺性能分析报告",
            "generated_time": "2024-01-01",
            "analysis_config": {
                "metrics_calculated": self.config.metrics_to_calculate,
                "input_file": self.config.input_path,
                "output_dir": self.config.output_dir
            },
            "performance_metrics": metrics,
            "data_summary": {
                "time_duration": self.data['time'][-1] - self.data['time'][0] if len(self.data['time']) > 0 else 0,
                "sample_rate": 1.0 / (self.data['time'][1] - self.data['time'][0]) if len(self.data['time']) >= 2 else 0,
                "num_samples": len(self.data['time']) if 'time' in self.data else 0
            },
            "conclusions": [],
            "recommendations": []
        }
        
        # 添加结论
        if 'bias_stability' in metrics:
            bias_stability_deg_h = metrics['bias_stability'] * (180/np.pi) * 3600
            if bias_stability_deg_h < 0.1:
                report['conclusions'].append("零偏稳定性优秀 (< 0.1 deg/h)")
            elif bias_stability_deg_h < 1.0:
                report['conclusions'].append("零偏稳定性良好 (0.1 - 1.0 deg/h)")
            else:
                report['conclusions'].append(f"零偏稳定性一般 (> 1.0 deg/h, 实际值: {bias_stability_deg_h:.2f} deg/h)")
        
        if 'bandwidth' in metrics:
            if metrics['bandwidth'] > 100:
                report['conclusions'].append("系统带宽宽 (> 100 Hz)")
            elif metrics['bandwidth'] > 10:
                report['conclusions'].append("系统带宽适中 (10 - 100 Hz)")
            else:
                report['conclusions'].append(f"系统带宽窄 (< 10 Hz, 实际值: {metrics['bandwidth']:.2f} Hz)")
        
        # 添加建议
        if 'noise_floor' in metrics and metrics['noise_floor'] > 0.1:
            report['recommendations'].append("建议优化电路设计，降低噪声基底")
        
        if 'linearity_error' in metrics and metrics['linearity_error'] > 1.0:
            report['recommendations'].append("建议校准系统，降低线性度误差")
        
        # 保存报告
        report_path = os.path.join(self.config.output_dir, 'gyro_analysis_report.json')
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"分析报告已保存: {report_path}")
        
        return report
    
    def run_analysis(self):
        """
        运行完整分析流程
        """
        print("\n=== 激光陀螺结果分析开始 ===")
        
        # 1. 加载数据
        self.load_data()
        
        # 2. 计算性能指标
        metrics = self.calculate_performance_metrics()
        
        print("\n=== 性能指标计算结果 ===")
        for metric_name, value in metrics.items():
            print(f"{metric_name}: {value:.6f}")
        
        # 3. 可视化结果
        self.visualize_results(metrics)
        
        # 4. 生成分析报告
        report = self.generate_analysis_report(metrics)
        
        print("\n=== 激光陀螺结果分析完成 ===")
        
        return metrics, report


def main():
    """
    主函数
    """
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="激光陀螺结果分析工具")
    
    # 输入输出参数
    parser.add_argument('--input', type=str, default=None, help="输入数据文件路径")
    parser.add_argument('--output-dir', type=str, default=None, help="输出目录")
    parser.add_argument('--no-visualize', action='store_true', help="不显示可视化结果")
    parser.add_argument('--no-report', action='store_true', help="不生成分析报告")
    
    # 分析参数
    parser.add_argument('--metrics', type=str, nargs='+', default=None, 
                        help="要计算的性能指标")
    
    args = parser.parse_args()
    
    # 创建配置
    config = ResultAnalyzerConfig(
        input_path=args.input,
        output_dir=args.output_dir,
        visualize=not args.no_visualize,
        generate_report=not args.no_report,
        metrics_to_calculate=args.metrics
    )
    
    # 创建分析器
    analyzer = LaserGyroResultAnalyzer(config)
    
    # 运行分析
    analyzer.run_analysis()


if __name__ == "__main__":
    main()
    
    print("\n使用示例:")
    print("   分析默认数据:")
    print("   python tools_result_analyzer.py")
    print("   ")
    print("   分析指定数据文件:")
    print("   python tools_result_analyzer.py --input results/gyro_data_custom.npz")
    print("   ")
    print("   只计算特定性能指标:")
    print("   python tools_result_analyzer.py --metrics bias_stability bandwidth noise_floor")
    print("   ")
    print("   不显示可视化结果:")
    print("   python tools_result_analyzer.py --no-visualize")
    print("   ")
    print("   不生成分析报告:")
    print("   python tools_result_analyzer.py --no-report")
    print("   ")
    print("   自定义输出目录:")
    print("   python tools_result_analyzer.py --output-dir custom_results")
