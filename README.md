# 激光陀螺控制电路建模框架

## 概述
这是一个完全基于Python的激光陀螺控制电路层级化建模框架。框架支持从系统级到电路级的全流程建模，特别关注运放精度对系统性能的影响。

## 主要特性
- 多层次建模：系统级、电路级、器件级
- 高精度运放模型（包含非理想特性）
- 自动误差预算分配与分析
- 噪声分析、蒙特卡洛仿真、灵敏度分析
- 交互式可视化与报告生成

## 安装
```bash
pip install -r requirements.txt
```

## 快速开始
```python
from src.system_level.system_simulator import LaserGyroSimulator
sim = LaserGyroSimulator()
results = sim.run_simulation()
```

## 项目结构
详见项目结构文档。

## 许可证
MIT License
