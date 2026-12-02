# Gyro 激光陀螺仿真工作台

> **简版工作台 R1（开发中）**：规范入口采用 FastAPI + 原生 HTML/CSS/JavaScript。仿真仍由现有 Python 系统级模型执行；浏览器负责配置、控制、状态展示、分析和结果管理。旧 Flet GUI 不属于 R1 规范运行路径。

## 快速启动

Windows PowerShell：

```powershell
uv lock --project .workbench
uv sync --project .workbench --locked
uv run --project .workbench python run_web_workbench.py
```

Linux/macOS：

```bash
uv lock --project .workbench
uv sync --project .workbench --locked
uv run --project .workbench python run_web_workbench.py
```

R1 Web 工作台使用独立的 `.workbench/pyproject.toml`；CI 验收包会附带该 commit 对应的 `.workbench/uv.lock`。目标 Windows 验收优先使用包内的 PowerShell 脚本。

浏览器打开终端输出的地址，默认是 `http://127.0.0.1:8000`。默认只监听本机；需要局域网访问时显式指定：

```bash
python run_web_workbench.py --host 0.0.0.0 --port 8000
```

可用 `--config <path>` 指定配置文件。

## 工作台功能

- **仿真实验**：参数配置与校验；快速仿真、计算后时间同步回放、分步仿真。
- **运行状态**：通过 WebSocket 推送状态和有限点数预览；原始科研数据保存在 NPZ/分块工件中。
- **实验历史**：SQLite 记录、筛选、详情、删除、窗口化回放、CSV 导出。
- **数据分析**：基于所选窗口的原始样本计算时域统计、单边 periodogram PSD、重叠 Allan deviation 和去均值残差分布。
- **工况对比**：比较两条已完成实验的共同指标、配置差异，并提示随机种子和样本数差异。
- **实验报告**：导出包含配置、运行信息、统计摘要及解释边界的 TXT 报告。
- **设备结构**：展示环形谐振腔、顺/逆时针光路、探测与控制信号链，并明确当前模型接入边界。

## 仿真语义与限制

- “计算后时间同步回放”是在真实模型计算完成后，按仿真时间轴展示结果；不是在线逐步积分或硬实时闭环求解。
- 分步模式按 chunk 推进；暂停和停止是 chunk 边界协作式控制，不是对正在执行的数值内核进行硬中断。
- 分步模式目前支持 step、sine、ramp 输入；random profile 仍使用整段滤波路径，不支持分步分块输入。
- 分步 1/f 噪声使用有界状态的 Voss–McCartney 生成方式；批量路径保留既有 FFT realization。两条路径统计特性分别验证，不应视为逐样本相同的随机过程。
- minmax 降采样仅用于交互预览和尖峰保留；科研计算、指标与导出应使用原始样本。
- Allan deviation 是所选速率序列的统计结果。只有输入为已标定、平稳的陀螺速率记录并完成适当去趋势时，才可解释为偏置稳定性指标。
- 设备结构页是概念原理图，不代表实物装配尺寸或已经完成的光机电全耦合模型。
- 故障类型以当前模型和配置表单实际支持项为准；不要依据旧文档中的“11种故障”描述推断未实现能力。

## 目录入口

- `run_web_workbench.py`：R1 规范 Web 启动入口。
- `gyro_web/`：FastAPI API、报告生成和静态 Web 前端。
- `src/system_level/`：系统级仿真与分析模型。
- `operator/simulator/`：运行控制、实验历史和持久化。
- `scripts/benchmark_incremental_memory.py`：分步仿真内存/耗时基准。
- `docs/engineering/gyro-workbench-r1-windows-acceptance.md`：目标 Windows 设备人工验收清单。

## 自动化测试

```bash
uv sync --project .workbench --locked --extra test --extra browser
uv run --project .workbench python -m pytest tests/test_web_workbench_api.py tests/test_web_workbench_simulation_e2e.py -q
uv run --project .workbench python -m pytest tests/test_web_workbench_browser.py -q
```

完整 CI 还包括 launcher/API 回归、编译检查、20k 样本 benchmark smoke，以及 Windows 长记录 RSS 矩阵。

## 开发与验收边界

R1 沿用既有仿真内核，不以 UI 改造为由重写物理模型。所有曲线和指标必须来自真实仿真工件，不允许模拟数据冒充运行数据。CI 和托管 Windows runner 通过不等于用户目标电脑验收通过；目标设备的启动、浏览器交互、长记录性能和异常恢复需按人工清单独立留证。

当前工作仍在 `feature/gyro-workbench-r1` 分支，通过 PR 评审后再合并；不得直接修改 `main`。


## Windows 实机验收包

每次向 `feature/gyro-workbench-r1` 推送代码，GitHub Actions 工作流 **Gyro Windows Acceptance Build** 会在 Windows Runner 上安装依赖、运行真实仿真 smoke 和回归测试，并在全部通过后构建固定 commit 的源码测试包（ZIP + SHA-256 + manifest）。打开 [Gyro Windows Acceptance Build 工作流](https://github.com/clonetimer/Gyro/actions/workflows/gyro-windows-acceptance.yml)，选择最新成功的运行记录，在 Artifacts 中下载 `gyro-r1-windows-acceptance-<run_number>`。

解压后在 PowerShell 执行：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\install_gyro_windows.ps1
.\scripts\run_windows_acceptance.ps1
.\scripts\start_gyro_workbench_windows.ps1
```

验收 smoke 会启动本机 Web 服务、运行短时真实仿真，并检查历史工件、采样时间轴、报告和时域分析。证据写入 `acceptance-results/\`。测试包是源码包，不是 EXE 或离线安装包；依赖安装需要网络。完整人工验收项目见 [Windows 实机验收清单](docs/engineering/gyro-workbench-r1-windows-acceptance.md)。

