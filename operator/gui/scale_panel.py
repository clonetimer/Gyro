"""Interactive beat-frequency calibration for the operator workbench."""

import flet as ft
import numpy as np

from src.system_level.scale_validation import DURATION, PROFILES, SAMPLE_RATES, run_calibration


class ScalePanel:
    def __init__(self, page):
        self.page = page
        self.result = None
        self.profile = ft.Dropdown(
            label="角速度输入", value="step", width=165,
            options=[ft.dropdown.Option(key, title) for key, title in PROFILES.items()],
            on_change=self._profile_changed,
        )
        self.amplitude = ft.TextField(label="幅值（rad/s）", value="0.14", width=150)
        self.rate = self._rate_menu("主采样率", 5000)
        self.comparison = self._rate_menu("对照采样率", 20000)
        self.feedback = ft.Text("", color=ft.Colors.RED_700, visible=False)
        self.metrics = ft.Text(selectable=True)
        self.sample = ft.Text(selectable=True)
        self.cursor = ft.Slider(label="第 {value} 帧", on_change_end=self._move)
        self.rotation_chart = self._chart()
        self.beat_chart = self._chart()
        self.results = ft.Column(visible=False, spacing=12, controls=[
            self.metrics,
            self.sample,
            self.cursor,
            ft.Text("输入角速度（rad/s）", weight=ft.FontWeight.W_600),
            self.rotation_chart,
            ft.Text("拍频偏移（Hz） · 蓝实线为仿真，橙虚线为理论", weight=ft.FontWeight.W_600),
            self.beat_chart,
            ft.Text("横轴为仿真时间（s）", size=12),
        ])

    def build(self):
        return ft.ListView(padding=18, spacing=12, controls=[
            ft.Text("拍频与标度校核", size=22, weight=ft.FontWeight.W_600),
            ft.Text("两种采样率使用相同的角速度输入。在共有时刻比较仿真拍频读数，并用谐振腔几何参数计算理论标度。"),
            ft.Row(wrap=True, controls=[
                self.profile, self.amplitude, self.rate, self.comparison,
                ft.FilledButton("运行校核", on_click=self._run),
            ]),
            self.feedback, self.results,
        ])

    @staticmethod
    def _rate_menu(label, initial):
        return ft.Dropdown(
            label=label, value=str(initial), width=140,
            options=[ft.dropdown.Option(str(rate), f"{rate / 1000:g} kHz") for rate in SAMPLE_RATES],
        )

    @staticmethod
    def _chart():
        return ft.LineChart(
            height=172, min_x=0, max_x=DURATION, interactive=False, animate=0,
            left_axis=ft.ChartAxis(labels_size=58),
            bottom_axis=ft.ChartAxis(labels_size=24, labels_interval=0.1),
            horizontal_grid_lines=ft.ChartGridLines(color=ft.Colors.BLUE_GREY_100),
        )

    def _profile_changed(self, _):
        self.amplitude.disabled = self.profile.value == "zero"
        self.amplitude.value = "0.00001" if self.profile.value == "sine" else "0.14"
        self.amplitude.update()

    def _run(self, _):
        self.feedback.visible = True
        self.results.visible = False
        try:
            amplitude = float(self.amplitude.value)
        except ValueError:
            self.feedback.value = "请输入有效的角速度幅值。"
            self.page.update()
            return
        try:
            self.result = run_calibration(
                self.profile.value, amplitude,
                int(self.rate.value), int(self.comparison.value),
            )
        except ValueError as exc:
            self.feedback.value = str(exc)
            self.page.update()
            return

        result = self.result
        measured = (f"{result.measured_scale:,.6f} Hz/(rad/s)"
                    if result.measured_scale is not None else "恒定输入无法拟合")
        self.metrics.value = (
            f"零速拍频 {result.bias_hz:,.3f} Hz　实测标度 {measured}\n"
            f"理论标度 {result.reference_scale:,.6f} Hz/(rad/s)　"
            f"与理论最大偏差 {result.reference_max_error_hz:.3g} Hz　"
            f"采样率间最大偏差 {result.comparison_max_error_hz:.3g} Hz"
        )
        last = len(result.time) - 1
        self.cursor.max = self.cursor.divisions = last
        self.cursor.value = 0
        indices = np.arange(0, last, max(1, last // 160))
        edges = np.flatnonzero(np.diff(result.rotation, 2)) if self.profile.value == "step" else []
        indices = np.unique(np.concatenate((indices, edges, np.asarray(edges) + 2, [last])).astype(int))
        self._set_chart(self.rotation_chart, indices, result.rotation)
        self._set_chart(self.beat_chart, indices, result.beat_hz - result.bias_hz,
                        result.reference_beat_hz - result.bias_hz)
        self.feedback.visible = False
        self.results.visible = True
        self._show_frame(0)
        self.page.update()

    def _set_chart(self, chart, indices, values, reference=None):
        def points(series):
            return [ft.LineChartDataPoint(float(self.result.time[i]), float(series[i])) for i in indices]

        low, high = float(min(values)), float(max(values))
        pad = (high - low) * 0.12 or max(abs(low) * 0.12, 1e-5)
        chart.min_y, chart.max_y = low - pad, high + pad
        chart.baseline_y = chart.min_y
        interval = (chart.max_y - chart.min_y) / 4
        chart.left_axis.labels_interval = interval
        chart.horizontal_grid_lines.interval = interval
        chart.data_series = [
            ft.LineChartData(points(values), color=ft.Colors.BLUE_600, stroke_width=2),
        ]
        if reference is not None:
            chart.data_series.append(
                ft.LineChartData(points(reference), color=ft.Colors.DEEP_ORANGE_700,
                                 stroke_width=1, dash_pattern=[5, 4])
            )
        chart.data_series.append(ft.LineChartData(color=ft.Colors.BLUE_GREY_500, stroke_width=1))

    def _show_frame(self, index):
        result = self.result
        time = float(result.time[index])
        self.sample.value = (
            f"第 {index} 帧 · {time:.6f} s　"
            f"角速度 {result.rotation[index]:.6g} rad/s　"
            f"拍频 {result.beat_hz[index]:,.6f} Hz"
        )
        for chart in (self.rotation_chart, self.beat_chart):
            chart.data_series[-1].data_points = [
                ft.LineChartDataPoint(time, chart.min_y),
                ft.LineChartDataPoint(time, chart.max_y),
            ]

    def _move(self, event):
        self._show_frame(round(float(event.data)))
        self.page.update()
