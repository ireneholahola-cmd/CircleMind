"""Calculation result display panel."""

from __future__ import annotations

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QTabWidget, QTextBrowser, QTableWidget,
    QTableWidgetItem, QHeaderView,
)

from src.core.models import Arterial
from src.modules.calculator.ui.time_space_widget import TimeSpaceWidget


class ResultPanel(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.tabs = QTabWidget()

        self.text_browser = QTextBrowser()
        self.text_browser.setOpenExternalLinks(False)
        self.tabs.addTab(self.text_browser, "结果摘要")

        self.time_space = TimeSpaceWidget()
        self.tabs.addTab(self.time_space, "时距图")

        self.offset_table = QTableWidget()
        self.offset_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabs.addTab(self.offset_table, "相位差详情")

        layout.addWidget(self.tabs)

    def clear(self) -> None:
        """Reset all result displays to empty state."""
        self.text_browser.clear()
        self.offset_table.setRowCount(0)
        self.offset_table.setColumnCount(0)
        self.time_space.ax.clear()
        self.time_space.draw()

    def show_results(
        self, arterial: Arterial, result_up: dict, result_down: dict,
        ts_data: dict, cycle_warning: str | None = None,
    ) -> None:
        self._update_text(result_up, result_down, cycle_warning)
        self._update_offsets(arterial, result_up, result_down)
        self._update_diagram(ts_data)
        self.tabs.setCurrentIndex(0)

    def _update_text(self, up: dict, down: dict, warning: str | None) -> None:
        lines = []
        C = up.get("common_cycle", 0)
        v = up.get("design_speed", 0)

        lines.append(f"公共周期: {C:.1f} s")
        lines.append(f"设计车速: {v:.1f} km/h")

        if warning:
            lines.append("")
            lines.append(f"⚠ {warning}")

        lines.append("")

        for label, band in [("上行", up), ("下行", down)]:
            bw_s = band.get("bandwidth_seconds", 0)
            bw_p = band.get("bandwidth_percent", 0)
            lines.append(f"【{label}绿波】")
            lines.append(f"  带宽: {bw_s:.2f} s ({bw_p:.1f}% 周期)")
            deps = band.get("feasible_departures", [])
            if deps:
                for i, (l, r) in enumerate(deps, 1):
                    lines.append(f"  出发窗口 {i}: [{l:.2f}, {r:.2f}] s (宽 {r - l:.2f} s)")
            else:
                lines.append("  无法形成绿波带")
            lines.append("")

        self.text_browser.setPlainText("\n".join(lines))

    def _update_offsets(self, arterial: Arterial, up: dict, down: dict) -> None:
        offsets_up = up.get("offsets", [])
        C = up.get("common_cycle", 1.0)
        v_ms = arterial.design_speed / 3.6 if arterial.design_speed > 0 else 1.0

        if not offsets_up:
            self.offset_table.setRowCount(0)
            self.offset_table.setColumnCount(0)
            return

        n = len(offsets_up)
        self.offset_table.setRowCount(n)
        self.offset_table.setColumnCount(7)
        self.offset_table.setHorizontalHeaderLabels([
            "路口", "里程 (m)", "间距 (m)", "行程时间 (s)",
            "有效偏移 (s)", "到达时刻 (s)", "到达时绿灯?"
        ])

        feasible = up.get("feasible_departures", [])
        if feasible:
            t_depart_ref = (feasible[0][0] + feasible[0][1]) / 2.0
        else:
            t_depart_ref = 0.0

        for i, off in enumerate(offsets_up):
            self._set_cell(i, 0, off["name"])
            self._set_cell(i, 1, f"{off['distance']:.0f}")
            self._set_cell(i, 2, f"{off['segment_length']:.0f}")
            self._set_cell(i, 3, f"{off['travel_time_from_prev']:.1f}")
            self._set_cell(i, 4, f"{off['effective_offset']:.1f}")

            distance = float(off["distance"])
            arrival = (t_depart_ref + distance / v_ms) % C
            self._set_cell(i, 5, f"{arrival:.1f}")

            inter = arterial.intersections[i]
            o_i = sum(p.total_time for j, p in enumerate(inter.phases)
                      if j < inter.coordination_phase_index)
            g_i = inter.phases[inter.coordination_phase_index].green_time
            t_i = inter.absolute_zero
            green_start = (t_i + o_i) % C
            green_end = (green_start + g_i) % C

            if green_start <= green_end:
                in_green = green_start <= arrival <= green_end
            else:
                in_green = arrival >= green_start or arrival <= green_end

            self._set_cell(i, 6, "是" if in_green else "否")

    def _update_diagram(self, ts_data: dict) -> None:
        self.time_space.plot(ts_data)

    def _set_cell(self, row: int, col: int, text: str) -> None:
        item = self.offset_table.item(row, col)
        if item is None:
            item = QTableWidgetItem(text)
            self.offset_table.setItem(row, col, item)
        else:
            item.setText(text)
