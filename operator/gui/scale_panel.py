"""Interactive beat-frequency calibration for the operator workbench."""

import math

import flet as ft
import numpy as np

from gui.palette import INK, MUTED, REFERENCE, RULE, SIGNAL, SURFACE
from src.system_level.scale_validation import DURATION, PROFILES, SAMPLE_RATES, run_calibration


class ScalePanel:
    def __init__(self, page):
        self.page = page
        self.result = None
        self.index = 0
        self.plot_values = ()
        self.profile = ft.Dropdown(
            label="角速度输入", value="step", col={"xs": 6, "lg": 3},
            options=[
                ft.dropdown.Option(
                    key, {"step": "阶跃", "sine": "低速正弦"}.get(key, title),
                ) for key, title in PROFILES.items()
            ],
            on_change=self._profile_changed,
        )
        self.amplitude = ft.TextField(
            label="幅值（rad/s）", value="0.14", col={"xs": 6, "lg": 3},
            on_submit=self._run,
        )
        self.rate = self._rate_menu("主采样率", 5000)
        self.comparison = self._rate_menu("对照采样率", 20000)
        self.feedback = ft.Text("", color=ft.Colors.RED_800, visible=False)
        self.result_context = ft.Text(size=12, color=MUTED)
        self.frame_context = ft.Text(size=12, color=MUTED, selectable=True)
        self.frame_reading = self._reading(color=SIGNAL)
        self.rotation_reading = self._reading()
        self.beat_reading = self._reading()
        self.fit_reading = self._reading(color=SIGNAL)
        self.theory_reading = self._reading()
        self.reference_error = self._reading()
        self.comparison_error = self._reading()
        self.bias_reading = self._reading()
        self.cursor = ft.Slider(
            label="第 {value} 帧", round=0, expand=True,
            active_color=SIGNAL, inactive_color=RULE, on_change=self._move,
            tooltip="选择主采样的原始帧",
        )
        self.previous = ft.IconButton(
            icon=ft.Icons.CHEVRON_LEFT, tooltip="上一帧", on_click=lambda _: self._step(-1),
        )
        self.next = ft.IconButton(
            icon=ft.Icons.CHEVRON_RIGHT, tooltip="下一帧", on_click=lambda _: self._step(1),
        )
        self.rotation_title = ft.Text(weight=ft.FontWeight.W_600, color=INK)
        self.beat_title = ft.Text(weight=ft.FontWeight.W_600, color=INK)
        self.rotation_chart = self._chart()
        self.beat_chart = self._chart()
        self.results = ft.Column(visible=False, spacing=14, controls=[
            ft.Container(
                ft.Column([
                    self.result_context,
                    ft.ResponsiveRow([
                        self._metric("采样时刻", self.frame_reading, cols={"xs": 6, "md": 4}),
                        self._metric("输入角速度", self.rotation_reading, cols={"xs": 6, "md": 4}),
                        self._metric("拍频", self.beat_reading, cols={"xs": 12, "md": 4}),
                    ], spacing=10, run_spacing=6),
                    ft.Row([self.previous, self.cursor, self.next], spacing=0),
                    self.frame_context,
                    ft.Divider(height=12, color=RULE),
                    ft.ResponsiveRow([
                        self._plot(self.beat_title, self.beat_chart, ft.Row([
                            ft.Text("━ 仿真", size=12, color=SIGNAL),
                            ft.Text("┄ 理论", size=12, color=REFERENCE),
                        ], spacing=12, tight=True)),
                        self._plot(self.rotation_title, self.rotation_chart),
                    ], spacing=20, run_spacing=14),
                ], spacing=4),
                bgcolor=SURFACE, border=ft.border.all(1, RULE), border_radius=8, padding=12,
            ),
            ft.Column([
                ft.Text("标度与误差", size=16, weight=ft.FontWeight.W_600, color=INK),
                ft.ResponsiveRow([
                    self._metric("仿真拟合标度", self.fit_reading, unit="Hz/(rad/s)"),
                    self._metric("几何理论标度", self.theory_reading, unit="Hz/(rad/s)"),
                    self._metric("理论最大偏差", self.reference_error),
                    self._metric("采样率间最大偏差", self.comparison_error),
                    self._metric("零速拍频", self.bias_reading),
                ], spacing=12, run_spacing=12),
            ], spacing=9),
        ])

    def build(self):
        button = ft.Container(
            ft.FilledButton("运行校核", icon=ft.Icons.PLAY_ARROW, bgcolor=SIGNAL, on_click=self._run),
            col={"xs": 12, "lg": 2},
        )
        return ft.Container(
            ft.Column([
                ft.Text("拍频与标度校核", size=25, weight=ft.FontWeight.W_700, color=INK),
                ft.Text("用同一角速度输入，在两种采样率共有的时刻比较拍频。", color=MUTED, size=13),
                ft.ResponsiveRow([
                    self.profile, self.amplitude, self.rate, self.comparison, button,
                ], spacing=10, run_spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                self.feedback,
                self.results,
            ], spacing=12, scroll=ft.ScrollMode.AUTO, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            padding=16,
        )

    @staticmethod
    def _reading(color=INK):
        return ft.Text(size=17, color=color, weight=ft.FontWeight.W_600, selectable=True)

    @staticmethod
    def _metric(label, reading, cols=None, unit=None):
        controls = [ft.Text(label, size=12, color=MUTED), reading]
        if unit:
            controls.append(ft.Text(unit, size=11, color=MUTED))
        return ft.Column(
            controls, spacing=3, col=cols or {"xs": 6, "md": 4, "lg": 2},
        )

    @staticmethod
    def _plot(title, chart, legend=None):
        heading = ft.Row(
            [title] + ([legend] if legend else []),
            wrap=True, spacing=10, run_spacing=3, alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        return ft.Column([heading, chart], spacing=4, col={"xs": 12, "md": 6})

    @staticmethod
    def _rate_menu(label, initial):
        return ft.Dropdown(
            label=label, value=str(initial), col={"xs": 6, "lg": 2},
            options=[ft.dropdown.Option(str(rate), f"{rate / 1000:g} kHz") for rate in SAMPLE_RATES],
        )

    @staticmethod
    def _axis_label(value):
        return ft.ChartAxisLabel(value=value, label=ft.Text(f"{value:.4g}", size=11, color=MUTED))

    @classmethod
    def _chart(cls):
        end_ms = DURATION * 1000
        return ft.LineChart(
            height=180, min_x=0, max_x=end_ms, interactive=False, animate=0,
            left_axis=ft.ChartAxis(labels_size=45),
            bottom_axis=ft.ChartAxis(
                labels_size=22, labels_interval=end_ms / 4,
                labels=[cls._axis_label(t) for t in np.linspace(0, end_ms, 5)],
                title=ft.Text("时间（ms）", size=11, color=MUTED), title_size=19,
            ),
            horizontal_grid_lines=ft.ChartGridLines(color=RULE, width=1),
        )

    def _profile_changed(self, _):
        self.amplitude.disabled = self.profile.value == "zero"
        self.amplitude.value = "0.00001" if self.profile.value == "sine" else "0.14"
        self.amplitude.update()

    def _show_error(self, text):
        self.feedback.value = text
        self.feedback.visible = True
        self.page.update()

    def _run(self, _):
        try:
            amplitude = float(self.amplitude.value)
        except ValueError:
            self._show_error("请输入有效的角速度幅值。")
            return
        profile = self.profile.value
        rate = int(self.rate.value)
        comparison_rate = int(self.comparison.value)
        try:
            result = run_calibration(profile, amplitude, rate, comparison_rate)
        except ValueError as exc:
            self._show_error(str(exc))
            return

        offset = result.beat_hz - result.bias_hz
        reference = result.reference_beat_hz - result.bias_hz
        if not all(np.isfinite(values).all() for values in (result.rotation, offset, reference)):
            self._show_error("幅值超出图表可显示范围，请减小幅值。")
            return

        self.result = result
        condition = PROFILES[profile]
        if profile != "zero":
            condition += f" {amplitude:g} rad/s"
        self.result_context.value = f"{condition}，{rate / 1000:g} kHz 对照 {comparison_rate / 1000:g} kHz"
        self.fit_reading.value = (
            f"{result.measured_scale:,.6f}"
            if result.measured_scale is not None else "恒速无法拟合"
        )
        self.theory_reading.value = f"{result.reference_scale:,.6f}"
        self.bias_reading.value = f"{result.bias_hz:,.3f} Hz"
        self.reference_error.value = f"{result.reference_max_error_hz:.3g} Hz"
        self.comparison_error.value = f"{result.comparison_max_error_hz:.3g} Hz"

        last = len(result.time) - 1
        self.cursor.max = self.cursor.divisions = last
        indices = np.arange(0, last, max(1, last // 160))
        if profile == "step":
            # Keep both original samples bordering a discontinuity.
            edges = np.flatnonzero(np.diff(result.rotation))
            indices = np.concatenate((indices, edges, edges + 1))
        indices = np.unique(np.append(indices, last))

        rotation_peak = float(np.max(np.abs(result.rotation)))
        rotation_factor = 1e6 if 0 < rotation_peak < 0.001 else 1
        rotation_unit = "µrad/s" if rotation_factor != 1 else "rad/s"
        beat_factor = 0.001 if float(np.max(np.abs(offset))) >= 1000 else 1
        beat_unit = "kHz" if beat_factor < 1 else "Hz"
        self.rotation_title.value = f"输入角速度（{rotation_unit}）"
        self.beat_title.value = f"相对零速的拍频偏移（{beat_unit}）"
        self.plot_values = (result.rotation * rotation_factor, offset * beat_factor)
        self._set_chart(self.rotation_chart, indices, self.plot_values[0])
        self._set_chart(self.beat_chart, indices, self.plot_values[1], reference * beat_factor)
        self.feedback.visible = False
        self.results.visible = True
        self._show_frame(0)
        self.page.update()

    def _set_chart(self, chart, indices, values, reference=None):
        def points(series):
            return [ft.LineChartDataPoint(float(self.result.time[i] * 1000), float(series[i])) for i in indices]

        low = min(float(np.min(values)), 0.0)
        high = max(float(np.max(values)), 0.0)
        span = high - low
        # A zero input still has a useful axis centered on zero.
        raw_step = max(span / 4, 1e-12) if span else 1.0
        power = 10 ** math.floor(math.log10(raw_step))
        step = next(n * power for n in (1, 2, 2.5, 5, 10) if n * power >= raw_step)
        first, last = math.floor((low - step / 4) / step), math.ceil((high + step / 4) / step)
        chart.min_y, chart.max_y = first * step, last * step
        chart.baseline_y = 0
        chart.left_axis.labels_interval = step
        chart.left_axis.labels = [self._axis_label(i * step) for i in range(first, last + 1)]
        chart.horizontal_grid_lines.interval = step
        series = [ft.LineChartData(points(values), color=SIGNAL, stroke_width=2.8)]
        if reference is not None:
            series.append(ft.LineChartData(points(reference), color=REFERENCE, stroke_width=1.5, dash_pattern=[5, 4]))
        series.extend([
            ft.LineChartData(color=MUTED, stroke_width=1, dash_pattern=[3, 3]),
            ft.LineChartData(point=ft.ChartCirclePoint(color=SIGNAL, radius=4, stroke_color=SURFACE, stroke_width=1)),
        ])
        chart.data_series = series

    def _show_frame(self, index):
        result = self.result
        self.index = min(max(index, 0), len(result.time) - 1)
        self.cursor.value = self.index
        self.previous.disabled = self.index == 0
        self.next.disabled = self.index == len(result.time) - 1
        ms = float(result.time[self.index] * 1000)
        self.frame_context.value = f"主采样原始帧 {self.index + 1:,} / {len(result.time):,}"
        self.frame_reading.value = f"{ms:.3f} ms"
        self.rotation_reading.value = f"{result.rotation[self.index]:.6g} rad/s"
        self.beat_reading.value = f"{result.beat_hz[self.index]:,.6f} Hz"
        for chart, values in zip((self.rotation_chart, self.beat_chart), self.plot_values):
            chart.data_series[-2].data_points = [
                ft.LineChartDataPoint(ms, chart.min_y), ft.LineChartDataPoint(ms, chart.max_y),
            ]
            chart.data_series[-1].data_points = [ft.LineChartDataPoint(ms, float(values[self.index]))]

    def _step(self, delta):
        if self.result is not None:
            self._show_frame(self.index + delta)
            self.page.update()

    def _move(self, event):
        if self.result is not None:
            self._show_frame(round(event.control.value))
            self.page.update()
