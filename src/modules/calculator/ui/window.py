"""Calculator main window — wires input panel, engine, result panel, and file I/O."""

from __future__ import annotations

import os

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QMainWindow, QSplitter, QAction, QFileDialog, QMessageBox,
    QStatusBar,
)

from src.core.models import Arterial
from src.core.io import (
    save_arterial, load_arterial, export_offsets_csv, export_timespace_csv,
)
from src.modules.calculator.engine import through_band, time_space_data
from src.modules.calculator.ui.input_panel import InputPanel
from src.modules.calculator.ui.result_panel import ResultPanel


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self._current_file: str = ""
        self._last_up: dict | None = None
        self._last_down: dict | None = None
        self._last_ts: dict | None = None
        self._setup_ui()
        self._setup_menu()
        self._connect_signals()

    def _setup_ui(self) -> None:
        self.setWindowTitle("CircleMind - 绿波协调计算")
        self.resize(1100, 800)

        splitter = QSplitter(Qt.Vertical)

        self.input_panel = InputPanel()
        self.result_panel = ResultPanel()

        splitter.addWidget(self.input_panel)
        splitter.addWidget(self.result_panel)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)

        self.setCentralWidget(splitter)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")

    def _setup_menu(self) -> None:
        menubar = self.menuBar()

        file_menu = menubar.addMenu("文件(&F)")

        new_action = QAction("新建(&N)", self)
        new_action.triggered.connect(self._on_new)
        file_menu.addAction(new_action)

        open_action = QAction("打开(&O)...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self._on_open)
        file_menu.addAction(open_action)

        save_action = QAction("保存(&S)", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self._on_save)
        file_menu.addAction(save_action)

        save_as_action = QAction("另存为(&A)...", self)
        save_as_action.setShortcut("Ctrl+Shift+S")
        save_as_action.triggered.connect(self._on_save_as)
        file_menu.addAction(save_as_action)

        file_menu.addSeparator()

        self.export_offsets_action = QAction("导出相位差表 (CSV)...", self)
        self.export_offsets_action.setEnabled(False)
        self.export_offsets_action.triggered.connect(self._on_export_offsets)
        file_menu.addAction(self.export_offsets_action)

        self.export_ts_action = QAction("导出时距图数据 (CSV)...", self)
        self.export_ts_action.setEnabled(False)
        self.export_ts_action.triggered.connect(self._on_export_timespace)
        file_menu.addAction(self.export_ts_action)

        self.export_png_action = QAction("保存时距图为图片 (PNG)...", self)
        self.export_png_action.setEnabled(False)
        self.export_png_action.triggered.connect(self._on_export_png)
        file_menu.addAction(self.export_png_action)

        file_menu.addSeparator()

        exit_action = QAction("退出(&X)", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # ---- Module menu ----
        module_menu = menubar.addMenu("模块(&M)")
        data_wizard_action = QAction("数据填表向导...", self)
        data_wizard_action.triggered.connect(self._on_open_data_wizard)
        module_menu.addAction(data_wizard_action)
        module_menu.addSeparator()
        perturbation_action = QAction("扰动分析...", self)
        perturbation_action.triggered.connect(self._on_open_perturbation)
        module_menu.addAction(perturbation_action)
        safety_action = QAction("安全冗余分析...", self)
        safety_action.triggered.connect(self._on_open_safety)
        module_menu.addAction(safety_action)
        module_menu.addSeparator()
        optimizer_action = QAction("方案优化...", self)
        optimizer_action.triggered.connect(self._on_open_optimizer)
        module_menu.addAction(optimizer_action)

    def _connect_signals(self) -> None:
        self.input_panel.calculate_requested.connect(self._on_calculate)

    def _on_calculate(self, arterial: Arterial) -> None:
        try:
            cycles = [(i.name, i.cycle_length) for i in arterial.intersections]
            max_name, max_cycle = max(cycles, key=lambda x: x[1])
            min_name, min_cycle = min(cycles, key=lambda x: x[1])
            cycle_warning = None
            if max_cycle - min_cycle > 0.5:
                cycle_warning = (
                    f"各路口周期不一致：{min_name} = {min_cycle:.1f}s, "
                    f"{max_name} = {max_cycle:.1f}s。公共周期取最大值 {max_cycle:.1f}s。"
                )

            up = through_band(arterial, direction="up")
            down = through_band(arterial, direction="down")
            ts = time_space_data(arterial)

            self._last_up = up
            self._last_down = down
            self._last_ts = ts

            self.result_panel.show_results(arterial, up, down, ts, cycle_warning)
            self.export_offsets_action.setEnabled(True)
            self.export_ts_action.setEnabled(True)
            self.export_png_action.setEnabled(True)

            self.status_bar.showMessage(
                f"计算完成 | 公共周期 {up['common_cycle']:.1f} s | "
                f"上行带宽 {up['bandwidth_percent']:.1f}% | "
                f"下行带宽 {down['bandwidth_percent']:.1f}%"
                + (" | ⚠ 周期不一致" if cycle_warning else "")
            )
        except Exception as e:
            QMessageBox.critical(self, "计算出错", str(e))

    def _on_new(self) -> None:
        self.input_panel.clear_all()
        self.result_panel.clear()
        self._current_file = ""
        self._last_up = self._last_down = self._last_ts = None
        self.export_offsets_action.setEnabled(False)
        self.export_ts_action.setEnabled(False)
        self.export_png_action.setEnabled(False)
        self.setWindowTitle("CircleMind - 绿波协调计算 - 新建")
        self.status_bar.showMessage("新建")

    def _on_open(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "打开干线数据", "", "JSON 文件 (*.json);;所有文件 (*)"
        )
        if not path:
            return
        try:
            arterial = load_arterial(path)
            self.input_panel.load_arterial(arterial)
            self.result_panel.clear()
            self._current_file = path
            self._last_up = self._last_down = self._last_ts = None
            self.export_offsets_action.setEnabled(False)
            self.export_ts_action.setEnabled(False)
            self.export_png_action.setEnabled(False)
            self.setWindowTitle(f"CircleMind - 绿波协调计算 - {os.path.basename(path)}")
            self.status_bar.showMessage(f"已加载: {path}")
        except Exception as e:
            QMessageBox.critical(self, "加载失败", f"无法读取文件：{e}")

    def _on_save(self) -> None:
        if self._current_file:
            self._do_save(self._current_file)
        else:
            self._on_save_as()

    def _on_save_as(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "保存干线数据", "untitled.json", "JSON 文件 (*.json);;所有文件 (*)"
        )
        if not path:
            return
        self._do_save(path)
        self._current_file = path
        self.setWindowTitle(f"CircleMind - 绿波协调计算 - {os.path.basename(path)}")

    def _do_save(self, path: str) -> None:
        try:
            arterial = self.input_panel.build_arterial()
            save_arterial(arterial, path)
            self.status_bar.showMessage(f"已保存: {path}")
        except Exception as e:
            QMessageBox.critical(self, "保存失败", str(e))

    def _on_export_offsets(self) -> None:
        if not self._last_up:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "导出相位差表", "phase_offsets.csv", "CSV 文件 (*.csv)"
        )
        if not path:
            return
        try:
            export_offsets_csv(self._last_up, self._last_down, path)
            self.status_bar.showMessage(f"相位差表已导出: {path}")
        except Exception as e:
            QMessageBox.critical(self, "导出失败", str(e))

    def _on_export_timespace(self) -> None:
        if not self._last_ts:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "导出时距图数据", "timespace_data.csv", "CSV 文件 (*.csv)"
        )
        if not path:
            return
        try:
            export_timespace_csv(self._last_ts, path)
            self.status_bar.showMessage(f"时距图数据已导出: {path}")
        except Exception as e:
            QMessageBox.critical(self, "导出失败", str(e))

    def _on_export_png(self) -> None:
        if not self._last_ts:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "保存时距图", "timespace_diagram.png", "PNG 图片 (*.png)"
        )
        if not path:
            return
        try:
            self.result_panel.time_space.save_figure(path)
            self.status_bar.showMessage(f"时距图已保存: {path}")
        except Exception as e:
            QMessageBox.critical(self, "保存图片失败", str(e))

    def _on_open_data_wizard(self) -> None:
        from src.modules.data_wizard.ui.window import DataWizardWindow
        self._data_wizard_window = DataWizardWindow()
        self._data_wizard_window.show()

    def _on_open_perturbation(self) -> None:
        from src.modules.perturbation.ui.window import PerturbationWindow
        self._perturbation_window = PerturbationWindow()
        self._perturbation_window.show()

    def _on_open_safety(self) -> None:
        from src.modules.safety_redundancy.ui.window import SafetyRedundancyWindow
        self._safety_window = SafetyRedundancyWindow()
        self._safety_window.show()

    def _on_open_optimizer(self) -> None:
        from src.modules.optimizer.ui.window import OptimizerWindow
        # Pass currently loaded arterial if available
        try:
            current = self.input_panel.build_arterial()
            if current.intersections:
                self._optimizer_window = OptimizerWindow(arterial=current)
            else:
                self._optimizer_window = OptimizerWindow()
        except Exception:
            self._optimizer_window = OptimizerWindow()
        self._optimizer_window.show()
