#!/usr/bin/env python3
"""
系统级仿真测试
"""

import os
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import numpy as np
import pytest
from src.system_level.system_simulator import (
    LaserGyroSystemSimulator, SimulationParameters
)
from src.system_level.sagnac import SagnacEffect, CavityParameters

class TestLaserGyroSystemSimulator:
    """激光陀螺系统仿真器测试"""
    
    @pytest.fixture
    def simulator(self):
        """创建系统仿真器实例"""
        params = SimulationParameters(
            duration=0.1,
            sample_rate=1e6,
            rotation_amplitude=1.0
        )
        return LaserGyroSystemSimulator(params)
    
    def test_init(self, simulator):
        """测试初始化"""
        assert simulator.params is not None
        assert hasattr(simulator, 'sagnac')
        assert hasattr(simulator, 'control_system')
        assert hasattr(simulator, 'error_budget')
    
    def test_generate_rotation_profile(self, simulator):
        """测试生成旋转剖面"""
        # 测试阶跃旋转剖面
        rotation_step = simulator.generate_rotation_profile(profile_type="step")
        assert isinstance(rotation_step, np.ndarray)
        assert len(rotation_step) == int(simulator.params.duration * simulator.params.sample_rate)
        
        # 测试正弦旋转剖面
        rotation_sine = simulator.generate_rotation_profile(profile_type="sine")
        assert isinstance(rotation_sine, np.ndarray)
        assert len(rotation_sine) > 0
        
        # 测试斜坡旋转剖面
        rotation_ramp = simulator.generate_rotation_profile(profile_type="ramp")
        assert isinstance(rotation_ramp, np.ndarray)
        assert len(rotation_ramp) > 0
        
        # 测试随机旋转剖面
        rotation_random = simulator.generate_rotation_profile(profile_type="random")
        assert isinstance(rotation_random, np.ndarray)
        assert len(rotation_random) > 0
    
    def test_add_noise(self, simulator):
        """测试添加噪声"""
        signal = np.ones(1000)
        noisy_signal = simulator.add_noise(signal, noise_type="white")
        
        assert isinstance(noisy_signal, np.ndarray)
        assert len(noisy_signal) == len(signal)
        assert not np.allclose(noisy_signal, signal)  # 噪声信号不应与原始信号完全相同
    
    def test_simulate(self, simulator):
        """测试执行系统仿真"""
        results = simulator.simulate()
        
        assert isinstance(results, dict)
        assert "time" in results
        assert "rotation_rate" in results
        assert "frequency_shift" in results
        assert "beat_frequency" in results
        assert "phase_output" in results
        assert "accumulated_phase" in results
        
        # 检查结果数组长度是否一致
        assert len(results["time"]) == len(results["rotation_rate"])
        assert len(results["time"]) == len(results["frequency_shift"])
        assert len(results["time"]) == len(results["beat_frequency"])
    
    def test_calculate_performance_metrics(self, simulator):
        """测试计算性能指标"""
        simulator.simulate()
        metrics = simulator.calculate_performance_metrics()
        
        assert isinstance(metrics, dict)
        assert "bias_stability" in metrics
        assert "angle_random_walk" in metrics
        assert "scale_factor_nonlinearity" in metrics
        assert "bandwidth" in metrics
        assert "noise_floor" in metrics
        assert "dynamic_range" in metrics
        
        # 检查指标值是否合理
        assert metrics["bias_stability"] >= 0
        assert metrics["angle_random_walk"] >= 0
        assert metrics["bandwidth"] >= 0
    
    def test_sagnac_effect_integration(self, simulator):
        """测试萨格纳克效应集成"""
        # 创建一个简单的旋转信号
        n_samples = int(simulator.params.duration * simulator.params.sample_rate)
        time = np.linspace(0, simulator.params.duration, n_samples)
        rotation = np.ones_like(time) * 1.0  # 1 rad/s
        
        # 直接使用SagnacEffect计算频移
        cavity_params = CavityParameters(
            length=0.15,
            perimeter=0.6,
            area=0.028,
            wavelength=632.8e-9
        )
        sagnac = SagnacEffect(cavity_params)
        expected_shift = sagnac.frequency_shift(rotation)
        
        # 运行系统仿真
        results = simulator.simulate(rotation)
        simulated_shift = results["frequency_shift"]
        
        # 检查仿真结果与直接计算结果是否一致
        assert np.allclose(simulated_shift, expected_shift, rtol=0.1)
    
    def test_noise_handling(self, simulator):
        """测试噪声处理"""
        # 关闭噪声
        simulator.params.noise_enabled = False
        results_no_noise = simulator.simulate()
        
        # 打开噪声
        simulator.params.noise_enabled = True
        results_with_noise = simulator.simulate()
        
        # 检查有噪声和无噪声结果的差异
        correlation = np.corrcoef(results_no_noise["frequency_shift"], 
                                 results_with_noise["frequency_shift"])[0, 1]
        assert correlation > 0.9  # 应该有高度相关性
        assert not np.allclose(results_no_noise["frequency_shift"], 
                             results_with_noise["frequency_shift"])
    
    def test_control_system_integration(self, simulator):
        """测试控制系统集成"""
        results = simulator.simulate()
        
        # 检查控制系统结果
        assert "control_results" in results
        assert isinstance(results["control_results"], dict)
        
        # 检查误差预算结果
        assert "error_budget" in results
        assert isinstance(results["error_budget"], dict)
        assert "monte_carlo" in results["error_budget"]
        assert "sensitivities" in results["error_budget"]

class TestSimulationParameters:
    """仿真参数测试"""
    
    def test_init_default(self):
        """测试默认初始化"""
        params = SimulationParameters()
        assert params.duration == 1.0
        assert params.sample_rate == 1e6
        assert params.temperature == 25.0
        assert params.rotation_profile == "step"
        assert params.rotation_amplitude == 1.0
    
    def test_init_custom(self):
        """测试自定义初始化"""
        params = SimulationParameters(
            duration=0.5,
            sample_rate=500e3,
            temperature=30.0,
            rotation_profile="sine",
            rotation_amplitude=0.5
        )
        assert params.duration == 0.5
        assert params.sample_rate == 500e3
        assert params.temperature == 30.0
        assert params.rotation_profile == "sine"
        assert params.rotation_amplitude == 0.5
    
    def test_with_different_parameters(self):
        """测试不同参数组合"""
        # 测试高采样率
        params_high = SimulationParameters(sample_rate=10e6)
        simulator_high = LaserGyroSystemSimulator(params_high)
        results_high = simulator_high.simulate()
        
        # 测试低采样率
        params_low = SimulationParameters(sample_rate=100e3)
        simulator_low = LaserGyroSystemSimulator(params_low)
        results_low = simulator_low.simulate()
        
        # 检查结果长度差异
        assert len(results_high["time"]) > len(results_low["time"])

class TestEdgeCases:
    """边界情况测试"""
    
    def test_short_simulation(self):
        """测试短时间仿真"""
        params = SimulationParameters(duration=0.01)
        simulator = LaserGyroSystemSimulator(params)
        results = simulator.simulate()
        assert len(results["time"]) > 0
    
    def test_high_rotation_rate(self):
        """测试高旋转速率"""
        params = SimulationParameters(rotation_amplitude=100.0)
        simulator = LaserGyroSystemSimulator(params)
        results = simulator.simulate()
        assert np.max(np.abs(results["rotation_rate"])) >= 100.0
    
    def test_zero_rotation(self):
        """测试零旋转情况"""
        params = SimulationParameters(rotation_amplitude=0.0)
        simulator = LaserGyroSystemSimulator(params)
        results = simulator.simulate()
        assert np.max(np.abs(results["rotation_rate"])) == 0.0
        
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
