#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将Word文档(.docx)转换为Markdown格式的脚本
"""

import sys
from pathlib import Path
from docx import Document
import markdownify

def convert_docx_to_md(docx_path, output_dir=None):
    """
    将Word文档转换为Markdown格式
    
    参数:
        docx_path: Word文档的路径
        output_dir: 输出Markdown文件的目录，默认与原文档同目录
    
    返回:
        str: 生成的Markdown文件路径
    """
    # 确保输入路径存在
    docx_path = Path(docx_path)
    if not docx_path.exists():
        raise FileNotFoundError(f"输入文件不存在: {docx_path}")
    
    # 设置输出目录
    if output_dir is None:
        output_dir = docx_path.parent
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 设置输出文件路径
    output_file = output_dir / f"{docx_path.stem}.md"
    
    # 读取Word文档
    doc = Document(docx_path)
    
    # 提取文档内容
    md_content = []
    
    # 初始化段落和表格计数器
    para_idx = 0
    table_idx = 0
    
    # 遍历文档中的所有元素
    for element in doc.element.body:
        if element.tag.endswith('p') and para_idx < len(doc.paragraphs):
            # 处理段落
            para = doc.paragraphs[para_idx]
            text = para.text.strip()
            if text:
                md_content.append(text)
            para_idx += 1
        elif element.tag.endswith('tbl') and table_idx < len(doc.tables):
            # 处理表格
            table = doc.tables[table_idx]
            md_table = convert_table_to_md(table)
            md_content.append(md_table)
            table_idx += 1
    
    # 合并内容
    full_content = '\n\n'.join(md_content)
    
    # 保存到Markdown文件
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(full_content)
    
    print(f"转换完成: {docx_path} -> {output_file}")
    return str(output_file)

def convert_table_to_md(table):
    """
    将Word表格转换为Markdown格式
    
    参数:
        table: 从docx.Document获取的表格对象
    
    返回:
        str: Markdown格式的表格
    """
    if not table or not table.rows:
        return ""
    
    md_table = []
    
    # 转换表头
    header_cells = table.rows[0].cells
    header = [cell.text.strip() for cell in header_cells]
    md_table.append('| ' + ' | '.join(header) + ' |')
    
    # 添加分隔线
    separator = ['---' for _ in header]
    md_table.append('| ' + ' | '.join(separator) + ' |')
    
    # 转换表格内容
    for row in table.rows[1:]:
        cells = row.cells
        row_content = [cell.text.strip() for cell in cells]
        md_table.append('| ' + ' | '.join(row_content) + ' |')
    
    return '\n'.join(md_table)

if __name__ == "__main__":
    # 默认转换docs目录下的Fmeca表示例.docx文件
    default_docx = Path(__file__).parent.parent / "docs" / "Fmeca表示例.docx"
    default_output = Path(__file__).parent.parent / "docs"
    
    # 命令行参数处理
    if len(sys.argv) > 1:
        docx_path = sys.argv[1]
    else:
        docx_path = default_docx
    
    if len(sys.argv) > 2:
        output_dir = sys.argv[2]
    else:
        output_dir = default_output
    
    # 执行转换
    try:
        convert_docx_to_md(docx_path, output_dir)
    except Exception as e:
        print(f"转换失败: {e}", file=sys.stderr)
        sys.exit(1)
