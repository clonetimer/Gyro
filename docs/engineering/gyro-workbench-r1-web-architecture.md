# Gyro R1 Web 前后端架构收敛方案

## 决策

Gyro R1 的规范工作台入口改为 **FastAPI + 原生 HTML/CSS/JavaScript**。参考 SatAgentSimulation 已落地的模式：Python ASGI API、同源静态 Web 资源、REST 业务接口与 WebSocket 运行事件。首阶段不引入 React/Vue 构建链，以降低安装、打包、升级和离线部署成本；前端规模确有需要时再独立评估组件框架。

## 为什么不继续以 Flet 为主入口

- Gyro 原有 `operator/gui/` 和 `interface/` 实际都依赖 Flet；`interface/` 是项目自建抽象层，不是独立的 Web 前端技术栈。
- 历次 CI 逐步暴露 Flet API 演进导致的 Image/ImageFit/Button/Dropdown 等兼容问题；通过逐控件补丁无法建立可靠的长期兼容边界。
- SatAgentSimulation 的生产工作台采用 FastAPI + 静态 HTML/CSS/JavaScript，并通过 `StaticFiles` 提供前端资源，API 和工作台同源部署。
- Gyro 的物理仿真内核与实验数据管理已独立于 Flet；将 Flet 从规范运行链移除，不需要重写仿真模型。

## 目标分层

1. **Web 前端**：`gyro_web/static/`，负责配置表单、仿真操作、运行状态、有限点数信号预览、实验历史、窗口回放与 CSV 导出。
2. **API 层**：`gyro_web/api.py`，FastAPI + Pydantic，负责输入校验、任务生命周期接口、历史/窗口查询和 WebSocket 事件。
3. **应用服务**：复用现有 `SimulationController`，不复制物理仿真逻辑；worker 仍由控制器管理。
4. **仿真内核**：`src/system_level/`，保持原样。
5. **数据层**：SQLite 实验索引、NPZ/分块 Manifest 工件，保持既有格式。

## API 契约（v1）

| 方法 | 路径 | 用途 |
|---|---|---|
| GET | `/api/v1/health` | 健康检查与前端资源状态 |
| GET / PUT | `/api/v1/config` | 获取/校验/应用完整配置 |
| GET | `/api/v1/status` | 当前运行状态、样本进度与 run_id |
| POST | `/api/v1/runs` | 启动 fast/realtime/incremental 实验 |
| POST | `/api/v1/control/pause` | 分步运行暂停 |
| POST | `/api/v1/control/resume` | 分步运行恢复 |
| POST | `/api/v1/control/stop` | 分步运行协作式停止 |
| GET | `/api/v1/runs` | 实验历史筛选 |
| GET | `/api/v1/runs/{id}` | 实验详情 |
| GET | `/api/v1/runs/{id}/window` | 有界窗口与 minmax/stride 预览 |
| GET | `/api/v1/runs/{id}/analysis` | 原始样本时域/频域/Allan deviation/残差分布分析 |
| DELETE | `/api/v1/runs/{id}` | 删除历史及受管工件 |
| WS | `/api/v1/events` | 状态、进度、轻量波形预览事件 |

WebSocket 只发送有限点数的显示预览，不传输全量科学数据。原始数据仍从 NPZ/分块 Manifest 获取；CSV 导出基于所选数据窗口。断线后前端重连并重新读取权威状态，不能仅依赖浏览器内存状态。

## 运行入口与依赖

规范入口：

```powershell
pip install -r requirements.txt
python run_web_workbench.py
```

默认监听 `127.0.0.1:8000`。外部网络访问需显式指定 `--host 0.0.0.0`，默认不开放远程访问。

- `requirements.txt`：FastAPI/Starlette/Uvicorn/WebSocket/Pydantic 运行栈，版本与 SatAgentSimulation 当前锁定组合对齐。
- `requirements-legacy-flet.txt`：只为旧版 `run_workbench.py` 和历史 GUI 保留的可选依赖；不是 R1 规范入口。

## 当前实现边界

本分支已建立 API、静态工作台、配置/运行控制/历史/窗口回放接口及初步契约测试。仍需验证：
- Linux CI 中 FastAPI TestClient、WebSocket 和静态资源测试；
- Windows 原生安装与启动；
- 真实浏览器页面交互与断线重连；
- fast/realtime/incremental 三种模式的端到端操作；
- 多次运行、取消、异常退出后的历史状态和临时工件清理。

当前只有单进程单控制器运行模型；不宣称多 worker/多用户并发任务调度能力。若未来要多进程部署，需将任务状态与事件广播迁移到共享队列/数据库，而不是依赖进程内 WebSocket subscriber 集合。

## 迁移策略

- Flet 旧代码暂时保留为 legacy，不再作为规范工作台入口。
- API 直接复用现有控制器与历史库；不复制模型、不改变噪声/故障/误差算法。
- 新前端按现有 R1 功能对齐，不借迁移扩大科学模型范围。
- 通过 API 契约测试和 Windows/Chromium 实机验收后，再将 PR 从 Draft 转为可审查状态。


## 数据分析口径

- 时域：对选定窗口原始旋转速率计算均值、标准差、RMS、峰峰值等统计量。
- 频域：对去均值原始样本计算单边 periodogram，明确频率分辨率和 Nyquist 频率。
- Allan：复用 `src/system_level/allan_analysis.py` 的重叠相邻簇平均估计器；界面必须同时显示解释限制，不能把未标定的仿真数据写成陀螺偏置稳定性认证。
- 残差分布：展示旋转速率去均值后的残差直方图与偏度/超额峰度；不声称已完成独立噪声源分离。
- 分析最多读取 2,000,000 个原始样本；浏览器图表只显示有限点数的分析结果，统计量仍由原始窗口计算。


## 新增的设备、报告与工况对比能力

- `GET /api/v1/runs/{id}/report`：下载基于 SQLite 实验元数据与已持久化摘要生成的证据型 TXT 报告。报告保留配置、随机种子、运行时间、数据摘要和性能解释边界；不读取/重复嵌入原始大数组，不自动判定设备合格。
- `GET /api/v1/runs/compare?first_run_id=...&second_run_id=...`：仅允许两条已完成实验，比较双方共有的持久化统计指标，另外列出递归配置差异、种子差异和样本数差异警告。缺失指标不会补零。
- 设备结构页用原生 SVG 表达激光器—环形谐振腔—探测—信号处理的概念链路；部件说明与模型关联和建模边界一起展示，明确镜面逐面动态、探测器电路耦合等尚未完成项。
- 历史详情可下载实验报告；新增工况对比页和设备结构页。Playwright 测试覆盖页面导航与部件选择。
