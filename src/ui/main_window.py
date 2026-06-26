"""主窗口 —— 组装输入面板、计算引擎、结果面板、文件IO。"""

from __future__ import annotations

import os

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QMainWindow, QSplitter, QAction, QFileDialog, QMessageBox,
    QStatusBar,
)

from src.models.arterial import Arterial
from src.engine.green_wave import through_band, time_space_data
from src.io.file_io import save_arterial, load_arterial
from src.ui.input_panel import InputPanel
from src.ui.result_panel import ResultPanel


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self._current_file: str = ""
        self._setup_ui()
        self._setup_menu()
        self._connect_signals()

    def _setup_ui(self) -> None:
        self.setWindowTitle("绿波协调计算")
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

        exit_action = QAction("退出(&X)", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

    def _connect_signals(self) -> None:
        self.input_panel.calculate_requested.connect(self._on_calculate)

    def _on_calculate(self, arterial: Arterial) -> None:
        try:
            up = through_band(arterial, direction="up")
            down = through_band(arterial, direction="down")
            ts = time_space_data(arterial)
            self.result_panel.show_results(up, down, ts)
            self.status_bar.showMessage(
                f"计算完成 | 公共周期 {up['common_cycle']:.1f} s | "
                f"上行带宽 {up['bandwidth_percent']:.1f}% | "
                f"下行带宽 {down['bandwidth_percent']:.1f}%"
            )
        except Exception as e:
            QMessageBox.critical(self, "计算出错", str(e))

    def _on_new(self) -> None:
        self.input_panel._clear_all()
        self._current_file = ""
        self.setWindowTitle("绿波协调计算 - 新建")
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
            self._current_file = path
            self.setWindowTitle(f"绿波协调计算 - {os.path.basename(path)}")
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
        self.setWindowTitle(f"绿波协调计算 - {os.path.basename(path)}")

    def _do_save(self, path: str) -> None:
        try:
            arterial = self.input_panel.build_arterial()
            save_arterial(arterial, path)
            self.status_bar.showMessage(f"已保存: {path}")
        except Exception as e:
            QMessageBox.critical(self, "保存失败", str(e))
