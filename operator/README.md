# 激光陀螺仿真工作台

工作台使用 FastAPI 提供模型与原始数据接口，浏览器加载本地 HTML、CSS 和 JavaScript。启动后服务监听本机 `127.0.0.1`。

## 启动

在仓库根目录安装依赖并运行。

```powershell
python -m pip install -r requirements.txt
python operator/main.py --check
python operator/main.py
```

使用 `--port 8551` 指定端口，使用 `--config <文件路径>` 载入已有配置。希望自行打开地址时使用 `--no-browser`。默认配置位于 `operator/config/default_config.json`。

## 工作台

- **仿真与回放**可设置角速度工况、运行时长、采样率与噪声，查看输入和测得角速度、拍频及性能指标。曲线适用相同的原始帧游标，也可重新打开已有遥测文件。
- **标度校核**以两种采样率运行同一输入，在共有采样时刻核对理论与仿真拍频。
- **环路试验**可独立运行锁频或机械抖动。锁频显示进入门限的时刻、确认锁定的时刻和稳态频差。抖动显示正弦、方波或三角波以及按实际采样率计算的同步检波低通输出。

锁频试验默认要求频差进入 ±1 Hz 后持续保持 10 ms。锁定时刻的读数取自首个满足条件的原始采样帧。机械抖动试验采用理想驱动波形，未纳入执行器的真实动态。

## 文件

- `operator/main.py` 启动本地服务。
- `operator/web_app.py` 提供配置、计算、原始数据和导出接口。
- `operator/web/` 存放浏览器工作台。
- `src/system_level/` 存放锁频、机械抖动、标度校核和整机测量模型。
