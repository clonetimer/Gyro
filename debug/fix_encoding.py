#!/usr/bin/env python3
"""
修复文件编码问题
"""

import os

def fix_file_encoding(file_path):
    """修复文件编码为UTF-8"""
    try:
        # 先尝试用UTF-8读取
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        print(f"✅ {file_path} 已经是UTF-8编码")
        return True
    except UnicodeDecodeError:
        # 如果UTF-8读取失败，尝试用GBK读取
        try:
            with open(file_path, 'r', encoding='gbk') as f:
                content = f.read()
            # 用UTF-8写入
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"✅ {file_path} 已从GBK转换为UTF-8")
            return True
        except Exception as e:
            print(f"❌ 修复 {file_path} 编码失败: {e}")
            return False

def main():
    """主函数"""
    # 需要修复编码的文件列表
    files_to_fix = [
        'src/circuit_level/opamp_models.py',
        'src/circuit_level/transimpedance.py',
        'src/system_level/sagnac.py',
        'examples/basic_demo.ipynb'
    ]
    
    print("开始修复文件编码...")
    
    # 修复每个文件
    for file_path in files_to_fix:
        full_path = os.path.abspath(file_path)
        if os.path.exists(full_path):
            fix_file_encoding(full_path)
        else:
            print(f"⚠️ {full_path} 不存在")
    
    print("编码修复完成！")

if __name__ == "__main__":
    main()
