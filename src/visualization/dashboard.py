"""
交互式仪表板
==========

创建交互式Web仪表板，用于实时监控和分析。
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
import ipywidgets as widgets
from IPython.display import display, HTML, clear_output
import plotly.graph_objs as go
from plotly.subplots import make_subplots
import dash
from dash import dcc, html
from dash.dependencies import Input, Output, State
import warnings
from typing import Dict, List, Optional, Tuple, Any, Callable
import threading
import time

class InteractiveDashboard:
    """交互式仪表板（基于Jupyter）"""
    
    def __init__(self, title: str = "激光陀螺建模分析"):
        self.title = title
        self.figures = {}
        self.widgets = {}
        self.data_sources = {}
        
    def add_data_source(self, name: str, data: Any, description: str = ""):
        """添加数据源"""
        self.data_sources[name] = {
            'data': data,
            'description': description
        }
        
    def create_widget(self, widget_type: str, name: str, **kwargs):
        """创建控件"""
        if widget_type == 'slider':
            widget = widgets.FloatSlider(
                value=kwargs.get('value', 0),
                min=kwargs.get('min', 0),
                max=kwargs.get('max', 100),
                step=kwargs.get('step', 1),
                description=name,
                continuous_update=kwargs.get('continuous_update', False)
            )
        elif widget_type == 'dropdown':
            widget = widgets.Dropdown(
                options=kwargs.get('options', []),
                value=kwargs.get('value', None),
                description=name,
                disabled=kwargs.get('disabled', False)
            )
        elif widget_type == 'checkbox':
            widget = widgets.Checkbox(
                value=kwargs.get('value', False),
                description=name,
                disabled=kwargs.get('disabled', False)
            )
        elif widget_type == 'button':
            widget = widgets.Button(
                description=name,
                disabled=kwargs.get('disabled', False),
                button_style=kwargs.get('button_style', '')
            )
        elif widget_type == 'text':
            widget = widgets.Text(
                value=kwargs.get('value', ''),
                placeholder=kwargs.get('placeholder', ''),
                description=name,
                disabled=kwargs.get('disabled', False)
            )
        else:
            raise ValueError(f"不支持的控件类型: {widget_type}")
            
        self.widgets[name] = widget
        return widget
    
    def create_plot(self, name: str, plot_type: str, **kwargs):
        """创建绘图区域"""
        output = widgets.Output()
        
        with output:
            fig = plt.figure(figsize=kwargs.get('figsize', (10, 6)))
            
            if plot_type == 'line':
                if 'x' in kwargs and 'y' in kwargs:
                    plt.plot(kwargs['x'], kwargs['y'])
                    
            elif plot_type == 'scatter':
                if 'x' in kwargs and 'y' in kwargs:
                    plt.scatter(kwargs['x'], kwargs['y'])
                    
            elif plot_type == 'histogram':
                if 'data' in kwargs:
                    plt.hist(kwargs['data'], bins=kwargs.get('bins', 50))
                    
            plt.title(kwargs.get('title', name))
            plt.xlabel(kwargs.get('xlabel', ''))
            plt.ylabel(kwargs.get('ylabel', ''))
            plt.grid(kwargs.get('grid', True))
            
            if 'xscale' in kwargs:
                plt.xscale(kwargs['xscale'])
            if 'yscale' in kwargs:
                plt.yscale(kwargs['yscale'])
                
            plt.tight_layout()
            plt.show()
            
        self.figures[name] = output
        return output
    
    def update_plot(self, name: str, update_function: Callable):
        """更新绘图"""
        if name in self.figures:
            with self.figures[name]:
                clear_output(wait=True)
                update_function()
                
    def create_control_panel(self, layout: List[List[str]]) -> widgets.VBox:
        """创建控制面板"""
        rows = []
        
        for row_widgets in layout:
            row = []
            for widget_name in row_widgets:
                if widget_name in self.widgets:
                    row.append(self.widgets[widget_name])
                else:
                    # 创建占位符
                    row.append(widgets.Label(widget_name))
                    
            rows.append(widgets.HBox(row))
            
        return widgets.VBox(rows)
    
    def create_dashboard(self):
        """创建完整仪表板"""
        # 创建标题
        title_widget = widgets.HTML(value=f"<h1>{self.title}</h1>")
        
        # 创建标签页
        tab_contents = []
        
        # 数据选择标签页
        data_tab = self._create_data_tab()
        tab_contents.append(data_tab)
        
        # 可视化标签页
        viz_tab = self._create_visualization_tab()
        tab_contents.append(viz_tab)
        
        # 分析标签页
        analysis_tab = self._create_analysis_tab()
        tab_contents.append(analysis_tab)
        
        # 创建标签页控件
        tab = widgets.Tab()
        tab.children = tab_contents
        tab.titles = ['数据管理', '可视化', '分析工具']
        
        # 组合所有组件
        dashboard = widgets.VBox([title_widget, tab])
        
        return dashboard
    
    def _create_data_tab(self) -> widgets.VBox:
        """创建数据管理标签页"""
        # 数据源列表
        data_list = widgets.Select(
            options=list(self.data_sources.keys()),
            description='数据源:',
            disabled=False
        )
        
        # 数据信息显示
        data_info = widgets.Output()
        
        def update_data_info(change):
            with data_info:
                clear_output()
                if change['new'] in self.data_sources:
                    data = self.data_sources[change['new']]
                    print(f"数据源: {change['new']}")
                    print(f"描述: {data['description']}")
                    
                    if isinstance(data['data'], np.ndarray):
                        print(f"形状: {data['data'].shape}")
                        print(f"数据类型: {data['data'].dtype}")
                        print(f"范围: [{np.min(data['data']):.3e}, "
                              f"{np.max(data['data']):.3e}]")
                        
        data_list.observe(update_data_info, names='value')
        
        # 数据操作按钮
        load_button = widgets.Button(description="加载数据")
        save_button = widgets.Button(description="保存数据")
        clear_button = widgets.Button(description="清除数据")
        
        button_box = widgets.HBox([load_button, save_button, clear_button])
        
        return widgets.VBox([data_list, data_info, button_box])
    
    def _create_visualization_tab(self) -> widgets.VBox:
        """创建可视化标签页"""
        # 绘图类型选择
        plot_type = widgets.Dropdown(
            options=['时域图', '频域图', 'Bode图', '噪声谱', '直方图', '散点图'],
            value='时域图',
            description='绘图类型:'
        )
        
        # 数据选择
        x_data = widgets.Dropdown(
            options=list(self.data_sources.keys()),
            description='X数据:'
        )
        
        y_data = widgets.Dropdown(
            options=list(self.data_sources.keys()),
            description='Y数据:'
        )
        
        # 绘图参数
        title_input = widgets.Text(value='', description='标题:')
        xlabel_input = widgets.Text(value='', description='X标签:')
        ylabel_input = widgets.Text(value='', description='Y标签:')
        
        xscale_select = widgets.Dropdown(
            options=['linear', 'log', 'symlog'],
            value='linear',
            description='X刻度:'
        )
        
        yscale_select = widgets.Dropdown(
            options=['linear', 'log', 'symlog'],
            value='linear',
            description='Y刻度:'
        )
        
        # 绘图按钮
        plot_button = widgets.Button(description="生成图形", button_style='success')
        
        # 绘图输出区域
        plot_output = widgets.Output()
        
        def on_plot_button_clicked(b):
            with plot_output:
                clear_output()
                
                # 获取数据
                x_name = x_data.value
                y_name = y_data.value
                
                if x_name in self.data_sources and y_name in self.data_sources:
                    x = self.data_sources[x_name]['data']
                    y = self.data_sources[y_name]['data']
                    
                    # 创建图形
                    fig, ax = plt.subplots(figsize=(10, 6))
                    
                    # 根据绘图类型绘制
                    if plot_type.value == '时域图':
                        ax.plot(x, y, 'b-', linewidth=2)
                    elif plot_type.value == '散点图':
                        ax.scatter(x, y, alpha=0.6)
                    elif plot_type.value == '直方图':
                        ax.hist(y, bins=50, alpha=0.7)
                    elif plot_type.value == '频域图':
                        ax.semilogx(x, y, 'g-', linewidth=2)
                    elif plot_type.value == '噪声谱':
                        ax.loglog(x, y, 'r-', linewidth=2)
                    elif plot_type.value == 'Bode图':
                        # 假设y是复数
                        if np.iscomplexobj(y):
                            ax.semilogx(x, 20*np.log10(np.abs(y)), 'b-', linewidth=2)
                        else:
                            ax.semilogx(x, y, 'b-', linewidth=2)
                            
                    # 设置图形属性
                    ax.set_title(title_input.value or f"{plot_type.value}")
                    ax.set_xlabel(xlabel_input.value or x_name)
                    ax.set_ylabel(ylabel_input.value or y_name)
                    ax.set_xscale(xscale_select.value)
                    ax.set_yscale(yscale_select.value)
                    ax.grid(True, alpha=0.3)
                    
                    plt.tight_layout()
                    plt.show()
                    
        plot_button.on_click(on_plot_button_clicked)
        
        # 组织控件
        controls = widgets.VBox([
            plot_type,
            x_data,
            y_data,
            title_input,
            xlabel_input,
            ylabel_input,
            xscale_select,
            yscale_select,
            plot_button
        ])
        
        return widgets.HBox([controls, plot_output])
    
    def _create_analysis_tab(self) -> widgets.VBox:
        """创建分析工具标签页"""
        # 分析类型选择
        analysis_type = widgets.Dropdown(
            options=['统计分析', '傅里叶分析', '相关分析', '回归分析', '灵敏度分析'],
            value='统计分析',
            description='分析类型:'
        )
        
        # 数据选择
        data_select = widgets.SelectMultiple(
            options=list(self.data_sources.keys()),
            description='选择数据:',
            disabled=False
        )
        
        # 分析参数
        param_inputs = widgets.VBox([])
        
        # 分析结果输出
        result_output = widgets.Output()
        
        # 分析按钮
        analyze_button = widgets.Button(description="运行分析", button_style='primary')
        
        def on_analyze_button_clicked(b):
            with result_output:
                clear_output()
                
                selected_data = data_select.value
                if not selected_data:
                    print("请选择要分析的数据")
                    return
                    
                print(f"运行 {analysis_type.value} 分析...")
                print(f"选中的数据: {selected_data}")
                
                # 这里可以添加具体的分析逻辑
                # 示例：统计分析
                if analysis_type.value == '统计分析':
                    for data_name in selected_data:
                        if data_name in self.data_sources:
                            data = self.data_sources[data_name]['data']
                            if isinstance(data, np.ndarray):
                                print(f"\n数据: {data_name}")
                                print(f"  样本数: {len(data)}")
                                print(f"  均值: {np.mean(data):.3e}")
                                print(f"  标准差: {np.std(data):.3e}")
                                print(f"  最小值: {np.min(data):.3e}")
                                print(f"  最大值: {np.max(data):.3e}")
                                print(f"  中位数: {np.median(data):.3e}")
                                
        analyze_button.on_click(on_analyze_button_clicked)
        
        return widgets.VBox([
            analysis_type,
            data_select,
            param_inputs,
            analyze_button,
            result_output
        ])
    
    def display(self):
        """显示仪表板"""
        dashboard = self.create_dashboard()
        display(dashboard)

class RealTimeMonitor:
    """实时监控器"""
    
    def __init__(self, update_interval: float = 1.0):
        self.update_interval = update_interval
        self.running = False
        self.data_streams = {}
        self.callbacks = []
        
    def add_data_stream(self, name: str, data_func: Callable):
        """添加数据流"""
        self.data_streams[name] = {
            'func': data_func,
            'history': [],
            'timestamps': []
        }
        
    def add_callback(self, callback: Callable):
        """添加回调函数"""
        self.callbacks.append(callback)
        
    def start(self):
        """启动监控"""
        self.running = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
        print("实时监控已启动")
        
    def stop(self):
        """停止监控"""
        self.running = False
        print("实时监控已停止")
        
    def _monitor_loop(self):
        """监控循环"""
        while self.running:
            timestamp = time.time()
            
            # 更新所有数据流
            for name, stream in self.data_streams.items():
                try:
                    data = stream['func']()
                    stream['history'].append(data)
                    stream['timestamps'].append(timestamp)
                    
                    # 保持历史长度
                    max_history = 1000
                    if len(stream['history']) > max_history:
                        stream['history'] = stream['history'][-max_history:]
                        stream['timestamps'] = stream['timestamps'][-max_history:]
                        
                except Exception as e:
                    warnings.warn(f"数据流 {name} 更新失败: {e}")
                    
            # 调用回调函数
            for callback in self.callbacks:
                try:
                    callback(self.data_streams)
                except Exception as e:
                    warnings.warn(f"回调函数执行失败: {e}")
                    
            time.sleep(self.update_interval)
            
    def get_data(self, name: str, n_points: Optional[int] = None):
        """获取数据"""
        if name in self.data_streams:
            stream = self.data_streams[name]
            history = stream['history']
            timestamps = stream['timestamps']
            
            if n_points is not None and len(history) > n_points:
                return timestamps[-n_points:], history[-n_points:]
            else:
                return timestamps, history
        else:
            return [], []
            
    def create_realtime_plot(self, data_names: List[str], 
                           figsize: Tuple[int, int] = (12, 8)) -> Figure:
        """创建实时绘图"""
        fig, axes = plt.subplots(len(data_names), 1, figsize=figsize, sharex=True)
        if len(data_names) == 1:
            axes = [axes]
            
        lines = []
        for ax, name in zip(axes, data_names):
            line, = ax.plot([], [], 'b-', linewidth=2)
            ax.set_title(name)
            ax.grid(True, alpha=0.3)
            lines.append(line)
            
        fig.tight_layout()
        
        # 更新函数
        def update_plot():
            for i, (ax, line, name) in enumerate(zip(axes, lines, data_names)):
                timestamps, data = self.get_data(name, 100)
                
                if timestamps and data:
                    # 转换为相对时间
                    rel_time = [t - timestamps[0] for t in timestamps]
                    
                    line.set_data(rel_time, data)
                    ax.relim()
                    ax.autoscale_view()
                    
        return fig, axes, lines, update_plot