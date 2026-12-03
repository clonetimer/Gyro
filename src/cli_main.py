#!/usr/bin/env python3
"""陀螺仪仿真系统命令行交互界面

该模块实现了一个直观易用的命令行交互界面，用于陀螺仪仿真的配置、控制和管理。
支持通过菜单选择不同类型的陀螺对象，配置故障参数，设置仿真任务，控制仿真流程，
查看仿真日志，以及回放仿真数据。
"""

import sys
import os
from pathlib import Path
import time
import json
import threading
import argparse
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
import signal
import pickle
import csv

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# 导入必要的模块
from src.simulation.simulator import Simulator
import numpy as np

# 确保必要的目录存在
PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR = str(PROJECT_ROOT / "config")
RESULTS_DIR = str(PROJECT_ROOT / "results")
DEBUG_DIR = str(PROJECT_ROOT / "debug")

for directory in [CONFIG_DIR, RESULTS_DIR, DEBUG_DIR]:
    if not os.path.exists(directory):
        os.makedirs(directory)

# 日志级别
LOG_LEVELS = {
    "DEBUG": 0,
    "INFO": 1,
    "WARNING": 2,
    "ERROR": 3,
    "CRITICAL": 4
}

class Logger:
    """日志系统"""
    def __init__(self, log_file: str, log_level: str = "INFO"):
        self.log_file = log_file
        self.log_level = LOG_LEVELS.get(log_level.upper(), LOG_LEVELS["INFO"])
        
    def log(self, level: str, message: str):
        """记录日志"""
        level = level.upper()
        if LOG_LEVELS.get(level, 4) < self.log_level:
            return
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        log_entry = f"[{timestamp}] [{level}] {message}"
        
        # 打印到控制台
        print(log_entry)
        
        # 写入日志文件
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(log_entry + "\n")
    
    def debug(self, message: str):
        self.log("DEBUG", message)
    
    def info(self, message: str):
        self.log("INFO", message)
    
    def warning(self, message: str):
        self.log("WARNING", message)
    
    def error(self, message: str):
        self.log("ERROR", message)
    
    def critical(self, message: str):
        self.log("CRITICAL", message)

class GyroBase:
    """陀螺基类"""
    def __init__(self, name: str, gyro_type: str):
        self.name = name
        self.gyro_type = gyro_type
        self.faults = {}
        self.is_running = False
    
    def generate_data(self, time: float) -> float:
        """生成陀螺数据"""
        raise NotImplementedError("子类必须实现generate_data方法")
    
    def apply_faults(self, faults: Dict[str, float]):
        """应用故障"""
        self.faults = faults
    
    def reset(self):
        """重置陀螺状态"""
        self.faults = {}
        self.is_running = False

class FloatingGyro(GyroBase):
    """二浮陀螺"""
    def __init__(self, name: str = "二浮陀螺"):
        super().__init__(name, "二浮陀螺")
    
    def generate_data(self, time: float) -> float:
        """生成二浮陀螺数据"""
        import math
        # 基础信号
        base_signal = math.sin(time) + 0.1 * math.sin(10 * time)
        
        # 应用故障
        if "drift" in self.faults:
            base_signal += self.faults["drift"] * time
        if "bias" in self.faults:
            base_signal += self.faults["bias"]
        if "noise" in self.faults:
            base_signal += np.random.normal(0, self.faults["noise"])
        
        return base_signal

class FiberOpticGyro(GyroBase):
    """光纤陀螺"""
    def __init__(self, name: str = "光纤陀螺"):
        super().__init__(name, "光纤陀螺")
    
    def generate_data(self, time: float) -> float:
        """生成光纤陀螺数据"""
        import math
        # 基础信号
        base_signal = math.sin(2 * time) + 0.05 * math.sin(20 * time)
        
        # 应用故障
        if "drift" in self.faults:
            base_signal += self.faults["drift"] * time
        if "bias" in self.faults:
            base_signal += self.faults["bias"]
        if "noise" in self.faults:
            base_signal += np.random.normal(0, self.faults["noise"])
        
        return base_signal

class LaserGyro(GyroBase):
    """激光陀螺"""
    def __init__(self, name: str = "激光陀螺"):
        super().__init__(name, "激光陀螺")
    
    def generate_data(self, time: float) -> float:
        """生成激光陀螺数据"""
        import math
        # 基础信号
        base_signal = math.sin(3 * time) + 0.02 * math.sin(30 * time)
        
        # 应用故障
        if "drift" in self.faults:
            base_signal += self.faults["drift"] * time
        if "bias" in self.faults:
            base_signal += self.faults["bias"]
        if "noise" in self.faults:
            base_signal += np.random.normal(0, self.faults["noise"])
        
        return base_signal

class GyroFactory:
    """陀螺工厂类，用于创建不同类型的陀螺对象"""
    @staticmethod
    def create_gyro(gyro_type: str, name: str = None) -> GyroBase:
        """创建陀螺对象"""
        if gyro_type == "二浮陀螺":
            return FloatingGyro(name)
        elif gyro_type == "光纤陀螺":
            return FiberOpticGyro(name)
        elif gyro_type == "激光陀螺":
            return LaserGyro(name)
        else:
            raise ValueError(f"不支持的陀螺类型: {gyro_type}")

class SimulationManager:
    """仿真管理器，负责管理仿真流程"""
    def __init__(self, logger: Logger):
        self.logger = logger
        self.gyro = None
        self.config = {
            "sample_rate": 100,  # Hz
            "duration": 60,  # 秒
            "temperature": 25,  # °C
            "voltage": 5.0,  # V
            "initial_conditions": {}
        }
        self.is_running = False
        self.is_paused = False
        self.simulation_data = []
        self.start_time = None
        self.paused_time = None
        self.simulation_thread = None
        self.simulation_id = None
        
    def set_gyro(self, gyro: GyroBase):
        """设置陀螺对象"""
        self.gyro = gyro
        self.logger.info(f"已设置陀螺类型: {gyro.gyro_type}")
    
    def update_config(self, config: Dict[str, Any]):
        """更新仿真配置"""
        self.config.update(config)
        self.logger.info(f"已更新仿真配置: {config}")
    
    def start_simulation(self):
        """开始仿真"""
        if not self.gyro:
            self.logger.error("请先选择陀螺类型")
            return False
        
        if self.is_running:
            self.logger.warning("仿真已经在运行中")
            return False
        
        self.is_running = True
        self.is_paused = False
        self.simulation_data = []
        self.simulation_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.start_time = time.time()
        
        self.logger.info(f"开始仿真，仿真ID: {self.simulation_id}")
        self.logger.info(f"仿真配置: {self.config}")
        
        # 启动仿真线程
        self.simulation_thread = threading.Thread(target=self._simulation_loop)
        self.simulation_thread.daemon = True
        self.simulation_thread.start()
        
        return True
    
    def pause_simulation(self):
        """暂停仿真"""
        if not self.is_running:
            self.logger.warning("仿真未在运行中")
            return False
        
        self.is_paused = not self.is_paused
        if self.is_paused:
            self.paused_time = time.time()
            self.logger.info("仿真已暂停")
        else:
            # 调整开始时间，补偿暂停时间
            if self.paused_time:
                pause_duration = time.time() - self.paused_time
                self.start_time += pause_duration
                self.paused_time = None
            self.logger.info("仿真已继续")
        
        return True
    
    def abort_simulation(self):
        """中止仿真"""
        if not self.is_running:
            self.logger.warning("仿真未在运行中")
            return False
        
        self.is_running = False
        self.is_paused = False
        
        if self.simulation_thread:
            self.simulation_thread.join(timeout=1.0)
        
        self.logger.info("仿真已中止")
        self._save_simulation_data()
        
        return True
    
    def _simulation_loop(self):
        """仿真循环"""
        sample_rate = self.config["sample_rate"]
        sample_interval = 1.0 / sample_rate
        duration = self.config["duration"]
        
        while self.is_running:
            if not self.is_paused:
                current_time = time.time() - self.start_time
                
                if current_time >= duration:
                    break
                
                # 生成陀螺数据
                gyro_output = self.gyro.generate_data(current_time)
                
                # 保存数据
                self.simulation_data.append({
                    "time": current_time,
                    "output": gyro_output,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
                })
                
                # 每1秒打印一次状态
                if len(self.simulation_data) % sample_rate == 0:
                    self.logger.info(f"仿真进度: {current_time:.1f}/{duration:.1f}秒, 当前输出: {gyro_output:.4f}")
            
            time.sleep(sample_interval)
        
        # 仿真结束
        self.is_running = False
        self.logger.info("仿真已完成")
        self._save_simulation_data()
    
    def _save_simulation_data(self):
        """保存仿真数据"""
        if not self.simulation_data:
            return
        
        # 保存为JSON格式
        json_file = os.path.join(RESULTS_DIR, f"simulation_{self.simulation_id}.json")
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump({
                "simulation_id": self.simulation_id,
                "gyro_type": self.gyro.gyro_type,
                "config": self.config,
                "faults": self.gyro.faults,
                "data": self.simulation_data
            }, f, ensure_ascii=False, indent=2)
        
        # 保存为CSV格式
        csv_file = os.path.join(RESULTS_DIR, f"simulation_{self.simulation_id}.csv")
        with open(csv_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["time", "output", "timestamp"])
            writer.writeheader()
            for row in self.simulation_data:
                writer.writerow(row)
        
        self.logger.info(f"仿真数据已保存: {json_file} 和 {csv_file}")
    
    def load_simulation_data(self, file_path: str) -> Dict[str, Any]:
        """加载仿真数据"""
        if not os.path.exists(file_path):
            self.logger.error(f"文件不存在: {file_path}")
            return None
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            self.logger.info(f"已加载仿真数据: {file_path}")
            return data
        except Exception as e:
            self.logger.error(f"加载仿真数据失败: {e}")
            return None
    
    def replay_simulation(self, data: Dict[str, Any], speed: float = 1.0):
        """回放仿真数据"""
        if not data or "data" not in data:
            self.logger.error("无效的仿真数据")
            return False
        
        self.logger.info(f"开始回放仿真数据，共 {len(data['data'])} 个数据点")
        
        for i, entry in enumerate(data["data"]):
            # 打印回放信息
            self.logger.info(f"回放 [{i+1}/{len(data['data'])}]: 时间={entry['time']:.3f}秒, 输出={entry['output']:.4f}")
            
            # 控制回放速度
            time.sleep(1.0 / self.config["sample_rate"] / speed)
        
        self.logger.info("回放完成")
        return True

class GyroSimulationCLI:
    """陀螺仪仿真系统命令行界面"""
    def __init__(self):
        # 创建日志文件
        log_file = os.path.join(RESULTS_DIR, f"simulation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
        self.logger = Logger(log_file)
        self.simulation_manager = SimulationManager(self.logger)
        self.gyro_types = ["二浮陀螺", "光纤陀螺", "激光陀螺"]
        self.current_gyro = None
        
        # 注册信号处理函数
        signal.signal(signal.SIGINT, self._handle_signal)
    
    def _handle_signal(self, signum, frame):
        """处理信号，优雅退出"""
        self.logger.info("收到退出信号，正在清理资源...")
        if self.simulation_manager.is_running:
            self.simulation_manager.abort_simulation()
        sys.exit(0)
    
    def run(self):
        """运行命令行界面"""
        self.logger.info("欢迎使用陀螺仪仿真系统")
        
        while True:
            self._show_main_menu()
            choice = self._get_input("请选择操作: ")
            
            if choice == "1":
                self._select_gyro()
            elif choice == "2":
                self._configure_faults()
            elif choice == "3":
                self._configure_simulation()
            elif choice == "4":
                self._control_simulation()
            elif choice == "5":
                self._view_logs()
            elif choice == "6":
                self._replay_simulation()
            elif choice == "7":
                self._save_config()
            elif choice == "8":
                self._load_config()
            elif choice == "9":
                self.logger.info("退出系统")
                break
            else:
                self.logger.warning("无效的选择，请重新输入")
    
    def _show_main_menu(self):
        """显示主菜单"""
        print("\n" + "="*50)
        print("陀螺仪仿真系统 - 主菜单")
        print("="*50)
        print("1. 选择陀螺类型")
        print("2. 配置故障参数")
        print("3. 配置仿真任务")
        print("4. 控制仿真流程")
        print("5. 查看仿真日志")
        print("6. 回放仿真数据")
        print("7. 保存当前配置")
        print("8. 加载配置文件")
        print("9. 退出系统")
        print("="*50)
    
    def _select_gyro(self):
        """选择陀螺类型"""
        print("\n" + "-"*30)
        print("选择陀螺类型")
        print("-"*30)
        
        for i, gyro_type in enumerate(self.gyro_types, 1):
            print(f"{i}. {gyro_type}")
        
        choice = self._get_input("请选择陀螺类型: ")
        
        try:
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(self.gyro_types):
                gyro_type = self.gyro_types[choice_idx]
                name = self._get_input(f"请输入陀螺名称 (默认: {gyro_type}): ") or gyro_type
                self.current_gyro = GyroFactory.create_gyro(gyro_type, name)
                self.simulation_manager.set_gyro(self.current_gyro)
                self.logger.info(f"已选择 {gyro_type}，名称: {name}")
            else:
                self.logger.warning("无效的选择，请重新输入")
        except ValueError:
            self.logger.warning("无效的输入，请输入数字")
    
    def _configure_faults(self):
        """配置故障参数"""
        if not self.current_gyro:
            self.logger.error("请先选择陀螺类型")
            return
        
        print("\n" + "-"*30)
        print("配置故障参数")
        print("-"*30)
        print("1. 漂移故障")
        print("2. 偏置故障")
        print("3. 噪声故障")
        print("4. 刻度因子误差")
        print("5. 应用故障配置")
        print("6. 返回主菜单")
        
        faults = {}
        
        while True:
            choice = self._get_input("请选择故障类型: ")
            
            if choice == "1":
                drift = self._get_float_input("请输入漂移值 (默认: 0.0): ", default=0.0)
                faults["drift"] = drift
            elif choice == "2":
                bias = self._get_float_input("请输入偏置值 (默认: 0.0): ", default=0.0)
                faults["bias"] = bias
            elif choice == "3":
                noise = self._get_float_input("请输入噪声强度 (默认: 0.0): ", default=0.0)
                faults["noise"] = noise
            elif choice == "4":
                scale_factor = self._get_float_input("请输入刻度因子误差 (默认: 1.0): ", default=1.0)
                faults["scale_factor"] = scale_factor
            elif choice == "5":
                self.current_gyro.apply_faults(faults)
                self.logger.info(f"已应用故障配置: {faults}")
                break
            elif choice == "6":
                break
            else:
                self.logger.warning("无效的选择，请重新输入")
    
    def _configure_simulation(self):
        """配置仿真任务"""
        print("\n" + "-"*30)
        print("配置仿真任务")
        print("-"*30)
        
        sample_rate = self._get_float_input("请输入采样频率 (Hz, 默认: 100): ", default=100.0)
        duration = self._get_float_input("请输入仿真时长 (秒, 默认: 60): ", default=60.0)
        temperature = self._get_float_input("请输入温度 (°C, 默认: 25): ", default=25.0)
        voltage = self._get_float_input("请输入电压 (V, 默认: 5.0): ", default=5.0)
        
        config = {
            "sample_rate": sample_rate,
            "duration": duration,
            "temperature": temperature,
            "voltage": voltage
        }
        
        self.simulation_manager.update_config(config)
    
    def _control_simulation(self):
        """控制仿真流程"""
        print("\n" + "-"*30)
        print("控制仿真流程")
        print("-"*30)
        print("1. 开始仿真")
        print("2. 暂停/继续仿真")
        print("3. 中止仿真")
        print("4. 返回主菜单")
        
        while True:
            choice = self._get_input("请选择操作: ")
            
            if choice == "1":
                self.simulation_manager.start_simulation()
            elif choice == "2":
                self.simulation_manager.pause_simulation()
            elif choice == "3":
                self.simulation_manager.abort_simulation()
            elif choice == "4":
                break
            else:
                self.logger.warning("无效的选择，请重新输入")
    
    def _view_logs(self):
        """查看仿真日志"""
        print("\n" + "-"*30)
        print("查看仿真日志")
        print("-"*30)
        
        # 列出所有日志文件
        log_files = [f for f in os.listdir(RESULTS_DIR) if f.startswith("simulation_") and f.endswith(".log")]
        log_files.sort(reverse=True)  # 按时间倒序排列
        
        if not log_files:
            self.logger.info("没有找到日志文件")
            return
        
        print("日志文件列表:")
        for i, log_file in enumerate(log_files[:10], 1):  # 只显示最近10个日志文件
            print(f"{i}. {log_file}")
        
        choice = self._get_input("请选择日志文件 (输入q返回): ")
        
        if choice.lower() == "q":
            return
        
        try:
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(log_files):
                log_file = os.path.join(RESULTS_DIR, log_files[choice_idx])
                self.logger.info(f"显示日志文件: {log_files[choice_idx]}")
                
                # 显示日志文件内容
                with open(log_file, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                
                # 分页显示
                page_size = 20
                for i in range(0, len(lines), page_size):
                    for line in lines[i:i+page_size]:
                        print(line.rstrip())
                    
                    if i + page_size < len(lines):
                        cont = self._get_input("按Enter键继续查看，输入q返回: ")
                        if cont.lower() == "q":
                            break
            else:
                self.logger.warning("无效的选择，请重新输入")
        except ValueError:
            self.logger.warning("无效的输入，请输入数字")
    
    def _replay_simulation(self):
        """回放仿真数据"""
        print("\n" + "-"*30)
        print("回放仿真数据")
        print("-"*30)
        
        # 列出所有仿真数据文件
        data_files = [f for f in os.listdir(RESULTS_DIR) if f.startswith("simulation_") and f.endswith(".json")]
        data_files.sort(reverse=True)  # 按时间倒序排列
        
        if not data_files:
            self.logger.info("没有找到仿真数据文件")
            return
        
        print("仿真数据文件列表:")
        for i, data_file in enumerate(data_files[:10], 1):  # 只显示最近10个数据文件
            print(f"{i}. {data_file}")
        
        choice = self._get_input("请选择仿真数据文件 (输入q返回): ")
        
        if choice.lower() == "q":
            return
        
        try:
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(data_files):
                data_file = os.path.join(RESULTS_DIR, data_files[choice_idx])
                data = self.simulation_manager.load_simulation_data(data_file)
                
                if data:
                    speed = self._get_float_input("请输入回放速度 (默认: 1.0): ", default=1.0)
                    self.simulation_manager.replay_simulation(data, speed)
            else:
                self.logger.warning("无效的选择，请重新输入")
        except ValueError:
            self.logger.warning("无效的输入，请输入数字")
    
    def _save_config(self):
        """保存当前配置"""
        if not self.current_gyro:
            self.logger.error("请先选择陀螺类型")
            return
        
        config_name = self._get_input("请输入配置名称 (默认: gyro_config.json): ") or "gyro_config.json"
        config_file = os.path.join(CONFIG_DIR, config_name)
        
        config = {
            "gyro_type": self.current_gyro.gyro_type,
            "gyro_name": self.current_gyro.name,
            "faults": self.current_gyro.faults,
            "simulation_config": self.simulation_manager.config
        }
        
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"配置已保存到: {config_file}")
    
    def _load_config(self):
        """加载配置文件"""
        print("\n" + "-"*30)
        print("加载配置文件")
        print("-"*30)
        
        # 列出所有配置文件
        config_files = [f for f in os.listdir(CONFIG_DIR) if f.endswith(".json")]
        
        if not config_files:
            self.logger.info("没有找到配置文件")
            return
        
        print("配置文件列表:")
        for i, config_file in enumerate(config_files, 1):
            print(f"{i}. {config_file}")
        
        choice = self._get_input("请选择配置文件 (输入q返回): ")
        
        if choice.lower() == "q":
            return
        
        try:
            choice_idx = int(choice) - 1
            if 0 <= choice_idx < len(config_files):
                config_file = os.path.join(CONFIG_DIR, config_files[choice_idx])
                
                with open(config_file, "r", encoding="utf-8") as f:
                    config = json.load(f)
                
                # 创建陀螺对象
                self.current_gyro = GyroFactory.create_gyro(config["gyro_type"], config["gyro_name"])
                self.current_gyro.apply_faults(config["faults"])
                self.simulation_manager.set_gyro(self.current_gyro)
                self.simulation_manager.update_config(config["simulation_config"])
                
                self.logger.info(f"已加载配置文件: {config_files[choice_idx]}")
                self.logger.info(f"陀螺类型: {config['gyro_type']}, 名称: {config['gyro_name']}")
                self.logger.info(f"故障配置: {config['faults']}")
                self.logger.info(f"仿真配置: {config['simulation_config']}")
            else:
                self.logger.warning("无效的选择，请重新输入")
        except ValueError:
            self.logger.warning("无效的输入，请输入数字")
        except Exception as e:
            self.logger.error(f"加载配置文件失败: {e}")
    
    def _get_input(self, prompt: str) -> str:
        """获取用户输入"""
        return input(prompt).strip()
    
    def _get_float_input(self, prompt: str, default: float = None) -> float:
        """获取浮点数输入"""
        while True:
            input_str = self._get_input(prompt)
            if not input_str:
                if default is not None:
                    return default
                else:
                    self.logger.warning("请输入一个数字")
                    continue
            
            try:
                return float(input_str)
            except ValueError:
                self.logger.warning("无效的输入，请输入一个数字")

if __name__ == "__main__":
    # 创建并运行命令行界面
    cli = GyroSimulationCLI()
    cli.run()
