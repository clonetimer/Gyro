#!/usr/bin/env python3
"""
运放模型测试
"""

import os
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import numpy as np
import pytest
from src.circuit_level.opamp_models import (
    OpAmpType, OpAmpParameters, BehavioralOpAmp,
    PrecisionOpAmp, LowNoiseOpAmp, OpAmpComparator
)

class TestOpAmpParameters:
    """运放参数测试"""
    
    def test_init_default(self):
        """测试默认初始化"""
        params = OpAmpParameters()
        assert params.name == "Generic OpAmp"
        assert params.manufacturer == "Generic"
        assert params.Aol == 100e3
        assert params.GBW == 10e6
    
    def test_init_custom(self):
        """测试自定义初始化"""
        params = OpAmpParameters(
            name="TestOpAmp",
            manufacturer="TestCo",
            Aol=200e3,
            GBW=20e6
        )
        assert params.name == "TestOpAmp"
        assert params.manufacturer == "TestCo"
        assert params.Aol == 200e3
        assert params.GBW == 20e6
    
    def test_to_dict(self):
        """测试转换为字典"""
        params = OpAmpParameters(name="TestOpAmp")
        params_dict = params.to_dict()
        assert isinstance(params_dict, dict)
        assert params_dict["name"] == "TestOpAmp"
        assert "type" in params_dict

class TestBehavioralOpAmp:
    """行为级运放模型测试"""
    
    @pytest.fixture
    def opamp(self):
        """创建运放实例"""
        params = OpAmpParameters(
            name="TestOpAmp",
            Aol=100e3,
            GBW=10e6,
            Vos=100e-6
        )
        return BehavioralOpAmp(params)
    
    def test_init(self, opamp):
        """测试初始化"""
        assert opamp.params is not None
        assert opamp.temperature == 25.0
    
    def test_transfer_function(self, opamp):
        """测试传递函数"""
        f = np.logspace(1, 9, 100)
        h = opamp.transfer_function(f)
        
        # 检查直流增益
        dc_gain = np.abs(h[0])
        assert np.isclose(dc_gain, opamp.params.Aol, rtol=0.01)
        
        # 检查GBW
        gain_db = 20 * np.log10(np.abs(h))
        idx_3db = np.argmin(np.abs(gain_db))  # 最接近0dB的点
        f_3db = f[idx_3db]
        assert np.isclose(f_3db, opamp.params.GBW, rtol=0.1)
    
    def test_closed_loop_response(self, opamp):
        """测试闭环响应"""
        f = np.logspace(1, 8, 100)
        h_cl = opamp.closed_loop_response(f, 1e3, 99e3)  # G=100
        
        # 检查低频增益
        low_freq_gain = np.abs(h_cl[0])
        assert np.isclose(low_freq_gain, 100, rtol=0.01)
    
    def test_noise_spectrum(self, opamp):
        """测试噪声谱"""
        f = np.logspace(0, 6, 100)
        noise = opamp.noise_spectrum(f)
        
        # 检查噪声谱是否是预期形状
        assert "voltage_psd" in noise
        assert "current_psd" in noise
        
        # 检查1kHz处的噪声密度
        idx_1khz = np.argmin(np.abs(f - 1000))
        expected_en = opamp.params.en
        actual_en = np.sqrt(noise["voltage_psd"][idx_1khz])
        assert np.isclose(actual_en, expected_en, rtol=0.1)
    
    def test_step_response(self, opamp):
        """测试阶跃响应"""
        dt = 1e-8
        vin = np.zeros(10000)
        vin[1000:] = 10e-6  # 10μV阶跃
        
        vout = opamp.step_response(dt, vin, add_noise=False, include_offset=False)
        
        # 检查输出是否正确放大
        final_vout = vout[-1]
        expected_vout = vin[-1] * opamp.params.Aol
        assert np.isclose(final_vout, expected_vout, rtol=0.01)

class TestSpecializedOpAmps:
    """专用运放测试"""
    
    def test_precision_opamp(self):
        """测试精密运放"""
        opamp = PrecisionOpAmp()
        assert opamp.params.type == OpAmpType.PRECISION
        assert opamp.params.Vos <= 50e-6  # 精密运放失调小
        assert opamp.params.dVos_dT <= 0.2e-6  # 温漂小
    
    def test_low_noise_opamp(self):
        """测试低噪声运放"""
        opamp = LowNoiseOpAmp()
        assert opamp.params.type == OpAmpType.LOW_NOISE
        assert opamp.params.en <= 1.5e-9  # 低噪声
        assert opamp.params.en_flicker <= 10  # 1/f转折频率低
    
    def test_analyze_stability(self):
        """测试稳定性分析"""
        params = OpAmpParameters(
            name="StableOpAmp",
            GBW=10e6,
            PM=60
        )
        opamp = BehavioralOpAmp(params)
        
        stability = opamp.analyze_stability(1e3, 99e3)
        assert "stable" in stability
        assert stability["stable"]
        assert stability["phase_margin"] > 0

class TestOpAmpComparator:
    """运放比较器测试"""
    
    def test_compare_noise(self):
        """测试噪声比较"""
        comparator = OpAmpComparator()
        
        # 添加运放
        opamp1 = LowNoiseOpAmp()
        opamp2 = PrecisionOpAmp()
        
        comparator.add_opamp("low_noise", opamp1)
        comparator.add_opamp("precision", opamp2)
        
        results = comparator.compare_noise(bandwidth=1e6)
        assert "low_noise" in results
        assert "precision" in results
        
        # 低噪声运放应该噪声更小
        assert results["low_noise"]["total_noise_v"] < results["precision"]["total_noise_v"]

if __name__ == "__main__":
    pytest.main([__file__, "-v"])