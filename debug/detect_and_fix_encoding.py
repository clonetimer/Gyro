#!/usr/bin/env python3
"""
检测并修复文件编码问题
"""

import os
import chardet

def detect_file_encoding(file_path):
    """检测文件的实际编码"""
    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read()
        result = chardet.detect(raw_data)
        return result['encoding'], result['confidence']
    except Exception as e:
        print(f"❌ 检测 {file_path} 编码失败: {e}")
        return None, 0

def fix_file_encoding(file_path, target_encoding='utf-8'):
    """修复文件编码"""
    try:
        # 检测文件编码
        detected_encoding, confidence = detect_file_encoding(file_path)
        
        if detected_encoding is None:
            return False
        
        print(f"🔍 {file_path}: 检测到编码 {detected_encoding} (置信度: {confidence:.2f})")
        
        # 读取文件内容
        with open(file_path, 'r', encoding=detected_encoding) as f:
            content = f.read()
        
        # 用目标编码写入
        with open(file_path, 'w', encoding=target_encoding) as f:
            f.write(content)
        
        print(f"✅ {file_path} 已从 {detected_encoding} 转换为 {target_encoding}")
        return True
        
    except Exception as e:
        print(f"❌ 修复 {file_path} 编码失败: {e}")
        return False

def main():
    """主函数"""
    # 需要检测和修复的文件
    files_to_check = [
        'src/circuit_level/opamp_models.py',
        'src/system_level/sagnac.py'
    ]
    
    print("开始检测和修复文件编码...")
    
    for file_path in files_to_check:
        full_path = os.path.abspath(file_path)
        if os.path.exists(full_path):
            fix_file_encoding(full_path)
        else:
            print(f"⚠️ {full_path} 不存在")
    
    print("检测和修复完成！")

if __name__ == "__main__":
    main()
