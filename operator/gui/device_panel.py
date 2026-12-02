#!/usr/bin/env python3
"""Laser gyro equipment overview and model-linked component reference."""

from __future__ import annotations

import base64
import io
from typing import Dict

import flet as ft
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle


COMPONENTS: Dict[str, Dict[str, str]] = {
    "cavity": {
        "name": "环形谐振腔",
        "role": "提供顺、逆时针两束激光的闭合传播路径，是萨格纳克频移产生的物理载体。",
        "model": "src/system_level/sagnac.py · CavityParameters / SagnacEffect",
        "parameters": "腔面积、周长、波长、折射率、精细度",
    },
    "mirrors": {
        "name": "腔镜 / 反射镜",
        "role": "维持腔内光束循环传播；镜面损耗会影响腔精细度与信号质量。",
        "model": "当前系统模型以等效腔参数表示，尚未逐面求解镜面几何与镀膜。",
        "parameters": "当前可追溯参数：腔精细度；独立镜面参数尚未接入系统级求解",
    },
    "laser": {
        "name": "激光器",
        "role": "提供腔内光场。当前系统级模型从角速度直接计算萨格纳克频移，激光器作为等效输入端展示。",
        "model": "src/system_level/sagnac.py · SagnacEffect.frequency_shift",
        "parameters": "激光波长（当前系统模型默认 632.8 nm）",
    },
    "detector": {
        "name": "光电探测器",
        "role": "将两束光的干涉信号转换为可测电信号。当前系统级模型未单独展开探测器电路动态。",
        "model": "器件/电路级模型目录；与当前系统级输出的逐级耦合需后续核验",
        "parameters": "当前系统级仿真未开放独立探测器参数",
    },
    "control": {
        "name": "控制环路",
        "role": "表示频率锁定环和抖动控制环的系统级控制响应。",
        "model": "src/system_level/control_loops.py · ControlSystem",
        "parameters": "频率锁定环、抖动控制环及其控制参数",
    },
    "error": {
        "name": "误差与噪声",
        "role": "描述噪声和误差源对累积相位、输出信号的影响。",
        "model": "src/system_level/error_budget.py · ErrorBudgetAnalyzer",
        "parameters": "噪声开关、噪声水平、误差预算源、故障类型与注入时间",
    },
}


def _make_schematic() -> str:
    """Render a conceptual ring-laser gyro optical/electronics schematic."""
    fig, ax = plt.subplots(figsize=(10.5, 5.5), dpi=150)
    fig.patch.set_facecolor("#0b1d2a")
    ax.set_facecolor("#0b1d2a")
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6)
    ax.axis("off")

    # Ring resonator and four mirrors
    ring_x, ring_y, ring_w, ring_h = 2.0, 1.55, 4.0, 3.25
    ax.add_patch(Rectangle((ring_x, ring_y), ring_w, ring_h, fill=False,
                           edgecolor="#b8cbd6", linewidth=2.2))
    mirror_points = [(ring_x, ring_y), (ring_x + ring_w, ring_y),
                     (ring_x + ring_w, ring_y + ring_h), (ring_x, ring_y + ring_h)]
    for x, y in mirror_points:
        ax.add_patch(Rectangle((x - 0.12, y - 0.12), 0.24, 0.24,
                               facecolor="#e6bd67", edgecolor="#fff0c4", linewidth=1.1))

    # Counter-propagating optical paths
    ax.add_patch(FancyArrowPatch((2.45, 1.85), (5.45, 1.85), arrowstyle="-|>",
                                 mutation_scale=16, linewidth=2.4, color="#42d6c5"))
    ax.add_patch(FancyArrowPatch((5.65, 2.05), (5.65, 4.25), arrowstyle="-|>",
                                 mutation_scale=16, linewidth=2.4, color="#42d6c5"))
    ax.add_patch(FancyArrowPatch((5.4, 4.55), (2.55, 4.55), arrowstyle="-|>",
                                 mutation_scale=16, linewidth=2.4, color="#f2a65a"))
    ax.add_patch(FancyArrowPatch((2.35, 4.25), (2.35, 2.05), arrowstyle="-|>",
                                 mutation_scale=16, linewidth=2.4, color="#f2a65a"))

    # Laser and detector coupling
    ax.add_patch(Rectangle((0.25, 2.65), 1.25, 0.85, facecolor="#18384a",
                           edgecolor="#7ca5b8", linewidth=1.2))
    ax.text(0.875, 3.08, "激光器", color="#e6f0f4", ha="center", va="center", fontsize=11)
    ax.add_patch(FancyArrowPatch((1.5, 3.08), (2.0, 3.08), arrowstyle="-|>",
                                 mutation_scale=14, color="#e6bd67", linewidth=1.7))
    ax.add_patch(Rectangle((6.45, 2.65), 1.5, 0.85, facecolor="#18384a",
                           edgecolor="#7ca5b8", linewidth=1.2))
    ax.text(7.2, 3.08, "光电探测器", color="#e6f0f4", ha="center", va="center", fontsize=10)
    ax.add_patch(FancyArrowPatch((6.0, 3.08), (6.45, 3.08), arrowstyle="-|>",
                                 mutation_scale=14, color="#e6bd67", linewidth=1.7))

    # Control and signal processing block
    ax.add_patch(Rectangle((8.75, 2.0), 2.75, 2.25, facecolor="#122d3d",
                           edgecolor="#7ca5b8", linewidth=1.2))
    ax.text(10.125, 3.65, "信号处理与控制", color="#e6f0f4",
            ha="center", va="center", fontsize=11, weight="bold")
    ax.text(10.125, 3.05, "频率锁定环 · 抖动控制", color="#b8d0dc",
            ha="center", va="center", fontsize=9)
    ax.text(10.125, 2.55, "误差预算 · 输出解算", color="#b8d0dc",
            ha="center", va="center", fontsize=9)
    ax.add_patch(FancyArrowPatch((7.95, 3.08), (8.75, 3.08), arrowstyle="-|>",
                                 mutation_scale=14, color="#e6bd67", linewidth=1.7))

    ax.text(4.0, 5.35, "环形谐振腔 / 萨格纳克光路", color="#e6f0f4",
            ha="center", fontsize=13, weight="bold")
    ax.text(4.0, 0.85, "顺时针光束", color="#42d6c5", ha="center", fontsize=9)
    ax.text(4.0, 0.55, "逆时针光束", color="#f2a65a", ha="center", fontsize=9)
    ax.text(6.0, 5.35, "概念原理示意 · 非实物装配图", color="#8faebb",
            ha="right", fontsize=8)

    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", facecolor=fig.get_facecolor(),
                bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


class DevicePanel:
    """Model-linked equipment schematic and component explorer."""

    def __init__(self, page: ft.Page, config: Dict[str, object]):
        self.page = page
        self.config = config
        self.detail = ft.Column(
            [
                ft.Text("选择部件查看说明", size=16, weight=ft.FontWeight.BOLD),
                ft.Text("示意图表达激光陀螺系统级原理，未建模的单机参数会明确标注。"),
            ],
            spacing=8,
        )
        self.schematic = ft.Image(
            src_base64=_make_schematic(),
            fit=ft.ImageFit.CONTAIN,
            width=1000,
            height=520,
        )

    def _select_component(self, key: str):
        item = COMPONENTS[key]
        parameter_text = item["parameters"]
        if key == "laser":
            wavelength = self.config.get("laser_gyro", {}).get("laser_wavelength", 632.8e-9)
            parameter_text = (
                f"当前激光波长：{float(wavelength) * 1e9:.4f} nm（已接入萨格纳克模型）"
            )
        elif key == "cavity":
            laser = self.config.get("laser_gyro", {})
            parameter_text = (
                f"当前模型参数：腔长 {laser.get('cavity_length', 0.15)} m；"
                f"面积 {laser.get('cavity_area', 0.028)} m²；"
                f"周长 {laser.get('cavity_perimeter', 0.6)} m；"
                f"精细度 {laser.get('cavity_finesse', 1000)}。"
                "以上参数已传入 SagnacEffect。"
            )
        self.detail.controls = [
            ft.Text(item["name"], size=17, weight=ft.FontWeight.BOLD),
            ft.Text(item["role"], size=13),
            ft.Text(f"模型关联：{item['model']}", size=11, color=ft.Colors.BLUE_GREY_300),
            ft.Text(f"参数：{parameter_text}", size=11, color=ft.Colors.BLUE_GREY_300),
        ]
        self.page.update()

    def update_config(self, config: Dict[str, object]):
        self.config = config

    def build(self):
        cards = []
        for key, item in COMPONENTS.items():
            cards.append(
                ft.ElevatedButton(
                    text=item["name"],
                    icon=ft.Icons.MEMORY,
                    on_click=lambda _e, component_key=key: self._select_component(component_key),
                    style=ft.ButtonStyle(
                        bgcolor=ft.Colors.BLUE_GREY_900,
                        color=ft.Colors.WHITE,
                    ),
                )
            )

        return ft.Column(
            [
                ft.Text("激光陀螺设备示意", size=20, weight=ft.FontWeight.BOLD),
                ft.Text(
                    "按系统级物理链路组织设备与模型关系；点击部件查看其当前建模边界。",
                    size=12,
                    color=ft.Colors.BLUE_GREY_300,
                ),
                ft.Container(
                    content=self.schematic,
                    bgcolor="#0b1d2a",
                    border=ft.border.all(1, ft.Colors.BLUE_GREY_700),
                    border_radius=8,
                    padding=8,
                    alignment=ft.alignment.center,
                ),
                ft.Text("部件导航", size=15, weight=ft.FontWeight.BOLD),
                ft.Row(cards[:3], wrap=True),
                ft.Row(cards[3:], wrap=True),
                ft.Container(
                    content=self.detail,
                    padding=14,
                    border=ft.border.all(1, ft.Colors.BLUE_GREY_700),
                    border_radius=8,
                ),
            ],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=12,
        )
