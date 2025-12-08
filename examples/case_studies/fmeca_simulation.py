#!/usr/bin/env python3
# 添加项目根目录到Python路径
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../')))

# 导入激光陀螺仿真框架模块
import numpy as np
import matplotlib.pyplot as plt
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# 导入核心模块
from src.system_level.system_simulator import LaserGyroSystemSimulator, SimulationParameters
from src.system_level.sagnac import SagnacEffect, CavityParameters
from src.system_level.control_loops import FrequencyLockLoop, DitherControl, LoopParameters, ControlSystem
from src.system_level.error_budget import ErrorBudgetAnalyzer, ErrorSource
from src.circuit_level.transimpedance import TransimpedanceAmplifier, TransimpedanceAmpParameters, PhotodiodeModel
from src.circuit_level.opamp_models import OpAmpParameters, BehavioralOpAmp

@dataclass
class FMECAFault:
    """FMEA故障定义"""
    id: str
    name: str
    description: str
    fault_location: str
    fault_mode: str
    fault_cause: str
    fault_effect: str
    fault_behavior: str
    severity: str
    is_storage_failure: bool
    fault_params: Dict
    test_params: Dict

@dataclass
class SimulationResult:
    """仿真结果"""
    fault: FMECAFault
    normal_results: Dict
    fault_results: Dict
    comparison: Dict
    metrics: Dict

class FMECASimulator:
    """FMEA故障仿真器"""
    
    def __init__(self):
        self.faults = self._define_faults()
        self.results = []
    
    def _define_faults(self) -> Dict[str, FMECAFault]:
        """定义FMEA故障模式"""
        return {
            # 陀螺本体故障
            "optical_no_signal": FMECAFault(
                id="001",
                name="激光陀螺仪无光故障",
                description="由于各种原因导致激光陀螺无法产生光信号",
                fault_location="陀螺本体",
                fault_mode="无光故障",
                fault_cause="谐振腔漏气",
                fault_effect="陀螺仪光强会降低甚至无光，导致陀螺丧失功能",
                fault_behavior="陀螺仪光强降低或无信号",
                severity="II",
                is_storage_failure=True,
                fault_params={
                    "photodiode_responsivity": 0.05,  # 降低响应度到正常的10%
                    "photodiode_dark_current": 10e-9  # 增加暗电流
                },
                test_params={
                    "duration": 0.5,
                    "sample_rate": 1e5,
                    "rotation_profile": "step",
                    "rotation_amplitude": 1.0
                }
            ),
            "mirror_loss": FMECAFault(
                id="002",
                name="反射镜损耗增大",
                description="反射镜表面损伤导致反射率降低",
                fault_location="陀螺本体",
                fault_mode="光损耗增大",
                fault_cause="反射镜损耗增大",
                fault_effect="陀螺仪光强会降低，导致陀螺灵敏度下降",
                fault_behavior="陀螺仪光强降低",
                severity="II",
                is_storage_failure=True,
                fault_params={
                    "cavity_finesse": 100  # 降低精细度到正常的10%
                },
                test_params={
                    "duration": 0.5,
                    "sample_rate": 1e5,
                    "rotation_profile": "sine",
                    "rotation_amplitude": 0.5
                }
            ),
            "photo_diode_abnormal": FMECAFault(
                id="003",
                name="光电管异常",
                description="光电管性能下降或损坏",
                fault_location="陀螺本体",
                fault_mode="光电转换异常",
                fault_cause="光电管异常",
                fault_effect="陀螺仪光强信号异常，导致陀螺输出不稳定",
                fault_behavior="陀螺仪光强无信号或变化大",
                severity="I",
                is_storage_failure=True,
                fault_params={
                    "photodiode_responsivity": 0.25,
                    "photodiode_dark_current": 5e-9,
                    "photodiode_noise_level": 5e-3
                },
                test_params={
                    "duration": 0.5,
                    "sample_rate": 1e5,
                    "rotation_profile": "random",
                    "rotation_amplitude": 0.3
                }
            ),
            # 控制电路故障
            "freq_lock_failure": FMECAFault(
                id="004",
                name="稳频控制异常",
                description="频率锁定环无法正常工作",
                fault_location="控制电路",
                fault_mode="稳频控制故障",
                fault_cause="运放器件损伤",
                fault_effect="陀螺仪稳频电压及光强异常",
                fault_behavior="陀螺仪稳频电压及光强异常",
                severity="II",
                is_storage_failure=False,
                fault_params={
                    "freq_lock_bandwidth": 1.0,  # 降低带宽到正常的10%
                    "freq_lock_gain": 0.1  # 降低增益到正常的10%
                },
                test_params={
                    "duration": 0.5,
                    "sample_rate": 1e5,
                    "rotation_profile": "step",
                    "rotation_amplitude": 0.5
                }
            ),
            "dither_control_failure": FMECAFault(
                id="005",
                name="抖动控制异常",
                description="抖动控制电路无法正常工作",
                fault_location="控制电路",
                fault_mode="抖动控制故障",
                fault_cause="抖动控制异常",
                fault_effect="陀螺仪抖动信号异常，无法正常进行机抖反馈控制",
                fault_behavior="陀螺仪抖动信号异常",
                severity="III",
                is_storage_failure=False,
                fault_params={
                    "dither_amplitude": 0.01,  # 降低抖动幅度
                    "dither_freq": 50  # 降低抖动频率
                },
                test_params={
                    "duration": 0.5,
                    "sample_rate": 1e5,
                    "rotation_profile": "sine",
                    "rotation_amplitude": 0.2
                }
            ),
            "preamp_failure": FMECAFault(
                id="006",
                name="前放电路故障",
                description="前置放大器无法正常工作",
                fault_location="控制电路",
                fault_mode="前放电路故障",
                fault_cause="运放器件损伤",
                fault_effect="光强或信息信号无输出",
                fault_behavior="光强或信息信号无输出",
                severity="II",
                is_storage_failure=True,
                fault_params={
                    "opamp_gain": 0.1,  # 降低运放开环增益
                    "opamp_noise_level": 10e-6  # 增加运放噪声
                },
                test_params={
                    "duration": 0.5,
                    "sample_rate": 1e5,
                    "rotation_profile": "step",
                    "rotation_amplitude": 0.5
                }
            )
        }
    
    def _create_faulty_cavity(self, fault_params: Dict) -> SagnacEffect:
        """创建带有故障的谐振腔"""
        cavity_params = CavityParameters(
            length=0.15,
            perimeter=0.6,
            area=0.028,
            wavelength=632.8e-9,
            finesse=fault_params.get("cavity_finesse", 1000)
        )
        return SagnacEffect(cavity_params)
    
    def _create_faulty_photodiode(self, fault_params: Dict) -> PhotodiodeModel:
        """创建带有故障的光电二极管"""
        return PhotodiodeModel(
            responsivity=fault_params.get("photodiode_responsivity", 0.5),
            dark_current=fault_params.get("photodiode_dark_current", 1e-9),
            capacitance=10e-12,
            bandwidth=100e6
        )
    
    def _create_faulty_control_system(self, fault_params: Dict) -> ControlSystem:
        """创建带有故障的控制系统"""
        control_system = ControlSystem()
        
        # 频率锁定环
        freq_lock_params = LoopParameters(
            name="frequency_lock",
            type="frequency_lock",
            bandwidth=fault_params.get("freq_lock_bandwidth", 10),
            phase_margin=60,
            gain_margin=10,
            proportional_gain=1e6 * fault_params.get("freq_lock_gain", 1.0),
            integral_gain=1e3 * fault_params.get("freq_lock_gain", 1.0)
        )
        freq_lock = FrequencyLockLoop(freq_lock_params)
        control_system.add_loop("frequency_lock", freq_lock)
        
        # 抖动控制环
        dither_params = LoopParameters(
            name="dither_control",
            type="dither",
            bandwidth=100,
            phase_margin=45,
            gain_margin=12,
            proportional_gain=0.1,
            integral_gain=0.01
        )
        dither = DitherControl(dither_params, dither_freq=fault_params.get("dither_freq", 500))
        dither.dither_amplitude = fault_params.get("dither_amplitude", 0.1)
        control_system.add_loop("dither_control", dither)
        
        return control_system
    
    def simulate_normal_operation(self, test_params: Dict) -> Dict:
        """模拟正常操作"""
        print("正在模拟正常操作...")
        
        # 创建仿真参数
        sim_params = SimulationParameters(
            duration=test_params["duration"],
            sample_rate=test_params["sample_rate"],
            rotation_profile=test_params["rotation_profile"],
            rotation_amplitude=test_params["rotation_amplitude"]
        )
        
        # 创建系统仿真器
        simulator = LaserGyroSystemSimulator(sim_params)
        
        # 执行仿真
        results = simulator.simulate()
        
        # 计算性能指标
        metrics = simulator.calculate_performance_metrics()
        
        return {
            "simulation_results": results,
            "performance_metrics": metrics,
            "parameters": test_params
        }
    
    def simulate_fault_operation(self, fault: FMECAFault) -> Dict:
        """模拟故障操作"""
        print(f"正在模拟故障: {fault.name}...")
        
        # 创建仿真参数
        test_params = fault.test_params
        sim_params = SimulationParameters(
            duration=test_params["duration"],
            sample_rate=test_params["sample_rate"],
            rotation_profile=test_params["rotation_profile"],
            rotation_amplitude=test_params["rotation_amplitude"]
        )
        
        # 创建系统仿真器
        simulator = LaserGyroSystemSimulator(sim_params)
        
        # 注入故障
        fault_params = fault.fault_params
        
        # 注入谐振腔故障
        if "cavity_finesse" in fault_params:
            simulator.sagnac = self._create_faulty_cavity(fault_params)
        
        # 注入控制系统故障（频率锁定、抖动控制等）
        if any(key in fault_params for key in ["freq_lock_bandwidth", "freq_lock_gain", "dither_amplitude", "dither_freq"]):
            simulator.control_system = self._create_faulty_control_system(fault_params)
        
        # 注入光电二极管和放大器故障 - 通过修改误差源
        # 清空现有误差源
        simulator.error_budget.error_sources.clear()
        
        # 基础误差源
        error_sources = [
            ErrorSource("optical_imperfections", "optical", "gaussian", 0, 1e-6, "rad/s"),
            ErrorSource("detector_noise", "electronic", "gaussian", 0, 2e-6, "rad/s"),
            ErrorSource("amplifier_offset", "electronic", "gaussian", 0, 5e-7, "rad/s"),
            ErrorSource("thermal_drift", "thermal", "gaussian", 0, 3e-6, "rad/s"),
            ErrorSource("mechanical_vibration", "mechanical", "gaussian", 0, 1e-6, "rad/s")
        ]
        
        # 根据故障参数调整误差源
        if "photodiode_responsivity" in fault_params or "photodiode_dark_current" in fault_params or "photodiode_noise_level" in fault_params:
            # 光电二极管故障 - 增加检测噪声
            det_noise = 2e-6
            if "photodiode_noise_level" in fault_params:
                det_noise *= fault_params["photodiode_noise_level"]
            if "photodiode_responsivity" in fault_params:
                # 响应度降低会导致噪声增加
                det_noise *= 0.5 / fault_params["photodiode_responsivity"]
            error_sources[1] = ErrorSource("detector_noise", "electronic", "gaussian", 0, det_noise, "rad/s")
        
        if "opamp_gain" in fault_params or "opamp_noise_level" in fault_params:
            # 放大器故障 - 增加放大器噪声
            amp_noise = 5e-7
            if "opamp_noise_level" in fault_params:
                amp_noise *= fault_params["opamp_noise_level"] / 1e-9
            if "opamp_gain" in fault_params:
                # 增益降低会导致噪声增加
                amp_noise *= 0.1 / fault_params["opamp_gain"]
            error_sources[2] = ErrorSource("amplifier_offset", "electronic", "gaussian", 0, amp_noise, "rad/s")
        
        # 添加修改后的误差源
        for source in error_sources:
            simulator.error_budget.add_error_source(source)
        
        # 执行仿真
        results = simulator.simulate()
        
        # 计算性能指标
        metrics = simulator.calculate_performance_metrics()
        
        return {
            "simulation_results": results,
            "performance_metrics": metrics,
            "parameters": test_params,
            "fault": asdict(fault)
        }
    
    def run_simulation(self, fault_id: str) -> SimulationResult:
        """运行单个故障仿真"""
        # 查找匹配的故障
        fault = None
        for f in self.faults.values():
            if f.id == fault_id:
                fault = f
                break
        
        if fault is None:
            raise ValueError(f"未知故障ID: {fault_id}")
        
        # 模拟正常操作
        normal_results = self.simulate_normal_operation(fault.test_params)
        
        # 模拟故障操作
        fault_results = self.simulate_fault_operation(fault)
        
        # 比较结果
        comparison = self._compare_results(normal_results, fault_results)
        
        # 生成指标比较
        metrics = self._calculate_fault_metrics(normal_results, fault_results)
        
        result = SimulationResult(
            fault=fault,
            normal_results=normal_results,
            fault_results=fault_results,
            comparison=comparison,
            metrics=metrics
        )
        
        self.results.append(result)
        
        return result
    
    def _compare_results(self, normal: Dict, fault: Dict) -> Dict:
        """比较正常和故障结果"""
        normal_rot = normal["simulation_results"]["rotation_rate"]
        fault_rot = fault["simulation_results"]["rotation_rate"]
        
        normal_beat = normal["simulation_results"]["beat_frequency"]
        fault_beat = fault["simulation_results"]["beat_frequency"]
        
        normal_phase = normal["simulation_results"]["accumulated_phase"]
        fault_phase = fault["simulation_results"]["accumulated_phase"]
        
        return {
            "rotation_difference": np.max(np.abs(normal_rot - fault_rot)),
            "beat_frequency_difference": np.max(np.abs(normal_beat - fault_beat)),
            "phase_difference": np.max(np.abs(normal_phase - fault_phase)),
            "time_vector": normal["simulation_results"]["time"]
        }
    
    def _calculate_fault_metrics(self, normal: Dict, fault: Dict) -> Dict:
        """计算故障影响指标"""
        normal_metrics = normal["performance_metrics"]
        fault_metrics = fault["performance_metrics"]
        
        metrics = {}
        epsilon = 1e-12  # 用于处理接近零的值
        
        for key in normal_metrics:
            if key in fault_metrics:
                normal_val = normal_metrics[key]
                fault_val = fault_metrics[key]
                
                # 处理NaN值
                if np.isnan(normal_val) or np.isnan(fault_val):
                    metrics[f"{key}_degradation"] = 0.0  # 如果有NaN，退化设为0（无法计算）
                else:
                    # 处理接近零的值
                    if abs(normal_val) < epsilon:
                        # 如果正常值接近零，使用绝对差值作为退化指标
                        if abs(fault_val) < epsilon:
                            metrics[f"{key}_degradation"] = 0.0  # 两者都接近零，退化很小
                        else:
                            metrics[f"{key}_degradation"] = abs(fault_val)  # 使用绝对差值
                    else:
                        # 正常情况：相对退化
                        metrics[f"{key}_degradation"] = abs(fault_val - normal_val) / abs(normal_val)
                
                metrics[f"{key}_normal"] = normal_val
                metrics[f"{key}_fault"] = fault_val
        
        return metrics
    
    def visualize_results(self, result: SimulationResult, save_path: Optional[str] = None):
        """可视化仿真结果"""
        fault = result.fault
        normal_results = result.normal_results["simulation_results"]
        fault_results = result.fault_results["simulation_results"]
        comparison = result.comparison
        
        # 设置中文显示字体
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False
        
        time = normal_results["time"]
        normal_rot = normal_results["rotation_rate"]
        fault_rot = fault_results["rotation_rate"]
        normal_beat = normal_results["beat_frequency"]
        fault_beat = fault_results["beat_frequency"]
        normal_phase = normal_results["accumulated_phase"]
        fault_phase = fault_results["accumulated_phase"]
        
        plt.figure(figsize=(15, 12))
        
        # 1. 旋转速率比较
        plt.subplot(3, 2, 1)
        plt.plot(time, normal_rot, label="正常操作")
        plt.plot(time, fault_rot, label="故障操作")
        plt.xlabel("时间 (s)")
        plt.ylabel("旋转速率 (rad/s)")
        plt.title(f"旋转速率比较 - {fault.name}")
        plt.legend()
        plt.grid(True)
        
        # 2. 拍频比较
        plt.subplot(3, 2, 2)
        plt.plot(time[:1000], normal_beat[:1000], label="正常操作")
        plt.plot(time[:1000], fault_beat[:1000], label="故障操作")
        plt.xlabel("时间 (s)")
        plt.ylabel("拍频 (Hz)")
        plt.title(f"拍频信号比较 - {fault.name}")
        plt.legend()
        plt.grid(True)
        
        # 3. 累积相位比较
        plt.subplot(3, 2, 3)
        plt.plot(time, normal_phase, label="正常操作")
        plt.plot(time, fault_phase, label="故障操作")
        plt.xlabel("时间 (s)")
        plt.ylabel("累积相位 (rad)")
        plt.title(f"累积相位比较 - {fault.name}")
        plt.legend()
        plt.grid(True)
        
        # 4. 相位差
        plt.subplot(3, 2, 4)
        plt.plot(time, np.abs(normal_phase - fault_phase))
        plt.xlabel("时间 (s)")
        plt.ylabel("相位差 (rad)")
        plt.title(f"相位差 - {fault.name}")
        plt.grid(True)
        
        # 5. 性能指标退化
        plt.subplot(3, 2, 5)
        metrics = result.metrics
        degradation_metrics = {k: v for k, v in metrics.items() if "_degradation" in k}
        
        if degradation_metrics:
            names = [k.replace("_degradation", "") for k in degradation_metrics.keys()]
            values = list(degradation_metrics.values())
            
            plt.bar(names, values)
            plt.xlabel("性能指标")
            plt.ylabel("退化比例")
            plt.title(f"性能指标退化 - {fault.name}")
            plt.xticks(rotation=45)
            plt.grid(True, axis='y')
        
        # 6. 故障信息
        plt.subplot(3, 2, 6)
        plt.axis('off')
        fault_info = f"故障ID: {fault.id}\n"
        fault_info += f"故障名称: {fault.name}\n"
        fault_info += f"故障部位: {fault.fault_location}\n"
        fault_info += f"故障模式: {fault.fault_mode}\n"
        fault_info += f"故障原因: {fault.fault_cause}\n"
        fault_info += f"影响程度: {fault.severity}\n"
        fault_info += f"贮存失效: {'是' if fault.is_storage_failure else '否'}"
        
        # 使用支持中文的字体
        plt.text(0.1, 0.5, fault_info, fontsize=10, va='center', family='SimHei')
        
        plt.tight_layout()
        
        if save_path:
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            # 保存时禁用字体警告
            import warnings
            with warnings.catch_warnings():
                warnings.filterwarnings('ignore', category=UserWarning, message='Glyph .* missing from font')
                plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"结果已保存至: {save_path}")
        else:
            plt.show()
        
        plt.close()
    
    def generate_report(self, result: SimulationResult, save_path: Optional[str] = None) -> str:
        """生成故障仿真报告"""
        fault = result.fault
        metrics = result.metrics
        
        report = "="*80 + "\n"
        report += f"激光陀螺FMEA故障仿真报告\n"
        report += "="*80 + "\n\n"
        
        # 故障信息
        report += "1. 故障信息\n"
        report += "-"*40 + "\n"
        report += f"故障ID: {fault.id}\n"
        report += f"故障名称: {fault.name}\n"
        report += f"故障描述: {fault.description}\n"
        report += f"故障部位: {fault.fault_location}\n"
        report += f"故障模式: {fault.fault_mode}\n"
        report += f"故障原因: {fault.fault_cause}\n"
        report += f"故障影响: {fault.fault_effect}\n"
        report += f"故障表现: {fault.fault_behavior}\n"
        report += f"影响程度: {fault.severity}\n"
        report += f"贮存失效: {'是' if fault.is_storage_failure else '否'}\n\n"
        
        # 仿真参数
        report += "2. 仿真参数\n"
        report += "-"*40 + "\n"
        for key, value in fault.test_params.items():
            report += f"{key}: {value}\n"
        report += "\n"
        
        # 性能指标
        report += "3. 性能指标比较\n"
        report += "-"*40 + "\n"
        report += f"{'指标名称':<30} {'正常值':<15} {'故障值':<15} {'退化比例':<15}\n"
        report += "-"*75 + "\n"
        
        for key, value in metrics.items():
            if "_normal" in key:
                base_key = key.replace("_normal", "")
                if f"{base_key}_fault" in metrics and f"{base_key}_degradation" in metrics:
                    normal_val = metrics[f"{base_key}_normal"]
                    fault_val = metrics[f"{base_key}_fault"]
                    degradation = metrics[f"{base_key}_degradation"]
                    
                    report += f"{base_key:<30} {normal_val:<15.4e} {fault_val:<15.4e} {degradation:<15.4e}\n"
        report += "\n"
        
        # 故障影响分析
        report += "4. 故障影响分析\n"
        report += "-"*40 + "\n"
        
        # 分析性能退化情况
        max_degradation = 0
        worst_metric = ""
        for key, value in metrics.items():
            if "_degradation" in key:
                if value > max_degradation:
                    max_degradation = value
                    worst_metric = key.replace("_degradation", "")
        
        if worst_metric:
            report += f"- 最严重的性能退化: {worst_metric} ({max_degradation:.2%})\n"
        
        # 建议措施
        report += "\n5. 建议措施\n"
        report += "-"*40 + "\n"
        if fault.is_storage_failure:
            report += "- 加强贮存环境控制，防止故障发生\n"
        else:
            report += "- 加强在线监测，及时发现故障\n"
        
        report += "- 定期维护和校准，确保系统性能\n"
        report += "- 考虑冗余设计，提高系统可靠性\n"
        report += "- 优化故障检测算法，提高故障诊断准确性\n\n"
        
        report += "="*80 + "\n"
        report += "报告生成时间: " + str(np.datetime64('now')) + "\n"
        report += "="*80
        
        if save_path:
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            with open(save_path, 'w', encoding='utf-8') as f:
                f.write(report)
            print(f"报告已保存至: {save_path}")
        
        return report
    
    def run_all_simulations(self, save_dir: Optional[str] = None):
        """运行所有故障仿真"""
        for fault in self.faults.values():
            fault_id = fault.id
            print(f"\n=== 开始仿真故障: {fault.name} ({fault_id}) ===")
            result = self.run_simulation(fault_id)
            
            if save_dir:
                # 可视化结果
                viz_path = os.path.join(save_dir, f"{fault_id}_{fault.name.replace(' ', '_')}_results.png")
                self.visualize_results(result, viz_path)
                
                # 生成报告
                report_path = os.path.join(save_dir, f"{fault_id}_{fault.name.replace(' ', '_')}_report.txt")
                self.generate_report(result, report_path)
            else:
                self.visualize_results(result)
            
            print(f"=== 故障仿真完成: {fault.name} ({fault_id}) ===\n")

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='激光陀螺FMEA故障仿真')
    parser.add_argument('--fault-id', type=str, help='故障ID，如001, 002等')
    parser.add_argument('--all', action='store_true', help='运行所有故障仿真')
    parser.add_argument('--save-dir', type=str, default='results/fmeca', help='结果保存目录')
    
    args = parser.parse_args()
    
    # 创建FMEA仿真器
    fmeca_simulator = FMECASimulator()
    
    # 运行仿真
    if args.all:
        # 运行所有故障仿真
        fmeca_simulator.run_all_simulations(args.save_dir)
    elif args.fault_id:
        # 运行指定故障仿真
        result = fmeca_simulator.run_simulation(args.fault_id)
        
        if args.save_dir:
            # 可视化结果
            viz_path = os.path.join(args.save_dir, f"{args.fault_id}_results.png")
            fmeca_simulator.visualize_results(result, viz_path)
            
            # 生成报告
            report_path = os.path.join(args.save_dir, f"{args.fault_id}_report.txt")
            fmeca_simulator.generate_report(result, report_path)
        else:
            fmeca_simulator.visualize_results(result)
            print("\n" + fmeca_simulator.generate_report(result))
    else:
        # 显示帮助信息和故障列表
        print("可用的故障ID列表:")
        print("-" * 60)
        for fault_id, fault in fmeca_simulator.faults.items():
            print(f"{fault_id}: {fault.name} ({fault.fault_location})")
        print("-" * 60)
        print("使用 --fault-id 参数指定要仿真的故障ID")
        print("使用 --all 参数运行所有故障仿真")
        print("使用 --save-dir 参数指定结果保存目录")

if __name__ == "__main__":
    main()
