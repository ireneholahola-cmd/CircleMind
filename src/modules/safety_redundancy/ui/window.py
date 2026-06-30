"""Safety redundancy analysis main window."""

from __future__ import annotations

import os
from typing import List

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLabel, QDoubleSpinBox, QComboBox, QPushButton,
    QFileDialog, QMessageBox, QStatusBar, QTextBrowser, QCheckBox,
    QScrollArea, QTabWidget, QAction,
)

from src.core.models import Arterial
from src.core.io import load_arterial
from src.modules.safety_redundancy.engine import (
    detect_independent_phases, create_merged_arterial,
    calculate_redundancy, per_intersection_analysis,
)
from src.modules.safety_redundancy.ui.charts import RedundancyChartWidget


class SafetyRedundancyWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self._arterial: Arterial | None = None
        self._detected_pairs: dict = {}
        self._checkboxes: dict = {}
        self._last_full: dict | None = None
        self._last_per: List[dict] = []
        self._setup_ui()
        self._setup_menu()
        self._connect_signals()

    def _setup_ui(self) -> None:
        self.setWindowTitle("CircleMind - 安全冗余分析")
        self.resize(950, 780)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # ---- Scheme loading ----
        scheme_group = QGroupBox("方案加载")
        sl = QHBoxLayout(scheme_group)
        self.path_label = QLabel("（未加载）")
        self.path_label.setStyleSheet("color: #888;")
        sl.addWidget(self.path_label)
        sl.addStretch()
        self.load_btn = QPushButton("加载 JSON...")
        sl.addWidget(self.load_btn)
        layout.addWidget(scheme_group)

        # ---- Phase detection ----
        detect_group = QGroupBox("南北独立相位识别")
        self.detect_layout = QVBoxLayout(detect_group)
        self.detect_label = QLabel("加载 JSON 后自动识别，勾选确认要分析的相位对：")
        self.detect_layout.addWidget(self.detect_label)
        self.detect_scroll = QScrollArea()
        self.detect_scroll.setWidgetResizable(True)
        self.detect_container = QWidget()
        self.detect_container_layout = QVBoxLayout(self.detect_container)
        self.detect_scroll.setWidget(self.detect_container)
        self.detect_scroll.setMaximumHeight(150)
        self.detect_layout.addWidget(self.detect_scroll)
        layout.addWidget(detect_group)

        # ---- Merge config ----
        merge_group = QGroupBox("合并配置")
        ml = QVBoxLayout(merge_group)

        alloc_row = QHBoxLayout()
        alloc_row.addWidget(QLabel("省下时间分配："))
        self.alloc_combo = QComboBox()
        self.alloc_combo.addItems(["全给协调相位", "按比例分配", "自定义"])
        alloc_row.addWidget(self.alloc_combo)
        alloc_row.addStretch()
        ml.addLayout(alloc_row)

        self.custom_row = QHBoxLayout()
        self.custom_label = QLabel("协调相位额外增加 (s)：")
        self.custom_spin = QDoubleSpinBox()
        self.custom_spin.setRange(0, 200)
        self.custom_spin.setValue(10)
        self.custom_spin.setDecimals(1)
        self.custom_row.addWidget(self.custom_label)
        self.custom_row.addWidget(self.custom_spin)
        self.custom_row.addStretch()
        self.custom_label.setVisible(False)
        self.custom_spin.setVisible(False)
        ml.addLayout(self.custom_row)

        layout.addWidget(merge_group)

        # ---- Run button ----
        self.run_btn = QPushButton("▶ 运行分析")
        self.run_btn.setMinimumHeight(36)
        self.run_btn.setEnabled(False)
        layout.addWidget(self.run_btn)

        # ---- Results: tabbed (text + chart) ----
        self.result_tabs = QTabWidget()

        self.report_browser = QTextBrowser()
        self.report_browser.setOpenExternalLinks(False)
        self.result_tabs.addTab(self.report_browser, "文字报告")

        self.chart_widget = RedundancyChartWidget()
        self.result_tabs.addTab(self.chart_widget, "对比图表")

        layout.addWidget(self.result_tabs, stretch=1)

        # ---- Status bar ----
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪 - 请加载配时文件")

    def _setup_menu(self) -> None:
        menubar = self.menuBar()
        file_menu = menubar.addMenu("文件(&F)")
        save_chart_action = QAction("保存对比图表为图片 (PNG)...", self)
        save_chart_action.triggered.connect(self._on_save_chart)
        save_chart_action.setEnabled(False)
        self.save_chart_action = save_chart_action
        file_menu.addAction(save_chart_action)

    def _connect_signals(self) -> None:
        self.load_btn.clicked.connect(self._on_load)
        self.run_btn.clicked.connect(self._on_run)
        self.alloc_combo.currentIndexChanged.connect(self._on_alloc_changed)

    def _on_alloc_changed(self, idx: int) -> None:
        is_custom = (idx == 2)
        self.custom_label.setVisible(is_custom)
        self.custom_spin.setVisible(is_custom)

    def _on_load(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "加载配时方案", "", "JSON 文件 (*.json);;所有文件 (*)"
        )
        if not path:
            return
        try:
            self._arterial = load_arterial(path)
            self.path_label.setText(os.path.basename(path))
            self.path_label.setStyleSheet("color: #333; font-weight: bold;")
            self._detect_phases()
            self.run_btn.setEnabled(bool(self._detected_pairs))
            self.save_chart_action.setEnabled(False)
            self.status_bar.showMessage(
                f"已加载: {os.path.basename(path)} | "
                f"{len(self._arterial.intersections)} 个路口 | "
                f"{len(self._detected_pairs)} 个有南北独立相位"
            )
        except Exception as e:
            QMessageBox.critical(self, "加载失败", str(e))

    def _detect_phases(self) -> None:
        for i in reversed(range(self.detect_container_layout.count())):
            w = self.detect_container_layout.itemAt(i).widget()
            if w:
                w.setParent(None)

        self._detected_pairs.clear()
        self._checkboxes.clear()

        if not self._arterial:
            return

        for i, inter in enumerate(self._arterial.intersections):
            pairs = detect_independent_phases(inter)
            if pairs:
                self._detected_pairs[i] = pairs[0]

        if not self._detected_pairs:
            self.detect_label.setText("未检测到南北独立相位结构。")
            return

        self.detect_label.setText(
            f"检测到 {len(self._detected_pairs)} 个路口存在南北独立相位，确认后运行分析："
        )

        for idx, (s_i, n_i) in self._detected_pairs.items():
            inter = self._arterial.intersections[idx]
            row = QHBoxLayout()
            row.addWidget(QLabel(f"{inter.name}："))

            cb_s = QCheckBox(inter.phases[s_i].name)
            cb_s.setChecked(True)
            row.addWidget(cb_s)

            row.addWidget(QLabel("+"))

            cb_n = QCheckBox(inter.phases[n_i].name)
            cb_n.setChecked(True)
            row.addWidget(cb_n)

            row.addStretch()
            row_widget = QWidget()
            row_widget.setLayout(row)
            self.detect_container_layout.addWidget(row_widget)
            self._checkboxes[idx] = (cb_s, cb_n)

    def _get_active_pairs(self) -> dict:
        active = {}
        for idx, (cb_s, cb_n) in self._checkboxes.items():
            if cb_s.isChecked() and cb_n.isChecked():
                active[idx] = self._detected_pairs[idx]
        return active

    def _on_run(self) -> None:
        if not self._arterial:
            return
        active_pairs = self._get_active_pairs()
        if not active_pairs:
            QMessageBox.warning(self, "数据不全", "请至少勾选一个南北独立相位对。")
            return

        alloc_idx = self.alloc_combo.currentIndex()
        alloc_map = {0: "coordination", 1: "proportional", 2: "custom"}
        allocation = alloc_map[alloc_idx]
        custom_split = self.custom_spin.value() if allocation == "custom" else None

        try:
            merged = create_merged_arterial(self._arterial, active_pairs, allocation,
                                            {k: custom_split for k in active_pairs} if custom_split else None)
            full = calculate_redundancy(self._arterial, merged)
            per = per_intersection_analysis(self._arterial, active_pairs, allocation)

            self._last_full = full
            self._last_per = per

            self._show_report(full, per)
            self._show_chart(full, per)
            self.save_chart_action.setEnabled(True)
            self.result_tabs.setCurrentIndex(0)

            self.status_bar.showMessage(
                f"分析完成 | 周期冗余 {full['cycle_redundancy_pct']:+.1f}% | "
                f"带宽收益 {full['BW_gain_pct']:+.1f}%"
            )
        except Exception as e:
            QMessageBox.critical(self, "分析出错", str(e))

    def _show_report(self, full: dict, per: List[dict]) -> None:
        lines = []
        lines.append("═══════════════════════════════════")
        lines.append("  安全冗余分析报告")
        lines.append("═══════════════════════════════════")
        lines.append("")

        lines.append("【全干线分析】")
        lines.append(f"  原周期: {full['C_original']:.1f} s")
        lines.append(f"  合并后周期: {full['C_merged']:.1f} s")
        lines.append(f"  周期冗余比: {full['cycle_redundancy_pct']:+.1f}%")
        lines.append(f"  原绿波带宽: {full['BW_original']:.1f} s ({full['BW_original_pct']:.1f}%)")
        lines.append(f"  合并后带宽: {full['BW_merged']:.1f} s ({full['BW_merged_pct']:.1f}%)")
        lines.append(f"  带宽收益比: {full['BW_gain_pct']:+.1f}%")
        lines.append("")

        lines.append("【逐路口瓶颈分析】")
        lines.append(f"  {'路口':<12} {'周期冗余%':>10} {'带宽收益%':>10}")
        lines.append(f"  {'-'*12} {'-'*10} {'-'*10}")
        for r in per:
            name = r["intersection_name"]
            lines.append(f"  {name:<12} {r['cycle_redundancy_pct']:>+10.1f} {r['BW_gain_pct']:>+10.1f}")

        if per:
            max_bw = max(per, key=lambda r: r["BW_gain_pct"])
            lines.append("")
            lines.append(f"  瓶颈路口: {max_bw['intersection_name']}")
            lines.append(f"  周期可缩短 {max_bw['C_original'] - max_bw['C_merged']:.1f}s | "
                         f"带宽可增加 {max_bw['BW_gain_pct']:+.1f}%")

        lines.append("")
        lines.append("═══════════════════════════════════")
        lines.append(f"  结论：南北独立相位以 {full['cycle_redundancy_pct']:.1f}% 周期膨胀")
        lines.append(f"  换取了结构安全。带宽潜在损失 {full['BW_gain_pct']:.1f}%。")
        lines.append("═══════════════════════════════════")

        self.report_browser.setPlainText("\n".join(lines))

    def _show_chart(self, full: dict, per: List[dict]) -> None:
        self.chart_widget.plot(full, per)

    def _on_save_chart(self) -> None:
        if not self._last_full:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "保存对比图表", "redundancy_chart.png", "PNG 图片 (*.png)"
        )
        if not path:
            return
        try:
            self.chart_widget.save_figure(path)
            self.status_bar.showMessage(f"图表已保存: {path}")
        except Exception as e:
            QMessageBox.critical(self, "保存图片失败", str(e))
