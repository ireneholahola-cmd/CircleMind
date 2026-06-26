"""Arterial data input panel."""

from __future__ import annotations

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel,
    QLineEdit, QDoubleSpinBox, QTableWidget, QTableWidgetItem,
    QPushButton, QHeaderView, QMessageBox, QAbstractItemView,
)

from src.models.arterial import Arterial, Intersection, Phase


class InputPanel(QWidget):
    calculate_requested = pyqtSignal(Arterial)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._intersections: list[Intersection] = []
        self._selected_row: int = -1
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # ---- Arterial info ----
        arterial_group = QGroupBox("干线信息")
        al = QVBoxLayout(arterial_group)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("干线名称："))
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("如：环保大道-金海路")
        row1.addWidget(self.name_edit)

        row1.addWidget(QLabel("方向描述："))
        self.direction_edit = QLineEdit()
        self.direction_edit.setPlaceholderText("如：西→东 为上行")
        row1.addWidget(self.direction_edit)
        al.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("设计车速 (km/h)："))
        self.speed_spin = QDoubleSpinBox()
        self.speed_spin.setRange(1.0, 120.0)
        self.speed_spin.setValue(45.0)
        self.speed_spin.setDecimals(1)
        self.speed_spin.setSuffix(" km/h")
        row2.addWidget(self.speed_spin)
        row2.addStretch()
        al.addLayout(row2)

        layout.addWidget(arterial_group)

        # ---- Intersection list ----
        inter_group = QGroupBox("交叉口列表")
        il = QVBoxLayout(inter_group)

        btn_row = QHBoxLayout()
        self.add_inter_btn = QPushButton("＋ 添加交叉口")
        self.remove_inter_btn = QPushButton("－ 删除选中")
        self.remove_inter_btn.setEnabled(False)
        btn_row.addWidget(self.add_inter_btn)
        btn_row.addWidget(self.remove_inter_btn)
        btn_row.addStretch()
        il.addLayout(btn_row)

        self.inter_table = QTableWidget(0, 5)
        self.inter_table.setHorizontalHeaderLabels(
            ["名称", "累计里程 (m)", "绝对零点 (s)", "协调相位", "周期 (s)"]
        )
        self.inter_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.inter_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.inter_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.inter_table.setMinimumHeight(120)
        il.addWidget(self.inter_table)

        layout.addWidget(inter_group)

        # ---- Phase editor ----
        phase_group = QGroupBox("相位编辑（选中上方交叉口后编辑）")
        pl = QVBoxLayout(phase_group)

        pbtn_row = QHBoxLayout()
        self.add_phase_btn = QPushButton("＋ 添加相位")
        self.remove_phase_btn = QPushButton("－ 删除选中相位")
        self.add_phase_btn.setEnabled(False)
        self.remove_phase_btn.setEnabled(False)
        pbtn_row.addWidget(self.add_phase_btn)
        pbtn_row.addWidget(self.remove_phase_btn)
        pbtn_row.addStretch()
        pl.addLayout(pbtn_row)

        self.phase_table = QTableWidget(0, 5)
        self.phase_table.setHorizontalHeaderLabels(
            ["名称", "流向", "绿灯 (s)", "黄灯 (s)", "全红 (s)"]
        )
        self.phase_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.phase_table.setMinimumHeight(100)
        pl.addWidget(self.phase_table)

        layout.addWidget(phase_group)

        # ---- Action buttons ----
        op_row = QHBoxLayout()
        self.calc_btn = QPushButton("▶ 计算绿波")
        self.calc_btn.setMinimumHeight(36)
        self.clear_btn = QPushButton("清空")
        op_row.addWidget(self.calc_btn)
        op_row.addWidget(self.clear_btn)
        op_row.addStretch()
        layout.addLayout(op_row)

        # ---- Signal connections ----
        self.add_inter_btn.clicked.connect(self._add_intersection)
        self.remove_inter_btn.clicked.connect(self._remove_intersection)
        self.add_phase_btn.clicked.connect(self._add_phase)
        self.remove_phase_btn.clicked.connect(self._remove_phase)
        self.inter_table.itemSelectionChanged.connect(self._on_inter_selection_changed)
        self.inter_table.cellChanged.connect(self._on_inter_cell_changed)
        self.phase_table.cellChanged.connect(self._on_phase_cell_changed)
        self.calc_btn.clicked.connect(self._on_calculate)
        self.clear_btn.clicked.connect(self._clear_all)

    # ---- Intersection operations ----

    def _add_intersection(self) -> None:
        n = len(self._intersections)
        inter = Intersection(
            name=f"交叉口{n + 1}",
            distance=0.0 if n == 0 else 0.0,
            absolute_zero=0.0,
            coordination_phase_index=0,
            phases=[],
        )
        self._intersections.append(inter)
        self._refresh_inter_table()

    def _remove_intersection(self) -> None:
        row = self._selected_row
        if row < 0 or row >= len(self._intersections):
            return
        del self._intersections[row]
        self._selected_row = -1
        self._refresh_inter_table()
        self._refresh_phase_table()

    def _on_inter_selection_changed(self) -> None:
        rows = set(item.row() for item in self.inter_table.selectedItems())
        if len(rows) == 1:
            self._selected_row = rows.pop()
        else:
            self._selected_row = -1
        self.remove_inter_btn.setEnabled(self._selected_row >= 0)
        self.add_phase_btn.setEnabled(self._selected_row >= 0)
        self._refresh_phase_table()

    def _on_inter_cell_changed(self, row: int, col: int) -> None:
        if row >= len(self._intersections):
            return
        inter = self._intersections[row]
        item = self.inter_table.item(row, col)
        if item is None:
            return
        text = item.text().strip()
        try:
            if col == 0:
                inter.name = text
            elif col == 1:
                inter.distance = float(text)
            elif col == 2:
                inter.absolute_zero = float(text)
            elif col == 3:
                inter.coordination_phase_index = int(text)
        except ValueError:
            pass
        cycle_item = self.inter_table.item(row, 4)
        if cycle_item is None:
            cycle_item = QTableWidgetItem()
            self.inter_table.setItem(row, 4, cycle_item)
        cycle_item.setText(f"{inter.cycle_length:.1f}")

    def _refresh_inter_table(self) -> None:
        self.inter_table.blockSignals(True)
        self.inter_table.setRowCount(len(self._intersections))
        for i, inter in enumerate(self._intersections):
            self._set_table_cell(self.inter_table, i, 0, inter.name)
            self._set_table_cell(self.inter_table, i, 1, str(inter.distance))
            self._set_table_cell(self.inter_table, i, 2, f"{inter.absolute_zero:.3f}")
            self._set_table_cell(self.inter_table, i, 3, str(inter.coordination_phase_index))
            self._set_table_cell(self.inter_table, i, 4, f"{inter.cycle_length:.1f}")
        self.inter_table.blockSignals(False)

    # ---- Phase operations ----

    def _add_phase(self) -> None:
        if self._selected_row < 0:
            return
        inter = self._intersections[self._selected_row]
        inter.phases.append(Phase(name="新相位", flows=[""], green_time=30.0, yellow_time=3.0, all_red_time=2.0))
        self._refresh_phase_table()
        self._refresh_inter_table()

    def _remove_phase(self) -> None:
        if self._selected_row < 0:
            return
        inter = self._intersections[self._selected_row]
        selected = set(item.row() for item in self.phase_table.selectedItems())
        if not selected:
            return
        row = selected.pop()
        if row < len(inter.phases):
            del inter.phases[row]
        self._refresh_phase_table()
        self._refresh_inter_table()

    def _on_phase_cell_changed(self, row: int, col: int) -> None:
        if self._selected_row < 0:
            return
        inter = self._intersections[self._selected_row]
        if row >= len(inter.phases):
            return
        phase = inter.phases[row]
        item = self.phase_table.item(row, col)
        if item is None:
            return
        text = item.text().strip()
        try:
            if col == 0:
                phase.name = text
            elif col == 1:
                phase.flows = [f.strip() for f in text.split(",") if f.strip()]
            elif col == 2:
                phase.green_time = float(text)
            elif col == 3:
                phase.yellow_time = float(text)
            elif col == 4:
                phase.all_red_time = float(text)
        except ValueError:
            pass
        self._refresh_inter_table()

    def _refresh_phase_table(self) -> None:
        self.phase_table.blockSignals(True)
        self.remove_phase_btn.setEnabled(False)
        if self._selected_row < 0 or self._selected_row >= len(self._intersections):
            self.phase_table.setRowCount(0)
            self.phase_table.blockSignals(False)
            return

        inter = self._intersections[self._selected_row]
        self.phase_table.setRowCount(len(inter.phases))
        self.remove_phase_btn.setEnabled(len(inter.phases) > 0)
        for i, phase in enumerate(inter.phases):
            self._set_table_cell(self.phase_table, i, 0, phase.name)
            self._set_table_cell(self.phase_table, i, 1, ", ".join(phase.flows))
            self._set_table_cell(self.phase_table, i, 2, str(phase.green_time))
            self._set_table_cell(self.phase_table, i, 3, str(phase.yellow_time))
            self._set_table_cell(self.phase_table, i, 4, str(phase.all_red_time))
        self.phase_table.blockSignals(False)

    # ---- Calculation ----

    def _on_calculate(self) -> None:
        arterial = self.build_arterial()
        if not arterial.intersections:
            QMessageBox.warning(self, "数据不全", "请至少添加一个交叉口。")
            return
        for inter in arterial.intersections:
            if inter.coordination_phase_index >= len(inter.phases):
                QMessageBox.warning(
                    self, "数据错误",
                    f"交叉口「{inter.name}」的协调相位索引超出相位数量。"
                )
                return
            if not inter.phases:
                QMessageBox.warning(
                    self, "数据不全",
                    f"交叉口「{inter.name}」没有定义相位。"
                )
                return
            if inter.cycle_length <= 0:
                QMessageBox.warning(
                    self, "数据错误",
                    f"交叉口「{inter.name}」的周期无效（≤0）。"
                )
                return
        self.calculate_requested.emit(arterial)

    def build_arterial(self) -> Arterial:
        return Arterial(
            name=self.name_edit.text().strip(),
            direction_desc=self.direction_edit.text().strip(),
            design_speed=self.speed_spin.value(),
            intersections=list(self._intersections),
        )

    # ---- Load external data ----

    def load_arterial(self, arterial: Arterial) -> None:
        self.name_edit.setText(arterial.name)
        self.direction_edit.setText(arterial.direction_desc)
        self.speed_spin.setValue(arterial.design_speed)
        self._intersections = list(arterial.intersections)
        self._selected_row = -1
        self._refresh_inter_table()
        self._refresh_phase_table()

    # ---- Clear ----

    def _clear_all(self) -> None:
        self.name_edit.clear()
        self.direction_edit.clear()
        self.speed_spin.setValue(45.0)
        self._intersections.clear()
        self._selected_row = -1
        self._refresh_inter_table()
        self._refresh_phase_table()

    # ---- Helpers ----

    @staticmethod
    def _set_table_cell(table: QTableWidget, row: int, col: int, text: str) -> None:
        item = table.item(row, col)
        if item is None:
            item = QTableWidgetItem(text)
            table.setItem(row, col, item)
        else:
            item.setText(text)
