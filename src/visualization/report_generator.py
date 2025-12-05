"""
报告生成器
========

生成专业的分析报告，支持HTML、PDF等格式。
"""

import numpy as np
import pandas as pd
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
import warnings
import os
import json
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import base64
from io import BytesIO

class ReportGenerator:
    """报告生成器基类"""
    
    def __init__(self, title: str = "分析报告"):
        self.title = title
        self.sections = []
        self.figures = []
        self.tables = []
        self.metadata = {
            'generated_date': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'author': '激光陀螺建模框架',
            'version': '1.0.0'
        }
        
    def add_section(self, title: str, content: str):
        """添加章节"""
        self.sections.append({
            'title': title,
            'content': content,
            'level': 1
        })
        
    def add_subsection(self, title: str, content: str):
        """添加子章节"""
        self.sections.append({
            'title': title,
            'content': content,
            'level': 2
        })
        
    def add_figure(self, fig: plt.Figure, caption: str = ""):
        """添加图形"""
        self.figures.append({
            'figure': fig,
            'caption': caption,
            'timestamp': datetime.now()
        })
        
    def add_table(self, data: Any, caption: str = ""):
        """添加表格"""
        self.tables.append({
            'data': data,
            'caption': caption
        })
        
    def add_metadata(self, key: str, value: Any):
        """添加元数据"""
        self.metadata[key] = value
        
    def generate(self) -> str:
        """生成报告（抽象方法）"""
        raise NotImplementedError("子类必须实现generate方法")
        
    def save(self, filename: str):
        """保存报告"""
        report = self.generate()
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(report)
            
        print(f"报告已保存至: {filename}")

class HTMLReport(ReportGenerator):
    """HTML报告生成器"""
    
    def __init__(self, title: str = "分析报告"):
        super().__init__(title)
        self.styles = self._get_default_styles()
        
    def _get_default_styles(self) -> str:
        """获取默认CSS样式"""
        return """
        <style>
            body {
                font-family: 'Arial', sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 1200px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f5f5f5;
            }
            
            .report-header {
                background-color: #2c3e50;
                color: white;
                padding: 20px;
                border-radius: 5px;
                margin-bottom: 20px;
            }
            
            .section {
                background-color: white;
                padding: 20px;
                margin-bottom: 20px;
                border-radius: 5px;
                box-shadow: 0 2px 5px rgba(0,0,0,0.1);
            }
            
            h1 {
                color: #2c3e50;
                border-bottom: 2px solid #3498db;
                padding-bottom: 10px;
            }
            
            h2 {
                color: #34495e;
                border-left: 4px solid #3498db;
                padding-left: 10px;
            }
            
            h3 {
                color: #7f8c8d;
            }
            
            .figure {
                text-align: center;
                margin: 20px 0;
            }
            
            .figure img {
                max-width: 100%;
                height: auto;
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 5px;
            }
            
            .figure-caption {
                font-style: italic;
                color: #7f8c8d;
                margin-top: 5px;
            }
            
            table {
                width: 100%;
                border-collapse: collapse;
                margin: 20px 0;
            }
            
            table th {
                background-color: #3498db;
                color: white;
                padding: 12px;
                text-align: left;
            }
            
            table td {
                padding: 10px;
                border-bottom: 1px solid #ddd;
            }
            
            table tr:nth-child(even) {
                background-color: #f9f9f9;
            }
            
            .metadata {
                background-color: #ecf0f1;
                padding: 15px;
                border-radius: 5px;
                margin-bottom: 20px;
                font-size: 0.9em;
            }
            
            .code-block {
                background-color: #f8f8f8;
                border-left: 3px solid #3498db;
                padding: 10px;
                margin: 10px 0;
                font-family: 'Courier New', monospace;
                overflow-x: auto;
            }
            
            .warning {
                background-color: #fff3cd;
                border-left: 4px solid #ffc107;
                padding: 15px;
                margin: 15px 0;
            }
            
            .success {
                background-color: #d4edda;
                border-left: 4px solid #28a745;
                padding: 15px;
                margin: 15px 0;
            }
        </style>
        """
        
    def _figure_to_base64(self, fig: plt.Figure) -> str:
        """将图形转换为base64编码"""
        buf = BytesIO()
        fig.savefig(buf, format='png', dpi=150, bbox_inches='tight')
        buf.seek(0)
        
        img_base64 = base64.b64encode(buf.getvalue()).decode('utf-8')
        buf.close()
        
        return img_base64
        
    def _dataframe_to_html(self, df: pd.DataFrame) -> str:
        """将DataFrame转换为HTML表格"""
        if not isinstance(df, pd.DataFrame):
            # 尝试转换为DataFrame
            try:
                if isinstance(df, dict):
                    df = pd.DataFrame([df])
                elif isinstance(df, list):
                    df = pd.DataFrame(df)
                elif isinstance(df, np.ndarray):
                    df = pd.DataFrame(df)
                else:
                    return str(df)
            except:
                return str(df)
                
        return df.to_html(index=False, classes='dataframe', border=0)
        
    def generate(self) -> str:
        """生成HTML报告"""
        html_parts = []
        
        # HTML头部
        html_parts.append("""<!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{title}</title>
            {styles}
        </head>
        <body>
        """.format(title=self.title, styles=self.styles))
        
        # 报告头部
        html_parts.append(f"""
        <div class="report-header">
            <h1>{self.title}</h1>
            <p>生成时间: {self.metadata['generated_date']}</p>
            <p>作者: {self.metadata['author']} | 版本: {self.metadata['version']}</p>
        </div>
        """)
        
        # 元数据
        if len(self.metadata) > 3:  # 除了默认的3个之外
            html_parts.append("<div class='metadata'>")
            html_parts.append("<h3>报告元数据</h3>")
            for key, value in self.metadata.items():
                if key not in ['generated_date', 'author', 'version']:
                    html_parts.append(f"<p><strong>{key}:</strong> {value}</p>")
            html_parts.append("</div>")
            
        # 目录
        if self.sections:
            html_parts.append("<div class='section'>")
            html_parts.append("<h2>目录</h2>")
            html_parts.append("<ul>")
            for i, section in enumerate(self.sections):
                if section['level'] == 1:
                    html_parts.append(f"<li><a href='#section-{i}'>{section['title']}</a></li>")
            html_parts.append("</ul>")
            html_parts.append("</div>")
            
        # 章节内容
        for i, section in enumerate(self.sections):
            level_class = 'section'
            if section['level'] == 2:
                level_class = 'subsection'
                
            html_parts.append(f"<div class='{level_class}' id='section-{i}'>")
            
            if section['level'] == 1:
                html_parts.append(f"<h2>{section['title']}</h2>")
            else:
                html_parts.append(f"<h3>{section['title']}</h3>")
                
            html_parts.append(f"<div>{section['content']}</div>")
            html_parts.append("</div>")
            
        # 表格
        for i, table in enumerate(self.tables):
            html_parts.append("<div class='section'>")
            html_parts.append(f"<h3>表格 {i+1}: {table['caption']}</h3>")
            
            if isinstance(table['data'], pd.DataFrame):
                html_parts.append(self._dataframe_to_html(table['data']))
            else:
                html_parts.append(f"<div class='code-block'>{table['data']}</div>")
                
            html_parts.append("</div>")
            
        # 图形
        for i, fig_info in enumerate(self.figures):
            html_parts.append("<div class='section'>")
            html_parts.append(f"<h3>图 {i+1}: {fig_info['caption']}</h3>")
            
            # 转换为base64
            img_base64 = self._figure_to_base64(fig_info['figure'])
            
            html_parts.append(f"""
            <div class="figure">
                <img src="data:image/png;base64,{img_base64}" 
                     alt="{fig_info['caption']}">
                <div class="figure-caption">
                    图 {i+1}: {fig_info['caption']}
                </div>
            </div>
            """)
            
            html_parts.append("</div>")
            
        # 总结
        html_parts.append("""
        <div class="section">
            <h2>总结</h2>
            <p>报告生成完成。如有任何问题或建议，请联系系统管理员。</p>
            <div class="success">
                <strong>报告状态:</strong> 生成成功
            </div>
        </div>
        """)
        
        # HTML尾部
        html_parts.append("""
        </body>
        </html>
        """)
        
        return '\n'.join(html_parts)
        
    def save(self, filename: str):
        """保存HTML报告"""
        # 确保文件扩展名正确
        if not filename.endswith('.html'):
            filename += '.html'
            
        super().save(filename)

class PDFReport(ReportGenerator):
    """PDF报告生成器"""
    
    def __init__(self, title: str = "分析报告"):
        super().__init__(title)
        
    def generate(self) -> bytes:
        """生成PDF报告"""
        from reportlab.lib.pagesizes import letter, A4
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.lib import colors
        from reportlab.pdfgen import canvas
        from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
        
        # 创建PDF文档
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72
        )
        
        # 获取样式
        styles = getSampleStyleSheet()
        
        # 自定义样式
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        heading1_style = ParagraphStyle(
            'CustomHeading1',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=12,
            textColor=colors.HexColor('#2c3e50')
        )
        
        heading2_style = ParagraphStyle(
            'CustomHeading2',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=8,
            textColor=colors.HexColor('#34495e')
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=10,
            spaceAfter=6
        )
        
        # 构建故事（内容）
        story = []
        
        # 标题
        story.append(Paragraph(self.title, title_style))
        story.append(Spacer(1, 12))
        
        # 元数据
        meta_text = f"""
        生成时间: {self.metadata['generated_date']}<br/>
        作者: {self.metadata['author']}<br/>
        版本: {self.metadata['version']}
        """
        story.append(Paragraph(meta_text, normal_style))
        story.append(Spacer(1, 20))
        
        # 章节
        for section in self.sections:
            if section['level'] == 1:
                story.append(Paragraph(section['title'], heading1_style))
            else:
                story.append(Paragraph(section['title'], heading2_style))
                
            story.append(Paragraph(section['content'], normal_style))
            story.append(Spacer(1, 12))
            
        # 表格
        for i, table_info in enumerate(self.tables):
            story.append(Paragraph(f"表格 {i+1}: {table_info['caption']}", heading2_style))
            
            if isinstance(table_info['data'], pd.DataFrame):
                df = table_info['data']
                
                # 转换为列表格式
                table_data = [df.columns.tolist()]
                table_data.extend(df.values.tolist())
                
                # 创建表格
                table = Table(table_data)
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                
                story.append(table)
                story.append(Spacer(1, 12))
                
        # 构建文档
        doc.build(story)
        
        # 获取PDF字节
        pdf_bytes = buffer.getvalue()
        buffer.close()
        
        return pdf_bytes
        
    def save(self, filename: str):
        """保存PDF报告"""
        if not filename.endswith('.pdf'):
            filename += '.pdf'
            
        pdf_bytes = self.generate()
        
        with open(filename, 'wb') as f:
            f.write(pdf_bytes)
            
        print(f"PDF报告已保存至: {filename}")

class MarkdownReport(ReportGenerator):
    """Markdown报告生成器"""
    
    def __init__(self, title: str = "分析报告"):
        super().__init__(title)
        
    def generate(self) -> str:
        """生成Markdown报告"""
        md_parts = []
        
        # 标题
        md_parts.append(f"# {self.title}\n")
        
        # 元数据
        md_parts.append("## 报告信息\n")
        md_parts.append(f"- **生成时间**: {self.metadata['generated_date']}")
        md_parts.append(f"- **作者**: {self.metadata['author']}")
        md_parts.append(f"- **版本**: {self.metadata['version']}\n")
        
        # 其他元数据
        for key, value in self.metadata.items():
            if key not in ['generated_date', 'author', 'version']:
                md_parts.append(f"- **{key}**: {value}")
                
        md_parts.append("")
        
        # 目录
        if self.sections:
            md_parts.append("## 目录\n")
            for section in self.sections:
                if section['level'] == 1:
                    # 创建锚点（移除空格和特殊字符）
                    anchor = section['title'].lower().replace(' ', '-').replace('.', '')
                    md_parts.append(f"- [{section['title']}](#{anchor})")
                    
            md_parts.append("")
            
        # 章节
        for section in self.sections:
            if section['level'] == 1:
                md_parts.append(f"## {section['title']}\n")
            else:
                md_parts.append(f"### {section['title']}\n")
                
            md_parts.append(f"{section['content']}\n")
            
        # 表格
        for i, table in enumerate(self.tables):
            md_parts.append(f"### 表格 {i+1}: {table['caption']}\n")
            
            if isinstance(table['data'], pd.DataFrame):
                df = table['data']
                md_parts.append(df.to_markdown(index=False))
            else:
                md_parts.append(f"```\n{table['data']}\n```")
                
            md_parts.append("")
            
        # 图形占位符
        if self.figures:
            md_parts.append("## 图形\n")
            
            for i, fig_info in enumerate(self.figures):
                md_parts.append(f"### 图 {i+1}: {fig_info['caption']}\n")
                md_parts.append(f"![图 {i+1}](figure_{i+1}.png)\n")
                
        # 总结
        md_parts.append("## 总结\n")
        md_parts.append("报告生成完成。如有任何问题或建议，请联系系统管理员。\n")
        md_parts.append("**报告状态**: ✅ 生成成功")
        
        return '\n'.join(md_parts)
        
    def save(self, filename: str, save_figures: bool = True):
        """保存Markdown报告和图形"""
        if not filename.endswith('.md'):
            filename += '.md'
            
        # 生成Markdown内容
        md_content = self.generate()
        
        # 保存Markdown文件
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(md_content)
            
        # 保存图形
        if save_figures and self.figures:
            base_name = os.path.splitext(filename)[0]
            figures_dir = f"{base_name}_figures"
            os.makedirs(figures_dir, exist_ok=True)
            
            for i, fig_info in enumerate(self.figures):
                fig_path = os.path.join(figures_dir, f"figure_{i+1}.png")
                fig_info['figure'].savefig(fig_path, dpi=150, bbox_inches='tight')
                
        print(f"Markdown报告已保存至: {filename}")

def create_performance_report(simulation_results: Dict, 
                            metrics: Dict,
                            output_format: str = 'html') -> str:
    """
    创建性能报告
    
    Args:
        simulation_results: 仿真结果
        metrics: 性能指标
        output_format: 输出格式 ('html', 'pdf', 'md')
        
    Returns:
        报告文件路径
    """
    # 选择报告生成器
    if output_format.lower() == 'html':
        report = HTMLReport(title="激光陀螺性能分析报告")
    elif output_format.lower() == 'pdf':
        report = PDFReport(title="激光陀螺性能分析报告")
    elif output_format.lower() == 'md':
        report = MarkdownReport(title="激光陀螺性能分析报告")
    else:
        raise ValueError(f"不支持的输出格式: {output_format}")
        
    # 添加元数据
    report.add_metadata('仿真类型', '系统级性能分析')
    report.add_metadata('仿真时长', f"{simulation_results.get('duration', 0):.2f}秒")
    report.add_metadata('采样率', f"{simulation_results.get('sample_rate', 0):.2e} Hz")
    
    # 添加性能指标章节
    report.add_section("性能指标", "本章节展示系统的主要性能指标。")
    
    # 创建性能指标表格
    metrics_df = pd.DataFrame([metrics])
    report.add_table(metrics_df, "性能指标汇总")
    
    # 添加仿真结果章节
    if 'time' in simulation_results and 'signals' in simulation_results:
        report.add_section("仿真结果", "本章节展示详细的仿真结果。")
        
        # 创建信号统计表格
        signal_stats = []
        for name, signal in simulation_results['signals'].items():
            signal_stats.append({
                '信号名称': name,
                '均值': np.mean(signal),
                '标准差': np.std(signal),
                '最小值': np.min(signal),
                '最大值': np.max(signal),
                '动态范围(dB)': 20*np.log10(np.max(signal)/np.min(signal)) if np.min(signal) > 0 else np.inf
            })
            
        if signal_stats:
            stats_df = pd.DataFrame(signal_stats)
            report.add_table(stats_df, "信号统计")
            
        # 创建图形
        fig, axes = plt.subplots(2, 1, figsize=(10, 8))
        
        # 时域图
        time = simulation_results['time']
        ax1 = axes[0]
        for i, (name, signal) in enumerate(simulation_results['signals'].items()):
            if i < 5:  # 只显示前5个信号
                ax1.plot(time, signal, label=name, alpha=0.7)
        ax1.set_xlabel('时间 (s)')
        ax1.set_ylabel('幅度')
        ax1.set_title('时域信号')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # 频域图
        ax2 = axes[1]
        for i, (name, signal) in enumerate(simulation_results['signals'].items()):
            if i < 3:  # 只显示前3个信号
                fft_result = np.fft.fft(signal)
                freqs = np.fft.fftfreq(len(signal), time[1]-time[0])
                magnitude = np.abs(fft_result)
                
                # 只显示正频率
                pos_mask = freqs > 0
                ax2.semilogy(freqs[pos_mask], magnitude[pos_mask], label=name, alpha=0.7)
                
        ax2.set_xlabel('频率 (Hz)')
        ax2.set_ylabel('幅度')
        ax2.set_title('频域分析')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        fig.tight_layout()
        report.add_figure(fig, "仿真结果可视化")
        
    # 添加分析章节
    report.add_section("分析总结", """
    基于以上仿真结果和分析，可以得出以下结论：
    
    1. 系统性能满足/不满足设计规格
    2. 主要性能瓶颈是...
    3. 建议优化方向...
    """)
    
    # 生成报告
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"performance_report_{timestamp}"
    
    if output_format.lower() == 'html':
        filename += '.html'
    elif output_format.lower() == 'pdf':
        filename += '.pdf'
    elif output_format.lower() == 'md':
        filename += '.md'
        
    report.save(filename)
    
    return filename