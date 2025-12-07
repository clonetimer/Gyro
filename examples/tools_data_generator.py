#!/usr/bin/env python3
"""
激光陀螺数据生成工具
用于生成激光陀螺仿真数据，支持多种旋转剖面类型和输出格式。
"""

import numpy as np
import matplotlib.pyplot as plt
import argparse
import os
import json
from dataclasses import dataclass
from typing import Dict, Optional, List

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
class DataGeneratorConfig:
    """
    数据生成配置
    """
    duration: float = 10.0  # 仿真时长, s
    sample_rate: float = 100e3  # 采样率, Hz
    rotation_profile: str = "sine"  # 旋转剖面类型
    rotation_amplitude: float = 5.0  # 旋转幅度, rad/s
    noise_enabled: bool = True  # 是否添加噪声
    disturbances_enabled: bool = True  # 是否添加扰动
    output_format: str = "npz"  # 输出格式 (npz, csv, json)
    visualize: bool = True  # 是否可视化结果
    save_path: Optional[str] = None  # 保存路径


class LaserGyroDataGenerator:
    """
    激光陀螺数据生成器
    """
    
    def __init__(self, config: DataGeneratorConfig = None):
        """
        初始化数据生成器
        config: 数据生成配置
        """
        self.config = config or DataGeneratorConfig()
        self.simulator = None
        
    def create_simulator(self):
        """
        创建激光陀螺仿真器
        """
        # 创建仿真参数
        sim_params = SimulationParameters(
            duration=self.config.duration,
            sample_rate=self.config.sample_rate,
            rotation_profile=self.config.rotation_profile,
            rotation_amplitude=self.config.rotation_amplitude,
            noise_enabled=self.config.noise_enabled,
            disturbances_enabled=self.config.disturbances_enabled
        )
        
        # 创建仿真器
        self.simulator = LaserGyroSystemSimulator(sim_params)
        
        return self.simulator
    
    def generate_data(self, custom_rotation: Optional[np.ndarray] = None) -> Dict:
        """
        生成激光陀螺数据
        custom_rotation: 自定义旋转信号，None表示使用内置旋转剖面
        returns: 仿真结果字典
        """
        if self.simulator is None:
            self.create_simulator()
        
        # 生成数据
        results = self.simulator.simulate(custom_rotation)
        
        return results
    
    def save_data(self, data: Dict, save_path: Optional[str] = None):
        """
        保存数据到文件
        data: 仿真结果字典
        save_path: 保存路径，None表示使用配置中的路径
        """
        # 使用配置中的保存路径，如果没有则使用默认路径
        if save_path is None:
            save_path = self.config.save_path
        
        if save_path is None:
            # 默认保存路径
            output_dir = os.path.join(project_root, 'results')
            os.makedirs(output_dir, exist_ok=True)
            save_path = os.path.join(output_dir, 'gyro_data')
        
        # 根据输出格式保存
        if self.config.output_format == "npz":
            # 保存为numpy文件
            np.savez(save_path, **data)
            print(f"数据已保存为npz文件: {save_path}.npz")
        
        elif self.config.output_format == "csv":
            # 保存为CSV文件
            # 只保存主要数据
            import pandas as pd
            
            # 提取主要数据
            main_data = {
                'time': data['time'],
                'rotation_rate': data['rotation_rate'],
                'beat_frequency': data['beat_frequency'],
                'integrated_phase': data['accumulated_phase']
            }
            
            # 创建DataFrame
            df = pd.DataFrame(main_data)
            
            # 保存到CSV
            df.to_csv(f"{save_path}.csv", index=False)
            print(f"数据已保存为CSV文件: {save_path}.csv")
        
        elif self.config.output_format == "json":
            # 保存为JSON文件
            # 需要将numpy数组转换为列表
            json_data = {}
            for key, value in data.items():
                if isinstance(value, np.ndarray):
                    # 只保存前1000个点，避免文件过大
                    json_data[key] = value[:1000].tolist()
                elif isinstance(value, dict):
                    # 递归处理字典
                    json_data[key] = {}
                    for sub_key, sub_value in value.items():
                        if isinstance(sub_value, np.ndarray):
                            json_data[key][sub_key] = sub_value[:1000].tolist()
                        else:
                            json_data[key][sub_key] = sub_value
                else:
                    json_data[key] = value
            
            # 保存到JSON
            with open(f"{save_path}.json", 'w') as f:
                json.dump(json_data, f, indent=2)
            print(f"数据已保存为JSON文件: {save_path}.json")
        
        else:
            print(f"不支持的输出格式: {self.config.output_format}")
    
    def visualize_data(self, data: Dict):
        """
        可视化仿真结果
        data: 仿真结果字典
        """
        if not self.config.visualize:
            return
        
        plt.figure(figsize=(15, 10))
        
        # 旋转速率
        plt.subplot(3, 2, 1)
        plt.plot(data['time'], data['rotation_rate'])
        plt.title('旋转速率')
        plt.xlabel('时间 (s)')
        plt.ylabel('旋转速率 (rad/s)')
        plt.grid(True, alpha=0.3)
        
        # 萨格纳克频移
        plt.subplot(3, 2, 2)
        plt.plot(data['time'], data['freq_shift'])
        plt.title('萨格纳克频移')
        plt.xlabel('时间 (s)')
        plt.ylabel('频移 (Hz)')
        plt.grid(True, alpha=0.3)
        
        # 拍频信号
        plt.subplot(3, 2, 3)
        plt.plot(data['time'], data['beat_frequency'])
        plt.title('拍频信号')
        plt.xlabel('时间 (s)')
        plt.ylabel('拍频 (Hz)')
        plt.grid(True, alpha=0.3)
        
        # 累积相位
        plt.subplot(3, 2, 4)
        plt.plot(data['time'], data['accumulated_phase'])
        plt.title('累积相位')
        plt.xlabel('时间 (s)')
        plt.ylabel('累积相位 (rad)')
        plt.grid(True, alpha=0.3)
        
        # 光功率
        if 'optical_power' in data:
            plt.subplot(3, 2, 5)
            plt.plot(data['time'], data['optical_power'])
            plt.title('光功率')
            plt.xlabel('时间 (s)')
            plt.ylabel('光功率 (W)')
            plt.grid(True, alpha=0.3)
        
        # 光电流
        if 'photocurrent' in data:
            plt.subplot(3, 2, 6)
            plt.plot(data['time'], data['photocurrent'])
            plt.title('光电流')
            plt.xlabel('时间 (s)')
            plt.ylabel('光电流 (A)')
            plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        # 保存图像
        output_dir = os.path.join(project_root, 'results')
        os.makedirs(output_dir, exist_ok=True)
        image_path = os.path.join(output_dir, 'gyro_data_visualization.png')
        plt.savefig(image_path, dpi=300, bbox_inches='tight')
        print(f"可视化图像已保存: {image_path}")
        
        plt.show()
    
    def generate_custom_rotation(self, profile_type: str, duration: float, sample_rate: float, 
                               amplitude: float, **kwargs) -> np.ndarray:
        """
        生成自定义旋转信号
        profile_type: 旋转剖面类型
        duration: 时长, s
        sample_rate: 采样率, Hz
        amplitude: 幅度, rad/s
        kwargs: 其他参数
        returns: 旋转信号数组
        """
        n_samples = int(duration * sample_rate)
        time = np.linspace(0, duration, n_samples)
        
        if profile_type == "step":
            # 阶跃响应
            step_time = duration / 3
            rotation = np.zeros_like(time)
            rotation[time >= step_time] = amplitude
        
        elif profile_type == "sine":
            # 正弦旋转
            frequency = kwargs.get("frequency", 1.0)  # Hz
            rotation = amplitude * np.sin(2 * np.pi * frequency * time)
        
        elif profile_type == "ramp":
            # 斜坡
            rotation = amplitude * time / duration
        
        elif profile_type == "random":
            # 随机旋转（带限）
            from scipy import signal
            rotation = np.random.randn(len(time)) * amplitude
            b, a = signal.butter(4, 0.1, 'low')
            rotation = signal.filtfilt(b, a, rotation)
        
        elif profile_type == "square":
            # 方波
            frequency = kwargs.get("frequency", 1.0)  # Hz
            rotation = amplitude * np.sign(np.sin(2 * np.pi * frequency * time))
        
        elif profile_type == "triangle":
            # 三角波
            frequency = kwargs.get("frequency", 1.0)  # Hz
            rotation = amplitude * (2 * np.abs(2 * (time * frequency - np.floor(time * frequency + 0.5))) - 1)
        
        else:
            raise ValueError(f"未知的旋转剖面类型: {profile_type}")
        
        return rotation


def main():
    """
    主函数
    """
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="激光陀螺数据生成工具")
    
    # 基本参数
    parser.add_argument('--duration', type=float, default=10.0, help="仿真时长 (s)")
    parser.add_argument('--sample-rate', type=float, default=100e3, help="采样率 (Hz)")
    parser.add_argument('--rotation-profile', type=str, default="sine", 
                        choices=["step", "sine", "ramp", "random", "square", "triangle"],
                        help="旋转剖面类型")
    parser.add_argument('--rotation-amplitude', type=float, default=5.0, help="旋转幅度 (rad/s)")
    
    # 输出参数
    parser.add_argument('--output-format', type=str, default="npz", 
                        choices=["npz", "csv", "json"], help="输出格式")
    parser.add_argument('--save-path', type=str, default=None, help="保存路径")
    parser.add_argument('--no-visualize', action='store_true', help="不显示可视化结果")
    
    # 仿真参数
    parser.add_argument('--no-noise', action='store_true', help="不添加噪声")
    parser.add_argument('--no-disturbances', action='store_true', help="不添加扰动")
    
    args = parser.parse_args()
    
    # 创建配置
    config = DataGeneratorConfig(
        duration=args.duration,
        sample_rate=args.sample_rate,
        rotation_profile=args.rotation_profile,
        rotation_amplitude=args.rotation_amplitude,
        noise_enabled=not args.no_noise,
        disturbances_enabled=not args.no_disturbances,
        output_format=args.output_format,
        visualize=not args.no_visualize,
        save_path=args.save_path
    )
    
    # 创建数据生成器
    generator = LaserGyroDataGenerator(config)
    
    # 生成数据
    print("开始生成激光陀螺数据...")
    results = generator.generate_data()
    print("数据生成完成！")
    
    # 可视化结果
    generator.visualize_data(results)
    
    # 保存数据
    generator.save_data(results)
    
    print("\n🎉 数据生成工具运行完成！")
    print(f"\n生成的数据包含以下字段:")
    for key in results.keys():
        print(f"   - {key}")


if __name__ == "__main__":
    main()
    
    print("\n使用示例:")
    print("   生成正弦旋转数据:")
    print("   python tools_data_generator.py --rotation-profile sine --rotation-amplitude 5.0")
    print("   ")
    print("   生成阶跃响应数据:")
    print("   python tools_data_generator.py --rotation-profile step --duration 5.0")
    print("   ")
    print("   生成随机旋转数据:")
    print("   python tools_data_generator.py --rotation-profile random --sample-rate 50000")
    print("   ")
    print("   保存为CSV格式:")
    print("   python tools_data_generator.py --output-format csv --save-path gyro_data_test")
    print("   ")
    print("   不显示可视化结果:")
    print("   python tools_data_generator.py --no-visualize")
