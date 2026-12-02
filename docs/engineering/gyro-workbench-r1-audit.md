# Gyro 简版激光陀螺仿真工作台 R1 — P0 审计记录

- 审计基线：`main` @ `09a31be6c6eee5b6705c20d887d06addf1e7e1ef`
- 工作分支：`feature/gyro-workbench-r1`
- 跟踪任务：GitHub Issue #1
- 审计日期：2026-12-01
- 范围：入口、界面分层、仿真控制、配置、分析、回放及测试布局

## 1. 现有能力盘点

| 层级 | 代码位置 | 已有能力 | R1 处理 |
|---|---|---|---|
| 系统模型 | `src/system_level/` | 萨格纳克效应、控制环路、系统仿真、误差预算 | 复用；核对接口和指标 |
| 电路模型 | `src/circuit_level/` | 电路/放大器相关模型 | 暂不重写，后续按实验需求开放 |
| 器件模型 | `src/device_level/` | 器件级模型 | 暂不重写，梳理可调用入口 |
| 仿真控制 | `operator/simulator/simulation_controller.py` | 配置转换、线程调用、状态/数据回调、结果保存 | 重点修正生命周期和进度语义 |
| 现有 GUI | `operator/gui/` | 配置、监控、分析、回放面板 | 复用组件，收敛导航和信息层级 |
| 分析 | `operator/analyzer/`、`operator/gui/analysis_panel.py` | 多类分析入口 | 公式、采样要求、单位及边界校验 |
| 数据回放 | `operator/gui/replay_panel.py` | NPZ 文件选择、加载和通道展示 | 增加历史索引；默认禁止不可信 pickle |
| 组件框架 | `interface/`、`src/main_program.py` | 另一套 Flet 组件和交互流程 | 不作为 R1 主入口，避免双 UI 架构 |

## 2. 已确认问题

### P0-00：目录名与 Python 标准库模块冲突（已在 R1 分支修复）
仓库顶层目录名为 `operator/`，与 Python 标准库 `operator` 模块同名；其原 `__init__.py` 又在导入阶段立即加载仿真控制器，导致 Python 启动期间导入 `collections/functools/pip` 时发生循环导入。首轮 CI 在安装 pytest 阶段复现该问题。R1 分支已调整为优先从内置 `_operator` 重导出标准库 API，并将应用类导出改为惰性加载；回归测试已覆盖 `eq`、`itemgetter` 和包路径属性。修复后的 CI 已通过。

### P0-01：正式启动入口不一致
仓库 README 和 operator README 使用 `cd operator && python main.py --web`，但 main 分支没有 `operator/main.py`。旧应用入口位于 `operator/trash/main.py`。该文件按自身目录拼接 `trash/config/default_config.json`，而当前默认配置位于 `operator/config/default_config.json`。文档命令不能作为可用性证据。

### P0-02：存在第二套不适合作为产品入口的界面
`src/main_program.py` 依赖 `interface/`，并将结果目录硬编码为 `d:/Project/py/Gyro/results`。这会造成 Windows 路径耦合，并与 operator GUI 重复。R1 统一正式入口，不继续扩展这套旧交互程序。

### P0-03：仿真控制状态与内核执行脱节
`SimulationController` 在线程中一次性调用 `simulator.simulate()`。当前进度按墙钟耗时和配置时长估算，并非内核实际完成比例。暂停逻辑只设置 `is_paused` 标志；没有证据表明正在执行的内核会检查该标志。停止逻辑也不能保证中断一次已进入的同步计算。R1 在实现可中断执行前，必须禁用或明确标注不支持暂停/停止，不能误导用户。

### P0-04：故障类型数量声明不一致
配置面板故障下拉项当前列出 `none` 加 9 个故障项（共 10 项），README 描述为 11 种。必须进一步核对模型故障注入实现，建立唯一故障枚举来源；不根据 README 补造选项。

### P0-05：分析结果需要科学有效性审查
分析面板含时域、频域、Allan 方差、噪声分布和性能对比入口；当前 Allan 方差代码注释明确为简化版，且若干结果显示和单位表述需要与理论定义及内核输出核对。R1 不将未经验证的数值包装成合格性能指标。

### P0-06：回放安全与历史管理
NPZ 回放先以 `allow_pickle=False` 加载，这是安全的默认方向。历史记录功能尚未形成统一的运行元数据索引；R1 保持安全加载默认值，不自动开启 pickle。

## 3. R1 产品边界

面向非程序员的首屏只保留：
1. 开始仿真
2. 历史记录
3. 查看结果
4. 帮助

主工作流：
选择预设工况 → 调整必要参数 → 查看参数解释与校验 → 启动真实仿真 → 查看运行状态/结果 → 保存记录 → 对比或导出。

专业参数放入“高级设置”，不删除模型能力。正常工况是主线；故障注入是可选实验，不得喧宾夺主。

## 4. 实施顺序与退出条件

- P0（本审计）：完成入口/模块/风险盘点，确认 feature 分支和任务跟踪。
- P1：创建唯一可运行的 Web 入口；提供可重复的启动命令和依赖说明；启动冒烟测试通过。
- P2：参数表单、默认值、范围/单位/推荐值、预设工况、配置保存/载入；无效配置不得启动仿真。
- P3：状态机、运行结果和监控数据与内核一致；进度不得伪造；不支持的暂停/停止操作明确禁用。
- P4：对分析算法做单元测试和已知信号校验；图表和指标可追溯至真实输出。
- P5：历史记录、回放、对比、导出、报告；Windows 端到端验收。

## 5. 验收证据要求

- 运行入口和完整启动命令。
- 依赖安装及启动日志。
- 正常工况至少一例真实仿真结果。
- 主要结果曲线、性能指标及单位核对记录。
- 配置校验、故障枚举、暂停/停止语义测试。
- 历史记录、回放、导出及 Windows 实机证据。
- CI 全绿；PR 不直接合并 main。

## 6. 当前结论

P0 审计已完成。现有代码具备复用基础，但当前 README 中的 Web 启动命令与仓库真实文件布局不一致，且仿真控制器的暂停/停止/进度语义不足以支撑产品级实时工作台。下一步应先收敛正式入口和仿真控制契约，再开展 UI 产品化，不应先做纯视觉改版。

## 7. R1 分支进展补充（2026-12-01）

- 首轮 CI 失败原因已定位为 `operator/` 与标准库同名导致的 Python 启动循环导入，不是 pytest 测试断言失败。
- 已在 feature 分支修复兼容层并增加回归测试。
- GitHub Actions 对最新提交 `6e730c379452faa99c67ca9fe4916671e94ae7b1` 的启动器测试通过（push 与 pull_request 触发均通过）。
- 该 CI 仅覆盖配置加载和入口模块的基础检查，不代表 Flet 浏览器启动、物理仿真或 Windows 端到端验收通过。

## 8. P2 配置可靠性进展（2026-12-01）

- 新增根目录 `gyro_config.py`：统一校验仿真时长、采样率、温度、旋转剖面/幅度、噪声水平、故障类型/严重程度/注入时间及布尔开关。
- 根据系统仿真器当前一次性分配多组 float64 数组的实现，将工作台单次仿真采样点数限制为 2,000,000；超限时在启动前给出可操作的错误信息。
- 故障枚举以 `src/system_level/system_simulator.py` 的实际分支为准：9 种已实现故障 + `none`，不再沿用文档中“11种”的错误说法。
- 配置应用、保存、载入和启动入口均执行校验；载入配置后同步更新仿真控制器。
- 删除配置面板被后续同名方法覆盖的重复实现。
- 控制器配置更新改为递归合并，避免只更新一个配置分组时丢失其他分组。
- 原噪声水平滑块没有传入仿真模型；现已增加 `SimulationParameters.noise_level`，并将其应用于白噪声、1/f 噪声和布朗噪声幅值。默认值显式设为 0.5，与现有界面默认一致。
- 新增纯 Python 配置校验单元测试，并纳入 CI。

## 9. P3 仿真状态真实性进展（2026-12-01）

- 旧控制器根据墙钟耗时估算进度，现已移除该估算；状态接口返回 `progress: null` 和 `progress_mode: indeterminate`，只有内核完成回调才能报告 100%。
- 监控页在仿真运行时显示不定进度活动状态，不再声称具有真实实时遥测。
- 当前模型仍以一次性同步 `simulate()` 调用执行，尚无安全检查点或取消令牌；因此暂停/停止按钮已禁用，控制器 API 对这两项操作返回不支持，不再改变虚假运行状态。
- 仿真结果仍在内核完成后统一送达。分阶段进度、流式遥测、可暂停和可取消仍属于后续 P3 工作，不能据此宣称 P3 完成。

## 10. 当前验证边界

- CI 当前覆盖启动入口和纯 Python 配置校验，不覆盖 Flet 全依赖安装、浏览器 UI、系统仿真器长时运行或 Windows 实机。
- 噪声水平接入模型后，需要用固定随机种子和统计试验验证不同噪声水平的方差关系；这项模型级验证尚未完成。
- 采样点上限是工作台保护阈值，不是仿真模型的物理限制。

## 11. 设备图示与实时仿真模式（用户新增要求，2026-12-01）

参考用户提供的「整星工作台」界面，Gyro 工作台新增两项产品验收要求：

1. **设备图示**：采用激光陀螺专属的设备/光路图，不照搬卫星整星图。首版示意包含环形谐振腔、顺/逆时针两束光、腔镜、激光器、光电探测器、信号处理与控制。部件卡片点击后显示功能、当前代码关联和参数可配置边界。图示明确标注“概念原理示意”，避免误认为真实装配 CAD。
2. **实时仿真模式**：提供快速批量计算与实时结果展示两种模式。当前系统模型仍是向量化批量求解，因此首版实时模式先完成真实求解，再将实际数组按 `time` 轴分块、按 0.5×/1×/2×/5×速度展示；播放进度只代表已展示的仿真时间，不代表内核在线积分进度。后续若要达到在线实时求解，必须将核心模型升级为逐步积分/状态更新接口，并提供可验证的中断/检查点机制。

### 本次代码落点
- `operator/gui/device_panel.py`：Matplotlib 绘制的环形激光陀螺原理图与模型关联部件卡片。
- `operator/gui/main_window.py`：增加“设备示意”入口，接入分块数据回调。
- `operator/gui/monitor_panel.py`：增加快速仿真/实时结果展示选择和展示速度。
- `operator/simulator/simulation_controller.py`：增加真实计算结果按仿真时间轴分块推送，不合成、不插值、不伪造信号。
- `tests/test_workbench_realtime_device.py`：覆盖模式校验、真实结果切片完整性和设备图 PNG 渲染。

- 最新设备图示/实时结果展示实现提交：`e45027791251b945e521d45c222da44ad217ba4e`。
- 对应 push 与 PR Actions 均通过：`46642516575`、`46642509613`。
- 实时展示测试将控制器隔离于完整可选模型依赖，验证分块样本拼接后与原始计算数组完全一致；它不替代完整物理模型集成测试。

## 12. 实时曲线与设备参数关联深化（2026-12-01）

- 监控面板新增时序曲线图，实时结果展示时按已计算样本刷新角速度与拍频曲线；快速模式在计算完成后绘制完整结果。绘图前最多保留 6,000 个最新样本，并按不超过约 1,200 个绘图点进行抽取，限制 UI 绘图开销；数值读数仍来自最新原始样本。
- 每次启动新仿真先清空上次曲线缓存，避免跨实验串线。
- 将 `laser_gyro.laser_wavelength` 接入 `SimulationParameters` 和 `SagnacEffect` 的腔参数，设备面板显示当前实际使用波长。
- 设备面板明确提示：`cavity_length` 目前未参与频移计算；当前系统级模型的腔面积 0.028 m²、周长 0.6 m 仍为固定值。不能把配置表里未接线的参数误称为生效参数。
- 新增测试确认配置波长传入模型参数；此前的实时结果流完整性与图像渲染测试继续保留。
- 最新提交 `9dc8f6a8f8d15b40e39e55bfeecec663256b3fc0` 的 Actions 检查通过（run `46643680101`）。

## 13. 谐振腔物理参数接入（2026-12-01）

- 将高级配置中的腔长、激光波长改为真实表单字段；新增腔面积、腔周长、腔精细度。
- 配置校验统一检查上述物理参数为有限正数。
- `SimulationParameters` 新增 cavity_length / cavity_area / cavity_perimeter / cavity_finesse；`LaserGyroSystemSimulator._init_cavity` 将它们映射到 `CavityParameters`，不再硬编码面积、周长、精细度。
- 控制器从 `laser_gyro` 配置组读取上述值；测试覆盖配置值到参数对象的映射。
- 腔面积、周长和波长参与当前萨格纳克频移公式；精细度参与当前灵敏度/误差调整；腔长进入腔参数对象，但现有频移公式本身不直接使用腔长。界面说明这一物理边界。
- 反射镜反射率、探测器响应度、前置放大器增益当前尚未接入系统级求解，界面已禁用并明确标注，避免产生“参数已生效”的误解。

## 14. 分步信号内核第一阶段（2026-12-01）

### 新增接口
`LaserGyroSystemSimulator.iter_ideal_signal_chunks(rotation_profile=None, chunk_size=50000)` 以惰性迭代器方式按块产生：
- 时间轴
- 输入角速度
- 萨格纳克频移
- 含偏置频率的拍频
- 单步积分相位输出
- 跨 chunk 连续累计相位

累计相位状态跨块保留，chunk 大小不影响拼接后的数值序列。外部消费方可以逐块消费/暂停消费/结束消费，形成后续调度器和取消令牌的基础。

### 当前边界（必须保留）
这是**确定性理想信号链路**的分步计算原语，不是完整系统仿真。现有 `simulate()` 还包括随机白噪声/1f噪声、Monte-Carlo 误差预算、敏感度分析、随机误差信号、故障注入和控制环路。它们尚未改造成可分步推进的状态机，因此当前实时工作台仍使用完整批量仿真后的时间同步结果展示，不切换到这个局部接口。

### 数值验证
新增 `tests/test_incremental_signal_kernel.py`，对 chunk_size=1/3/7/100 验证分块拼接结果与现有批量方程一致，覆盖拍频偏置、积分相位累计、非法 chunk size 和非法输入剖面。该测试对系统模块做隔离加载，验证本接口算法本身，不替代完整依赖栈下的物理模型集成验证。

## 15. 分块噪声状态第一阶段（2026-12-01）

新增 `LaserGyroSystemSimulator.iter_noisy_signal_chunks()`：
- 使用持久化 NumPy Generator，白噪声跨 chunk 连续取样。
- Brownian 噪声增量跨 chunk 累计，维护累计状态，不会在每个 chunk 边界重置。
- 现有 1/f 噪声定义是全记录频域合成，当前一次性生成完整记录后按 chunk 切片；通过同一个 Generator 的相位采样支持固定 seed。它尚不是在线因果 1/f 滤波器，不能宣称常数内存或完全流式生成。
- 输出原始频移、三类噪声分量及加噪频移；只覆盖萨格纳克频移信号通道，不代表故障、控制环路和误差预算已完成分步化。
- 新测试验证固定 seed 下 chunk_size=1 与 7 的各噪声分量及合成结果逐元素一致；噪声关闭时输出与原频移完全一致。

当前完整在线系统仿真仍未接入此接口。保留批量 `simulate()` 为正式工作台执行路径，直到完整系统的噪声/故障/控制/误差状态都具备对照测试。

## 16. 噪声与故障分块状态原语（2026-12-01）

### 噪声分块
- `iter_noisy_signal_chunks()` 增加固定 seed 的白噪声、1/f 噪声和 Brownian 噪声分量。
- 为保证 NumPy 正态随机数在不同 chunk_size 下不改变样本序列，白噪声和 Brownian 增量当前按完整记录生成后切片；Brownian 累积量仍跨 chunk 维护。
- 1/f 噪声依旧是全记录频谱合成后切片。该实现保证可复现和 chunk 输出一致，但尚非严格常数内存的在线随机过程生成器。

### 故障注入分块
- 新增 `FaultInjectionStream`，支持当前九种故障模式及 none。
- 随机型故障使用完整记录的 seeded 随机实现再切片，确保 chunk 边界不改变样本。
- 热漂移和机械振动按全局时间/索引计算，不会在 chunk 边界重置。
- 放大器偏移跨 chunk 累积注入前基线误差的和与计数，再计算前置均值。
- 注入时刻前输出保持 baseline 不变；t=0 时放大器偏移没有前置历史，采用零偏移避免 legacy empty-mean 产生 NaN。

### 当前边界
上述噪声与故障类目前是独立的分块计算原语，尚未替换 `simulate()` 的正式执行路径。分块随机实现为了复现性仍保留完整记录随机数组，不能宣称整个系统已经具备常数内存实时执行。下一阶段还需将误差预算、控制环路和结果汇总接入同一可暂停状态机，并完成与旧批量实现的全链路统计对照。

## 17. 离散控制环路状态原语（2026-12-01）

新增 `src/system_level/discrete_control.py`：
- 提供显式离散时间 PID 状态：积分项、上一采样误差、低通输出、样本计数。
- 提供逐样本 `step()` 与分块 `process_chunk()`，chunk 之间保留控制器状态。
- 可选一阶因果低通，截止频率需低于 Nyquist。
- 提供 `reset()`，为后续暂停/恢复/重启语义提供明确状态边界。

### 验证
- 新增 `tests/test_discrete_control.py`。
- 比较一次性处理 101 个样本与按 13 个样本分块处理的输出，逐点误差容限 1e-13。
- 覆盖 reset 后重复运行一致性、非法 dt、Nyquist 约束和非有限输入。
- 当前为新的因果离散控制原语，尚未替换 legacy TransferFunction、FrequencyLockLoop 或 DitherControl；没有声称与旧控制环路数值等价。需要先明确控制对象、采样率、执行器/被控对象模型，再做闭环标定与批量对照。

- 控制环路原语已加入 R1 CI：`tests/test_discrete_control.py` 覆盖分块/整批一致性、reset、Nyquist 和非法输入。CI 中发现并修复一处 NumPy 测试包装器兼容问题，最终以直接数组相等性断言验证 reset 重现性。

## 18. 在线误差预算统计原语（2026-12-01）

新增 `src/system_level/streaming_error_budget.py`：
- `RunningStatistics` 使用 Welford 算法维护 count/mean/M2/min/max，分块输入无需保留完整样本。
- `MonteCarloErrorStream` 汇总 Monte-Carlo 误差样本的在线均值、总体标准差、最小/最大值；分位数使用固定容量 reservoir 抽样近似，并在输出中明确标注 `quantile_method=reservoir_approximation`。
- `iter_error_source_chunks()` 按配置中的 Gaussian/Uniform/Triangular 分布生成各误差源的分块总误差。

### 当前边界
- 该统计器是独立分析原语，尚未替换 `ErrorBudgetAnalyzer.monte_carlo_analysis()` 或正式 `simulate()`。
- Reservoir 分位数是近似值，不可与全样本精确 percentile 混称；报告必须保留方法标记。
- 误差源样本的随机生成在不同 chunk_size 下不保证逐样本完全相同，当前验证的是分布统计近似一致；后续如需严格跨块可复现，应采用按样本索引派生随机流或固定随机数组。
- 系统主流程尚未整合离散控制、误差预算、噪声和故障状态，也未开放在线实时模式。

## 19. 分块系统会话整合原型（2026-12-01）

新增 `src/system_level/streaming_session.py`，把现有分块原语按固定顺序组合：
1. 从系统仿真器读取带噪声的萨格纳克频移分块。
2. 将噪声相对理想频移的差值作为当前故障误差通道输入 `FaultInjectionStream`。
3. 生成故障后测量信号。
4. 可选地送入 `DiscreteControlLoop`，保留控制器跨块状态。
5. 将故障误差输入 `MonteCarloErrorStream`，在线累计统计。
6. 输出信号、噪声、故障、控制输出等每块结果。

### 验证
- 新增 `tests/test_streaming_session.py`，验证会话组件的组合、块边界、样本总数、控制器样本计数、错误预算统计及参数边界。
- 会话要求使用系统误差预算的 RSS 值，或显式提供 `adjusted_rss_error`；不再硬编码故障幅值。

### 重要限制
- 该会话是**集成原型**，未替换正式 `LaserGyroSystemSimulator.simulate()` 或控制器现有执行路径。
- 当前信号链将“频移噪声差值”作为故障误差输入，并将离散控制器作用于测量频移；这不是已标定的激光陀螺物理执行器/被控对象闭环模型。
- 噪声生成仍可能物化完整记录随机数组；随机误差源 Monte-Carlo 采样也未在会话中自动执行，当前只对流入的故障误差做在线统计。
- 因此该原型证明了软件状态和分块调度可组合，不证明完整物理系统已具备在线实时求解。正式工作台继续使用已验证的批量仿真/时间同步展示模式，直到物理闭环和批量对照完成。

## 20. 稳频环执行器/被控对象原型（2026-12-01）

新增 `src/system_level/frequency_lock_plant.py`：
- 一阶频率执行器：增益、时间常数、采样周期、输出饱和和内部状态。
- `FrequencyLockClosedLoop`：将离散 PID、执行器和残余频率误差状态按采样点串联。
- 支持逐样本 step、分块 process_chunk、reset；控制器和执行器采样周期必须一致。

### 验证范围
- 新增测试比较整批与分块输出。
- 测试初始频率误差在负反馈配置下衰减、执行器饱和、reset 重放和非法输入。
- 会话可选接入该稳频环，并将残余频率误差输出到每个数据块。

### 物理边界
该执行器/被控对象是**明确标注的一级 surrogate**，参数尚无实测标定；其作用方向和一阶响应仅用于验证状态机、符号约定及数值调度。它没有代表 PZT、压电陶瓷、热调谐腔长或实际激光频率伺服的已验证物理模型。不得据此宣称稳频闭环物理性能或稳定裕度已通过。

- 频率锁闭环测试使用独立包命名空间加载相对导入模块；首次 CI 暴露测试加载方式错误，已修复测试装载路径，不改生产代码导入语义。

- 首轮稳频环 CI 还发现测试断言包装器的兼容问题（与控制器计算无关），已改为直接比较 NumPy 数组；后续提交重新触发完整 Push/PR 检查。

## 21. 抖动控制因果解调原语（2026-12-01）

新增 `src/system_level/dither_control_stream.py`：
- `CausalDitherDemodulator`：按采样索引生成连续相位的正弦参考，执行同步乘法解调和一阶因果低通；低通状态与参考相位跨 chunk 保留。
- `DitherControlStream`：可选接入离散 PID，输出解调误差和控制量；支持 reset。
- 已接入 `StreamingGyroSession`，每个 chunk 可输出 dither reference、demodulated signal、demodulated error 和控制输出。

### 验证
- 新增 `tests/test_dither_control_stream.py`：整批与 137 点分块结果一致、跨块参考相位连续、reset 重放一致、Nyquist/参数边界检查。
- 扩展会话测试，验证 dither 控制输出透传和样本计数。

### 物理边界
当前只实现同步解调与数字因果低通，不包含真实机械抖动器、角度/频率调制响应、光电探测器传递函数或已标定偏置误差斜率。其控制误差不可直接解释为物理陀螺偏置，也不宣称抖动控制闭环已经验证。

- 抖动控制会话接入后，CI 首轮发现 session 单元测试的隔离模块未 stub 新增相对依赖；已补充 dither 模块 stub 并重跑全量 R1 检查。

## 22. 双环同步调度器（2026-12-01）

新增 `src/system_level/dual_loop_coordinator.py`：
- 将稳频环和抖动控制环放入同一采样时钟/分块边界。
- 构造时校验两个环的采样周期一致。
- 每次调用同时推进相同数量样本，输出统一 sample_index/time 和两环各自输出。
- 支持双环联合 reset 和样本计数快照。
- 接入 `StreamingGyroSession` 的可选 `dual_loop` 参数；与分别传入单环对象互斥，防止重复推进。

### 当前边界
此调度器只保证时间同步和软件状态协调，**没有引入未经识别的交叉耦合系数**。当前 coupling_mode 明确标记为 independent synchronous；真实耦合必须来自测量辨识或验证过的光学/机电模型。频率环 actuator 仍是未标定 surrogate，抖动环仍缺少机械抖动器和光学偏置响应 plant，因此双环物理协调尚未通过。

### 验证
- 新增 `tests/test_dual_loop_coordinator.py`：采样周期一致性、分块样本同步、长度不一致拒绝、reset 后两环重放。
- 扩展 `tests/test_streaming_session.py`：验证双环结果透传、样本计数和双重配置冲突拒绝。
- 双环协调器测试 Push CI PASS（run `46653698465`）；完整 PR 检查 run `46653708126` 正在执行。

## 23. 分块运行生命周期管理（2026-12-01）

新增 `src/system_level/streaming_runtime.py` 的 `StreamingSessionRunner`，并由 `StreamingGyroSession.create_runner()` 提供入口。

### 生命周期
- READY：尚未启动。
- RUNNING：允许调用 step() 消费下一个数据块。
- PAUSED：停止消费后续数据块，保留当前 Python generator 及所有组件内存状态。
- COMPLETED：迭代器自然结束并调用 session.finalize()。
- CANCELLED：关闭迭代器，不再继续处理。
- FAILED：记录异常，关闭迭代器并保留错误说明。

### 语义边界
- pause/cancel 是**协作式块边界控制**：不能中断正在执行的一个 chunk；调用者需在 chunk 返回后检查状态。
- resume 继续同一个进程内 generator，因此保留当前内存状态；进程退出后不能恢复。
- snapshot 明确标记 `checkpoint_kind=in_process_generator_state`、`durable_checkpoint=false`；目前没有持久化 checkpoint。
- 这不是硬实时调度器，也未接入 Flet UI/SimulationController 的正式运行线程。
- 完整工作台仍使用旧批量模型路径，尚未切换到该 runner。

### 验证
- 新增 `tests/test_streaming_runtime.py`，覆盖 pause/resume、cancel（启动前及运行中）、自然完成、异常失败、生成器关闭、不可重启和非持久化快照声明。
- 本轮 CI 将纳入该测试和新模块 compileall。

## 24. 工作台分步实验模式接入（2026-12-01）

### 本轮改动
- `SimulationController` 新增 `incremental` 执行模式分支：初始化现有系统模型，生成旋转输入，创建 `StreamingGyroSession` 和 `StreamingSessionRunner`，在后台工作线程逐块消费。
- 每个真实数据块通过既有 stream callback 送到监控面板；进度以已处理样本数/输入样本数计算，来源是 Runner 会话计数，不再使用墙钟时间估算。
- 暂停时由 UI 请求 Runner 在当前 chunk 完成后进入 PAUSED，并由工作线程等待事件；恢复后继续同一 generator。
- 停止通过线程安全的取消请求和唤醒事件传递，实际关闭 generator 由工作线程在 chunk 边界执行，避免从 UI 线程跨线程关闭正在执行的 Python generator。
- 监控面板新增明确标注的“分步仿真（实验模式）”，并启用暂停/恢复/停止；快速仿真与“批量计算后回放”保持独立。
- 状态回调驱动按钮可用状态和文案；编译检查纳入 controller/UI/runtime 文件。

### 关键限制
- 实验模式当前运行 `StreamingGyroSession` 的已实现信号/噪声/故障/统计原语；默认不自动创建已标定的稳频/抖动双环，因为它们的物理参数仍未标定。
- 该模式不是现有 `simulate()` 的等价替代；不应将其实验输出解释为经过完整物理验证的整机结果。
- 当前分块噪声和随机故障为 chunk-size 可复现可能预先生成完整随机数组；不是严格常数内存。
- 暂停/取消是块边界协作式，不能中断当前 chunk；没有持久化 checkpoint。
- 由于这条路径尚未完成真实 Windows 浏览器交互和长时间运行测试，暂不移除“实验模式”标签，也不把其作为默认模式。

### 验证
- Runner 单元测试此前已通过（Push/PR：`46659633912` / `46659624716`）。
- 本轮新增 controller/UI 集成后，Actions 检查正在运行；需以最新 commit 对应的两条检查全绿为准。

## 25. 分步工作台集成后的运行语义修正（2026-12-01）

对接 UI 后复核控制链，发现并修正三个实际问题：
1. 控制器状态接口此前将 `is_paused` 固定返回 false，现改为读取 Runner 状态，并返回已处理/总样本数及样本驱动百分比。
2. `iter_noisy_signal_chunks()` 此前未返回 `beat_frequency`，导致分步模式的监控曲线无法绘制拍频；现已输出该字段并增加回归测试。
3. 分步会话完成后返回的是会话统计摘要，不是批量仿真数组字典；此前若继续调用批量 `data_callback` 会把摘要误送到结果面板，现分步模式只使用逐块回调，不再走批量结果回调。

另增加启动互斥锁与 launching 标志，防止快速重复点击启动造成多个 worker；启动早期的停止请求不再被分步会话初始化覆盖，取消仍由 worker 在块边界处理。

### 验证
- 拍频字段回归测试的 Push CI PASS：`46661744426`。
- 最新 controller 启动竞争修复后续 Push/PR 检查待最新提交触发完成。
- 上述改动仍未替代 Windows 浏览器实机操作验收。

## 26. 控制器线程级集成测试（2026-12-01）

新增控制器测试覆盖：
- 后台 worker 正在运行时重复调用 start_simulation() 会被拒绝，不会创建第二个线程。
- incremental 模式在 runner 初始化前收到 stop 请求时，取消标志不会被会话初始化覆盖。
- get_simulation_status() 从 runner 读取 paused 状态、processed/total samples 和样本驱动百分比。

### 当前验证边界
这些测试验证线程启动互斥、取消请求保留和状态接口，不等同于在 Windows/Flet 实机上对真实物理模型做端到端压力测试。最新提交 `e879a43ead2346e2aea2cbf1d0e601fe23e535c2` 的 CI 正在执行。

## 27. 批量—分步确定性基准与噪声语义对齐（2026-12-01）

### B1 确定性对照
- 新增批量 `simulate()` 与分步理想信号链的对照测试。
- 在噪声关闭、无故障、零 RSS 误差及零控制输出夹具下，逐点比较 time、rotation_rate、frequency_shift、beat_frequency、phase_output、accumulated_phase。
- 数值容限：rtol=1e-12、atol=1e-12。
- 首次 CI 失败原因是测试夹具未提供 `sagnac.cavity.finesse`，已补齐夹具并重新运行；这不是生产模型故障。

### 发现并修正的模型语义差异
- 原批量 `simulate()` 默认只叠加 white + flicker 噪声，不叠加 Brownian 噪声。
- 分步 `iter_noisy_signal_chunks()` 此前默认还叠加 Brownian，导致默认分步工况与批量基线不是同一噪声模型。
- 现将 Brownian 改为显式 `include_brownian=True` 才启用；默认分步噪声与批量路径一致，只包含 white + flicker。
- 测试分别验证默认 Brownian 为零，以及显式启用后 Brownian 非零；原分块随机可复现测试明确开启 Brownian。

### 仍未声称的内容
- B1 只验证无噪声、无故障、零误差基准信号，不代表 B2/B3/B4 的统计/频谱对照已完成。
- 批量与分步随机噪声目前还没有同 seed 逐样本完全一致的统一随机流契约；需要后续增加可注入 RNG/seed 的批量仿真入口，才能进行严格随机样本配对。
- 九种故障的分块一致性测试仍是分块实现自身的 chunk-boundary 测试，尚未逐种与 legacy batch fault injection 配对。

### B2 白噪声/1f 噪声统计补充
- 新增回归测试检查白噪声标准差与 `1e-3 * noise_level` 的尺度关系、1/f 噪声幅值缩放及默认 Brownian 关闭。
- 该测试使用可控的 1/f 生成器替身隔离噪声幅值契约；不替代真实 1/f PSD 斜率估计，也不构成批量/分步同随机种子的逐样本配对。
## 28. 批量仿真 RNG 注入与随机工况配对（2026-12-01）

### 实现
- LaserGyroSystemSimulator.simulate(rotation_profile=None, seed=None) 增加可选 seed；未传 seed 时保留旧的全局 NumPy 随机源行为。
- add_noise(..., rng=None) 支持注入 Generator；白噪声和频域 1/f 噪声使用同一随机流。
- ErrorBudgetAnalyzer.monte_carlo_analysis(n_samples, rng=None) 支持注入 Generator，Gaussian/Uniform/Triangular 误差源均可复现。
- 批量路径中的基础相位误差和六类随机故障改用同一 Generator。
- 分步噪声路径的抽样顺序调整为与批量路径一致：先白噪声、再 1/f；Brownian 仍是显式 opt-in。

### 验证
- 新增同 seed 批量 add_noise 与分步 iter_noisy_signal_chunks 的白噪声 + 1/f 逐样本配对测试。
- 新增同 seed 批量 simulate() 随机输出重放测试，覆盖频移、相位、累积相位及 Monte-Carlo 样本。
- 新增实际 ErrorBudgetAnalyzer RNG 注入重放测试，覆盖三种误差分布。

### 发现的测试夹具问题
- 初次 CI 失败包含：旧确定性测试夹具的 Monte-Carlo stub 未接受 rng 参数；配对测试误用 NumPy assert wrapper；seed replay 测试没有替换需要 SciPy 的 1/f 生成器。
- 已修复夹具，生产代码保留真实 SciPy 1/f 实现；CI 中通过替身隔离随机流顺序与可复现契约。

### 仍未完成
- 批量 simulate() 的 seed 与分步 session 的全链路随机流尚未形成完全统一的跨所有模块 API；本轮配对仅验证白噪声和 1/f 噪声通道。
- Monte-Carlo 误差源的批量/分块随机样本配对、九种故障与 legacy batch 的逐项配对尚待完成。
- 真实 1/f PSD 斜率、Brownian PSD 与 Allan 偏差仍未验证。
## 29. 1/f 噪声频谱验证（2026-12-01）

- 将 flicker 噪声频域合成的 IFFT 从 SciPy fftpack 改为 NumPy FFT，生成公式与频谱构造不变，减少测试和运行环境的额外依赖。
- 新增 PSD 斜率测试：固定 seed 生成 8192 点 1/f 噪声，使用 rFFT periodogram，在 5–1500 Hz 区间对 log10(power) 与 log10(frequency) 线性拟合，斜率目标 -1.0，容限 ±0.03。
- 同时检查输出标准差归一化至 1e-7。
- 此测试是当前频域合成器的算法回归测试，不等同于实测设备噪声谱验证，也不包含采样窗、泄漏和仪器噪声影响。

本节对应提交：3ed1f590cf041dbdfec8d0ba6fc70e8961e8c7f7；该代码 Push/PR 检查已触发。## 30. Brownian PSD 与 Allan 偏差估计器复核（2026-12-01）

### Brownian 随机游走谱
- 新增随机游走 Brownian 序列的 Welch 风格分段平均 periodogram 回归测试。
- 在 3–1000 Hz 频带拟合 log(PSD)-log(f)，目标斜率 -2.0，容限 ±0.2；这是对离散积分白噪声随机游走实现的算法级回归，不是实测器件噪声分类。

### Allan 偏差估计器
- 新增 allan_analysis.overlapping_allan_deviation(rate_samples, sample_period_s, cluster_sizes=None)。
- 对均匀采样 rate 序列，采用重叠相邻 m 点平均差的标准估计式；输出 tau、Allan variance/deviation、cluster size 和每个 tau 的有效差分项数。
- 严格检查输入维度、有限值、正采样周期和有效 cluster size。
- 将 LaserGyroSystemSimulator._calculate_allan_variance() 改为调用该估计器，校验时间轴均匀采样，并显式记录 sample_period_s 与 input_kind。
- 保留旧的 min 字段仅作兼容；结果解释明确指出最小 Allan deviation 不自动等于陀螺零偏稳定性。

### 验证
- 新增 tests/test_allan_analysis.py：与直接 O(N) 参考实现逐项对照、tau 单位、有效项数、非法输入，以及白色 rate 噪声 Allan deviation 的 tau^-1/2 斜率。
- tests/test_incremental_signal_kernel.py 增加 Brownian 随机游走 PSD 斜率约 -2 的分段平均 periodogram 测试。
- CI 纳入 Allan 测试和新模块 compileall。

### 物理解释边界
- Brownian 测试验证当前实现是积分白噪声型随机游走，其 PSD 斜率预期约 -2；不能将其与任意物理噪声分类直接等同。
- Allan deviation 当前输入是仿真输出的 rate samples；要报告 bias stability，仍需稳定零输入、正确单位、足够长记录、去趋势策略和适用的 tau 区间，并按工程规范报告指定 tau 处的值，而不是全曲线最小值。
- 当前系统的 gyro_output 从带噪声累积相位差分而来；其噪声单位、采样带宽和误差映射仍需单独审计，因此本轮只验证估计器算法，不宣称整机 bias stability 指标已验收。## 31. 九种故障的 legacy batch 公式配对测试（2026-12-01）

- 新增参数化回归测试，将 FaultInjectionStream 分块拼接输出与原 simulate() 中九种故障的误差叠加公式逐点对照。
- 覆盖 optical_imperfection、detector_noise、amplifier_offset、thermal_drift、mechanical_vibration、cavity_leak、mirror_loss、electrode_short、control_loop_failure。
- 使用相同的基线误差序列、故障注入索引、severity、adjusted RSS 和随机种子；随机故障按 legacy 全记录正态数组生成顺序配对。
- 比较容限 rtol=1e-13、atol=1e-13。
- 测试采用非零故障前历史，避免旧批量 amplifier_offset 在注入时刻为零时对空数组求均值产生 NaN；流式实现对 t=0 的零偏移保护仍属于有意的健壮性差异。

### 物理语义边界
- 该测试证明现有代码公式的实现一致，不证明这些故障模型已被真实器件数据标定，也不证明故障诊断性能。
- 当前故障输入仍是误差通道，不等价于对腔体、镜面、探测器、电极和控制执行器的完整机理级故障建模。
- 新测试 Push/PR CI 运行中，结果以最新提交对应的 Actions 为准。## 32. B6 控制响应特性测试（2026-12-01）

- 新增 tests/test_control_response_characterization.py，覆盖稳频环初始频率误差收敛、有限幅值扰动抑制、抖动同步解调 DC 分量恢复，以及阶跃/正弦输入下分块与整批输出一致性。
- 稳频环测试针对当前离散 PID + 一阶执行器 surrogate 的离散模型，不与 legacy ControlSystem 的旧控制环作数值等价宣称。
- 抖动解调测试用同频同相正弦输入，验证乘法解调后的理论 DC 分量 A*a/2；这只验证数字同步解调器，不验证真实机械抖动/光学偏置响应。
- 测试已纳入 Gyro Workbench R1 CI 与 compileall。

### 物理边界
- 当前旧 FrequencyLockLoop.simulate_lock_transient 仅把扰动数组首元素用作初始误差，后续扰动样本没有进入状态更新；旧 DitherControl.demodulate 使用 filtfilt（非因果）且固定假设 1 kHz 采样。它们与新分步因果实现的执行契约不同，因此本轮不做错误的伪等价比较。
- 新闭环参数仍是测试 surrogate 参数，不是设备标定值；响应特性测试不能作为真实稳频性能或稳定裕度验收。
- B6 首轮测试将稳频残差误设为严格单调衰减，CI 显示系统在接近零点时存在轻微阻尼过冲/符号穿越；已将断言修正为有限峰值、无发散和最终收敛，不再要求不符合闭环响应的严格单调性。修订后 CI 重新运行中。

### B6 闭环方程修正
- 响应测试暴露频率锁 surrogate 将执行器绝对输出每个采样点重复加到残余频率误差，造成同一修正被反复积分。已修正为仅将执行器输出相对上一采样的变化量作用于残余误差，并在 reset 时清零上一修正状态。
- 这属于测试发现的生产模型状态方程缺陷，不只是测试阈值问题。
- 抖动解调 DC 分量测试考虑一阶因果低通的有限收敛时间，将绝对误差容限调整为 4e-4；仍检查理论 A*a/2 稳态值。
- 修复后的代码 Push/PR CI 正在运行，结果未出前不登记通过。
### B6 频率锁 plant 扰动语义修正
- 进一步复核发现 disturbance_hz 表示测量端加性频率扰动，不是每个采样点累加到 plant state 的频率增量；此前将其加进存储状态会把持续 N 个样本的阶跃误当成 N 次积分，产生不合理的大偏移。
- 已修正为测量值 = plant residual + 当前测量扰动；plant residual 只由执行器修正量变化更新。测试相应区分 P-only 闭环的静态误差（5/(1+Kp*gain)）与有限时长测量扰动的抑制/恢复。
- 这两处均是 B6 对状态方程的实际缺陷发现和修复；当前执行器仍是一级 surrogate，不能替代真实腔体调谐模型。## 33. B7 综合分块工况回归（2026-12-02）

- 新增参数化综合场景：正常无噪声、探测器噪声、热漂移、机械振动、控制环路故障；按场景组合启用白噪声/1f 噪声、可选 Brownian 随机游走和故障注入。
- 每个场景分别以单块全记录和 1/17/128/511 点分块运行，逐点比较 measured signal、white/flicker/Brownian 分量、faulted error 和 beat frequency。
- 对拼接后的测量信号同时计算 count/mean/std/min/max，验证不同 chunk size 下统计结果一致。
- 固定 seed，故障随机项使用独立 seed，确保对照可复现。

### B7 边界
- 当前 B7 是分块信号—噪声—故障—统计链的集成一致性测试，不代表真实完整 simulate() 中控制系统、Monte-Carlo 误差预算和物理双环均已参与。
- 场景覆盖是代表性组合，不是九种故障与所有噪声/控制组合的全笛卡尔积。
- 由于 batch 控制路径和新分步 surrogate 的执行契约不同，控制环暂不伪装成 batch/stream 完整物理等价；B6 单独验证 surrogate 响应。
- 后续仍需补齐 Monte-Carlo 全样本/分块统计配对、实际系统状态机集成、运行性能与内存测量。
### B7 回归结果
- 奇数长度 1/f 频谱镜像修复后，4097 点综合场景通过。
- Brownian 累积和在不同 chunk_size 下因浮点加法分组产生微小舍入差异，测试改为 rtol=1e-12、atol=1e-18 的逐点对照；不降低噪声模型的物理阈值，只接受浮点运算顺序差异。
- 最终 B7 测试提交 `a13279406f3a9615fe3674fe3f1ce898affed808` Push CI PASS（`46776807284`），PR CI PASS（`46776820114`）。## 34. Monte-Carlo 批量/分块配对与会话收尾集成（2026-12-02）

### 随机流契约
- 批量 ErrorBudgetAnalyzer.monte_carlo_analysis() 新增 seed 参数。seed 模式按误差源使用 SeedSequence.spawn() 建立独立 RNG 子流。
- 分块 iter_error_source_chunks() 使用相同 SeedSequence 派生策略，每个误差源持有独立 Generator；按任意 chunk_size 连续抽样，避免不同误差源交错消费同一个 RNG 导致批量/分块序列错位。
- 旧 rng 参数仍保留兼容；rng 与 seed 不允许同时传入。

### 配对测试
- 新增三类误差分布（Gaussian、Uniform、Triangular）共 10003 个样本的批量/分块全样本配对测试。
- chunk_size=1/17/128/997/10003 均与批量 total_error 逐样本一致；在线 RunningStatistics 的 count/mean/std/min/max 与批量统计一致。

### 会话集成
- StreamingGyroSession.finalize() 在 simulator.error_budget 暴露 error_sources 时，自动执行 1000 样本分块 Monte-Carlo，并返回 monte_carlo_error_statistics。
- 输出包含 count、mean、std、min、max、sample_count、seed；明确不计算精确分位数（quantiles=not_computed_in_streaming_summary）。
- 增加会话收尾测试验证 MC 摘要生成。

### 边界
- Monte-Carlo 汇总独立于时间序列信号样本，不应误解为每个遥测时刻对应一个 MC 误差样本。
- 流式会话目前使用同一 session seed 作为 MC 子流根 seed；批量 simulate(seed=) 内部还会消耗随机流用于噪声和故障，因此跨整个 simulate 与 session 的所有随机变量尚未建立一个统一 SeedSequence 树。
- 分块统计提供精确一阶/二阶矩和极值；未保留全部样本，不提供精确分位数。若要提供精确分位数，需要显式保留样本或排序外存；reservoir 近似应单独标识。
- 代码 Push/PR 检查以本轮最新提交对应 Actions 完成状态为准。
## 35. 命名随机流树统一（2026-12-02）

### 实现
- 新增 random_streams.py，以固定命名顺序从根 seed 派生 signal_noise、phase_error、fault_injection、monte_carlo 四条独立子流。
- 批量 simulate(seed=) 使用相同命名子流：白噪声/1f 使用 signal_noise；相位误差使用 phase_error；随机故障使用 fault_injection；Monte-Carlo 使用 monte_carlo 子 seed。
- StreamingGyroSession 从同一个根 seed 派生相同四条子流，噪声、故障和 MC 分别使用对应子流，避免不同子系统复用同一随机序列。
- seed=None 时继续使用 NumPy 全局 RNG，保留旧调用兼容。

### 测试
- 新增 test_random_streams.py，验证同根 seed 可复现、各命名子流独立、seed=None 保持全局 RNG 兼容。
- 会话测试更新为校验派生后的 monte_carlo seed。
- 批量 simulate 的 MC 测试替身更新为支持 seed 参数。

### 边界
- 命名子流为新增可复现契约；后续新增随机子系统应追加 stream 名称，不得重排既有名称。
- 批量和分步路径的同名子流现有相同根 seed 派生策略；但完整故障误差模型与会话 baseline 误差通道是否逐样本同义，仍需端到端对照验证。
- 当前 MC 在线会话只返回精确一阶/二阶矩和极值，不计算精确分位数。
- 本轮 CI 曾暴露测试替身未支持新增 seed 参数，已修复并重新运行；最终状态以最新提交 Actions 为准。
## 36. 统一随机流与实验历史管理首版（2026-12-02）

### 命名随机流树
- 新增 random_streams.py，从根 seed 派生 signal_noise、phase_error、fault_injection、monte_carlo 四条独立子流。
- 批量 simulate(seed=) 和 StreamingGyroSession(seed=) 使用同名子流，噪声、相位误差、故障和 Monte-Carlo 不再共用同一 RNG 序列。
- seed=None 继续使用 NumPy 全局 RNG，兼容旧调用。

### SQLite 实验历史
- 新增 operator/simulator/experiment_history.py，使用标准库 sqlite3 建立 experiments 表及 created_at 索引。
- 每次控制器运行记录 run_id、创建/开始/结束时间、模式、seed、状态、配置 JSON、紧凑结果摘要和错误信息。
- 终态包括 completed/cancelled/failed；初始化失败也留下 failed 记录。
- 结果摘要仅保留关键时序数组的 count/min/max/mean 和会话统计，不把完整时序数组写入 SQLite。
- 控制器在批量模式向 simulate(seed=) 传入配置 seed，在分步模式向 StreamingGyroSession 传入同一根 seed。
- 监控面板新增最近 8 条实验历史的刷新/展示，显示时间、模式、状态、样本数和 seed。
- 更新 operator/README.md，纠正旧文档中“仅两种模式、暂停停止不可用”的过期说明。

### 测试
- 新增 tests/test_random_streams.py：命名子流独立、相同 seed 可复现、seed=None 兼容。
- 新增 tests/test_experiment_history.py：SQLite 生命周期、completed/cancelled/failed、摘要压缩和参数校验。
- 扩展控制器测试：批量完成记录及初始化失败记录。

### 边界
- SQLite 当前保存实验索引与摘要，不保存完整原始波形；历史记录不能单独重建完整波形回放。完整 NPZ/CSV 工件存储和关联仍待实现。
- 历史界面目前只显示最近 8 条记录；尚无筛选、详情、删除、对比和导出。
- 批量与分步同名 RNG 子流派生策略一致，但故障/相位误差通道的物理语义仍需更完整端到端配对。
- 最新代码提交的 Push/PR CI 尚在运行，需以最新 SHA 对应结果登记验收。
### 本轮最终 CI 登记
- 最新提交 `0b8776301c97f83726331f71afb884335b6861d8` 的 Push CI PASS（`46782092059`），PR CI PASS（`46782083985`）。
- 实验历史核心提交 `e04b0ecae902227cc9906014823db38706fcf224` 的 Push/PR CI 均 PASS（`46781991776` / `46781999394`）。

## 37. 原始实验结果工件与历史回放接入（2026-12-02）

### NPZ 工件
- 新增 `save_result_artifact()`：对已完成的 fast/realtime 批量运行，将数值型一维/多维数组保存为压缩 NPZ，按 run_id 命名，写入 output_dir/experiments。
- 文件采用临时文件写入、flush/fsync 后原子 replace，避免进程中断留下半写文件被登记为正式工件。
- SQLite experiments 表新增 artifact_path；初始化时检查旧表结构并执行 ALTER TABLE，兼容此前已创建的历史数据库。
- 新增 `load_result_artifact()`，固定 `allow_pickle=False`，拒绝 object/pickle 数组。
- 历史详情下拉仅显示 completed 且存在工件路径的记录；加载后沿用原有数据通道列表与绘图能力，存在 time 数组时使用真实时间轴绘图。

### 控制器生命周期
- fast/realtime 完成时保存原始数值数组并将工件路径写回对应 run_id。
- 若 NPZ 工件写入失败，仍必须写入实验终态；记录保持 completed，并在 error 字段标明结果文件保存失败，避免历史记录永久卡在 running。
- incremental 当前会话结果只保留统计摘要，没有缓存完整时序数组，因此本轮不为其伪造 NPZ；后续需增加有界/可配置原始数据 sink 后再支持完整回放。

### 测试
- NPZ 数值数组往返逐项一致。
- 历史记录保存 artifact_path 并能重新读取。
- object 数组在 allow_pickle=False 下拒绝加载。
- 控制器批量完成时生成工件并关联历史记录。

### 边界
- 目前只持久化批量 fast/realtime 的数值数组；控制结果嵌套结构、Monte-Carlo 全样本和非数组元数据不进入 NPZ，摘要仍在 SQLite。
- 历史回放加载已接入 ReplayPanel，但需要 Windows/Flet 实机确认交互与文件选择器行为。
- 历史筛选、删除、跨实验曲线叠加对比、CSV 导出与报告仍待实现。
- 分步模式完整波形持久化暂缓，避免未经内存预算就把高采样率完整波形全部缓存到内存。
### NPZ 回放 CI 修复与迁移回归补充
- NPZ 往返测试初次 CI 失败是测试断言 helper 签名问题，不是文件内容损坏；改为直接使用 `np.array_equal` 比较保存前后数组。
- 最新修复提交 `7388283a5818877071fed5e38fda9b6b62449cd5` Push/PR CI PASS（`46783475404` / `46783467733`）。
- 新增旧 SQLite schema 迁移测试：预置无 artifact_path 的历史表，实例化 Store 自动 ALTER TABLE，随后完成一条新记录并验证 artifact_path 为 null。
- 迁移测试提交 `ac09e4f1457b8090c635d124735e62b4ad3a3ef8` 的 CI 正在运行，结果待登记。

### NPZ 工件与历史迁移最终验收登记
- NPZ 工件/回放提交 `7388283a5818877071fed5e38fda9b6b62449cd5` Push/PR PASS：`46783475404` / `46783467733`。
- 旧 SQLite schema 自动迁移测试提交 `ac09e4f1457b8090c635d124735e62b4ad3a3ef8` Push/PR PASS：`46783531137` / `46783543229`。
- 当前最新审计文档提交 `389790074b36876cc57507e58204e7338cef662e` Push/PR PASS：`46783599995` / `46783590118`。

## 38. 历史详情、多工况摘要对比与 CSV 导出（2026-12-02）

### 历史详情
- ReplayPanel 历史记录下拉支持查看 run_id、状态、模式、seed、起止时间、样本数、工件路径、完整保存配置 JSON、紧凑统计摘要和错误信息。
- 只有 completed 且关联 NPZ 的记录可直接加载原始波形；所有历史记录可用于元数据摘要对比。

### 多工况对比
- 新增 compare_run_summaries()，只对两条记录都存在的 rotation_rate、frequency_shift、beat_frequency、phase_output 指标进行比较。
- 对 count/min/max/mean 输出 A、B 和 B-A 差值；缺失指标不补零、不推断。
- ReplayPanel 增加 A/B 两个历史记录选择器和“对比工况”操作；没有共同指标时明确提示。

### CSV 导出
- 新增 export_run_csv()，从安全加载的 NPZ 工件导出一维数值通道，UTF-8 BOM 编码，run_id 命名。
- 要求参与导出的通道长度一致；不一致时拒绝生成错位 CSV。
- 默认写入 output_dir/exports，采用临时文件、flush/fsync 和原子替换。
- ReplayPanel 在选择具有工件的历史实验后提供“导出 CSV”。

### 实验报告科学性修正
- 重写 AnalysisPanel 报告正文：只汇总实际配置与当前结果数组的 count/min/max/mean/std。
- 删除旧模板自动宣称“性能指标符合设计要求”“噪声在预期范围内”等没有证据支持的结论。
- 报告明确说明未标定 surrogate 不可解释为实测性能；零偏稳定性、角度随机游走、标度因数非线性度、带宽等必须经过单位、标定工况、采样条件和估计方法专项验证。
- 报告使用 UTF-8 写入 output_dir/reports。

### 测试与 CI
- 新增 compare_run_summaries 共同指标/差值测试。
- 新增 CSV 导出头部、时间轴和行数测试。
- 新增 AnalysisPanel 报告测试，确认只输出实测数据统计并包含验证边界。
- 报告功能提交 `029fcd7ebd2dc67470f271a3f26213f670edbc9c` Push/PR PASS（`46786290770` / `46786296845`）。
- 对比和 CSV 导出提交 `4a1050fbedcf2a2530cbd09b20e9983ad40538ab` 的 Push/PR PASS（`46786070107` / `46786076936`）。

### 边界
- 对比目前是摘要统计对比，不是原始波形重采样/时间对齐后的叠加图；不同采样率或不同记录长度不可直接做逐点差值。
- CSV 当前导出所有等长一维数值通道，不含嵌套对象、二维通道和 Monte-Carlo 原始样本。
- 本轮 UI 已接入代码并通过 CI，但仍未完成 Windows/Flet 实机验收。
## 39. 历史管理收尾与分步波形分块持久化（2026-12-02）

### 历史查询与删除
- ExperimentHistoryStore.list_runs() 增加 status、mode、search 过滤；search 覆盖 run_id、config_json 和 error，保留 limit 上限。
- 新增 delete_run()：删除 SQLite 记录前校验 artifact_path 必须位于数据库同级 experiments 管理目录，拒绝目录外任意路径删除。
- 普通 NPZ 删除单文件；分步 manifest 删除对应 `.chunks` 目录；无 artifact 的失败/取消记录只删除数据库行。
- ReplayPanel 增加状态、模式、关键字筛选，以及确认后删除记录和其 Gyro 管理目录工件。

### 分步波形有界持久化
- 新增 ChunkedResultWriter，每个分步数据块独立压缩为 NPZ，单次只持有当前 chunk 的数组；写入使用临时文件、flush/fsync 和原子 replace。
- 完成后写入 manifest.json，包含格式版本、run_id、通道列表、样本数和有序 chunk 文件列表；SQLite artifact_path 指向 manifest。
- SimulationController 在 incremental 模式每得到一个数据块即写盘；成功后 finalize manifest 并关联历史记录；取消/失败则 abort 清理未完成工件，不把部分数据标记为完整结果。
- load_result_artifact() 支持 manifest 回放，校验文件名、目录边界、文件存在、通道集合/维度/长度和总样本数；NPZ 仍固定 allow_pickle=False。
- 删除分步历史时移除整个 `.chunks` 目录；CSV 导出可复用 manifest loader，将分步历史数据导出为统一 CSV。

### 测试
- 新增 chunked writer 多块往返、通道集合变化拒绝、abort 清理、manifest 路径穿越拒绝测试。
- 新增历史按 mode/status/search 过滤、删除 NPZ 工件、目录外 artifact_path 删除拒绝测试。
- 这些功能已纳入 tests/test_experiment_history.py 与 Gyro Workbench R1 CI。

### 重要限制
- 写盘是分块有界内存；ReplayPanel 加载完整历史波形时仍会将各块拼接进内存，超大记录的可视化仍需增加窗口化/抽取加载。
- 分步信号生成器目前仍可能在底层预生成完整记录的 1/f 随机实现；本轮只解决结果持久化不累积完整波形，不宣称整个分步计算路径已完全 O(chunk_size) 内存。
- Windows/Flet 实机验收仍未完成；历史筛选/删除的真实交互和长记录回放性能仍需实机验证。
## 40. 长记录窗口化回放与分块读取优化（2026-12-02）

### 实现
- 新增 `load_result_window(artifact_path, start, stop, max_points)`，按样本区间加载并按 max_points 降采样。
- 对 chunk manifest 增加 `chunk_sizes` 索引。新格式可根据样本范围跳过完全不相交的数据块，不解压无关 NPZ；旧 manifest 没有 chunk_sizes 时采用兼容扫描。
- 对单文件压缩 NPZ，因 ZIP/NPZ 不提供数组内部随机访问索引，仍需解压后切片；该限制在接口文档中明确。
- ReplayPanel 增加起始样本、结束样本和最多绘图点数输入；加载历史结果/加载数据窗口统一使用窗口加载器。
- UI 显示总样本量和当前窗口降采样后的绘图点数。

### 测试
- 构造 10 个数据块的分步实验，读取 25:45 区间且 max_points=5；验证只打开第 3、4 个数据块，并得到正确抽取的时间和信号数组。
- 增加非法窗口边界测试。
- 此测试同时验证窗口读取没有遍历/解压全部不相交分块，是回放 I/O 复杂度的回归约束。

### 性能边界
- 分块 manifest 回放只解压与窗口相交的块，内存峰值与窗口大小及相交块数相关。
- 降采样目前采用固定 stride 抽取，不是峰值保持或抗混叠重采样；适合交互预览，不可替代科研分析的原始全采样数据。
- 单文件 NPZ 仍需整体解压，后续可考虑统一将大记录迁移到 chunk manifest 格式。
- 当前 CI 对新窗口读取测试正在运行，最终以提交 SHA 对应 Push/PR 状态登记。
### 窗口读取测试断言校正
- 首轮窗口测试期望只打开 2 个数据块，但区间 `[25,45)` 实际与 `[20,30)`、`[30,40)`、`[40,50)` 三个块相交；CI 正确报告实际打开 3 个块。
- 已修正测试预期为 3 个相交块，并保持对其余 7 个不相交块不打开的断言。此修订不放宽生产读取逻辑。
- 修订提交 `dd18bf305de27a1421febb7798199dbb93609732` 的 Push/PR CI 运行中，待最终结果登记。

## 41. 分步 1/f 噪声有界状态生成与峰值保持预览（2026-12-02）

### 1/f 噪声分块生成
- 新增 PinkNoiseStream，采用 stateful Voss-McCartney octave-row 更新；状态只保留固定数量（默认 16）的行值、计数器和 RNG，不分配与总记录长度相同的 flicker 数组。
- iter_noisy_signal_chunks() 改为逐 chunk 生成 white、pink 和可选 Brownian 分量；white/pink/Brownian 使用独立 RNG 子流，确保 chunk_size 变化不改变同 seed 的各噪声序列。
- streaming pink noise 对数 PSD 斜率测试覆盖 2–100 Hz，目标 -1.0 ±0.15；标准差目标 1e-7，相对容差 8%。
- 增加 10003 点跨 chunk_size=1/17/128/997/8860 逐样本完全一致测试，并检查 generator 内部 pink state 固定为 16 行。
- 明确批量 simulate() 仍使用整段 FFT 1/f 实现；流式 Voss-McCartney 是有界状态近似，不能声称与 legacy FFT realization 逐样本一致。二者的频谱统计分别验证。

### 峰值保持降采样
- load_result_window() 新增 downsample_mode=minmax|stride，默认 minmax。
- minmax 按窗口分桶，保留每桶极小值/极大值样本索引，并对 time 和其他通道使用同一索引；保证尖峰不会像固定 stride 那样轻易丢失。
- ReplayPanel 增加“峰值保持/固定步长”选择；默认峰值保持。
- 新增窄脉冲回归测试，1000 点信号仅一个采样点出现幅值 100，40 点预览仍必须保留该尖峰和对应时间。

### CI 与边界
- 首轮将旧的“流式 flicker 与批量 FFT 逐样本配对”测试继续沿用，CI 正确暴露两种不同随机过程不应要求 bitwise equality；已将验收改为流式统计特性、同 seed 分块不变性和有界状态。
- streaming pink-noise 测试提交 `f4132ea1d99eb64744f170ecf194c21417ce65a5` Push/PR PASS（`46805591287` / `46805596553`）。
- 新增 minmax 尖峰保持测试及更明确的 chunk 采集断言后，最新代码/文档 CI 以最新 SHA 对应 Actions 为准。
- minmax 是交互预览算法，不是科研用抗混叠滤波器或完整峰值包络；精密分析仍需原始全采样数据。
- 当前 rotation_profile 仍在会话开始时持有完整输入数组；本轮解决的是 1/f 随机实现不再按总记录长度分配数组，不宣称整条仿真管线已完全 O(chunk_size) 内存。

## 42. 分步路径峰值内存边界审计与下一轮工作（2026-12-02）

### 本轮代码审计发现
当前分步路径已经将 pink noise 状态、输出波形写盘和窗口化回放做成分块处理，但仍有几处与记录总长度成正比的常驻分配，不能宣称整条路径 O(chunk_size)：

1. `SimulationController._run_incremental_session()` 先调用 `generate_rotation_profile()`，一次性生成完整旋转输入。
2. `LaserGyroSystemSimulator.generate_rotation_profile()` 同时生成完整时间轴并写入 `self.time_vector`。
3. `StreamingGyroSession` 将旋转输入转换并保存在 `self.rotation_profile`，会话生命周期内一直持有。
4. `iter_noisy_signal_chunks()` 目前仍依赖完整旋转数组和完整时间轴切片。
5. `FaultInjectionStream` 保存完整 `time_axis`，对六类随机故障还预生成完整 `random_fault_record`。
6. `ChunkedResultWriter` 已按块落盘，但这只约束输出持久化，不会自动消除上述输入/故障状态分配。

### 下一轮实施顺序（P6，不改变物理模型）
- P6.1：为 step/sine/ramp 三种确定性输入增加按样本区间生成的接口；逐块生成时间轴和旋转输入，不创建完整 `time_vector`。random profile 继续保留现有滤波实现，除非能证明分块滤波与原实现的边界语义一致，不做不等价替换。
- P6.2：将 `StreamingGyroSession` 改为消费总样本数及分块输入源，不再强制持有完整 `rotation_profile`；保留现有 ndarray 输入兼容。
- P6.3：将 `FaultInjectionStream` 的注入索引改为由采样周期/样本数计算；随机故障改为持久 RNG 按块抽样，并用多种 chunk_size 做固定 seed 逐样本一致性测试。若 NumPy 抽样器的分块调用不能保持既有序列，则保留旧路径并明确内存成本，不以降低可复现性换取表面优化。
- P6.4：补充长记录峰值内存/运行时间基准，分别测量输入生成、噪声/故障处理、结果写盘和回放窗口；报告样本数、chunk_size、峰值 RSS、耗时及环境，不把单元测试结果写成硬件性能结论。
- P6.5：完成 Windows + 浏览器真实启动和端到端操作验收，覆盖正常快速仿真、分步仿真、暂停/恢复/取消、历史详情、窗口回放、CSV 导出和异常退出后的历史状态。

### 验收边界
- 在 P6.1–P6.3 完成前，分步路径仍不得标记为“全链路有界内存”或 O(chunk_size)。
- 对 random profile 不得使用逐块独立滤波替代整段 `filtfilt`，否则会改变边界瞬态和统计特性。
- 暂停/取消仍是块边界协作式，不是硬实时中断；checkpoint 仍仅为进程内 generator 状态。
- CI 通过只证明自动化契约；Windows/Flet 实机验收、长记录真实峰值内存和耗时必须单独提供证据。
- 不扩展到执行器标定、真实机械抖动建模或整机性能指标认证；这些超出 R1 当前工作台收敛范围。


## 43. P6.1/P6.2 确定性输入分块生成（2026-12-02）

### 实现
- 新增 `_rotation_profile_chunk(start, stop, total, profile_type)`，step/sine/ramp 按样本索引计算局部时间轴和旋转输入，不分配整段时间/旋转数组。
- 新增 `iter_rotation_profile_chunks(chunk_size, profile_type)`，按 chunk_size 逐块产出确定性输入。
- `iter_noisy_signal_chunks(rotation_profile=None)` 改为直接消费输入块；显式 ndarray 输入继续兼容。
- `StreamingGyroSession` 支持不持有 rotation_profile，仅记录 sample_count；工作台 incremental 入口不再调用 `generate_rotation_profile()`。
- random profile 依赖整段 `scipy.signal.filtfilt`。分步分块接口明确拒绝该 profile，不以分块独立滤波伪造等价结果；快速批量路径保留原实现。

### 回归验证新增
- step/sine/ramp 对 chunk_size=1/7/64 分别与 legacy `np.linspace` 时间轴及对应解析表达式对照。
- noisy incremental kernel 在 rotation_profile=None 时逐块输出，验证总样本数、每块长度及 `simulator.time_vector is None`。
- random profile 分块入口必须明确拒绝，不允许静默回退到整段分配。

### 尚未完成
- P6.3 故障流仍保留完整 time_axis，六类随机故障仍预生成整段 random_fault_record；这是下一项内存热点。
- P6.4 峰值 RSS/耗时基准和 P6.5 Windows/Flet 端到端实机验收未完成。
- 因而本轮只登记“确定性输入生成分块化”，不登记全链路 O(chunk_size) 或 R1 完成。


## 44. P6.3 故障注入流有界状态改造（2026-12-02）

### 实现
- `FaultInjectionStream` 增加不持有完整 time_axis 的模式：通过 total_samples/duration 推导采样时刻和故障注入索引；原显式 time_axis 调用方式继续兼容。
- 六类随机故障不再预生成整段 `random_fault_record`，改为持久 Generator 在每次 apply_chunk() 中按块抽样。
- 固定 seed 下，NumPy Generator 的正态序列按连续块请求保持与整段请求一致；新增 chunk_size=1/7/全记录的逐样本配对测试。
- 热漂移和机械振动使用样本索引/局部时间块计算，不再依赖整段时间轴。
- StreamingGyroSession 改为向故障流传入 total_samples/duration，不再构造完整 np.linspace 时间数组。

### 验证新增
- 九种故障均对照旧显式时间轴路径；检查分块路径不持有 time_axis 或 random_fault_record。
- 随机故障、热漂移、机械振动和放大器偏置均纳入 chunk_size 配对测试。
- 之前 P6.1/P6.2 的 step/sine/ramp 分块输入测试继续保留。

### 当前剩余边界
- rotation_profile=None 的分步工作台路径已消除完整确定性旋转输入和完整时间轴；FaultInjectionStream 已消除整段随机故障数组。
- 噪声与故障每次仅保留当前块和固定大小状态；但完整链路峰值 RSS 尚未实测，不能仅凭代码结构宣称已通过内存性能验收。
- 随机旋转剖面仍不支持分步模式，快速批量模式保留 legacy 整段 filtfilt。
- 仍需完成 P6.4 长记录峰值 RSS/耗时基准、P6.5 Windows/Flet 实机端到端验收。


### P6.1–P6.3 首轮 CI 反馈与修正记录（2026-12-02）
- 旧提交 `487e5a410d573701efb826f8bb43937bc790fc1f` 对应 Actions run `46818731378` 失败：输入分块改造时一次字符串替换误改了既有 ideal-chunk 的 time 字段，并在 noisy-chunk 循环残留旧的 end/start 变量引用；另有一条 random profile 错误消息断言不匹配。
- 已在后续提交修正：`eb8c2fbb9f5783c1859eacf36ce81e4618523621` 修复分块局部变量和时间轴；`1aadcac290ba6f479fec628271150299b0d23b11` 修正 random profile 限制断言。
- P6.3 实现及配对测试提交：`d866aa3fd7fcced9a97f9f49615b9c54c2430ddd`、`ba82b3232eb7f5bbcce4aa728dfeffd9e4795336`、`a51b10bf358435976966b4e643fb2a90f3d6071a`、`efd5b93324a636fd3a0b77de5a4658ce95ff1188`。
- 当前最新 head 为后续修正提交；截至本记录，GitHub 接口未返回该 head 的新 Actions run 或 combined status。因此，旧 run 的失败不能作为最新代码的最终结论，最新代码也不能登记 CI PASS。必须在有新运行结果后再验收。


## 45. P6.4 性能基准工具与样本数契约（2026-12-02）

### 样本数契约修正
- 分步工作台以校验后的 sample_count 为记录长度契约，不再要求通过 duration * sample_rate 的浮点乘积反推每个调用的确切样本数。
- iter_rotation_profile_chunks() 和 iter_noisy_signal_chunks() 增加可选 total_samples/sample_count 参数；StreamingGyroSession 将自身 sample_count 传入内核输入生成器。
- 增加显式 sample_count=21、duration=1、sample_rate=20 的回归用例，防止浮点乘积/舍入导致分步输入比 UI 声明少一个样本。

### 性能基准工具
- 新增 scripts/benchmark_incremental_memory.py，通过真实 StreamingGyroSession + ChunkedResultWriter 跑完整分步链，输出 JSON 证据。
- 使用 psutil 每 10 ms 采样进程 RSS，报告基线 RSS、峰值 RSS、峰值增量、样本吞吐率。
- 分别计时 chunk compute loop、chunk NPZ 写入、manifest finalize 和 manifest 窗口回放；记录 artifact bytes、回放点数、OS/Python/NumPy/psutil 版本、工况、故障、seed 和 chunk_size。
- 脚本以唯一 run_id 写入独立 chunks 目录，避免覆盖既有实验数据；通过文件路径加载历史模块，避免 Python 标准库 operator 命名冲突。
- CI 仅 compile 脚本，不将性能数值作为跨机器硬阈值；真实性能结果必须在目标 Windows 设备上运行并保存 JSON。

### 建议实测矩阵
- 固定样本数 2,000,000，分别运行 chunk_size=10,000 / 50,000 / 100,000。
- 固定 chunk_size=50,000，分别运行 samples=500,000 / 2,000,000 / 5,000,000。
- 每组使用独立进程、相同 Python/依赖/电源模式；先跑一次预热，再保留正式 JSON。
- 至少覆盖 fault=none 与 detector_noise；随机故障测试应确认固定 seed 及 chunk-size 不变性。
- 报告中区分 RSS 峰值采样、算法吞吐、压缩写盘和窗口回放；不得将单机样本直接外推为所有 Windows 设备的性能保证。

### 验收边界
- 本轮只提供可重复的基准工具和样本数契约修正；尚未在真实 Windows 设备取得 RSS/耗时测量值。
- 脚本运行输出是 P6.4 实测证据；CI 编译通过不代表性能验收通过。
- R1 仍需 P6.5 Windows/Flet 实机端到端验收。


### P6.4 CI 冒烟实测结果（Linux runner，2026-12-02）
- Workflow run 46824192411 全部步骤通过：173 tests passed；incremental pipeline benchmark smoke passed；artifact 上传通过；compileall 通过。
- 冒烟工况：20,000 samples、chunk_size=1,024、100 kHz、sine profile、detector_noise、seed=20261202；实际输出样本数 20,000。
- 环境：Linux x86_64 runner、Python 3.11.18、NumPy 2.4.6、psutil 7.2.2。
- RSS：基线 156,790,784 bytes，峰值 161,669,120 bytes，观测增量 4,878,336 bytes（约 4.65 MiB）。RSS 每 10 ms 采样，且基线在导入后采集；该数值只描述本次短记录 CI 进程。
- 时间：compute loop 0.1001 s，chunk write 0.4641 s，manifest finalize 0.00050 s，窗口回放 0.0301 s，总耗时 0.5967 s，吞吐约 33,520 samples/s；工件 1,308,372 bytes。
- 证据 artifact：gyro-incremental-benchmark-smoke，Actions run 46824192411；artifact SHA-256 为 ade9ff21dbaac80b9823c57aff6ad884c56953be7ffb382e604fe23edf3569f1。
- 解释限制：这是 GitHub Linux runner 上 20k 样本的冒烟测试，不是 Windows 实机或长记录性能验收；不能据此推断 2M/5M 样本的内存曲线或目标电脑吞吐。P6.4 仍需执行文档中的 Windows 样本数/chunk_size 矩阵。

### P6.4 冒烟阶段 CI 依赖修正
- 首轮冒烟执行依次暴露 control、PyYAML 以及顶层 src 包初始化时加载无关 circuit_level/networkx 的依赖耦合。
- CI 补齐系统级真实模型所需 control/PyYAML；基准脚本改为建立仅指向 src/system_level 的命名空间包，避免为了测量系统级模型而加载无关电路、器件和可视化子系统。
- 最终 run 46824010621 全绿；此修正只隔离基准脚本加载边界，不改变生产仿真模型的导入行为。


## 46. Windows 长记录基准矩阵与回放内存口径修正（2026-12-02）

### Windows runner 矩阵
- 新增 windows-latest 性能矩阵：500k/50k、2M/10k、2M/50k、2M/100k、5M/50k；每个 case 独立进程，上传 JSON 工件。
- 基准现使用 psutil 的进程峰值工作集字段（Windows 可用 peak_rss/peak_wset）与 10 ms RSS 采样值的较大者，避免仅靠周期采样漏掉短时峰值；同时保留 sampled/native 两个原始字段。
- Windows RSS 对应 Working Set，表示当前驻留物理内存页；它不是进程私有提交内存。解释时需同时注明测量定义，必要时后续补充 USS/Private Bytes。参考 psutil 文档及 Windows PROCESS_MEMORY_COUNTERS 定义。

### 首轮 Windows 结果的测量口径问题
- Run 46825034811 的首轮矩阵已产生 500k/50k、2M/10k、2M/50k 的结果工件；其中 500k/50k 的峰值增量约 112.6 MiB，2M/10k 约 402.2 MiB，2M/50k 约 410.5 MiB。
- 复核发现基准将整个记录作为回放窗口（start=0, stop=emitted），load_result_window 为完整窗口返回全量波形数组，导致峰值 RSS 包含 O(total_samples) 的完整回放分配。该组峰值不能作为“分步计算内存”验收结论，相关数值只保留为“全记录回放负载”观察，不用于证明流式计算不满足有界内存。

### 修正
- benchmark 新增 replay_window_samples，默认 100,000；回放窗口选取记录中部固定长度区间，避免全记录回放污染计算/写盘峰值。
- 新增写盘完成后 RSS、窗口回放后 RSS、窗口起止样本等字段；最终 peak RSS 仍为整个进程峰值，但回放窗口已受控。
- 后续 Windows 矩阵以新脚本版本重新运行；旧 run 46825034811 的峰值结果不再作为计算内存验收证据。

### 当前状态
- Windows 5 组矩阵首次运行中，部分作业已成功；修正后的新矩阵等待新提交触发。
- P6.4 只有在修正口径下完成 500k/2M/5M 记录、不同 chunk_size 的 Windows 结果比较后，才可登记性能基准验收。
- GitHub windows-latest 是托管 Windows runner，不等于用户自己的 Windows 设备；P6.5 仍需目标设备/Flet 浏览器实机验收。


## 47. P6.4 Windows 长记录基准复测结果（2026-12-02）

### 修正口径后的 Windows runner 实测
- 最新 workflow run `46825480077` / `Gyro Workbench R1` 全部 6 个 job PASS：Linux 173 tests + smoke/compile，以及 5 组 Windows 长记录矩阵。
- Windows 环境：`Windows-10-10.0.26100-SP0`，Python 3.11；每个 case 独立 runner 进程；detector_noise、seed=20261202；固定回放窗口 100,000 samples。

| 样本数 | chunk_size | 峰值 RSS 增量 | 计算耗时 | 写盘耗时 | 窗口回放耗时 | 吞吐 |
|---:|---:|---:|---:|---:|---:|---:|
| 500,000 | 50,000 | 32.77 MiB | 2.27 s | 1.56 s | 0.29 s | 121,338 samples/s |
| 2,000,000 | 10,000 | 24.43 MiB | 6.84 s | 4.74 s | 0.23 s | 169,371 samples/s |
| 2,000,000 | 50,000 | 33.03 MiB | 12.65 s | 7.35 s | 0.49 s | 97,560 samples/s |
| 2,000,000 | 100,000 | 43.17 MiB | 12.34 s | 7.33 s | 0.52 s | 99,040 samples/s |
| 5,000,000 | 50,000 | 32.99 MiB | 22.68 s | 15.86 s | 0.30 s | 128,694 samples/s |

### 结果解释
- 5M 样本、chunk_size=50k 的峰值 RSS 增量约 32.99 MiB，与 500k/50k 的 32.77 MiB、2M/50k 的 33.03 MiB 接近；在本测试工况中，峰值内存没有随总样本数从 0.5M 增至 5M 而同比增长，符合分块计算/分块写盘的有界内存预期。
- 固定 2M 样本时，chunk_size 从 10k 增至 50k/100k，峰值 RSS 增量从 24.43 MiB 增至 33.03/43.17 MiB；说明块大小确实影响峰值内存，默认 50k 是内存和吞吐之间的折中候选，仍需在目标设备确认。
- 5M 记录的 NPZ 工件约 303.9 MB；计算约 22.68 s、写盘约 15.86 s。当前瓶颈已较明显地转向数据压缩/写盘，后续若需优化应优先研究压缩级别/后台写盘，不应先改物理仿真算法。
- 所有 case 使用中部 100k 样本窗口回放；回放 RSS 不再因请求完整波形而污染峰值。Windows peak working set 与 10 ms RSS 采样取较大值；该指标是进程 Working Set，不等于私有内存/USS。

### 证据与结论
- Run `46825480077`：Linux 测试、基准 smoke、compileall 与五组 Windows benchmark 全部 PASS。
- 工件：`gyro-windows-benchmark-500000-50000`、`gyro-windows-benchmark-2000000-10000`、`gyro-windows-benchmark-2000000-50000`、`gyro-windows-benchmark-2000000-100000`、`gyro-windows-benchmark-5000000-50000`；均保留 JSON 原始测量。
- 本轮可登记 **P6.4 托管 Windows runner 长记录性能基准 PASS**。这不是用户目标 PC 的硬件认证，也不覆盖长时间多次连续运行、Flet GUI 同时绘图时的额外内存。
- P6.5 仍未完成：需要用户目标 Windows 设备真实启动 Flet 浏览器工作台，验收快速/分步仿真、暂停/恢复/取消、历史详情、窗口回放、CSV 导出及异常退出恢复。


## 48. P6.5 启动 API 与运行控制交互收敛（2026-12-02）

### 发现与修正
- 当前 Flet 文档的动态 Web 启动 API 使用 `ft.run(..., view=ft.AppView.WEB_BROWSER)`；旧入口继续调用 `ft.app` 并强制指定 `web_renderer="html"`，与当前 WebRenderer 枚举（CanvasKit / skwasm / auto）不一致。
- 新增 `run_flet_web_app()`：优先使用当前 `ft.run` + `AppView.WEB_BROWSER`，仅在旧 Flet 没有 `run` 时回退到 `ft.app` + `WEB_BROWSER`；移除已不适用的硬编码 html renderer。
- 增加当前与 legacy Flet API 的 launcher 单元测试。
- 修复运行控制生命周期：快速/实时展示/分步模式启动时均禁用重复启动与模式切换；只有分步 worker 真正启动后才开放暂停/停止；完成、失败、初始化失败、取消后恢复控件；启动被控制器拒绝时给出明确提示。
- 修复空闲状态下选择 incremental 模式就启用暂停/停止按钮的问题。
- 新增 UI 状态契约测试，覆盖 fast/realtime 生命周期、incremental 暂停/恢复/取消、初始化失败和空闲模式切换。

### 适用边界
- 这些是 API 兼容和控件状态逻辑的自动化测试，不替代真实浏览器/Flet 页面启动、WebSocket 交互、图表渲染和目标 Windows 人工验收。
- P6.5 的 Windows/Flet 实机验收清单仍全部 NOT RUN，需在目标设备执行并提交证据。


### P6.5 控件状态回归反馈（2026-12-02）
- 首轮控件生命周期新增测试发现：通用“仿真开始”回调到达时，分步模式的 pause/stop 按钮可能早于 StreamingGyroSession 创建而提前启用。
- 已修正为：worker 启动期间只禁用重复启动和模式切换；pause/stop 保持禁用，直到控制器发出“分步仿真开始”（runner 已创建）才启用。
- 测试覆盖 generic start → incremental session ready → pause → resume → cancel 全状态序列；当前修正提交 `ccd011c55e8c4a6a7ad17bba82a0f8a8d93de52d`，等待最新 SHA 的 CI 结果。


## 49. R1 前端架构由 Flet 转为 FastAPI Web（2026-12-02）

### 技术决策
- 规范入口采用 FastAPI + 原生 HTML/CSS/JavaScript，借鉴 SatAgentSimulation 的同源 ASGI API + 静态 Web 资源模式；首阶段不引入 React/Vue 构建链，降低 Windows 安装和离线部署复杂度。
- 原 `operator/gui/` 与 `interface/` 都依赖 Flet；`interface/` 是自建封装层，并非独立 Web 前端框架。Flet GUI 保留为 legacy，不再作为 R1 默认入口。
- 物理仿真内核、SimulationController、SQLite 历史、NPZ/Chunked Manifest 均继续复用，不重写模型。

### 已落地
- `gyro_web/api.py`：FastAPI API v1，覆盖 health/config/status/run/control/history/detail/window/delete/WebSocket events。
- `gyro_web/static/index.html`、`styles.css`、`app.js`：浏览器端配置、运行控制、进度、有限点数波形预览、实验历史、窗口回放和 CSV 导出。
- `run_web_workbench.py`：规范启动入口；`requirements.txt` 改为 FastAPI/Starlette/Uvicorn/WebSocket/Pydantic 固定版本；旧 Flet 依赖隔离到 `requirements-legacy-flet.txt`。
- README 与架构文档已切换到新入口；API 测试覆盖静态资源同源、配置校验、历史窗口、受管工件删除、WebSocket 初始状态和 worker launch race。
- API 采用受限 WebSocket 预览，不将全量科学数据推送给浏览器；原始数据仍由 NPZ/Manifest 提供。
- API 加载系统级仿真时使用只包含 `src/system_level` 的命名空间，避免旧 `src/__init__.py` 导入与工作台无关的电路/器件/仪表板依赖。

### 首轮 CI 反馈
- Actions run `46846900023` 暴露了旧 `src/__init__.py` 会 eager import `circuit_level` 并依赖 networkx；Web API 只需要 system_level。已通过隔离 system-level namespace 处理，不向 R1 API 引入无关依赖。
- 随后的 Windows benchmark run `46847402484` 中，launcher-tests 通过（185 passed）；五组 Windows benchmark 因 workflow 文本替换误把 `gyro_web/api.py` 追加到 benchmark 脚本命令而失败。已修复 workflow 命令与 compile target 的边界，最新提交触发新 run `46847669042`，等待结果。

### 尚未完成
- 新 Web 前端当前是第一条可运行纵向切片：配置、运行、历史、窗口回放、CSV；原 Flet 的完整分析面板、设备示意、报告生成功能尚未全部迁移。
- 浏览器端 Playwright/Chromium 真实交互验收、Windows 本机启动和长记录 GUI 同时运行仍待完成。
- 目前 API 是单进程单控制器模型；不宣称多进程、多用户并发调度。远程监听默认不开放，当前规范启动默认仅绑定 localhost。
- PR #2 继续 Draft，不合并 main；本次迁移不能登记 R1 完成。


### P6.5 Web 前后端第一轮自动化验收（2026-12-02）
- Linux API/单元测试：185 passed；覆盖 API config、health、history/window/delete、WebSocket snapshot、worker launch 状态。
- 新增 Playwright + Chromium 浏览器冒烟：真实启动 `run_web_workbench.py` 子进程，访问首页、等待 WebSocket 连接、检查配置表单/启动按钮、切换实验历史和返回仿真实验；Actions run `46848247297` 对应 browser job PASS。
- 同一 Actions run 的 launcher-tests PASS，Windows benchmark matrix 中 2M/10k、2M/50k、2M/100k 已 PASS；500k/50k 和 5M/50k 尚在执行中，需全部结束后再登记整轮 workflow PASS。
- 该自动化浏览器测试证明页面可启动、资源可加载、WebSocket 可连通和基础导航可用；尚不代表真实仿真按钮端到端执行、用户目标 Windows 电脑验收或完整功能迁移。



### P6.6 设备结构、报告与工况对比迁移（2026-12-02）
- 新增纯 Python `gyro_web/reporting.py`：报告从持久化实验记录和摘要生成，保留随机种子、配置、运行时间、数据统计和性能解释边界；不伪造指标、不将 surrogate 结果写成设备合格结论。
- 新增报告下载 API `GET /api/v1/runs/{run_id}/report`，历史详情新增下载报告操作。
- 新增工况对比 API `GET /api/v1/runs/compare`：仅比较两条已完成记录中双方共同存在的统计量；输出递归配置差异、不同随机种子/样本数提示；不对缺失指标补零。
- 新增设备结构页，使用 SVG 表达激光器、环形谐振腔、光电探测和信号处理的概念关系；点击部件查看功能、模型关联和当前建模边界。页面明确其不是实物装配图，未完成的逐面镜面模型和探测器电路耦合不作已实现宣称。
- 新增 API 测试：报告内容/下载头、共有指标对比、配置差异、不同种子/样本数警告、非法比较请求。
- Playwright 测试扩展到设备页、部件详情和工况对比页。
- 新一轮 CI 等待验证；尚未完成真实仿真按钮端到端和 Windows 用户设备验收。


### P6.6 第二轮综合 CI 验收（2026-12-02）
- Actions run #817 / `46878571913`，head `509b1c5ea9a5a1463fd827fa80eb8c61e1ca9392`：7/7 jobs PASS。
- API/launcher 测试：189 passed，54 warnings；benchmark smoke 和 Python compileall PASS。
- Playwright + Chromium 浏览器冒烟 PASS，覆盖首页、WebSocket、仿真配置入口、历史导航、设备结构页与环形谐振腔部件详情、工况对比页。
- Windows RSS 矩阵 5 组全部 PASS：500k/50k、2M/10k、2M/50k、2M/100k、5M/50k。
- 该 CI 验收不等于目标 Windows 设备真人验收，也不等于真实仿真从浏览器按钮启动、运行、报告下载的完整端到端流程已经通过；这些继续列为收口项。


### P6.7 真实仿真端到端测试与 NumPy 兼容性修复（2026-12-02）
- 新增 `tests/test_web_workbench_simulation_e2e.py`：通过 FastAPI 启动真实 fast 模式仿真，等待 worker 完成，检查 SQLite 终态、NPZ 工件、实验历史、报告下载与原始数据分析。
- 首轮 E2E 暴露系统级 `FrequencyLockLoop.lock()` 调用 `np.trapz([error])`：一元素积分始终为零，且 NumPy 2.4 已移除 `np.trapz`，导致真实仿真 worker 失败。
- 修复为显式离散 PID 状态：梯形积分累积误差、按 dt 计算导数、首个样本也执行比例项；每次独立瞬态仿真重置 PID 状态。该修改修复算法实现与 NumPy API 双重问题，不是仅将旧函数名替换。
- 新增 PID 单元测试覆盖首样本比例项、梯形积分、导数时间尺度与跨实验状态重置；CI 已纳入真实仿真 E2E 和 PID 回归测试。
- 最新 Actions run 尚待完成，必须确认真实仿真 E2E PASS 后，才能将“浏览器可执行仿真”列为已验证能力。


### P6.7 E2E 结果与运行终态事件收敛（2026-12-02）
- NumPy 2.4 下的真实 fast 仿真 API E2E 已通过：Actions run #834 / `46880199826` launcher-tests 为 194 passed，57 warnings；覆盖实际系统模型执行、SQLite 完成记录、NPZ 工件、报告下载和时域分析。
- 测试中首次发现历史记录 run_id 会在 worker cleanup 后清空；E2E 改为从持久化历史读取 run_id，避免依赖控制器临时状态。
- 进一步审计发现原 worker 在 `is_running=False` 前推送“仿真完成”，导致浏览器终态事件可能仍携带 `is_running=True`。现已将终态事件移至 `_finish_history` 和运行标志清理之后，并在 E2E 中断言最终 callback 为 `("仿真完成", False)`。
- 终态事件修复后的最新提交 `6af8b2ce0f16c2ba574911c32564810640674f9b` 对应 Actions run `46880429024`，等待 CI 验证；尚不登记本轮最新 head 全绿。

## 19. R1 采样时间轴契约修正（2026-12-02）

### 发现
浏览器原始 CSV 已能逐样本复现持久化工件，但配置 sample_rate=2000 Hz、duration=0.05 s 时，旧批量时间轴使用 linspace(0, duration, N)，实际步长为 duration/(N-1)=0.00050505... s，与相位积分和采样率参数采用的 1/sample_rate=0.0005 s 不一致。

### 统一约定
- duration 表示名义记录时长，sample_rate 表示采样频率。
- 常规样本数仍按既有契约 N=int(duration*sample_rate) 计算。
- 时间戳统一为半开区间 [0, duration)：t[k]=k/sample_rate，最后一个样本时刻为 (N-1)/sample_rate。
- phase_shift、累积相位、控制离散步长、噪声采样及时间轴使用同一 dt=1/sample_rate。
- 显式传入的旋转数组按配置采样率生成时间戳；调用方若传入与 duration*sample_rate 不同长度的数组，应明确其样本数契约。

### 实施
- 批量、分步 step/sine/ramp、随机输入和显式数组路径统一按 1/sample_rate 生成时间戳。
- FaultInjectionStream 增加可选 sample_period；旧调用方不传该值时保留 duration-endpoint 兼容行为，StreamingGyroSession 显式传入 1/sample_rate。
- 增加批量时间轴、分步时间轴、流式故障注入采样周期回归测试。
- 不修改 Sagnac 频移公式；时间步长变化属于纠正原来“时间戳与积分步长不一致”的定义错误，需完整回归验证。

### 验收边界
- 以 np.diff(time) 与 1/sample_rate 一致作为数值验收条件。
- 对齐后重新执行 PID、Allan、频谱、故障注入、批量/分步一致性和真实仿真 E2E。
- 旧版结果工件保留原时间戳，不进行静默重写；跨版本 A/B 比较应检查 sample period 和配置差异。
- 最新修复在 feature 分支，CI 未全绿前不合并 main。