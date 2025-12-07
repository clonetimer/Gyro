#!/usr/bin/env python3
"""
激光陀螺模型比较工具
用于比较不同激光陀螺模型或参数配置的性能差异。
"""

import numpy as np
import matplotlib.pyplot as plt
import argparse
import os
import json
from dataclasses import dataclass
from typing import Dict, Optional, List, Tuple

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
import sys
sys.path.append(project_root)

# 导入激光陀螺仿真框架模块
try:
    from src.system_level import LaserGyroSystemSimulator, SimulationParameters
    print("✅ 成功导入激光陀螺仿真框架模块")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)


@dataclass
class ModelConfig:
    """
    单个模型配置
    """
    name: str = "model"
    parameters: Dict = None
    color: str = None
    linestyle: str = "-"


@dataclass
class ComparatorConfig:
    """
    模型比较器配置
    """
    duration: float = 10.0  # 仿真时长, s
    sample_rate: float = 100e3  # 采样率, Hz
    rotation_profile: str = "sine"  # 旋转剖面类型
    rotation_amplitude: float = 5.0  # 旋转幅度, rad/s
    output_dir: str = None  # 输出目录
    visualize: bool = True  # 是否可视化
    save_results: bool = True  # 是否保存结果
    compare_metrics: List[str] = None  # 要比较的性能指标


class LaserGyroModelComparator:
    """
    激光陀螺模型比较器
    """
    
    def __init__(self, config: ComparatorConfig = None):
        """
        初始化模型比较器
        config: 比较器配置
        """
        self.config = config or ComparatorConfig()
        self.model_configs: List[ModelConfig] = []
        self.results: Dict[str, Dict] = {}
        self.metrics: Dict[str, Dict] = {}
        
        # 默认要比较的性能指标
        if self.config.compare_metrics is None:
            self.config.compare_metrics = [
                "scale_factor",
                "bias",
                "noise_floor",
                "dynamic_range",
                "linearity"
            ]
        
        # 默认输出目录
        if self.config.output_dir is None:
            self.config.output_dir = os.path.join(project_root, 'results')
        os.makedirs(self.config.output_dir, exist_ok=True)
        
        # 预定义颜色和线型
        self.colors = ['b', 'g', 'r', 'c', 'm', 'y', 'k']
        self.linestyles = ['-', '--', '-.', ':']
    
    def add_model_config(self, config: ModelConfig):
        """
        添加模型配置
        config: 模型配置
        """
        # 自动分配颜色和线型
        if config.color is None:
            config.color = self.colors[len(self.model_configs) % len(self.colors)]
        
        config.linestyle = self.linestyles[len(self.model_configs) % len(self.linestyles)]
        
        self.model_configs.append(config)
    
    def run_comparison(self):
        """
        运行模型比较
        """
        print("\n=== 开始激光陀螺模型比较 ===")
        print(f"比较 {len(self.model_configs)} 个模型配置")
        
        # 生成旋转信号
        time = np.linspace(0, self.config.duration, int(self.config.duration * self.config.sample_rate))
        
        if self.config.rotation_profile == "sine":
            rotation = self.config.rotation_amplitude * np.sin(2 * np.pi * 1.0 * time)  # 1Hz正弦波
        elif self.config.rotation_profile == "step":
            rotation = np.zeros_like(time)
            rotation[time >= self.config.duration / 3] = self.config.rotation_amplitude
        elif self.config.rotation_profile == "ramp":
            rotation = self.config.rotation_amplitude * time / self.config.duration
        else:
            rotation = np.zeros_like(time)
        
        # 运行每个模型
        for i, model_config in enumerate(self.model_configs):
            print(f"\n运行模型 {i+1}/{len(self.model_configs)}: {model_config.name}")
            
            # 创建仿真参数
            sim_params = SimulationParameters(
                duration=self.config.duration,
                sample_rate=self.config.sample_rate,
                **model_config.parameters
            )
            
            # 创建仿真器
            simulator = LaserGyroSystemSimulator(sim_params)
            
            # 运行仿真
            results = simulator.simulate(rotation)
            
            # 保存结果
            self.results[model_config.name] = results
            
            # 计算性能指标
            self.metrics[model_config.name] = self._calculate_model_metrics(results, rotation)
        
        print("\n=== 模型比较完成 ===")
        
        # 保存结果
        if self.config.save_results:
            self.save_comparison_results()
        
        # 可视化比较结果
        if self.config.visualize:
            self.visualize_comparison()
        
        return self.results, self.metrics
    
    def _calculate_model_metrics(self, results: Dict, rotation: np.ndarray) -> Dict:
        """
        计算单个模型的性能指标
        results: 仿真结果
        rotation: 旋转信号
        returns: 性能指标字典
        """
        metrics = {}
        
        # 提取数据
        time = results.get('time', np.array([]))
        beat_freq = results.get('beat_frequency', np.array([]))
        
        # 计算标度因数
        if len(rotation) > 0 and len(beat_freq) > 0:
            coeffs = np.polyfit(rotation, beat_freq, 1)
            metrics['scale_factor'] = coeffs[0]
            metrics['bias'] = coeffs[1]
        
        # 计算噪声基底
        if len(beat_freq) > 0:
            metrics['noise_floor'] = np.std(beat_freq)
        
        # 计算动态范围
        if len(beat_freq) > 0:
            peak = np.max(np.abs(beat_freq))
            metrics['dynamic_range'] = 20 * np.log10(peak / metrics['noise_floor']) if metrics['noise_floor'] > 0 else 0
        
        # 计算线性度
        if len(rotation) > 0 and len(beat_freq) > 0:
            predicted = metrics['scale_factor'] * rotation + metrics['bias']
            residuals = beat_freq - predicted
            max_residual = np.max(np.abs(residuals))
            signal_range = np.max(beat_freq) - np.min(beat_freq)
            metrics['linearity'] = (max_residual / signal_range) * 100 if signal_range > 0 else 0
        
        return metrics
    
    def visualize_comparison(self):
        """
        可视化比较结果
        """
        # 创建多个子图
        plt.figure(figsize=(15, 12))
        
        # 1. 旋转信号和拍频信号比较
        plt.subplot(3, 2, 1)
        
        # 绘制旋转信号
        time = list(self.results.values())[0].get('time', np.array([]))
        rotation = self.config.rotation_amplitude * np.sin(2 * np.pi * 1.0 * time)  # 与run_comparison中的旋转信号保持一致
        plt.plot(time, rotation, 'k--', label='输入旋转', alpha=0.7)
        
        # 绘制每个模型的拍频信号
        for model_name, results in self.results.items():
            model_config = next(mc for mc in self.model_configs if mc.name == model_name)
            beat_freq = results.get('beat_frequency', np.array([]))
            plt.plot(time, beat_freq, color=model_config.color, linestyle=model_config.linestyle, label=model_name)
        
        plt.title('拍频信号比较')
        plt.xlabel('时间 (s)')
        plt.ylabel('频率 (Hz)')
        plt.grid(True, alpha=0.3)
        plt.legend()
        
        # 2. 累积相位比较
        plt.subplot(3, 2, 2)
        
        for model_name, results in self.results.items():
            model_config = next(mc for mc in self.model_configs if mc.name == model_name)
            accumulated_phase = results.get('accumulated_phase', np.array([]))
            plt.plot(time, accumulated_phase, color=model_config.color, linestyle=model_config.linestyle, label=model_name)
        
        plt.title('累积相位比较')
        plt.xlabel('时间 (s)')
        plt.ylabel('相位 (rad)')
        plt.grid(True, alpha=0.3)
        plt.legend()
        
        # 3. 旋转速率 vs 拍频信号散点图
        plt.subplot(3, 2, 3)
        
        for model_name, results in self.results.items():
            model_config = next(mc for mc in self.model_configs if mc.name == model_name)
            beat_freq = results.get('beat_frequency', np.array([]))
            plt.scatter(rotation, beat_freq, s=10, alpha=0.5, color=model_config.color, label=model_name)
        
        plt.title('旋转速率 vs 拍频信号')
        plt.xlabel('旋转速率 (rad/s)')
        plt.ylabel('拍频 (Hz)')
        plt.grid(True, alpha=0.3)
        plt.legend()
        
        # 4. 标度因数比较
        plt.subplot(3, 2, 4)
        
        model_names = list(self.metrics.keys())
        scale_factors = [m['scale_factor'] for m in self.metrics.values()]
        colors = [mc.color for mc in self.model_configs]
        
        plt.bar(range(len(scale_factors)), scale_factors, color=colors)
        plt.xticks(range(len(model_names)), model_names, rotation=45)
        plt.title('标度因数比较')
        plt.ylabel('标度因数 (Hz/(rad/s))')
        plt.grid(True, alpha=0.3)
        
        # 5. 噪声基底比较
        plt.subplot(3, 2, 5)
        
        noise_floors = [m['noise_floor'] for m in self.metrics.values()]
        
        plt.bar(range(len(noise_floors)), noise_floors, color=colors)
        plt.xticks(range(len(model_names)), model_names, rotation=45)
        plt.title('噪声基底比较')
        plt.ylabel('噪声基底 (Hz)')
        plt.grid(True, alpha=0.3)
        
        # 6. 线性度比较
        plt.subplot(3, 2, 6)
        
        linearities = [m['linearity'] for m in self.metrics.values()]
        
        plt.bar(range(len(linearities)), linearities, color=colors)
        plt.xticks(range(len(model_names)), model_names, rotation=45)
        plt.title('线性度比较')
        plt.ylabel('线性度误差 (%)')
        plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        # 保存图像
        image_path = os.path.join(self.config.output_dir, 'model_comparison.png')
        plt.savefig(image_path, dpi=300, bbox_inches='tight')
        print(f"比较结果图像已保存: {image_path}")
        
        plt.show()
    
    def save_comparison_results(self):
        """
        保存比较结果
        """
        # 保存性能指标
        metrics_path = os.path.join(self.config.output_dir, 'model_comparison_metrics.json')
        with open(metrics_path, 'w') as f:
            # 将numpy数组转换为列表
            def convert_numpy(obj):
                if isinstance(obj, np.ndarray):
                    return obj.tolist()
                elif isinstance(obj, dict):
                    return {k: convert_numpy(v) for k, v in obj.items()}
                else:
                    return obj
            
            json.dump(convert_numpy(self.metrics), f, indent=2)
        
        print(f"比较指标已保存: {metrics_path}")
        
        # 保存完整结果（可选，文件可能较大）
        full_results_path = os.path.join(self.config.output_dir, 'model_comparison_full_results.npz')
        np.savez(full_results_path, **self.results)
        print(f"完整比较结果已保存: {full_results_path}")
    
    def print_comparison_summary(self):
        """
        打印比较总结
        """
        print("\n=== 激光陀螺模型比较总结 ===")
        
        # 打印表头
        header = f"{'模型名称':<20}"
        for metric in self.config.compare_metrics:
            header += f"{'':<5}{metric:<15}"
        print(header)
        print("=" * (20 + 5 + 15 * len(self.config.compare_metrics)))
        
        # 打印每个模型的指标
        for model_name, metrics in self.metrics.items():
            line = f"{model_name:<20}"
            for metric in self.config.compare_metrics:
                if metric in metrics:
                    line += f"{'':<5}{metrics[metric]:<15.4f}"
                else:
                    line += f"{'':<5}{'N/A':<15}"
            print(line)
        
        print("=" * (20 + 5 + 15 * len(self.config.compare_metrics)))
        
        # 找出最佳模型
        print("\n=== 最佳模型分析 ===")
        
        for metric in self.config.compare_metrics:
            if metric == "scale_factor":
                # 标度因数通常希望接近理论值，这里简化为最大值
                best_model = max(self.metrics.items(), key=lambda x: x[1].get(metric, 0))
            elif metric == "bias" or metric == "noise_floor" or metric == "linearity":
                # 这些指标希望越小越好
                best_model = min(self.metrics.items(), key=lambda x: x[1].get(metric, float('inf')))
            elif metric == "dynamic_range":
                # 动态范围希望越大越好
                best_model = max(self.metrics.items(), key=lambda x: x[1].get(metric, 0))
            
            print(f"{metric:<15}: {best_model[0]} (值: {best_model[1].get(metric, 0):.4f})")


def main():
    """
    主函数
    """
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="激光陀螺模型比较工具")
    
    # 基本参数
    parser.add_argument('--duration', type=float, default=10.0, help="仿真时长 (s)")
    parser.add_argument('--sample-rate', type=float, default=100e3, help="采样率 (Hz)")
    parser.add_argument('--rotation-profile', type=str, default="sine", 
                        choices=["sine", "step", "ramp"], help="旋转剖面类型")
    parser.add_argument('--rotation-amplitude', type=float, default=5.0, help="旋转幅度 (rad/s)")
    
    # 输出参数
    parser.add_argument('--output-dir', type=str, default=None, help="输出目录")
    parser.add_argument('--no-visualize', action='store_true', help="不显示可视化结果")
    parser.add_argument('--no-save', action='store_true', help="不保存结果")
    
    args = parser.parse_args()
    
    # 创建比较器配置
    config = ComparatorConfig(
        duration=args.duration,
        sample_rate=args.sample_rate,
        rotation_profile=args.rotation_profile,
        rotation_amplitude=args.rotation_amplitude,
        output_dir=args.output_dir,
        visualize=not args.no_visualize,
        save_results=not args.no_save
    )
    
    # 创建模型比较器
    comparator = LaserGyroModelComparator(config)
    
    # 添加示例模型配置
    # 示例1: 不同精细度的比较
    comparator.add_model_config(ModelConfig(
        name="精细度=1000",
        parameters={"noise_enabled": True, "disturbances_enabled": True, "finesse": 1000}
    ))
    
    comparator.add_model_config(ModelConfig(
        name="精细度=2000",
        parameters={"noise_enabled": True, "disturbances_enabled": True, "finesse": 2000}
    ))
    
    comparator.add_model_config(ModelConfig(
        name="精细度=5000",
        parameters={"noise_enabled": True, "disturbances_enabled": True, "finesse": 5000}
    ))
    
    # 运行比较
    comparator.run_comparison()
    
    # 打印比较总结
    comparator.print_comparison_summary()
    
    print("\n🎉 模型比较工具运行完成！")


if __name__ == "__main__":
    main()
    
    print("\n使用示例:")
    print("   比较不同精细度的模型:")
    print("   python tools_model_comparator.py")
    print("   ")
    print("   自定义仿真时长:")
    print("   python tools_model_comparator.py --duration 5.0")
    print("   ")
    print("   不同旋转剖面:")
    print("   python tools_model_comparator.py --rotation-profile step")
    print("   ")
    print("   非可视化模式:")
    print("   python tools_model_comparator.py --no-visualize")
    print("   ")
    print("   不保存结果:")
    print("   python tools_model_comparator.py --no-save")
