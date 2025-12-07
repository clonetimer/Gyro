# visualization 模块说明

## 1. 模块概述

`visualization` 模块是激光陀螺设计与仿真项目的数据可视化和报告生成核心，提供了从基本图表绘制到完整报告生成的功能。该模块为项目中的其他模块提供了强大的可视化支持，帮助工程师直观地理解仿真结果和设计参数。

## 2. 文件清单及说明

### 2.1 __init__.py

**功能描述**：模块初始化文件，定义了模块的导出接口和版本信息。

**核心内容**：
- 定义 `__all__` 列表，指定可导出的类和函数
- 导入并暴露主要可视化工具和报告生成器
- 定义模块版本和元数据

**导出接口**：
```python
__all__ = [
    'PlotUtils',
    'Dashboard',
    'HTMLReport',
    'MarkdownReport',
    'generate_report',
    'plot_frequency_response',
    'plot_noise_spectrum',
    'plot_time_domain_signal',
    'plot_phase_margin',
    'plot_sensitivity_analysis'
]
```

### 2.2 dashboard.py

**功能描述**：可视化仪表盘，用于创建交互式数据可视化界面。

**核心类**：
- `Dashboard`：仪表盘主类
- `InteractivePlot`：交互式图表类
- `DataPanel`：数据面板类
- `ControlPanel`：控制面板类

**核心功能**：
- 交互式图表创建
- 实时数据更新
- 多图表布局管理
- 用户交互控制
- 数据筛选和缩放

**关键技术点**：
- 基于web的交互式可视化
- 响应式设计
- 实时数据处理
- 事件驱动编程

**依赖关系**：
- `dash`：交互式仪表盘框架
- `plotly`：交互式图表库
- `flask`：web服务器
- `numpy`：数值计算

### 2.3 plot_utils.py

**功能描述**：绘图工具函数，提供各种图表绘制支持。

**核心功能**：
- 基本图表绘制（线图、柱状图、散点图等）
- 专业图表绘制（波特图、频谱图、相位图等）
- 图表样式定制
- 多图表布局
- 图表导出（PNG、PDF、SVG等格式）

**关键技术点**：
- matplotlib库的高级应用
- 图表样式设计
- 专业图表算法
- 高效绘图技术

**依赖关系**：
- `matplotlib`：图表绘制
- `numpy`：数值计算
- `scipy.signal`：信号处理

### 2.4 report_generator.py

**功能描述**：报告生成器，用于生成各种格式的设计报告。

**核心类**：
- `ReportGenerator`：报告生成器基类
- `HTMLReport`：HTML格式报告生成器
- `MarkdownReport`：Markdown格式报告生成器
- `PDFReport`：PDF格式报告生成器

**核心功能**：
- 多格式报告生成（HTML、Markdown、PDF）
- 报告模板管理
- 数据可视化集成
- 报告自动生成
- 报告导出和分享

**关键技术点**：
- 模板引擎应用
- 多格式文档生成
- 数据可视化集成
- 报告自动化

**依赖关系**：
- `jinja2`：模板引擎
- `markdown`：Markdown解析
- `weasyprint`：HTML到PDF转换
- `matplotlib`：图表绘制

## 3. 核心类与函数说明

### 3.1 PlotUtils 类

**功能**：绘图工具类，提供各种专业图表绘制方法。

**关键方法**：
- `plot_frequency_response()`：绘制频率响应曲线
- `plot_noise_spectrum()`：绘制噪声频谱
- `plot_time_domain_signal()`：绘制时域信号
- `plot_phase_margin()`：绘制相位裕度
- `plot_bode_diagram()`：绘制波特图
- `plot_sensitivity_analysis()`：绘制灵敏度分析图

**使用示例**：
```python
from src.visualization.plot_utils import PlotUtils
import numpy as np

# 创建PlotUtils实例
plotter = PlotUtils()

# 生成测试数据
t = np.linspace(0, 1, 1000)
signal = np.sin(2 * np.pi * 10 * t) + 0.1 * np.random.randn(1000)

# 绘制时域信号
plotter.plot_time_domain_signal(t, signal, title='测试信号', xlabel='时间 (s)', ylabel='振幅')

# 绘制频谱
plotter.plot_noise_spectrum(signal, sampling_rate=1000, title='信号频谱')
```

### 3.2 HTMLReport 类

**功能**：HTML格式报告生成器，用于生成美观的HTML报告。

**关键方法**：
- `add_section()`：添加报告章节
- `add_plot()`：添加图表
- `add_table()`：添加表格
- `add_text()`：添加文本内容
- `generate()`：生成最终报告

**使用示例**：
```python
from src.visualization.report_generator import HTMLReport
from src.visualization.plot_utils import PlotUtils
import numpy as np

# 创建报告生成器
report = HTMLReport(title='激光陀螺设计报告')
plotter = PlotUtils()

# 添加标题和简介
report.add_section('项目概述', level=1)
report.add_text('本报告介绍了激光陀螺的设计和仿真结果...')

# 生成测试数据
t = np.linspace(0, 1, 1000)
signal = np.sin(2 * np.pi * 10 * t)

# 添加图表
fig = plotter.plot_time_domain_signal(t, signal, show=False)
report.add_plot(fig, caption='时域信号示例')

# 生成报告
report.generate('laser_gyro_report.html')
```

### 3.3 Dashboard 类

**功能**：交互式仪表盘，用于创建实时数据可视化界面。

**关键方法**：
- `add_plot()`：添加交互式图表
- `add_control()`：添加控制组件
- `update_data()`：更新数据
- `run_server()`：启动web服务器

**使用示例**：
```python
from src.visualization.dashboard import Dashboard
import numpy as np

# 创建仪表盘
dashboard = Dashboard(title='激光陀螺实时监控')

# 生成初始数据
t = np.linspace(0, 1, 1000)
signal = np.sin(2 * np.pi * 10 * t)

# 添加图表
dashboard.add_plot(
    plot_type='line',
    x_data=t,
    y_data=signal,
    title='实时信号',
    x_label='时间 (s)',
    y_label='振幅'
)

# 添加控制组件
dashboard.add_control(
    control_type='slider',
    label='频率',
    min_val=1,
    max_val=100,
    default_val=10,
    callback=update_frequency
)

# 启动服务器
dashboard.run_server(port=8050)
```

## 4. 模块使用流程

### 4.1 图表绘制流程

1. **创建PlotUtils实例**：初始化绘图工具
2. **准备数据**：获取或生成需要绘制的数据
3. **选择图表类型**：根据数据类型选择合适的图表
4. **绘制图表**：调用相应的绘图方法
5. **定制样式**：调整图表样式和布局
6. **导出图表**：保存或导出图表

### 4.2 报告生成流程

1. **选择报告类型**：选择HTML、Markdown或PDF格式
2. **创建报告生成器**：初始化报告生成器实例
3. **添加内容**：添加章节、文本、图表和表格
4. **定制样式**：调整报告样式和布局
5. **生成报告**：生成最终报告文件
6. **分享报告**：分享或发布生成的报告

### 4.3 仪表盘创建流程

1. **创建Dashboard实例**：初始化仪表盘
2. **设计布局**：规划仪表盘布局和组件
3. **添加图表**：添加各种交互式图表
4. **添加控件**：添加用户交互控件
5. **实现回调**：实现控件的回调函数
6. **启动服务器**：启动web服务器并访问仪表盘

## 5. 依赖关系

```
visualization/
├── __init__.py              # 模块初始化
├── dashboard.py            # 可视化仪表盘
├── plot_utils.py           # 绘图工具函数
└── report_generator.py     # 报告生成器
    └── 依赖: matplotlib, numpy, dash, plotly, jinja2
```

## 6. 注意事项

1. **图表性能**：对于大规模数据，建议使用高效的绘图方法或数据采样技术

2. **报告样式**：可以通过修改模板文件来自定义报告样式

3. **仪表盘部署**：生产环境部署时，建议使用专业的web服务器

4. **依赖版本**：不同版本的依赖库可能导致图表样式或功能差异

5. **跨平台兼容性**：生成的报告和图表应考虑跨平台兼容性

6. **版本兼容性**：该模块与 Python 3.8+ 兼容，依赖库版本请参考项目根目录下的 `requirements.txt`

## 7. 扩展建议

- 添加更多专业图表类型
- 实现3D可视化支持
- 添加机器学习结果可视化
- 实现实时数据流式可视化
- 添加报告模板库
- 实现报告的协作编辑功能

## 8. 使用示例

### 8.1 波特图绘制示例

```python
#!/usr/bin/env python3
"""
波特图绘制示例
"""

from src.visualization.plot_utils import PlotUtils
import numpy as np
from scipy import signal

# 创建PlotUtils实例
plotter = PlotUtils()

# 定义传递函数
# 例如：跨阻放大器的传递函数
Rf = 100e3       # 100kΩ
Cf = 10e-12      # 10pF
GBW = 18e6       # 18MHz

# 创建传递函数
num = [Rf]
den = [Cf * (1/(2*np.pi*GBW)) * Rf, Cf * Rf, 1]

# 生成频率响应
w, mag, phase = signal.bode((num, den))

# 绘制波特图
plotter.plot_bode_diagram(
    w=w,
    mag=mag,
    phase=phase,
    title='跨阻放大器波特图',
    xlabel='频率 (Hz)',
    ylabel_mag='增益 (dB)',
    ylabel_phase='相位 (度)',
    grid=True,
    show=True
)

print("波特图绘制完成!")
```

### 8.2 HTML报告生成示例

```python
#!/usr/bin/env python3
"""
HTML报告生成示例
"""

from src.visualization.report_generator import HTMLReport
from src.visualization.plot_utils import PlotUtils
import numpy as np

# 创建报告生成器
report = HTMLReport(
    title='激光陀螺设计报告',
    author='激光陀螺设计团队',
    date='2024-01-15',
    version='1.0'
)

# 创建绘图工具
plotter = PlotUtils()

# 1. 添加封面
report.add_cover(
    title='激光陀螺设计报告',
    subtitle='高精度环形激光陀螺设计与仿真',
    author='激光陀螺设计团队',
    date='2024-01-15',
    logo='https://example.com/logo.png'
)

# 2. 添加目录
report.add_table_of_contents()

# 3. 添加项目概述
report.add_section('1. 项目概述', level=1)
report.add_text('''
本报告介绍了高精度环形激光陀螺的设计与仿真结果。
激光陀螺是一种基于Sagnac效应的惯性传感器，具有高精度、高可靠性等优点。
''')

# 4. 添加设计参数
report.add_section('2. 设计参数', level=1)

# 添加参数表格
params_table = {
    '参数名称': ['环形面积', '激光波长', '运放型号', '反馈电阻', '反馈电容'],
    '数值': ['0.1 m²', '1064 nm', 'ADA4625', '100 kΩ', '10 pF'],
    '单位': ['m²', 'nm', '-', 'Ω', 'F'],
    '说明': ['环形谐振腔面积', '激光波长', '运算放大器型号', '跨阻放大器反馈电阻', '跨阻放大器反馈电容']
}
report.add_table(params_table, title='激光陀螺关键设计参数')

# 5. 添加仿真结果
report.add_section('3. 仿真结果', level=1)

# 生成测试数据
freq = np.linspace(1e3, 1e6, 1000)
gain = 20 * np.log10(1 / (1 + (freq / 50e3)**2))
phase = -np.arctan2(freq, 50e3) * 180 / np.pi

# 绘制频率响应图
fig_freq = plotter.plot_frequency_response(
    freq=freq,
    gain=gain,
    phase=phase,
    title='跨阻放大器频率响应',
    show=False
)
report.add_plot(fig_freq, caption='图1: 跨阻放大器频率响应曲线')

# 6. 添加结论和建议
report.add_section('4. 结论和建议', level=1)
report.add_text('''
通过仿真分析，我们验证了设计方案的可行性。
建议在实际实现中注意以下几点：
1. 优化电路板布局，减小寄生电容
2. 采用温度补偿措施，减小温度漂移
3. 增加电磁屏蔽，减小外部干扰
4. 进行长期稳定性测试
''')

# 7. 生成报告
report_file = 'laser_gyro_report.html'
report.generate(report_file)

print(f"HTML报告已生成: {report_file}")
print(f"报告可以通过浏览器打开查看")
```

---

通过 `visualization` 模块，可以高效地创建各种专业图表、生成多格式报告和交互式仪表盘。该模块为激光陀螺设计提供了强大的可视化支持，帮助工程师更好地理解设计结果和优化方案。