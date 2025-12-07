#!/usr/bin/env python3
"""
测试修复后的PhotodiodeModel和TiaDesigner类
"""

# 添加项目根目录到Python路径
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.circuit_level import PhotodiodeModel, TiaDesigner
from src.circuit_level.opamp_models import OpAmpParameters
from src.circuit_level.transimpedance import TransimpedanceAmpParameters, TransimpedanceAmplifier

def test_photodiode_model():
    """测试光电二极管模型"""
    print("测试PhotodiodeModel...")
    pd = PhotodiodeModel(
        responsivity=0.5,
        dark_current=1e-9,
        capacitance=10e-12,
        bandwidth=100e6
    )
    print(f"  响应度: {pd.responsivity} A/W")
    print(f"  暗电流: {pd.dark_current} A")
    print(f"  电容: {pd.capacitance} F")
    print(f"  带宽: {pd.bandwidth} Hz")
    
    # 测试电流计算
    optical_power = 1e-3  # 1mW
    current = pd.current_from_power(optical_power)
    print(f"  光功率 {optical_power} W 产生的电流: {current} A")
    assert current > 0, "电流计算错误"
    print("  ✓ PhotodiodeModel测试通过")

def test_tia_designer():
    """测试跨阻放大器设计器"""
    print("\n测试TiaDesigner...")
    designer = TiaDesigner()
    
    # 创建运放参数
    opamp_params = OpAmpParameters(
        name="ADA4625-1",
        en=1e-9,
        GBW=18e6
    )
    
    # 创建跨阻放大器参数
    tia_params = TransimpedanceAmpParameters(
        Rf=1e6,
        Cf=10e-12,
        Cin=10e-12,
        Rin=1e12,
        opamp_params=opamp_params
    )
    
    # 创建跨阻放大器
    tia = designer.create_design(tia_params)
    print(f"  创建了跨阻放大器，反馈电阻: {tia.params.Rf} Ω")
    
    # 测试频率响应
    import numpy as np
    f = np.array([1000])  # 1kHz
    gain = tia.transfer_function(f)
    print(f"  1kHz时的跨阻增益: {np.abs(gain[0])} Ω")
    assert np.abs(gain[0]) > 0, "增益计算错误"
    print("  ✓ TiaDesigner测试通过")

if __name__ == "__main__":
    print("=== 测试修复后的激光陀螺电路模块 ===")
    test_photodiode_model()
    test_tia_designer()
    print("\n=== 所有测试通过！修复成功！ ===")