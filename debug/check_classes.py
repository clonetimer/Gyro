#!/usr/bin/env python3
"""
检查transimpedance.py文件中是否包含PhotodiodeModel和TiaDesigner类
"""

import re

def check_class_in_file(file_path, class_name):
    """检查文件中是否包含指定类"""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 查找类定义
    pattern = rf'class\s+{class_name}\s*'
    match = re.search(pattern, content)
    return match is not None

# 检查transimpedance.py文件
file_path = 'src/circuit_level/transimpedance.py'

print(f"检查文件: {file_path}")

# 检查PhotodiodeModel
has_photodiode = check_class_in_file(file_path, 'PhotodiodeModel')
print(f"PhotodiodeModel类: {'✓ 存在' if has_photodiode else '✗ 不存在'}")

# 检查TiaDesigner
has_tiadesigner = check_class_in_file(file_path, 'TiaDesigner')
print(f"TiaDesigner类: {'✓ 存在' if has_tiadesigner else '✗ 不存在'}")

# 检查__all__列表
print("\n检查__init__.py中的__all__列表...")
init_file_path = 'src/circuit_level/__init__.py'
with open(init_file_path, 'r', encoding='utf-8') as f:
    init_content = f.read()

# 查找__all__列表
all_pattern = r'__all__\s*=\s*\[([\s\S]*?)\]'
all_match = re.search(all_pattern, init_content, re.DOTALL)

if all_match:
    all_content = all_match.group(1)
    has_photodiode_in_all = 'PhotodiodeModel' in all_content
    has_tiadesigner_in_all = 'TiaDesigner' in all_content
    
    print(f"PhotodiodeModel在__all__中: {'✓ 存在' if has_photodiode_in_all else '✗ 不存在'}")
    print(f"TiaDesigner在__all__中: {'✓ 存在' if has_tiadesigner_in_all else '✗ 不存在'}")
else:
    print("✗ 未找到__all__列表")

# 总结
print("\n=== 总结 ===")
if has_photodiode and has_tiadesigner and has_photodiode_in_all and has_tiadesigner_in_all:
    print("✓ 所有检查通过！PhotodiodeModel和TiaDesigner类已成功添加。")
    print("✓ 类已添加到__init__.py的__all__列表中。")
else:
    print("✗ 部分检查失败，请检查上述输出。")
