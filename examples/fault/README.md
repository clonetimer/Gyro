# FMEA故障仿真示例

本目录包含激光陀螺FMEA（故障模式与影响分析）的仿真示例脚本，用于模拟激光陀螺系统在各种故障条件下的行为和性能表现。

## 功能说明

`fmeca_simulation.py`脚本实现了以下功能：

1. **故障定义**：基于FMECA文档定义了6种典型故障模式
2. **故障注入**：支持在仿真过程中注入各种故障，包括谐振腔故障和控制系统故障
3. **正常与故障对比**：同时运行正常操作和故障操作，进行对比分析
4. **性能指标计算**：计算并分析故障对系统性能的影响程度
5. **可视化结果**：生成6个面板的对比图表，直观展示故障影响
6. **自动报告生成**：生成详细的故障仿真报告，包含故障信息、仿真参数、性能指标比较和建议措施

### 脚本局限性

- 目前只实现了FMECA文档中27种故障模式中的6种
- 故障注入逻辑主要针对谐振腔和控制系统，其他故障模式的仿真需要进一步扩展
- 部分故障参数虽然定义了，但实际影响程度可能需要进一步调整

### 功能特点

- **可配置性**：支持通过命令行参数指定故障ID、运行模式和结果保存目录
- **可扩展性**：易于添加新的故障模式和故障注入逻辑
- **可视化结果**：生成直观的对比图表，便于理解故障影响
- **自动报告生成**：生成详细的仿真报告，便于分析和存档
- **性能指标分析**：自动计算故障对系统性能的影响程度

## 支持的故障模式

| 故障ID | 故障名称 | 故障部位 | 影响程度 |
|--------|----------|----------|----------|
| 001    | 激光陀螺仪无光故障 | 陀螺本体 | II |
| 002    | 反射镜损耗增大 | 陀螺本体 | II |
| 003    | 光电管异常 | 陀螺本体 | I |
| 004    | 稳频控制异常 | 控制电路 | II |
| 005    | 抖动控制异常 | 控制电路 | III |
| 006    | 前放电路故障 | 控制电路 | II |

## 使用方法

### 1. 查看可用故障

```bash
# 在项目根目录运行
python examples/case_studies/fmeca_simulation.py
```

### 2. 运行单个故障仿真

```bash
# 在项目根目录运行
python examples/case_studies/fmeca_simulation.py --fault-id 001
```

### 3. 运行所有故障仿真

```bash
# 在项目根目录运行
python examples/case_studies/fmeca_simulation.py --all
```

### 4. 保存结果到指定目录

```bash
# 在项目根目录运行
python examples/case_studies/fmeca_simulation.py --all --save-dir results/fmeca
```

## 输出结果

1. **控制台输出**：显示仿真进度和关键结果
2. **可视化图表**：生成6个面板的对比图表，包括：
   - 旋转速率比较
   - 拍频信号比较
   - 累积相位比较
   - 相位差
   - 性能指标退化
   - 故障信息
3. **仿真报告**：详细的故障仿真报告，包括：
   - 故障信息
   - 仿真参数
   - 性能指标比较
   - 故障影响分析
   - 建议措施

## 脚本结构

```
fmeca_simulation.py
├── FMECAFault  # FMEA故障定义数据类
├── SimulationResult  # 仿真结果数据类
└── FMECASimulator  # FMEA仿真器类
    ├── _define_faults  # 定义故障模式
    ├── _create_faulty_cavity  # 创建故障谐振腔
    ├── _create_faulty_control_system  # 创建故障控制系统
    ├── simulate_normal_operation  # 模拟正常操作
    ├── simulate_fault_operation  # 模拟故障操作
    ├── run_simulation  # 运行单个故障仿真
    ├── visualize_results  # 可视化仿真结果
    └── generate_report  # 生成仿真报告
```

## 扩展指南

### 添加新的故障模式

1. 在`_define_faults`方法中添加新的`FMECAFault`实例
2. 定义故障参数和测试参数
3. 在适当的故障注入方法中实现故障逻辑

### 自定义故障注入逻辑

1. 在`simulate_fault_operation`方法中添加新的故障注入逻辑
2. 实现自定义的故障参数处理

### 扩展性能指标

1. 在`_calculate_fault_metrics`方法中添加新的性能指标计算
2. 在可视化和报告生成中添加相应的处理逻辑

## 依赖说明

- numpy
- matplotlib
- scipy
- 激光陀螺仿真框架核心模块

## 运行环境

- Python 3.10+
- 建议在虚拟环境中运行

## 示例运行

### 运行单个故障仿真

```bash
python examples/case_studies/fmeca_simulation.py --fault-id 001 --save-dir results/fmeca
```

### 运行所有故障仿真

```bash
python examples/case_studies/fmeca_simulation.py --all --save-dir results/fmeca
```

## 结果查看

运行完成后，结果将保存到指定的保存目录中，包括：

- 可视化图表（PNG文件）
- 仿真报告（TXT文件）

您可以使用图像查看器查看图表，使用文本编辑器查看报告。

## 注意事项

1. 运行所有故障仿真可能需要较长时间
2. 建议先运行单个故障仿真，确认环境配置正确
3. 结果目录会自动创建，无需手动创建
4. 仿真参数可以根据需要调整

## 联系方式

如有问题或建议，请联系激光陀螺仿真框架开发团队。