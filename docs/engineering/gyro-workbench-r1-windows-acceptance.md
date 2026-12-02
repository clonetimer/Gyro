# Gyro Workbench R1 — Windows 目标设备人工验收记录表

> 本清单用于用户目标 Windows 设备的真实人工验收。GitHub Windows runner、API 自动化和 Playwright CI 均不能代替目标设备验收。未执行项目必须保持 `NOT RUN`，不得预填 PASS。

## 1. 验收环境

| 项目 | 记录 |
|---|---|
| Windows 版本 / Build | 待填写 |
| CPU / 内存 | 待填写 |
| Python 版本 | 待填写（建议 Python 3.11） |
| Git commit | 待填写 |
| 浏览器 / 版本 | 待填写 |
| 显示分辨率 / 缩放 | 待填写 |
| 验收日期 / 验收人 | 待填写 |

## 2. 启动与页面

使用 CI 验收包中的固定 `.workbench/uv.lock`，在仓库根目录执行：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\install_gyro_windows.ps1
.\scripts\start_gyro_workbench_windows.ps1
```

安装脚本会检查/安装 `uv`，并通过 `uv sync --locked --python 3.11` 创建可复现环境。默认访问 `http://127.0.0.1:8000`。不要再用 `pip install -r requirements.txt` 为 R1 Web 工作台安装依赖。

| ID | 检查项 | 预期结果 | 结果 |
|---|---|---|---|
| W01 | 依赖安装 | 无未解决依赖错误；不需要安装 Flet | NOT RUN |
| W02 | 规范入口 | `python run_web_workbench.py` 正常启动 FastAPI 服务 | NOT RUN |
| W03 | 浏览器访问 | 页面正常显示，无空白页或致命控制台错误 | NOT RUN |
| W04 | 页面导航 | 仿真实验、设备结构、工况对比、实验历史、数据分析均可切换 | NOT RUN |
| W05 | WebSocket | 连接状态正确；断开后状态提示可理解 | NOT RUN |

## 3. 仿真操作闭环

首轮使用小规模配置，例如 duration=1 s、sample_rate=10 kHz。

| ID | 模式 / 操作 | 预期结果 | 结果 |
|---|---|---|---|
| S01 | 快速仿真 | 真实系统模型执行完成，历史状态为 completed | NOT RUN |
| S02 | 计算后时间同步回放 | 先完成真实计算，再按仿真时间轴展示；0.5×/1×/2×/5×可切换 | NOT RUN |
| S03 | 分步 step 输入 | 按 chunk 推进，进度对应已处理样本数 | NOT RUN |
| S04 | 分步 sine 输入 | 按 chunk 推进；同 seed 可复现 | NOT RUN |
| S05 | 分步 ramp 输入 | 时间轴和样本数完整 | NOT RUN |
| S06 | 分步 random 输入 | 明确提示当前不支持，不得静默替换算法 | NOT RUN |
| S07 | 分步暂停/恢复 | 在 chunk 边界暂停，恢复后继续同一会话 | NOT RUN |
| S08 | 分步停止 | 在 chunk 边界取消，记录状态为 cancelled | NOT RUN |
| S09 | 连续重复点击开始 | 不创建多个 worker；界面拒绝重复启动 | NOT RUN |
| S10 | 运行中切换模式/改配置 | 控件按运行状态禁用，避免状态错乱 | NOT RUN |

说明：回放模式不是在线积分；分步控制不是硬实时中断。分步控制环尚未完成整机标定，不得将 surrogate 输出解释为已标定整机性能。

## 4. 历史、分析与导出

| ID | 操作 | 预期结果 | 结果 |
|---|---|---|---|
| H01 | 刷新历史 | 新实验记录出现，模式、状态、样本数正确 | NOT RUN |
| H02 | 查看详情 | run_id、配置、摘要和工件信息一致 | NOT RUN |
| H03 | 状态/模式/关键字筛选 | 结果符合筛选条件 | NOT RUN |
| H04 | 加载历史结果 | 仅加载有完整工件的 completed 记录 | NOT RUN |
| H05 | 加载窗口 | 显示窗口范围、总样本数和预览点数 | NOT RUN |
| H06 | 峰值保持预览 | 窄脉冲/尖峰在 minmax 预览中保留 | NOT RUN |
| H07 | 导出 CSV | 时间轴、行数、通道长度正确，Excel 可正常打开 | NOT RUN |
| H08 | A/B 对比 | 只比较双方共有指标；不对缺失项补零 | NOT RUN |
| H09 | 下载 TXT 报告 | 文件可打开，配置/结果/限制说明完整 | NOT RUN |
| H10 | 时域/频域/Allan/噪声分析 | 分析使用原始选定窗口，不使用图表降采样数据 | NOT RUN |
| H11 | 删除历史记录 | 仅删除 Gyro 管理目录内关联记录和工件 | NOT RUN |

## 5. 稳定性与异常恢复

| ID | 操作 | 预期结果 | 结果 |
|---|---|---|---|
| R01 | 连续执行 10 次小规模实验 | 无线程残留、历史串线或 UI 卡死 | NOT RUN |
| R02 | 分步运行时关闭浏览器标签 | 后端行为可解释；重开页面不显示虚假运行状态 | NOT RUN |
| R03 | 分步运行时强制结束 Python 进程 | 部分 chunk 不得误标 completed；无效工件可识别 | NOT RUN |
| R04 | 重启工作台 | SQLite 历史可重新读取，已完成实验仍可回放 | NOT RUN |
| R05 | 运行至少 2M 样本 | 无崩溃；记录 RSS、耗时与工件大小 | NOT RUN |

## 6. 目标设备性能复测

每条命令单独运行，避免进程高水位互相影响：

```powershell
python scripts/benchmark_incremental_memory.py --samples 2000000 --chunk-size 10000 --fault detector_noise --report-json benchmark-results/2m-10k.json
python scripts/benchmark_incremental_memory.py --samples 2000000 --chunk-size 50000 --fault detector_noise --report-json benchmark-results/2m-50k.json
python scripts/benchmark_incremental_memory.py --samples 2000000 --chunk-size 100000 --fault detector_noise --report-json benchmark-results/2m-100k.json
python scripts/benchmark_incremental_memory.py --samples 5000000 --chunk-size 50000 --fault detector_noise --report-json benchmark-results/5m-50k.json
```

记录 peak RSS / native peak working set、计算/写盘/回放耗时、samples/s、工件大小、chunk_size、seed、Python 与 NumPy 版本。

## 7. 验收结论

| 维度 | 结果 |
|---|---|
| 启动与页面导航 | NOT RUN |
| 快速仿真 | NOT RUN |
| 时间同步回放 | NOT RUN |
| 分步运行/暂停/恢复/取消 | NOT RUN |
| 历史/窗口回放/CSV | NOT RUN |
| 数据分析与报告下载 | NOT RUN |
| A/B 工况对比 | NOT RUN |
| 连续运行与异常恢复 | NOT RUN |
| 目标设备长记录性能 | NOT RUN |
| 阻断问题与复现步骤 | 待填写 |
| 证据目录（截图、日志、JSON） | 待填写 |

**总体验收状态：NOT RUN。** 只有完成目标设备操作并附上截图、日志和 benchmark JSON，才能登记 P6.5 PASS。

## 8. CI 测试版本获取与执行（推荐路径）

不要从开发机临时打包，也不要让验收人员自行挑选 commit。由 GitHub Actions 为固定 commit 构建 Windows 验收包。

1. 将待验收代码推送到 `feature/gyro-workbench-r1`；该分支 push 会自动触发 **Gyro Windows Acceptance Build**。
2. 打开 [Gyro Windows Acceptance Build 工作流](https://github.com/clonetimer/Gyro/actions/workflows/gyro-windows-acceptance.yml)，找到对应 commit 的运行记录，确认 Windows smoke、回归测试和打包步骤全部成功。
3. 下载名为 `gyro-r1-windows-acceptance-<run_number>` 的 artifact；其中包含源码 ZIP、SHA-256、manifest，以及 CI smoke 的 JSON 结果和服务日志。解压源码 ZIP 到本机工作目录。
4. 先在下载目录校验 ZIP（将文件名替换为实际 artifact 文件名）：

```powershell
Get-FileHash .\gyro-r1-windows-acceptance.zip -Algorithm SHA256
Get-Content .\gyro-r1-windows-acceptance.sha256
```

两处 SHA-256 必须一致，再解压 ZIP。

5. 在 PowerShell 中执行：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\install_gyro_windows.ps1
.\scripts\run_windows_acceptance.ps1
.\scripts\start_gyro_workbench_windows.ps1
```

6. 浏览器访问 `http://127.0.0.1:8000`。结束服务时回到启动窗口按 Ctrl+C。
7. 检查 `acceptance-results\acceptance-result.json`、`workbench-server.log`、TXT 报告和 `run-data\` 工件；将整个 `acceptance-results\` 目录连同人工验收表一起回传。

### 包含内容与限制

- `gyro-r1-windows-acceptance.zip` 是完整源码测试包，不是单文件 EXE，也不是离线依赖包。
- `.workbench/pyproject.toml` 与 CI 生成并随 ZIP 交付的 `.workbench/uv.lock` 固定 R1 Web 工作台依赖；目标机使用 `uv sync --locked`，不安装 legacy Flet。
- `SHA256` 与 manifest 用于核验包完整性和追溯 commit。
- 自动 smoke 会实际启动本机 FastAPI 服务，执行短时真实仿真，检查 SQLite/NPZ 历史、原始时间轴、TXT 报告和时域分析。
- 安装步骤需要网络访问 Python 包索引；如目标机无法联网，应先单独准备受控 wheelhouse，不得声称该包离线可安装。
- CI 上 Windows runner 的 smoke 和回归通过是发包门槛；只有目标 PC 上的人工操作、硬件性能与异常恢复证据齐全，才可将 P6.10 标记 PASS。

