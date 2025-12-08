# scripts 文件夹说明

## 1. 文件夹概述

`scripts` 文件夹包含了激光陀螺设计和分析的核心脚本工具集，提供了从运放比较、系统分析到报告生成的完整工作流程支持。这些脚本可以独立运行，也可以作为自动化设计流程的组成部分，帮助工程师快速评估设计方案、优化参数和生成专业报告。

## 2. 文件清单及说明

### 2.1 compare_opamps.py

**功能描述**：比较不同运放在激光陀螺电路中的性能，包括噪声特性、失调性能和跨阻放大器性能。

**实现逻辑**：
- 定义多种运放候选参数
- 使用 `OpAmpComparator` 类进行性能比较
- 计算噪声性能、失调性能和跨阻放大器性能
- 生成综合评分并绘制比较图表

**关键技术点**：
- 运放噪声模型比较
- 温度特性分析
- 跨阻放大器性能评估
- 可视化比较图表生成

**依赖关系**：
- `numpy`：数值计算
- `matplotlib`：图表绘制
- `src.circuit_level.opamp_models`：运放模型定义
- `src.circuit_level.transimpedance`：跨阻放大器设计

### 2.2 generate_report.py

**功能描述**：生成激光陀螺设计的综合报告，包括误差预算分析、蒙特卡洛分析和优化结果。

**实现逻辑**：
- 加载系统规格和组件参数
- 运行误差预算分析
- 执行蒙特卡洛分析
- 进行优化分析
- 生成HTML、PDF和JSON格式的报告

**关键技术点**：
- 报告模板设计
- 多格式报告生成
- 数据可视化集成
- 结果导出与存档

**依赖关系**：
- `numpy`：数值计算
- `json`/`yaml`：配置文件处理
- `src.system_level.error_budget`：误差预算分析
- `src.visualization.report_generator`：报告生成器
- `src.simulation.monte_carlo`：蒙特卡洛分析
- `src.simulation.optimizer`：优化器

### 2.3 optimize_design.py

**功能描述**：对激光陀螺电路进行参数优化，平衡性能、噪声和成本。

**实现逻辑**：
- 定义目标函数，综合考虑相位裕度、噪声和成本
- 使用差分进化算法进行全局优化
- 约束优化变量范围
- 返回最优设计参数

**关键技术点**：
- 多目标优化算法
- 电路性能建模
- 成本效益分析
- 并行计算支持

**依赖关系**：
- `numpy`：数值计算
- `scipy.optimize`：优化算法
- `concurrent.futures`：并行计算

### 2.4 run_system_analysis.py

**功能描述**：运行激光陀螺系统级分析，包括控制环路设计、运放选择和蒙特卡洛仿真。

**实现逻辑**：
- 配置系统规格参数
- 创建多个运放候选模型
- 构建跨阻放大器实例
- 运行蒙特卡洛分析
- 评估系统性能

**关键技术点**：
- 系统级建模
- 运放性能评估
- 统计分析
- 结果可视化

**依赖关系**：
- `numpy`：数值计算
- `matplotlib`：图表绘制
- `src.system_level.control_loops`：控制环路设计
- `src.circuit_level.opamp_models`：运放模型
- `src.simulation.monte_carlo`：蒙特卡洛分析

### 2.5 convert_docx_to_md.py

**功能描述**：将Word文档(.docx)转换为Markdown格式，支持表格和段落的转换。

**实现逻辑**：
- 读取Word文档内容
- 提取段落和表格元素
- 将表格转换为Markdown格式
- 保持文档的原始结构
- 生成Markdown文件

**关键技术点**：
- Word文档解析
- 表格结构转换
- 中文编码处理
- 文档结构保持

**依赖关系**：
- `python-docx`：Word文档处理
- `markdownify`：文本格式转换

## 3. 使用示例

### 3.1 比较运放性能

```bash
# 运行运放比较脚本
python scripts/compare_opamps.py
```

### 3.2 生成设计报告

```bash
# 生成设计报告
python scripts/generate_report.py
```

### 3.3 优化电路设计

```bash
# 运行设计优化
python scripts/optimize_design.py
```

### 3.4 执行系统分析

```bash
# 运行系统级分析
python scripts/run_system_analysis.py
```

### 3.5 转换文档格式

```bash
# 转换指定的Word文档
python scripts/convert_docx_to_md.py <文档路径>

# 转换默认的Fmeca文档
python scripts/convert_docx_to_md.py
```

## 4. 注意事项或已知限制

1. **执行环境要求**：
   - 所有脚本需要在项目根目录下执行，或确保正确设置了Python路径
   - 依赖库需要通过 `requirements.txt` 安装

2. **配置文件**：
   - 部分脚本依赖于 `config` 文件夹中的配置文件
   - 自定义配置时需保持文件格式一致

3. **性能考虑**：
   - 蒙特卡洛分析可能需要较长的计算时间
   - 建议根据实际需求调整仿真次数

4. **扩展建议**：
   - 可以根据需要添加更多运放模型到比较列表
   - 可以扩展优化目标函数，添加更多性能指标
   - 报告模板可以根据项目需求自定义修改
   - 文档转换脚本可以扩展支持更多格式和复杂文档结构

5. **版本兼容性**：
   - 脚本使用Python 3.8+语法
   - 依赖库版本请参考 `requirements.txt`

## 5. 扩展建议

- 添加更多电路拓扑的优化支持
- 集成更多器件模型库
- 实现自动化的设计验证流程
- 添加与CAD工具的接口支持

---

通过使用这些脚本工具，可以显著提高激光陀螺设计的效率和准确性，帮助工程师快速评估不同设计方案的优劣，优化关键参数，并生成专业的设计报告。