#!/usr/bin/env python3
"""
修复中文注释乱码
"""

import re

def fix_chinese_comments(file_path):
    """修复文件中的中文注释乱码"""
    
    # 乱码中文到正确中文的映射
    chinese_fixes = {
        # 运放模型相关
        "杩愭斁琛屼负妯″瀷": "运放行为模型",
        "瀹炵幇鍖呭惈闈炵悊鎯崇壒鎬х殑杩愮畻鏀惧ぇ鍣ㄨ涓烘ā鍨嬨€?": "实现包含非理想特性的运算放大器行为模型。",
        "鍖呭惈锛氬け璋冪數鍘嬨€佹俯婕傘€佸櫔澹般€佹湁闄愬甫瀷姐€佸帇鎽嗙巼绛夈€?": "包含：失调电压、温漂、噪声、有限带宽、压摆率等。",
        "杩愭斁绫诲瀷鏋氫妇": "运放类型枚举",
        "绮惧瘑杩愭斁": "精密运放",
        "浣庡櫔澹拌繍鏀?": "低噪声运放",
        "楂橀€熻繍鏀?": "高速运放",
        "浣庡姛鑰楄繍鏀?": "低功耗运放",
        "杞ㄥ埌杞ㄨ繍鏀?": "轨到轨运放",
        "鑷姩褰掗浂杩愭斁": "自动调零运放",
        "鏂╂尝绋抽浂杩愭斁": "斩波调零运放",
        "杩愭斁鍙傛暟鏁版嵁绫?": "运放参数数据类",
        "鍩烘湰淇℃伅": "基本信息",
        "杈撳叆澶辫皟鐢靛帇 (V)": "输入失调电压 (V)",
        "澶辫皟鐢靛帇娓╂紓 (V/掳C)": "失调电压温漂 (V/℃)",
        "杈撳叆澶辫皟鐢垫祦 (A)": "输入失调电流 (A)",
        "澶辫皟鐢垫祦娓╂紓 (A/掳C)": "失调电流温漂 (A/℃)",
        "杈撳叆鍋忕疆鐢垫祦 (A)": "输入偏置电流 (A)",
        "鍋忕疆鐢垫祦娓╂紓 (A/掳C)": "偏置电流温漂 (A/℃)",
        "浜ゆ祦鍙傛暟": "交流参数",
        "寮€鐜洿娴佸鐩?(V/V)": "开环直流增益 (V/V)",
        "寮€鐜鐩婃粴闄?(dB/decade)": "开环增益滚降 (dB/decade)",
        "澧炵泭甯﹀绉?(Hz)": "增益带宽积 (Hz)",
        "鍘嬫憜鐜?(V/s)": "压摆率 (V/s)",
        "鐩镐綅瑁曞害 (degrees)": "相位裕度 (degrees)",
        "娉㈢巼浠?": "相位裕度",
        
        # 其他乱码
        "璋愭尟鑵斿弬鏁?": "谐振腔参数",
        "鑵旈暱, m": "腔长, m",
        "鍛ㄩ暱, m": "周长, m",
        "闈㈢Н, m虏": "面积, m²",
        "娉㈤暱, m": "波长, m",
        "鎶樺皠鐜?": "折射率",
        "绮剧粏搴?": "精细度",
        "钀ㄦ牸绾冲厠鏁堝簲璁＄畻鍣?": "萨格纳克效应计算器",
        "鍒濆鍖栬惃鏍肩撼鍏嬫晥搴旀ā鍨?": "初始化萨格纳克效应模型",
        "璋愭尟鑵斿弬鏁?": "谐振腔参数"
    }
    
    try:
        # 读取文件内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 修复乱码
        for messed_up, fixed in chinese_fixes.items():
            content = content.replace(messed_up, fixed)
        
        # 写回修复后的内容
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"✅ {file_path} 中文注释修复完成")
        return True
        
    except Exception as e:
        print(f"❌ 修复 {file_path} 中文注释失败: {e}")
        return False

def main():
    """主函数"""
    # 需要修复中文注释的文件列表
    files_to_fix = [
        'src/circuit_level/opamp_models.py',
        'src/system_level/sagnac.py'
    ]
    
    print("开始修复中文注释...")
    
    # 修复每个文件
    for file_path in files_to_fix:
        full_path = file_path
        if fix_chinese_comments(full_path):
            # 验证修复结果
            with open(full_path, 'r', encoding='utf-8') as f:
                sample = f.read(1000)
                if "杩愭斁" not in sample:
                    print(f"  ✅ {file_path} 乱码已清除")
                else:
                    print(f"  ⚠️ {file_path} 仍存在乱码")
    
    print("中文注释修复完成！")

if __name__ == "__main__":
    main()
