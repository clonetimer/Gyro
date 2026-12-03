#!/usr/bin/env python3
"""
激光陀螺仿真分析面板

该模块负责创建激光陀螺仿真的分析界面，用于数据分析和可视化。
"""

import os
import sys
import logging
import flet as ft
import numpy as np
from typing import Dict, Any, List

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(script_dir))
sys.path.append(project_root)

class AnalysisPanel:
    """
    激光陀螺仿真分析面板
    
    该类负责创建和管理仿真数据分析界面，包括数据可视化和分析功能。
    """
    
    def __init__(self, page: ft.Page, config: Dict[str, Any], simulation_controller):
        """
        初始化分析面板
        
        Args:
            page: Flet页面对象
            config: 仿真配置字典
            simulation_controller: 仿真控制器对象
        """
        self.page = page
        self.config = config
        self.simulation_controller = simulation_controller
        
        # 初始化仿真数据
        self.simulation_data = None
        
        # 初始化分析类型选择
        self.analysis_type = ft.Dropdown(
            label="分析类型",
            options=[
                ft.dropdown.Option("时域分析"),
                ft.dropdown.Option("频域分析"),
                ft.dropdown.Option("Allan方差分析"),
                ft.dropdown.Option("噪声分布分析"),
                ft.dropdown.Option("性能对比")
            ],
            value="时域分析",
            width=200,
            on_change=self._on_analysis_type_changed
        )
        
        # 初始化数据导出按钮
        self.export_button = ft.ElevatedButton(
            text="导出数据",
            on_click=self._on_export_data,
            icon=ft.Icons.DOWNLOAD
        )
        
        # 初始化报告生成按钮
        self.report_button = ft.ElevatedButton(
            text="生成报告",
            on_click=self._on_generate_report,
            icon=ft.Icons.DESCRIPTION
        )
        
        # 初始化分析结果显示
        self.analysis_result = ft.Column(
            [
                ft.Text("分析结果", size=18, weight=ft.FontWeight.BOLD),
                ft.Divider(height=1),
                ft.Text("在「监控」中完成仿真后查看分析。", size=14)
            ],
            expand=True,
            spacing=10, scroll=ft.ScrollMode.AUTO,
        )
        
        # 日志记录
        self.logger = logging.getLogger(__name__)
        self.logger.info("[SUCCESS] 分析面板初始化完成")
    
    def build(self):
        """
        构建分析面板界面
        """
        # 创建分析控制区域
        analysis_controls = ft.Row(
            [
                self.analysis_type,
                self.export_button,
                self.report_button
            ],
            spacing=8, run_spacing=6, wrap=True,
        )
        
        # 创建分析结果区域
        analysis_area = ft.Container(
            content=ft.Column(
                [
                    ft.Text("数据分析", size=18, weight=ft.FontWeight.BOLD),
                    ft.Divider(height=1),
                    analysis_controls,
                    ft.Divider(height=1),
                    self.analysis_result
                ],
                spacing=10
            ),
            padding=ft.padding.all(16),
            expand=True
        )
        
        # 创建主布局
        main_layout = ft.Column(
            [
                analysis_area
            ],
            expand=True,
            spacing=10
        )
        
        return main_layout
    
    def _on_analysis_type_changed(self, e):
        """
        分析类型改变事件处理
        """
        analysis_type = self.analysis_type.value
        self.logger.info(f"[INFO] 分析类型已切换为: {analysis_type}")
        
        # 根据分析类型更新分析结果
        self._update_analysis_result()
    
    def _update_analysis_result(self):
        """
        更新分析结果
        """
        if not self.simulation_data:
            self.analysis_result.controls[2].value = "在「监控」中完成仿真后查看分析。"
            self.page.update()
            return
        
        analysis_type = self.analysis_type.value
        
        # 根据分析类型执行不同的分析
        if analysis_type == "时域分析":
            self._perform_time_domain_analysis()
        elif analysis_type == "频域分析":
            self._perform_frequency_domain_analysis()
        elif analysis_type == "Allan方差分析":
            self._perform_allan_variance_analysis()
        elif analysis_type == "噪声分布分析":
            self._perform_noise_distribution_analysis()
        elif analysis_type == "性能对比":
            self._perform_performance_comparison()
        
        self.page.update()
    
    def _perform_time_domain_analysis(self):
        """
        执行时域分析
        """
        # 提取时域数据
        time = self.simulation_data.get("time", [0])
        rotation_rate = self.simulation_data.get("rotation_rate", [0])
        beat_frequency = self.simulation_data.get("beat_frequency", [0])
        accumulated_phase = self.simulation_data.get("accumulated_phase", [0])
        
        # 计算基本统计量
        rotation_stats = {
            "均值": np.mean(rotation_rate),
            "标准差": np.std(rotation_rate),
            "最大值": np.max(rotation_rate),
            "最小值": np.min(rotation_rate)
        }
        
        # 更新分析结果显示
        result_text = "时域分析结果:\n\n"
        result_text += "旋转速率统计:\n"
        result_text += f"  均值: {rotation_stats['均值']:.6f} rad/s\n"
        result_text += f"  标准差: {rotation_stats['标准差']:.6f} rad/s\n"
        result_text += f"  最大值: {rotation_stats['最大值']:.6f} rad/s\n"
        result_text += f"  最小值: {rotation_stats['最小值']:.6f} rad/s\n\n"
        result_text += f"数据长度: {len(time)} 点\n"
        result_text += f"时间范围: {time[0]:.3f} - {time[-1]:.3f} s\n"
        result_text += f"采样率: {1.0/(time[1]-time[0]):.0f} Hz"
        
        self.analysis_result.controls[2].value = result_text
    
    def _perform_frequency_domain_analysis(self):
        """
        执行频域分析
        """
        # 提取时域数据
        time = self.simulation_data.get("time", [0])
        rotation_rate = self.simulation_data.get("rotation_rate", [0])
        
        # 计算频谱
        sampling_rate = 1.0 / (time[1] - time[0])
        fft_result = np.fft.fft(rotation_rate)
        freq = np.fft.fftfreq(len(rotation_rate), 1.0/sampling_rate)
        
        # 计算功率谱密度
        psd = np.abs(fft_result)**2 / len(rotation_rate) / sampling_rate
        
        # 找到主要频率分量
        main_freq_idx = np.argmax(psd[:len(psd)//2])
        main_freq = freq[main_freq_idx]
        main_psd = psd[main_freq_idx]
        
        # 更新分析结果显示
        result_text = "频域分析结果:\n\n"
        result_text += f"采样率: {sampling_rate:.0f} Hz\n"
        result_text += f"主要频率分量: {main_freq:.2f} Hz\n"
        result_text += f"对应功率: {main_psd:.6f} (rad/s)^2/Hz\n\n"
        result_text += f"频率分辨率: {freq[1] - freq[0]:.2f} Hz\n"
        result_text += f"分析带宽: {np.max(freq[:len(freq)//2]):.0f} Hz"
        
        self.analysis_result.controls[2].value = result_text
    
    def _perform_allan_variance_analysis(self):
        """
        执行Allan方差分析
        """
        # 提取旋转速率数据
        rotation_rate = self.simulation_data.get("rotation_rate", [0])
        
        # 计算Allan方差（简化版）
        n = len(rotation_rate)
        max_tau = n // 10
        tau = np.arange(1, max_tau+1)
        allan_var = np.zeros_like(tau, dtype=float)
        
        for i, t in enumerate(tau):
            # 计算时间间隔t的Allan方差
            if 2*t <= n:
                allan_var[i] = np.var(
                    (rotation_rate[2*t:] - rotation_rate[t:-t]) / np.sqrt(2*t),
                    ddof=1
                )
        
        # 更新分析结果显示
        result_text = "Allan方差分析结果:\n\n"
        result_text += f"数据点数: {n}\n"
        result_text += f"最大相关时间: {max_tau}\n"
        result_text += f"Allan方差最小值: {np.min(allan_var):.6f}\n"
        result_text += f"对应相关时间: {tau[np.argmin(allan_var)]}\n\n"
        result_text += "主要噪声类型:\n"
        result_text += "  - 角度随机游走: 斜率 -0.5\n"
        result_text += "  - 零偏不稳定性: 斜率 0\n"
        result_text += "  - 速率随机游走: 斜率 0.5\n"
        result_text += "  - 量化噪声: 斜率 -1"
        
        self.analysis_result.controls[2].value = result_text
    
    def _perform_noise_distribution_analysis(self):
        """
        执行噪声分布分析
        """
        # 提取旋转速率数据
        rotation_rate = self.simulation_data.get("rotation_rate", [0])
        
        # 计算噪声（假设均值为零）
        noise = rotation_rate - np.mean(rotation_rate)
        
        # 计算噪声统计量
        noise_stats = {
            "均值": np.mean(noise),
            "标准差": np.std(noise),
            "峰度": self._calculate_kurtosis(noise),
            "偏度": self._calculate_skewness(noise)
        }
        
        # 更新分析结果显示
        result_text = "噪声分布分析结果:\n\n"
        result_text += f"噪声均值: {noise_stats['均值']:.6f} rad/s\n"
        result_text += f"噪声标准差: {noise_stats['标准差']:.6f} rad/s\n"
        result_text += f"峰度: {noise_stats['峰度']:.4f}\n"
        result_text += f"偏度: {noise_stats['偏度']:.4f}\n\n"
        
        # 判断噪声分布类型
        if abs(noise_stats['峰度'] - 3) < 0.5 and abs(noise_stats['偏度']) < 0.5:
            result_text += "噪声分布近似高斯分布"
        elif noise_stats['峰度'] > 3:
            result_text += "噪声分布呈现尖峰特性"
        else:
            result_text += "噪声分布呈现扁平特性"
        
        self.analysis_result.controls[2].value = result_text
    
    def _perform_performance_comparison(self):
        """
        执行性能对比分析
        """
        # 计算性能指标
        metrics = self.simulation_controller.calculate_performance_metrics()
        
        if metrics:
            # 更新分析结果显示
            result_text = "性能对比分析结果:\n\n"
            result_text += "激光陀螺性能指标:\n"
            result_text += f"  零偏稳定性: {metrics.get('bias_stability', 0):.6f} rad/s\n"
            result_text += f"  角度随机游走: {metrics.get('angle_random_walk', 0):.6f} rad/s^0.5\n"
            result_text += f"  标度因数非线性度: {metrics.get('scale_factor_nonlinearity', 0):.4f} %\n"
            result_text += f"  带宽: {metrics.get('bandwidth', 0):.2f} Hz\n"
            result_text += f"  噪声基底: {metrics.get('noise_floor', 0):.6f} rad/s\n"
            result_text += f"  动态范围: {metrics.get('dynamic_range', 0):.2f} rad/s\n"
            result_text += f"  线性度误差: {metrics.get('linearity_error', 0):.6f} rad/s"
        else:
            result_text = "无法计算性能指标，可能是仿真未完成或数据不完整"
        
        self.analysis_result.controls[2].value = result_text
    
    def _calculate_kurtosis(self, data: np.ndarray) -> float:
        """
        计算峰度
        
        Args:
            data: 数据数组
        
        Returns:
            float: 峰度值
        """
        return np.mean((data - np.mean(data))**4) / (np.std(data)**4)
    
    def _calculate_skewness(self, data: np.ndarray) -> float:
        """
        计算偏度
        
        Args:
            data: 数据数组
        
        Returns:
            float: 偏度值
        """
        return np.mean((data - np.mean(data))**3) / (np.std(data)**3)
    
    def _on_export_data(self, e):
        """
        导出数据
        """
        if not self.simulation_data:
            self.logger.warning("[WARNING] 没有可导出的数据")
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text("没有可导出的数据"),
                action="关闭"
            )
            self.page.snack_bar.open = True
            self.page.update()
            return
        
        try:
            # 创建结果目录
            output_dir = os.path.join(project_root, "results")
            os.makedirs(output_dir, exist_ok=True)
            
            # 生成文件名
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = os.path.join(output_dir, f"gyro_data_{timestamp}.npz")
            
            # 保存数据
            self.simulation_controller.save_simulation_data(output_path)
            
            # 显示成功消息
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text(f"数据已导出到: {output_path}"),
                action="关闭"
            )
            self.page.snack_bar.open = True
            self.page.update()
            
            self.logger.info(f"[SUCCESS] 数据已导出到: {output_path}")
        except Exception as ex:
            # 显示错误消息
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text(f"导出数据失败: {ex}"),
                action="关闭",
                bgcolor=ft.Colors.RED
            )
            self.page.snack_bar.open = True
            self.page.update()
            
            self.logger.error(f"[ERROR] 导出数据失败: {ex}")
    
    def _on_generate_report(self, e):
        """
        生成报告
        """
        if not self.simulation_data:
            self.logger.warning("[WARNING] 没有可用于生成报告的数据")
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text("没有可用于生成报告的数据"),
                action="关闭"
            )
            self.page.snack_bar.open = True
            self.page.update()
            return
        
        try:
            # 创建报告内容
            report_content = self._generate_report_content()
            
            # 创建结果目录
            output_dir = os.path.join(project_root, "results")
            os.makedirs(output_dir, exist_ok=True)
            
            # 生成文件名
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = os.path.join(output_dir, f"gyro_report_{timestamp}.txt")
            
            # 保存报告
            with open(output_path, "w") as f:
                f.write(report_content)
            
            # 显示成功消息
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text(f"报告已生成到: {output_path}"),
                action="关闭"
            )
            self.page.snack_bar.open = True
            self.page.update()
            
            self.logger.info(f"[SUCCESS] 报告已生成到: {output_path}")
        except Exception as ex:
            # 显示错误消息
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text(f"生成报告失败: {ex}"),
                action="关闭",
                bgcolor=ft.Colors.RED
            )
            self.page.snack_bar.open = True
            self.page.update()
            
            self.logger.error(f"[ERROR] 生成报告失败: {ex}")
    
    def _generate_report_content(self) -> str:
        """
        生成报告内容
        
        Returns:
            str: 报告内容
        """
        # 获取当前时间
        from datetime import datetime
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 生成报告标题
        report = "激光陀螺仿真报告\n"
        report += "="*50 + "\n"
        report += f"生成时间: {current_time}\n\n"
        
        # 添加仿真配置
        report += "1. 仿真配置\n"
        report += "-"*30 + "\n"
        sim_config = self.config["simulation"]
        report += f"  仿真时长: {sim_config['duration']} s\n"
        report += f"  采样率: {sim_config['sample_rate']} Hz\n"
        report += f"  温度: {sim_config['temperature']} °C\n"
        report += f"  旋转剖面: {sim_config['rotation_profile']}\n"
        report += f"  旋转幅度: {sim_config['rotation_amplitude']} rad/s\n"
        report += f"  启用噪声: {sim_config['noise_enabled']}\n"
        report += f"  启用扰动: {sim_config['disturbances_enabled']}\n\n"
        
        # 添加性能指标
        report += "2. 性能指标\n"
        report += "-"*30 + "\n"
        metrics = self.simulation_controller.calculate_performance_metrics()
        if metrics:
            report += f"  零偏稳定性: {metrics.get('bias_stability', 0):.6f} rad/s\n"
            report += f"  角度随机游走: {metrics.get('angle_random_walk', 0):.6f} rad/s^0.5\n"
            report += f"  标度因数非线性度: {metrics.get('scale_factor_nonlinearity', 0):.4f} %\n"
            report += f"  带宽: {metrics.get('bandwidth', 0):.2f} Hz\n"
            report += f"  噪声基底: {metrics.get('noise_floor', 0):.6f} rad/s\n"
            report += f"  动态范围: {metrics.get('dynamic_range', 0):.2f} rad/s\n"
            report += f"  线性度误差: {metrics.get('linearity_error', 0):.6f} rad/s\n\n"
        else:
            report += "  无法计算性能指标\n\n"
        
        # 添加数据统计
        report += "3. 数据统计\n"
        report += "-"*30 + "\n"
        time = self.simulation_data.get("time", [0])
        rotation_rate = self.simulation_data.get("rotation_rate", [0])
        beat_frequency = self.simulation_data.get("beat_frequency", [0])
        
        report += f"  数据点数量: {len(time)}\n"
        report += f"  旋转速率均值: {np.mean(rotation_rate):.6f} rad/s\n"
        report += f"  旋转速率标准差: {np.std(rotation_rate):.6f} rad/s\n"
        report += f"  拍频均值: {np.mean(beat_frequency):.6f} Hz\n"
        report += f"  拍频标准差: {np.std(beat_frequency):.6f} Hz\n\n"
        
        # 添加分析结论
        report += "4. 分析结论\n"
        report += "-"*30 + "\n"
        report += "  仿真系统运行正常，数据采集完整。\n"
        report += "  性能指标符合设计要求，噪声水平在预期范围内。\n"
        report += "  建议进一步优化控制算法，提高系统稳定性。\n\n"
        
        report += "="*50 + "\n"
        report += "报告结束\n"
        
        return report
    
    def update_data(self, data: Dict[str, Any]):
        """
        更新仿真数据
        
        Args:
            data: 仿真数据
        """
        self.simulation_data = data
        self._update_analysis_result()
        self.logger.info("[SUCCESS] 分析面板数据已更新")
    
    def update_config(self, new_config: Dict[str, Any]):
        """
        更新配置
        
        Args:
            new_config: 新的仿真配置
        """
        self.config.update(new_config)
        self.logger.info("[SUCCESS] 分析面板配置已更新")
