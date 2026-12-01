#!/usr/bin/env python3
"""
激光陀螺仿真控制器

该模块负责管理激光陀螺仿真过程，包括初始化、控制和监控仿真运行。
"""

import os
import sys
import time
import threading
import logging
import copy
from typing import Dict, Any, Optional, Callable
import numpy as np

# 添加项目根目录到Python路径
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(script_dir))
sys.path.append(project_root)

# 导入系统级仿真器
try:
    from src.system_level.system_simulator import (
        LaserGyroSystemSimulator, SimulationParameters
    )
    logging.info("[SUCCESS] 成功导入系统级仿真器")
except ImportError as e:
    logging.error(f"[ERROR] 导入系统级仿真器失败: {e}")
    sys.exit(1)

class SimulationController:
    """
    激光陀螺仿真控制器
    
    该类负责管理仿真过程，包括初始化、控制和监控仿真运行。
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化仿真控制器
        
        Args:
            config: 仿真配置字典
        """
        self.config = config
        self.simulator = None
        self.simulation_thread = None
        self.is_running = False
        self.is_paused = False
        self.simulation_data = None
        self.simulation_results = None
        self.progress_callback = None
        self.status_callback = None
        self.data_callback = None
        self.simulation_start_time = None
        self.simulation_duration = 0.0
        
        # 初始化仿真参数
        self.sim_params = self._create_simulation_parameters()
        
        logging.info("[SUCCESS] 仿真控制器初始化完成")
    
    def _create_simulation_parameters(self) -> SimulationParameters:
        """
        创建仿真参数对象
        
        Returns:
            SimulationParameters: 仿真参数对象
        """
        sim_config = self.config.get("simulation", {})
        
        return SimulationParameters(
            duration=sim_config.get("duration", 1.0),
            sample_rate=sim_config.get("sample_rate", 1e6),
            temperature=sim_config.get("temperature", 25.0),
            rotation_profile=sim_config.get("rotation_profile", "sine"),
            rotation_amplitude=sim_config.get("rotation_amplitude", 5.0),
            noise_enabled=sim_config.get("noise_enabled", True),
            disturbances_enabled=sim_config.get("disturbances_enabled", True),
            noise_level=sim_config.get("noise_level", 0.5)
        )
    
    def set_progress_callback(self, callback: Callable[[float], None]):
        """
        设置进度回调函数
        
        Args:
            callback: 进度回调函数，接收进度值（0-100）
        """
        self.progress_callback = callback
    
    def set_status_callback(self, callback: Callable[[str], None]):
        """
        设置状态回调函数
        
        Args:
            callback: 状态回调函数，接收状态字符串
        """
        self.status_callback = callback
    
    def set_data_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """
        设置数据回调函数
        
        Args:
            callback: 数据回调函数，接收仿真数据
        """
        self.data_callback = callback
    
    @staticmethod
    def _deep_merge(target: Dict[str, Any], incoming: Dict[str, Any]) -> None:
        """Merge nested configuration groups without discarding sibling values."""
        for key, value in incoming.items():
            if isinstance(value, dict) and isinstance(target.get(key), dict):
                SimulationController._deep_merge(target[key], value)
            else:
                target[key] = copy.deepcopy(value)

    def update_config(self, config: Dict[str, Any]):
        """
        更新仿真配置
        
        Args:
            config: 新的仿真配置
        """
        if self.is_running:
            raise RuntimeError("仿真运行期间不能修改配置")
        merged = copy.deepcopy(self.config)
        self._deep_merge(merged, config)
        self.config.clear()
        self.config.update(merged)
        self.sim_params = self._create_simulation_parameters()
        logging.info("[SUCCESS] 仿真配置已更新")
    
    def init_simulation(self):
        """
        初始化仿真
        """
        if self.is_running:
            logging.warning("[WARNING] 仿真已经在运行中，无法初始化")
            return False
        
        try:
            # 创建仿真器实例
            self.simulator = LaserGyroSystemSimulator(self.sim_params)
            
            # 传递故障配置给仿真器
            sim_config = self.config.get("simulation", {})
            fault_config = {
                "fault_type": sim_config.get("fault_type", "none"),
                "fault_severity": sim_config.get("fault_severity", 0.5),
                "fault_injection_time": sim_config.get("fault_injection_time", 0.0)
            }
            self.simulator.fault_config = fault_config
            
            self.simulation_data = []
            self.simulation_results = None
            
            # 更新状态
            if self.status_callback:
                self.status_callback("初始化完成")
            
            logging.info("[SUCCESS] 仿真器初始化完成")
            return True
        except Exception as e:
            logging.error(f"[ERROR] 仿真器初始化失败: {e}")
            if self.status_callback:
                self.status_callback(f"初始化失败: {e}")
            return False
    
    def _simulation_thread_func(self):
        """
        仿真线程函数
        """
        try:
            # 初始化仿真，此时is_running应该为False
            if not self.init_simulation():
                logging.error("[ERROR] 仿真初始化失败")
                if self.status_callback:
                    self.status_callback("仿真初始化失败")
                return
            
            # 初始化成功后，设置is_running为True
            self.is_running = True
            
            # 更新状态
            if self.status_callback:
                self.status_callback("仿真开始")
            
            # 记录开始时间
            self.simulation_start_time = time.time()
            
            # 执行仿真
            self.simulation_results = self.simulator.simulate()
            
            # 更新状态
            if self.status_callback:
                self.status_callback("仿真完成")
            
            # 调用数据回调
            if self.data_callback and self.simulation_results:
                self.data_callback(self.simulation_results)
            
            # 更新进度
            if self.progress_callback:
                self.progress_callback(100.0)
            
            logging.info("[SUCCESS] 仿真执行完成")
        except Exception as e:
            logging.error(f"[ERROR] 仿真执行失败: {e}")
            if self.status_callback:
                self.status_callback(f"仿真失败: {e}")
        finally:
            self.is_running = False
            self.is_paused = False
    
    def start_simulation(self):
        """
        开始仿真
        
        Returns:
            bool: 仿真是否成功启动
        """
        if self.is_running:
            logging.warning("[WARNING] 仿真已经在运行中")
            return False
        
        if self.is_paused:
            # 恢复仿真
            self.is_paused = False
            if self.status_callback:
                self.status_callback("仿真恢复")
            logging.info("[SUCCESS] 仿真已恢复")
            return True
        
        # 启动新的仿真线程
        self.is_paused = False
        self.simulation_thread = threading.Thread(target=self._simulation_thread_func)
        self.simulation_thread.daemon = True
        self.simulation_thread.start()
        
        logging.info("[SUCCESS] 仿真已启动")
        return True
    
    def pause_simulation(self):
        """
        暂停仿真
        
        Returns:
            bool: 仿真是否成功暂停
        """
        if not self.is_running:
            logging.warning("[WARNING] 仿真未在运行中")
            return False
        
        self.is_paused = True
        if self.status_callback:
            self.status_callback("仿真暂停")
        
        logging.info("[SUCCESS] 仿真已暂停")
        return True
    
    def stop_simulation(self):
        """
        停止仿真
        
        Returns:
            bool: 仿真是否成功停止
        """
        if not self.is_running:
            logging.warning("[WARNING] 仿真未在运行中")
            return False
        
        self.is_running = False
        self.is_paused = False
        
        # 等待线程结束
        if self.simulation_thread and self.simulation_thread.is_alive():
            self.simulation_thread.join(timeout=2.0)
        
        if self.status_callback:
            self.status_callback("仿真停止")
        
        logging.info("[SUCCESS] 仿真已停止")
        return True
    
    def get_simulation_status(self) -> Dict[str, Any]:
        """
        获取仿真状态
        
        Returns:
            Dict[str, Any]: 仿真状态信息
        """
        status = {
            "is_running": self.is_running,
            "is_paused": self.is_paused,
            "simulator_ready": self.simulator is not None,
            "progress": 0.0
        }
        
        # 计算仿真进度
        if self.is_running and not self.is_paused and self.simulation_start_time:
            elapsed = time.time() - self.simulation_start_time
            progress = min((elapsed / self.sim_params.duration) * 100, 100)
            status["progress"] = progress
        
        return status
    
    def get_simulation_results(self) -> Optional[Dict[str, Any]]:
        """
        获取仿真结果
        
        Returns:
            Optional[Dict[str, Any]]: 仿真结果，如果仿真未完成则返回None
        """
        return self.simulation_results
    
    def calculate_performance_metrics(self) -> Optional[Dict[str, Any]]:
        """
        计算性能指标
        
        Returns:
            Optional[Dict[str, Any]]: 性能指标，如果仿真未完成则返回None
        """
        if not self.simulation_results:
            logging.warning("[WARNING] 仿真未完成，无法计算性能指标")
            return None
        
        try:
            # 使用系统仿真器的性能指标计算功能
            if hasattr(self.simulator, "calculate_performance_metrics"):
                metrics = self.simulator.calculate_performance_metrics()
                return metrics
            else:
                logging.warning("⚠️  系统仿真器不支持性能指标计算")
                return None
        except Exception as e:
            logging.error(f"[ERROR] 计算性能指标失败: {e}")
            return None
    
    def save_simulation_data(self, output_path: str):
        """
        保存仿真数据
        
        Args:
            output_path: 输出文件路径
        
        Returns:
            bool: 是否保存成功
        """
        if not self.simulation_results:
            logging.warning("[WARNING] 仿真未完成，无法保存数据")
            return False
        
        try:
            # 根据文件扩展名选择保存格式
            if output_path.endswith(".npz"):
                # 保存为NumPy压缩文件
                np.savez(output_path, **self.simulation_results)
            elif output_path.endswith(".json"):
                # 保存为JSON文件
                import json
                # 将NumPy数组转换为列表
                results_to_save = {}
                for key, value in self.simulation_results.items():
                    if isinstance(value, np.ndarray):
                        results_to_save[key] = value.tolist()
                    else:
                        results_to_save[key] = value
                
                with open(output_path, "w") as f:
                    json.dump(results_to_save, f, indent=2)
            elif output_path.endswith(".csv"):
                # 保存为CSV文件（仅支持一维数据）
                import csv
                
                # 找到时间向量
                time_key = "time" if "time" in self.simulation_results else next(
                    (key for key in self.simulation_results if "time" in key.lower()), None
                )
                
                if time_key:
                    time_data = self.simulation_results[time_key]
                    with open(output_path, "w", newline="") as f:
                        writer = csv.writer(f)
                        
                        # 写入表头
                        headers = [time_key] + [key for key in self.simulation_results if key != time_key]
                        writer.writerow(headers)
                        
                        # 写入数据
                        for i in range(len(time_data)):
                            row = [self.simulation_results[key][i] if isinstance(self.simulation_results[key], np.ndarray) else self.simulation_results[key]
                                  for key in headers]
                            writer.writerow(row)
                else:
                    logging.warning("[WARNING] 无法找到时间向量，无法保存为CSV文件")
                    return False
            else:
                logging.error(f"[ERROR] 不支持的文件格式: {output_path}")
                return False
            
            logging.info(f"[SUCCESS] 仿真数据已保存到: {output_path}")
            return True
        except Exception as e:
            logging.error(f"[ERROR] 保存仿真数据失败: {e}")
            return False
