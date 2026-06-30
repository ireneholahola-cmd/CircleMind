"""Perturbation analysis result display panel."""

from __future__ import annotations

import matplotlib
import matplotlib.font_manager as fm

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QTabWidget, QTextBrowser, QTableWidget,
    QTableWidgetItem, QHeaderView, QLabel,
)

# CJK font setup
_cjk_fonts = [f.name for f in fm.fontManager.ttflist
              if any(k in f.name for k in ("Microsoft YaHei", "SimHei", "SimSun", "WenQuanYi"))]
if _cjk_fonts:
    matplotlib.rcParams["font.sans-serif"] = [_cjk_fonts[0]] + matplotlib.rcParams["font.sans-serif"]
    matplotlib.rcParams["axes.unicode_minus"] = False


class DecayCurveWidget(FigureCanvasQTAgg):
    """Bandwidth decay curve plot."""

    def __init__(self, parent=None):
        self.fig = Figure(figsize=(8, 4.5), dpi=100)
        self.ax = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)

    def plot(self, base_results: list | None, compare_results: list | None,
             pert_type: str, x_label: str) -> None:
        self.ax.clear()

        colors = {
            "base_up": "#2196F3", "base_down": "#64B5F6",
            "compare_up": "#FF5722", "compare_down": "#FF8A65",
        }
        styles = {"up": "-", "down": "--"}

        def _plot_one(results, prefix):
            if not results:
                return
            xs = [r["perturbation_value"] for r in results]
            for direction in ["up", "down"]:
                ys = [r[f"{direction}_bandwidth_s"] for r in results]
                key = f"{prefix}_{direction}"
                self.ax.plot(xs, ys, color=colors[key], linestyle=styles[direction],
                             linewidth=1.8, marker="o", markersize=4,
                             label=f"{prefix.title()} {direction.title()}")

        _plot_one(base_results, "base")
        _plot_one(compare_results, "compare")

        self.ax.set_xlabel(x_label)
        self.ax.set_ylabel("带宽 (s)")
        self.ax.set_title("绿波带宽衰减曲线")
        self.ax.legend(fontsize=8)
        self.ax.grid(True, alpha=0.25)
        self.fig.tight_layout()
        self.draw()


class ResultPanel(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.tabs = QTabWidget()

        # Tab 1: Decay curve
        self.decay_curve = DecayCurveWidget()
        self.tabs.addTab(self.decay_curve, "衰减曲线")

        # Tab 2: Detail table
        self.detail_table = QTableWidget()
        self.detail_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabs.addTab(self.detail_table, "明细表")

        # Tab 3: Resilience scores
        self.resilience_browser = QTextBrowser()
        self.resilience_browser.setOpenExternalLinks(False)
        self.tabs.addTab(self.resilience_browser, "韧性评分")

        # Tab 4: Placeholder for future metrics
        from PyQt5.QtCore import Qt as QtCore
        self.other_tab = QLabel("（预留扩展空间）")
        self.other_tab.setAlignment(QtCore.AlignCenter)
        self.tabs.addTab(self.other_tab, "其他指标")

        layout.addWidget(self.tabs)

    def show_results(self, base_results: list | None, compare_results: list | None,
                     pert_type: str, x_label: str) -> None:
        self._update_curve(base_results, compare_results, pert_type, x_label)
        self._update_table(base_results, compare_results, pert_type)
        self._update_resilience(base_results, compare_results, pert_type)
        self.tabs.setCurrentIndex(0)

    def _update_curve(self, base_results, compare_results, pert_type, x_label):
        self.decay_curve.plot(base_results, compare_results, pert_type, x_label)

    def _update_table(self, base_results, compare_results, pert_type):
        if not base_results:
            self.detail_table.setRowCount(0)
            self.detail_table.setColumnCount(0)
            return

        n = len(base_results)
        has_compare = bool(compare_results)
        cols = 3 + (4 if has_compare else 0)
        headers = ["扰动值"]
        if pert_type == "flow":
            headers.append("对应速度 (km/h)")
        else:
            headers.append("")
        headers.extend(["基准上行 (s)", "基准下行 (s)"])
        if has_compare:
            headers.extend(["对比上行 (s)", "对比下行 (s)", "上行差异", "下行差异"])

        self.detail_table.setRowCount(n)
        self.detail_table.setColumnCount(cols)
        self.detail_table.setHorizontalHeaderLabels(headers)

        for i, br in enumerate(base_results):
            self._set_cell(i, 0, br["perturbation_label"])
            if pert_type == "flow":
                self._set_cell(i, 1, f"{br.get('speed', 0):.1f}")
            else:
                self._set_cell(i, 1, "")
            self._set_cell(i, 2, f"{br['up_bandwidth_s']:.2f}")
            self._set_cell(i, 3, f"{br['down_bandwidth_s']:.2f}")

            if has_compare and compare_results and i < len(compare_results):
                cr = compare_results[i]
                self._set_cell(i, 4, f"{cr['up_bandwidth_s']:.2f}")
                self._set_cell(i, 5, f"{cr['down_bandwidth_s']:.2f}")
                diff_up = cr['up_bandwidth_s'] - br['up_bandwidth_s']
                diff_down = cr['down_bandwidth_s'] - br['down_bandwidth_s']
                self._set_cell(i, 6, f"{diff_up:+.2f}")
                self._set_cell(i, 7, f"{diff_down:+.2f}")

    def _update_resilience(self, base_results, compare_results, pert_type):
        from src.modules.perturbation.engine import resilience_metrics

        lines = []
        lines.append("===== 韧性评分 =====")
        lines.append("")
        lines.append("半衰阈值：带宽降至基准值 50% 时对应的扰动强度（越高越韧）")
        lines.append("衰减面积：归一化带宽曲线下面积 0~1（越大越韧）")
        lines.append("")

        for label, results in [("基准方案", base_results), ("对比方案", compare_results)]:
            if not results:
                continue
            m = resilience_metrics(results)
            lines.append(f"【{label}】")
            lines.append(f"  上行半衰阈值: {_fmt(m['half_life_up']) or 'N/A'}")
            lines.append(f"  下行半衰阈值: {_fmt(m['half_life_down']) or 'N/A'}")
            lines.append(f"  上行衰减面积: {_fmt(m['decay_area_up'], 4) or 'N/A'}")
            lines.append(f"  下行衰减面积: {_fmt(m['decay_area_down'], 4) or 'N/A'}")
            lines.append("")

        self.resilience_browser.setPlainText("\n".join(lines))

    def _set_cell(self, row, col, text):
        item = self.detail_table.item(row, col)
        if item is None:
            item = QTableWidgetItem(text)
            self.detail_table.setItem(row, col, item)
        else:
            item.setText(text)


def _fmt(value, precision=3):
    if value is None:
        return None
    return f"{value:.{precision}f}"
