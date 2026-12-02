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
from pathlib import Path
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
    from .experiment_history import (
        ChunkedResultWriter, ExperimentHistoryStore,
        save_result_artifact, summarize_result,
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
        self.stream_callback = None
        self.execution_mode = "fast"
        self.realtime_speed = 1.0
        self.playback_progress = None
        self.is_streaming = False
        self.streaming_runner = None
        self._stream_pause_event = threading.Event()
        self._stream_pause_event.set()
        self._stream_cancel_requested = False
        self._stream_total_samples = 0
        self._launching = False
        self._start_lock = threading.Lock()
        self.simulation_start_time = None
        self.simulation_duration = 0.0
        self._history_run_id = None
        self._incremental_artifact_path = None
        self._incremental_writer = None
        self._run_seed = self.config.get("simulation", {}).get("seed")
        output_config = self.config.get("output", {})
        history_dir = output_config.get("output_dir", "results")
        history_path = Path(history_dir) / "gyro_experiments.sqlite3"
        self.history_store = ExperimentHistoryStore(history_path)
        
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
            noise_level=sim_config.get("noise_level", 0.5),
            laser_wavelength=self.config.get("laser_gyro", {}).get("laser_wavelength", 632.8e-9),
            cavity_length=self.config.get("laser_gyro", {}).get("cavity_length", 0.15),
            cavity_area=self.config.get("laser_gyro", {}).get("cavity_area", 0.028),
            cavity_perimeter=self.config.get("laser_gyro", {}).get("cavity_perimeter", 0.6),
            cavity_finesse=self.config.get("laser_gyro", {}).get("cavity_finesse", 1000.0)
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

    def set_stream_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """Set callback for time-synchronized slices of completed model output."""
        self.stream_callback = callback

    def set_execution_mode(self, mode: str, speed: float = 1.0):
        """Select fast batch mode or real-time playback of actual computed samples."""
        if self.is_running:
            raise RuntimeError("仿真运行期间不能切换执行模式")
        if mode not in {"fast", "realtime", "incremental"}:
            raise ValueError("执行模式必须为 fast、realtime 或 incremental")
        if speed not in {0.5, 1.0, 2.0, 5.0}:
            raise ValueError("实时展示速度仅支持 0.5x、1x、2x、5x")
        self.execution_mode = mode
        self.realtime_speed = float(speed)

    def _stream_completed_results(self, results: Dict[str, Any]) -> None:
        """Play back actual computed arrays along their simulation-time axis.

        This is real-time result playback, not an online/closed-loop solver.
        The full vectorized solve has completed before this method is entered.
        """
        time_axis = np.asarray(results.get("time", []))
        if time_axis.size < 2 or self.stream_callback is None:
            return
        sample_rate = float(self.sim_params.sample_rate)
        chunk_size = max(1, int(sample_rate * 0.05))
        sim_start = float(time_axis[0])
        wall_start = time.monotonic()
        self.is_streaming = True
        self.playback_progress = 0.0
        try:
            for start in range(0, len(time_axis), chunk_size):
                end = min(start + chunk_size, len(time_axis))
                chunk = {}
                for key, value in results.items():
                    if isinstance(value, np.ndarray) and value.ndim > 0 and len(value) == len(time_axis):
                        chunk[key] = value[start:end]
                if not chunk:
                    continue
                self.stream_callback(chunk)
                sim_elapsed = float(time_axis[end - 1] - sim_start)
                target_wall_elapsed = sim_elapsed / self.realtime_speed
                remaining = target_wall_elapsed - (time.monotonic() - wall_start)
                if remaining > 0:
                    time.sleep(remaining)
                self.playback_progress = min(100.0, sim_elapsed / max(float(time_axis[-1] - sim_start), 1e-12) * 100.0)
                if self.progress_callback:
                    self.progress_callback(self.playback_progress)
        finally:
            self.is_streaming = False
            self.playback_progress = 100.0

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
    
    def _run_incremental_session(self) -> bool:
        """Run the experimental chunk session through its lifecycle runner."""
        from src.system_level.streaming_session import StreamingGyroSession

        # Deterministic profiles are generated by the simulator per chunk;
        # avoid allocating a full-record rotation array in the workbench path.
        self._stream_total_samples = int(
            self.sim_params.duration * self.sim_params.sample_rate
        )
        session = StreamingGyroSession(
            simulator=self.simulator,
            rotation_profile=None,
            sample_count=self._stream_total_samples,
            seed=self._run_seed,
            chunk_size=max(1, int(self.sim_params.sample_rate * 0.05)),
            fault_config=self.simulator.fault_config,
            adjusted_rss_error=float(self.simulator.error_budget.rss_error()),
        )
        output_dir = self.config.get("output", {}).get("output_dir", "results")
        self._incremental_writer = ChunkedResultWriter(
            Path(output_dir) / "experiments", self._history_run_id
        )
        self._incremental_artifact_path = None
        self.streaming_runner = session.create_runner()
        self._stream_pause_event.set()
        if self.status_callback:
            self.status_callback("分步仿真开始")

        while self.streaming_runner.state.value in {"ready", "running", "paused"}:
            if self._stream_cancel_requested:
                self.streaming_runner.cancel()
                if self.status_callback:
                    self.status_callback("分步仿真已取消")
                return False

            self._stream_pause_event.wait()
            if self._stream_cancel_requested:
                self.streaming_runner.cancel()
                if self.status_callback:
                    self.status_callback("分步仿真已取消")
                return False

            chunk = self.streaming_runner.step()
            if chunk is None:
                continue
            if self._incremental_writer is not None:
                self._incremental_writer.append(chunk)
            if self.stream_callback:
                self.stream_callback(chunk)
            progress = (
                self.streaming_runner.session.processed_samples
                / max(self._stream_total_samples, 1) * 100.0
            )
            if self.progress_callback:
                self.progress_callback(min(progress, 100.0))

        if self.streaming_runner.state.value == "completed":
            self.simulation_results = self.streaming_runner.result
            if self._incremental_writer is not None:
                self._incremental_artifact_path = self._incremental_writer.finalize()
                self._incremental_writer = None
            if self.status_callback:
                self.status_callback("分步仿真完成")
            return True
        if self.streaming_runner.state.value == "failed":
            raise RuntimeError(self.streaming_runner.error or "分步仿真失败")
        return False

    def _finish_history(self, status: str, error: Optional[str] = None) -> None:
        if not self._history_run_id:
            return
        run_id = self._history_run_id
        try:
            summary = summarize_result(self.simulation_results)
            artifact_path = self._incremental_artifact_path
            artifact_error = None
            if status == "completed" and self.execution_mode in {"fast", "realtime"}:
                output_dir = self.config.get("output", {}).get("output_dir", "results")
                try:
                    artifact_path = save_result_artifact(
                        self.simulation_results,
                        Path(output_dir) / "experiments",
                        run_id,
                    )
                except Exception as exc:
                    artifact_error = f"结果文件保存失败: {type(exc).__name__}: {exc}"
                    logging.exception("[ERROR] 保存实验 NPZ 失败")
            if self._incremental_writer is not None:
                self._incremental_writer.abort()
                self._incremental_writer = None
            persisted_error = error or artifact_error
            self.history_store.finish_run(
                run_id, status=status, summary=summary,
                error=persisted_error, artifact_path=artifact_path,
            )
        except Exception:
            logging.exception("[ERROR] 保存实验历史记录失败")
        finally:
            self._history_run_id = None
            self._incremental_artifact_path = None

    def _simulation_thread_func(self):
        """Execute one run and persist its lifecycle metadata."""
        terminal_status = "failed"
        error_message = None
        try:
            self.simulation_results = None
            simulation_config = copy.deepcopy(self.config)
            self._run_seed = simulation_config.get("simulation", {}).get("seed")
            self._history_run_id = self.history_store.create_run(
                mode=self.execution_mode,
                seed=self._run_seed,
                config=simulation_config,
            )
            if not self.init_simulation():
                error_message = "仿真初始化失败"
                logging.error("[ERROR] %s", error_message)
                if self.status_callback:
                    self.status_callback(error_message)
                return

            self.is_running = True
            if self.status_callback:
                self.status_callback("仿真开始")
            self.simulation_start_time = time.time()

            if self.execution_mode == "incremental":
                completed = self._run_incremental_session()
                if not completed:
                    terminal_status = "cancelled"
                    return
            else:
                self.simulation_results = self.simulator.simulate(seed=self._run_seed)

            if self.execution_mode == "realtime":
                if self.status_callback:
                    self.status_callback("模型计算完成，开始实时结果展示")
                self._stream_completed_results(self.simulation_results)

            if (
                self.data_callback
                and self.simulation_results
                and self.execution_mode != "incremental"
            ):
                self.data_callback(self.simulation_results)
            if self.progress_callback:
                self.progress_callback(100.0)
            terminal_status = "completed"
            logging.info("[SUCCESS] 仿真执行完成")
        except Exception as exc:
            error_message = f"{type(exc).__name__}: {exc}"
            logging.exception("[ERROR] 仿真执行失败")
        finally:
            self._finish_history(terminal_status, error_message)
            self.is_running = False
            self.is_paused = False
            with self._start_lock:
                self._launching = False
            # Publish the terminal state only after lifecycle flags and history
            # have been finalized. Otherwise browser clients receive a final
            # "completed" event that still says is_running=True and leave the
            # run controls disabled indefinitely.
            if self.status_callback:
                if terminal_status == "completed":
                    terminal_message = "仿真完成"
                elif terminal_status == "cancelled":
                    terminal_message = "仿真已取消"
                else:
                    terminal_message = f"仿真失败: {error_message or '未知错误'}"
                self.status_callback(terminal_message)

    def start_simulation(self):
        """Start one simulation worker; reject duplicate launch races."""
        with self._start_lock:
            if self.is_running or self._launching:
                logging.warning("[WARNING] 仿真已经在启动或运行中")
                return False
            self._launching = True
            self._stream_cancel_requested = False
            self._stream_pause_event.set()
            self.is_paused = False
            self.simulation_thread = threading.Thread(
                target=self._simulation_thread_func,
                name="GyroSimulationWorker",
                daemon=True,
            )
            self.simulation_thread.start()
        logging.info("[SUCCESS] 仿真已启动")
        return True

    def pause_simulation(self):
        if self.execution_mode == "incremental" and self.streaming_runner is not None:
            paused = self.streaming_runner.pause()
            if paused:
                self._stream_pause_event.clear()
                if self.status_callback:
                    self.status_callback("分步仿真已暂停（当前数据块已完成）")
            return paused
        if self.status_callback:
            self.status_callback("当前模式不支持暂停")
        return False

    def resume_simulation(self):
        if self.execution_mode == "incremental" and self.streaming_runner is not None:
            resumed = self.streaming_runner.resume()
            if resumed:
                self._stream_pause_event.set()
                if self.status_callback:
                    self.status_callback("分步仿真已恢复")
            return resumed
        return False

    def stop_simulation(self):
        if self.execution_mode == "incremental":
            # Never close a running Python generator from the UI thread.
            # The worker observes this request at the next chunk boundary.
            self._stream_cancel_requested = True
            self._stream_pause_event.set()
            return True
        if self.status_callback:
            self.status_callback("当前模式不支持中途停止")
        return False

    def get_simulation_status(self) -> Dict[str, Any]:
        """Return controller and incremental-runner lifecycle truthfully."""
        runner_state = (
            self.streaming_runner.state.value if self.streaming_runner else None
        )
        is_paused = runner_state == "paused"
        is_running = bool(self.is_running and runner_state not in {"completed", "cancelled", "failed"})
        processed = (
            int(self.streaming_runner.session.processed_samples)
            if self.streaming_runner else 0
        )
        progress = (
            min(100.0, processed / max(self._stream_total_samples, 1) * 100.0)
            if self.streaming_runner else None
        )
        return {
            "is_running": is_running,
            "is_paused": is_paused,
            "is_cancel_requested": bool(self._stream_cancel_requested),
            "simulator_ready": self.simulator is not None,
            "processed_samples": processed,
            "total_samples": self._stream_total_samples,
            "progress": progress,
            "progress_mode": runner_state or ("indeterminate" if self.is_running else "idle"),
            "progress_source": "streaming_session_runner" if self.streaming_runner else "kernel_completion_callback_only",
        }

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
