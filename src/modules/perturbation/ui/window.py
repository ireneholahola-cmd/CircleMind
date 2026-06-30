"""Perturbation analysis main window."""

from __future__ import annotations

import os

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLabel, QLineEdit, QDoubleSpinBox, QComboBox, QPushButton,
    QFileDialog, QMessageBox, QStatusBar, QListWidget, QAbstractItemView,
)

from src.core.models import Arterial
from src.core.io import load_arterial
from src.modules.perturbation.engine import (
    generate_speed_scenarios, generate_flow_scenarios,
    run_speed_perturbation, run_flow_perturbation,
)
from src.modules.perturbation.ui.result_panel import ResultPanel


class PerturbationWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self._base_arterial: Arterial | None = None
        self._compare_arterial: Arterial | None = None
        self._last_base_results: list | None = None
        self._last_compare_results: list | None = None
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        self.setWindowTitle("CircleMind - 扰动分析")
        self.resize(1000, 800)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # ---- Scheme loading ----
        scheme_group = QGroupBox("方案加载")
        sl = QVBoxLayout(scheme_group)

        # Base scheme
        base_row = QHBoxLayout()
        base_row.addWidget(QLabel("基准方案："))
        self.base_path_label = QLabel("（未加载）")
        self.base_path_label.setStyleSheet("color: #888;")
        base_row.addWidget(self.base_path_label)
        base_row.addStretch()
        self.base_load_btn = QPushButton("加载 JSON...")
        base_row.addWidget(self.base_load_btn)
        sl.addLayout(base_row)

        # Compare scheme
        comp_row = QHBoxLayout()
        comp_row.addWidget(QLabel("对比方案："))
        self.comp_path_label = QLabel("（未加载）")
        self.comp_path_label.setStyleSheet("color: #888;")
        comp_row.addWidget(self.comp_path_label)
        comp_row.addStretch()
        self.comp_load_btn = QPushButton("加载 JSON...")
        comp_row.addWidget(self.comp_load_btn)
        sl.addLayout(comp_row)

        layout.addWidget(scheme_group)

        # ---- Perturbation settings ----
        pert_group = QGroupBox("扰动设置")
        pl = QVBoxLayout(pert_group)

        # Type + Model row
        type_row = QHBoxLayout()
        type_row.addWidget(QLabel("扰动类型："))
        self.pert_type_combo = QComboBox()
        self.pert_type_combo.addItems(["速度衰减", "流量激增"])
        type_row.addWidget(self.pert_type_combo)
        type_row.addSpacing(20)
        type_row.addWidget(QLabel("流量模型："))
        self.model_combo = QComboBox()
        self.model_combo.addItems(["简化线性", "Greenshields"])
        type_row.addWidget(self.model_combo)
        type_row.addStretch()
        pl.addLayout(type_row)

        # Range row
        range_row = QHBoxLayout()
        range_row.addWidget(QLabel("起始："))
        self.start_spin = QDoubleSpinBox()
        self.start_spin.setRange(1.0, 120.0)
        self.start_spin.setValue(45.0)
        self.start_spin.setDecimals(1)
        self.start_spin.setSuffix(" km/h")
        range_row.addWidget(self.start_spin)

        range_row.addWidget(QLabel("终止："))
        self.end_spin = QDoubleSpinBox()
        self.end_spin.setRange(1.0, 120.0)
        self.end_spin.setValue(15.0)
        self.end_spin.setDecimals(1)
        self.end_spin.setSuffix(" km/h")
        range_row.addWidget(self.end_spin)

        range_row.addWidget(QLabel("步长："))
        self.step_spin = QDoubleSpinBox()
        self.step_spin.setRange(0.1, 50.0)
        self.step_spin.setValue(5.0)
        self.step_spin.setDecimals(1)
        range_row.addWidget(self.step_spin)

        range_row.addStretch()
        pl.addLayout(range_row)

        # Model params row
        param_row = QHBoxLayout()
        self.param_label = QLabel("衰减系数：")
        param_row.addWidget(self.param_label)
        self.param1_spin = QDoubleSpinBox()
        self.param1_spin.setRange(0.0, 2.0)
        self.param1_spin.setValue(0.3)
        self.param1_spin.setDecimals(2)
        self.param1_spin.setSingleStep(0.05)
        param_row.addWidget(self.param1_spin)

        self.param2_label = QLabel("")
        self.param2_spin = QDoubleSpinBox()
        self.param2_spin.setRange(100.0, 5000.0)
        self.param2_spin.setValue(1800.0)
        self.param2_spin.setDecimals(0)
        self.param2_spin.setVisible(False)
        self.param2_label.setVisible(False)

        param_row.addWidget(self.param2_label)
        param_row.addWidget(self.param2_spin)
        param_row.addStretch()
        pl.addLayout(param_row)

        # Manual points row
        mp_row = QHBoxLayout()
        mp_row.addWidget(QLabel("手动额外点："))
        self.manual_input = QLineEdit()
        self.manual_input.setPlaceholderText("如: 35, 30")
        self.manual_input.setMaximumWidth(150)
        mp_row.addWidget(self.manual_input)
        self.add_manual_btn = QPushButton("+ 添加")
        mp_row.addWidget(self.add_manual_btn)
        self.remove_manual_btn = QPushButton("- 删除选中")
        mp_row.addWidget(self.remove_manual_btn)
        mp_row.addStretch()
        pl.addLayout(mp_row)

        self.manual_list = QListWidget()
        self.manual_list.setMaximumHeight(60)
        pl.addWidget(self.manual_list)

        layout.addWidget(pert_group)

        # ---- Run button ----
        run_row = QHBoxLayout()
        self.run_btn = QPushButton("▶ 运行分析")
        self.run_btn.setMinimumHeight(36)
        self.run_btn.setEnabled(False)
        run_row.addWidget(self.run_btn)
        run_row.addStretch()
        layout.addLayout(run_row)

        # ---- Results ----
        self.result_panel = ResultPanel()
        layout.addWidget(self.result_panel, stretch=1)

        # ---- Status bar ----
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪 - 请先加载基准方案")

    def _connect_signals(self) -> None:
        self.base_load_btn.clicked.connect(lambda: self._load_arterial("base"))
        self.comp_load_btn.clicked.connect(lambda: self._load_arterial("compare"))
        self.run_btn.clicked.connect(self._on_run)
        self.pert_type_combo.currentIndexChanged.connect(self._on_type_changed)
        self.model_combo.currentIndexChanged.connect(self._on_model_changed)
        self.add_manual_btn.clicked.connect(self._add_manual_point)
        self.remove_manual_btn.clicked.connect(self._remove_manual_point)

    def _load_arterial(self, which: str) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, f"加载{'基准' if which == 'base' else '对比'}方案",
            "", "JSON 文件 (*.json);;所有文件 (*)"
        )
        if not path:
            return
        try:
            arterial = load_arterial(path)
            if which == "base":
                self._base_arterial = arterial
                self.base_path_label.setText(os.path.basename(path))
                self.base_path_label.setStyleSheet("color: #333; font-weight: bold;")
            else:
                self._compare_arterial = arterial
                self.comp_path_label.setText(os.path.basename(path))
                self.comp_path_label.setStyleSheet("color: #333; font-weight: bold;")
            self._update_run_state()
        except Exception as e:
            QMessageBox.critical(self, "加载失败", f"无法读取文件：{e}")

    def _update_run_state(self) -> None:
        self.run_btn.setEnabled(self._base_arterial is not None)

    def _on_type_changed(self, idx: int) -> None:
        is_flow = (idx == 1)
        self.start_spin.setSuffix(" x" if is_flow else " km/h")
        self.end_spin.setSuffix(" x" if is_flow else " km/h")
        if is_flow:
            self.start_spin.setRange(1.0, 10.0)
            self.start_spin.setValue(1.0)
            self.end_spin.setRange(1.0, 10.0)
            self.end_spin.setValue(3.0)
            self.step_spin.setValue(0.2)
        else:
            self.start_spin.setRange(1.0, 120.0)
            self.start_spin.setValue(45.0)
            self.end_spin.setRange(1.0, 120.0)
            self.end_spin.setValue(15.0)
            self.step_spin.setValue(5.0)

    def _on_model_changed(self, idx: int) -> None:
        is_greenshields = (idx == 1)
        if is_greenshields:
            self.param_label.setText("自由流速 vf：")
            self.param1_spin.setRange(30.0, 150.0)
            self.param1_spin.setValue(60.0)
            self.param1_spin.setDecimals(1)
            self.param2_label.setText("最大流量 qmax：")
            self.param2_label.setVisible(True)
            self.param2_spin.setVisible(True)
        else:
            self.param_label.setText("衰减系数：")
            self.param1_spin.setRange(0.0, 2.0)
            self.param1_spin.setValue(0.3)
            self.param1_spin.setDecimals(2)
            self.param2_label.setVisible(False)
            self.param2_spin.setVisible(False)

    def _add_manual_point(self) -> None:
        text = self.manual_input.text().strip()
        if not text:
            return
        for part in text.split(","):
            part = part.strip()
            if part:
                self.manual_list.addItem(part)
        self.manual_input.clear()

    def _remove_manual_point(self) -> None:
        for item in self.manual_list.selectedItems():
            self.manual_list.takeItem(self.manual_list.row(item))

    def _on_run(self) -> None:
        if not self._base_arterial:
            return
        try:
            is_flow = (self.pert_type_combo.currentIndex() == 1)
            is_greenshields = (self.model_combo.currentIndex() == 1)

            manual_vals = []
            for i in range(self.manual_list.count()):
                try:
                    manual_vals.append(float(self.manual_list.item(i).text()))
                except ValueError:
                    pass

            if is_flow:
                base_speed = self._base_arterial.design_speed
                model_params = {}
                if is_greenshields:
                    model_params = {"vf": self.param1_spin.value(), "q_max": self.param2_spin.value()}
                else:
                    model_params = {"decay_coeff": self.param1_spin.value()}

                flow_pairs = generate_flow_scenarios(
                    self.start_spin.value(), self.end_spin.value(),
                    self.step_spin.value(), base_speed,
                    "greenshields" if is_greenshields else "linear",
                    model_params, manual_vals,
                )
                base_results = run_flow_perturbation(self._base_arterial, flow_pairs)

                compare_results = None
                if self._compare_arterial:
                    compare_speed = self._compare_arterial.design_speed
                    if is_greenshields:
                        cparams = {"vf": self.param1_spin.value(), "q_max": self.param2_spin.value()}
                    else:
                        cparams = {"decay_coeff": self.param1_spin.value()}
                    cflow_pairs = generate_flow_scenarios(
                        self.start_spin.value(), self.end_spin.value(),
                        self.step_spin.value(), compare_speed,
                        "greenshields" if is_greenshields else "linear",
                        cparams, manual_vals,
                    )
                    compare_results = run_flow_perturbation(self._compare_arterial, cflow_pairs)

                x_label = "流量倍数"
                self._last_base_results = base_results
                self._last_compare_results = compare_results
                self.result_panel.show_results(base_results, compare_results, "flow", x_label)

            else:
                speeds = generate_speed_scenarios(
                    self.start_spin.value(), self.end_spin.value(),
                    self.step_spin.value(), manual_vals,
                )
                base_results = run_speed_perturbation(self._base_arterial, speeds)

                compare_results = None
                if self._compare_arterial:
                    compare_results = run_speed_perturbation(self._compare_arterial, speeds)

                x_label = "车速 (km/h)"
                self._last_base_results = base_results
                self._last_compare_results = compare_results
                self.result_panel.show_results(base_results, compare_results, "speed", x_label)

            n = len(base_results)
            self.status_bar.showMessage(
                f"分析完成 | {n} 个扰动场景 | "
                f"基准上行带宽范围: {base_results[-1]['up_bandwidth_s']:.1f} ~ {base_results[0]['up_bandwidth_s']:.1f} s"
            )
        except Exception as e:
            QMessageBox.critical(self, "分析出错", str(e))
