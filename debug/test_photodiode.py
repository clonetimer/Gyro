#!/usr/bin/env python3
"""
测试PhotodiodeModel和TiaDesigner类的导入
"""

# 添加项目根目录到Python路径
import sys
import os
sys.path.append(os.path.abspath('.'))

# 直接导入，绕过src/__init__.py
import src.circuit_level.transimpedance

# 测试PhotodiodeModel
print("测试PhotodiodeModel...")
photodiode = src.circuit_level.transimpedance.PhotodiodeModel()
print(f"  PhotodiodeModel创建成功！")
print(f"  响应度: {photodiode.responsivity} A/W")
print(f"  暗电流: {photodiode.dark_current} A")
print(f"  电容: {photodiode.capacitance} F")

# 测试TiaDesigner
print("\n测试TiaDesigner...")
tia_designer = src.circuit_level.transimpedance.TiaDesigner()
print(f"  TiaDesigner创建成功！")

print("\n所有测试通过！PhotodiodeModel和TiaDesigner类已成功添加。")
