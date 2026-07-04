"""Optimizer dialog — scale greens, align offsets, preview bandwidth improvement."""

from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel,
    QPushButton, QDoubleSpinBox, QTextBrowser, QFileDialog,
    QMessageBox, QTableWidget, QTableWidgetItem, QHeaderView,
    QComboBox,
)

from src.core.models import Arterial
from src.core.io import load_arterial, save_arterial
from src.modules.optimizer.engine import optimize, method_options


class OptimizerWindow(QDialog):

    def __init__(self, parent=None, arterial: Arterial | None = None):
        super().__init__(parent)
        self._arterial = arterial
        self._result: dict | None = None
        self._setup_ui()

        if arterial:
            self._on_load_data()

    def _setup_ui(self) -> None:
        self.setWindowTitle("方案优化")
        self.resize(700, 600)
        self.setMinimumSize(600, 500)

        layout = QVBoxLayout(self)

        # ---- Top bar: load + speed ----
        top = QHBoxLayout()
        self.load_btn = QPushButton("加载现状 JSON...")
        self.load_btn.clicked.connect(self._on_browse)
        top.addWidget(self.load_btn)

        top.addWidget(QLabel("方案:"))
        self.method_combo = QComboBox()
        for key, label in method_options():
            self.method_combo.addItem(label, key)
        self.method_combo.currentIndexChanged.connect(self._on_method_changed)
        top.addWidget(self.method_combo)

        top.addWidget(QLabel("设计车速:"))
        self.speed_spin = QDoubleSpinBox()
        self.speed_spin.setRange(10, 80)
        self.speed_spin.setValue(40)
        self.speed_spin.setDecimals(0)
        self.speed_spin.setSuffix(" km/h")
        self.speed_spin.valueChanged.connect(self._on_speed_changed)
        top.addWidget(self.speed_spin)

        self.optimize_btn = QPushButton("执行优化")
        self.optimize_btn.setEnabled(False)
        self.optimize_btn.clicked.connect(self._on_optimize)
        top.addWidget(self.optimize_btn)

        top.addStretch()
        layout.addLayout(top)

        # ---- Method description ----
        self.method_desc = QLabel()
        self.method_desc.setWordWrap(True)
        self.method_desc.setStyleSheet("color: #666; padding: 4px;")
        self._on_method_changed()
        layout.addWidget(self.method_desc)

        # ---- Summary text ----
        summary_group = QGroupBox("优化结果")
        sl = QVBoxLayout(summary_group)
        self.summary = QTextBrowser()
        self.summary.setMaximumHeight(180)
        sl.addWidget(self.summary)
        layout.addWidget(summary_group)

        # ---- Detail table ----
        table_group = QGroupBox("各路口绿灯分配")
        tl = QVBoxLayout(table_group)
        self.table = QTableWidget()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        tl.addWidget(self.table)
        layout.addWidget(table_group)

        # ---- Bottom buttons ----
        bottom = QHBoxLayout()
        self.save_btn = QPushButton("保存优化方案 JSON...")
        self.save_btn.setEnabled(False)
        self.save_btn.clicked.connect(self._on_save)
        bottom.addWidget(self.save_btn)
        bottom.addStretch()
        self.close_btn = QPushButton("关闭")
        self.close_btn.clicked.connect(self.close)
        bottom.addWidget(self.close_btn)
        layout.addLayout(bottom)

    def load_arterial(self, arterial: Arterial) -> None:
        self._arterial = arterial
        self._on_load_data()

    def _on_browse(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "加载现状配时", "", "JSON 文件 (*.json);;所有文件 (*)"
        )
        if not path:
            return
        try:
            self._arterial = load_arterial(path)
            self._on_load_data()
        except Exception as e:
            import traceback
            detail = f"{e}\n\n{traceback.format_exc()}"
            QMessageBox.critical(self, "加载失败", detail)

    def _on_load_data(self) -> None:
        if not self._arterial:
            return
        a = self._arterial
        self.setWindowTitle(f"方案优化 — {a.name}")
        cycles = [f"{i.name}: {i.cycle_length:.0f}s" for i in a.intersections]
        self.summary.setPlainText(
            f"已加载: {a.name}\n"
            f"路口数: {len(a.intersections)}\n"
            f"各路口周期: {', '.join(cycles)}\n"
            f"公共周期: {a.common_cycle:.0f}s\n\n"
            f"点击「执行优化」开始。"
        )
        self.optimize_btn.setEnabled(True)
        self._on_optimize()  # auto-run

    _METHOD_DESCRIPTIONS = {
        "offset_only": "A. 仅相位差对齐 — 保持现状绿灯时长不变，仅重排各路口绝对零点以形成绿波。\n"
                        "改动最小，适合快速评估。代价：周期不统一，短周期路口有空等待时段。",
        "scale": "B. 等比缩放 — 周期统一为公共周期，绿灯按现状比例缩放，再排零点。\n"
                 "依据：绿灯比例来自现场实测，答辩可溯源。当前默认方案。",
        "heuristic": "C. 经验配时 — 周期统一，干线直行优先（间距/车速+5s），左转≥15s，支路按权重分配。\n"
                     "假设性较强，适合探索优化上限，报告中需标注假设条件。",
        "maxband": "D. MAXBAND (Little 1966) — 经典数解法，枚举理想信号间距，最大化双向绿波带宽。\n"
                   "是该领域引用最高的学术基准。无需流量数据，输入间距+周期+绿信比即可。",
        "amband": "E. AM-BAND — 在 MAXBAND 基础上引入非对称权重（α=0.7偏上行）和车队离散衰减。\n"
                  "考虑车辆在行驶中自然扩散导致的有效绿灯时间缩减。需设定权重 α 和衰减系数 β。",
    }

    def _on_method_changed(self) -> None:
        key = self.method_combo.currentData()
        self.method_desc.setText(self._METHOD_DESCRIPTIONS.get(key, ""))
        if self._result is not None:
            self._on_optimize()

    def _on_speed_changed(self) -> None:
        if self._result is not None:
            self._on_optimize()

    def _on_optimize(self) -> None:
        if not self._arterial:
            return
        method = self.method_combo.currentData()
        try:
            self._result = optimize(self._arterial, self.speed_spin.value(), method=method)
            self._update_display()
        except Exception as e:
            import traceback
            detail = f"{e}\n\n{traceback.format_exc()}"
            QMessageBox.critical(self, "优化失败", detail)

    def _update_display(self) -> None:
        r = self._result
        if not isinstance(r, dict):
            QMessageBox.critical(self, "内部错误",
                f"_result 类型错误: {type(r).__name__}\n预期 dict, 实际 {r!r}")
            return
        before_up = r.get("before_up", {})
        after_up = r.get("after_up", {})
        before_down = r.get("before_down", {})
        after_down = r.get("after_down", {})

        lines = []
        lines.append(f"方案: {r['method_label']}  |  公共周期: {r['common_cycle']:.0f}s  |  设计车速: {r['design_speed']:.0f} km/h")
        lines.append("")
        lines.append("--- 上行（西→东）---")
        lines.append(f"  现状带宽: {before_up['bandwidth_seconds']:.1f}s ({before_up['bandwidth_percent']:.1f}%)")
        lines.append(f"  优化带宽: {after_up['bandwidth_seconds']:.1f}s ({after_up['bandwidth_percent']:.1f}%)")
        improvement_up = after_up['bandwidth_percent'] - before_up['bandwidth_percent']
        lines.append(f"  提升: +{improvement_up:.1f}%")
        lines.append("")
        lines.append("--- 下行（东→西）---")
        lines.append(f"  现状带宽: {before_down['bandwidth_seconds']:.1f}s ({before_down['bandwidth_percent']:.1f}%)")
        lines.append(f"  优化带宽: {after_down['bandwidth_seconds']:.1f}s ({after_down['bandwidth_percent']:.1f}%)")

        if after_up["feasible_departures"]:
            for i, (left, right) in enumerate(after_up["feasible_departures"], 1):
                lines.append(f"\n上行出发窗口 {i}: [{left:.1f}, {right:.1f}]s (宽 {right-left:.1f}s)")

        self.summary.setPlainText("\n".join(lines))

        # Detail table
        arterial = result.get("arterial")
        if arterial is None:
            return
        self.table.setRowCount(len(arterial.intersections))
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["路口", "东西直行(s)", "累计里程(m)", "绝对零点(s)"])

        for i, inter in enumerate(arterial.intersections):
            coord_phase = inter.phases[inter.coordination_phase_index]
            self._set_cell(i, 0, inter.name)
            self._set_cell(i, 1, f"{coord_phase.green_time:.0f}")
            self._set_cell(i, 2, f"{inter.distance:.1f}")
            self._set_cell(i, 3, f"{inter.absolute_zero:.2f}")

        self.save_btn.setEnabled(True)

    def _on_save(self) -> None:
        if not self._result:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "保存优化方案", "optimized.json", "JSON 文件 (*.json)"
        )
        if not path:
            return
        try:
            save_arterial(self._result["arterial"], path)
            QMessageBox.information(self, "保存成功", f"优化方案已保存至:\n{path}")
        except Exception as e:
            QMessageBox.critical(self, "保存失败", str(e))

    def _set_cell(self, row: int, col: int, text: str) -> None:
        item = self.table.item(row, col)
        if item is None:
            item = QTableWidgetItem(text)
            self.table.setItem(row, col, item)
        else:
            item.setText(text)
