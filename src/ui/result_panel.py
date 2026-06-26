"""计算结果展示面板。"""

from __future__ import annotations

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QTabWidget, QTextBrowser, QTableWidget,
    QTableWidgetItem, QHeaderView,
)

from src.ui.time_space_widget import TimeSpaceWidget


class ResultPanel(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.tabs = QTabWidget()

        # Tab 1: 文字结果
        self.text_browser = QTextBrowser()
        self.text_browser.setOpenExternalLinks(False)
        self.tabs.addTab(self.text_browser, "结果摘要")

        # Tab 2: 时距图
        self.time_space = TimeSpaceWidget()
        self.tabs.addTab(self.time_space, "时距图")

        # Tab 3: 相位差详情
        self.offset_table = QTableWidget()
        self.offset_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabs.addTab(self.offset_table, "相位差详情")

        layout.addWidget(self.tabs)

    def show_results(self, result_up: dict, result_down: dict, ts_data: dict) -> None:
        self._update_text(result_up, result_down)
        self._update_offsets(result_up, result_down)
        self._update_diagram(ts_data)
        self.tabs.setCurrentIndex(0)

    def _update_text(self, up: dict, down: dict) -> None:
        lines = []
        C = up.get("common_cycle", 0)
        v = up.get("design_speed", 0)

        lines.append(f"公共周期: {C:.1f} s")
        lines.append(f"设计车速: {v:.1f} km/h")
        lines.append("")

        for label, band in [("上行", up), ("下行", down)]:
            bw_s = band.get("bandwidth_seconds", 0)
            bw_p = band.get("bandwidth_percent", 0)
            lines.append(f"【{label}绿波】")
            lines.append(f"  带宽: {bw_s:.1f} s ({bw_p:.1f}% 周期)")
            deps = band.get("feasible_departures", [])
            if deps:
                for i, (l, r) in enumerate(deps, 1):
                    lines.append(f"  出发窗口 {i}: [{l:.2f}, {r:.2f}] s (宽 {r - l:.2f} s)")
            else:
                lines.append("  无法形成绿波带")
            lines.append("")

        self.text_browser.setPlainText("\n".join(lines))

    def _update_offsets(self, up: dict, down: dict) -> None:
        offsets_up = up.get("offsets", [])
        offsets_down = down.get("offsets", [])

        if not offsets_up:
            self.offset_table.setRowCount(0)
            self.offset_table.setColumnCount(0)
            return

        self.offset_table.setRowCount(len(offsets_up))
        self.offset_table.setColumnCount(5)
        self.offset_table.setHorizontalHeaderLabels([
            "路口", "累计里程 (m)", "路段间距 (m)",
            "行程时间 (s)", "有效偏移 (s)"
        ])

        for i, off in enumerate(offsets_up):
            self._set_cell(i, 0, off["name"])
            self._set_cell(i, 1, f"{off['distance']:.0f}")
            self._set_cell(i, 2, f"{off['segment_length']:.0f}")
            self._set_cell(i, 3, f"{off['travel_time_from_prev']:.1f}")
            self._set_cell(i, 4, f"{off['effective_offset']:.1f}")

    def _update_diagram(self, ts_data: dict) -> None:
        self.time_space.plot(ts_data)

    def _set_cell(self, row: int, col: int, text: str) -> None:
        item = self.offset_table.item(row, col)
        if item is None:
            item = QTableWidgetItem(text)
            self.offset_table.setItem(row, col, item)
        else:
            item.setText(text)
