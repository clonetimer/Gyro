# Gyro Workbench R1 — Windows / Flet 实机验收记录表

> 本表用于用户目标 Windows 设备的人工验收。GitHub Windows runner 的性能矩阵不能代替本机 Flet 浏览器交互验收。未执行的项目必须标记为 NOT RUN，不得预填 PASS。

## 1. 验收环境

| 项目 | 记录 |
|---|---|
| Windows 版本 / Build | 待填写 |
| CPU / 内存 | 待填写 |
| Python 版本 | 待填写（建议 Python 3.11） |
| Git commit | 待填写 |
| 浏览器 / 版本 | 待填写 |
| 显示分辨率 / 缩放 | 待填写 |
| 验收日期 | 待填写 |
| 验收人 | 待填写 |

## 2. 启动与入口

在仓库根目录执行：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python run_workbench.py
```

浏览器访问 `http://127.0.0.1:8000`。

| ID | 检查项 | 预期结果 | 结果 |
|---|---|---|---|
| W01 | 依赖安装 | 无未解决依赖错误 | NOT RUN |
| W02 | 启动入口 | 命令正常退出到服务运行状态，无导入循环/路径错误 | NOT RUN |
| W03 | 浏览器访问 | 工作台页面正常显示，无空白页/控制台致命错误 | NOT RUN |
| W04 | 页面导航 | 配置、监控、分析、回放、设备示意标签可切换 | NOT RUN |
| W05 | 设备示意 | 环形谐振腔、顺/逆时针光路和部件说明可见 | NOT RUN |

## 3. 仿真运行

先使用默认配置或低采样规模进行首轮测试。建议先设置 duration=1 s、sample_rate=10 kHz；不要直接用最大采样数做首次启动测试。

| ID | 模式 / 操作 | 预期结果 | 结果 |
|---|---|---|---|
| S01 | 快速仿真，正常工况 | 执行完成；结果来自系统仿真内核；历史记录状态 completed | NOT RUN |
| S02 | 实时展示（批量计算后回放） | 先完成批量计算，再按真实 time 轴回放；速度 0.5×/1×/2×/5×可切换 | NOT RUN |
| S03 | 分步仿真，step profile | 按块推进；进度对应已处理样本数；波形逐块刷新 | NOT RUN |
| S04 | 分步仿真，sine profile | 按块推进；同 seed 重复运行结果可复现 | NOT RUN |
| S05 | 分步仿真，ramp profile | 按块推进；时间轴和样本数完整 | NOT RUN |
| S06 | 分步仿真，random profile | 应明确提示暂不支持分步分块输入；不得静默切换算法或伪造结果 | NOT RUN |
| S07 | 分步运行中暂停/恢复 | 在当前 chunk 完成后暂停；恢复后继续同一会话 | NOT RUN |
| S08 | 分步运行中停止 | 在 chunk 边界取消；状态为 cancelled，不登记为完整 completed 结果 | NOT RUN |
| S09 | 连续快速重复点击开始 | 不创建多个仿真 worker；界面明确提示或拒绝重复启动 | NOT RUN |

说明：
- “实时展示”是批量计算完成后的时间同步回放，不是在线求解。
- 分步模式暂停/停止为块边界协作式操作，不是硬实时中断。
- 当前分步稳频/抖动控制尚未标定，不得将 surrogate 输出解释为整机已标定闭环性能。
- random profile 使用整段滤波路径，保留快速批量模式；分步模式目前只支持 step/sine/ramp。

## 4. 历史、回放和导出

| ID | 操作 | 预期结果 | 结果 |
|---|---|---|---|
| H01 | 刷新历史记录 | 新实验出现，时间/模式/状态/seed正确 | NOT RUN |
| H02 | 查看历史详情 | run_id、配置、统计摘要、工件路径与状态一致 | NOT RUN |
| H03 | 状态/模式/关键字筛选 | 结果与筛选条件一致 | NOT RUN |
| H04 | 加载历史结果 | 只加载具有完整工件的 completed 记录；波形与原实验一致 | NOT RUN |
| H05 | 加载窗口（100k样本或更小） | 显示窗口范围、总样本数和降采样点数；窗口外分块不应被读取 | NOT RUN |
| H06 | 峰值保持预览 | 窄脉冲/尖峰可在 minmax 预览中保留；科研分析仍使用原始数据 | NOT RUN |
| H07 | 导出 CSV | 行数、时间轴、通道长度正确；UTF-8 BOM 可正常打开 | NOT RUN |
| H08 | A/B 工况摘要对比 | 只比较双方共有指标；缺失项不补零 | NOT RUN |
| H09 | 删除历史记录 | 只删除 Gyro 管理目录内对应工件和记录；不影响目录外文件 | NOT RUN |

## 5. 稳定性与异常恢复

| ID | 操作 | 预期结果 | 结果 |
|---|---|---|---|
| R01 | 连续执行 10 次小规模实验 | 无线程残留、历史错串或 UI 状态卡死 | NOT RUN |
| R02 | 分步运行时关闭浏览器标签页 | 后端行为可解释；重新打开页面后无虚假运行状态 | NOT RUN |
| R03 | 分步运行时强制终止 Python 进程 | 不将部分 chunks/无 manifest 工件误标为 completed；记录异常情况 | NOT RUN |
| R04 | 重启工作台 | 历史数据库可重新打开；已完成实验仍可回放 | NOT RUN |
| R05 | 长记录运行（至少 2M 样本） | 无崩溃；RSS/耗时与独立 benchmark 的差异有记录 | NOT RUN |

## 6. 性能复测命令

在同一台 Windows 设备、同一 Python 环境中，每条命令单独运行，避免进程高水位相互影响：

```powershell
python scripts/benchmark_incremental_memory.py --samples 2000000 --chunk-size 10000 --fault detector_noise --report-json benchmark-results/2m-10k.json
python scripts/benchmark_incremental_memory.py --samples 2000000 --chunk-size 50000 --fault detector_noise --report-json benchmark-results/2m-50k.json
python scripts/benchmark_incremental_memory.py --samples 2000000 --chunk-size 100000 --fault detector_noise --report-json benchmark-results/2m-100k.json
python scripts/benchmark_incremental_memory.py --samples 5000000 --chunk-size 50000 --fault detector_noise --report-json benchmark-results/5m-50k.json
```

性能结果需同时记录：
- peak RSS / native peak working set；
- RSS after chunk write / after bounded replay；
- compute / chunk write / manifest / replay elapsed；
- artifact size、samples/s、chunk_size、seed、profile、fault；
- Windows 版本、Python、NumPy、psutil 版本。

## 7. 验收结论

| 结论 | 填写 |
|---|---|
| 启动与页面导航 | NOT RUN |
| 快速仿真 | NOT RUN |
| 实时展示 | NOT RUN |
| 分步运行/暂停/恢复/取消 | NOT RUN |
| 历史/窗口回放/CSV | NOT RUN |
| 连续运行稳定性 | NOT RUN |
| 目标设备长记录性能 | NOT RUN |
| 阻断问题与复现步骤 | 待填写 |
| 证据目录（截图、日志、JSON） | 待填写 |

**总体验收状态：NOT RUN。** 只有所有阻断项关闭并附上截图、日志和 benchmark JSON 后，才能将 P6.5 登记为 PASS。
