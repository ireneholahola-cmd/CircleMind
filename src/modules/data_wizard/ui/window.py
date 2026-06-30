"""Data setup wizard — guided form to create arterial JSON files."""

from __future__ import annotations

import json
import os
from datetime import datetime

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QGroupBox,
    QLabel, QLineEdit, QDoubleSpinBox, QTableWidget, QTableWidgetItem,
    QPushButton, QHeaderView, QMessageBox, QStatusBar, QTextBrowser,
    QSplitter, QAbstractItemView,
)

from src.core.models import Arterial, Intersection, Phase
from src.core.io import save_arterial

HELP_TEXT = """\
<h2>一级数据填写说明</h2>

<p>一级数据 = 需要在现场观测、无法凭空推导的数据。以下按填写顺序说明。</p>

<h3>Step 1 · 干线信息</h3>
<table>
<tr><td><b>干线名称</b></td><td>必填</td><td>任意命名，如「环保大道-金海路」</td></tr>
<tr><td><b>方向描述</b></td><td>选填</td><td>标注哪个方向是上行，如「西→东 为上行」</td></tr>
<tr><td><b>设计车速</b></td><td>必填</td><td>干线预期行驶速度 (km/h)。取限速标志值，或实测路段自由流车速</td></tr>
</table>

<h3>Step 2 · 交叉口列表</h3>
<table>
<tr><td><b>名称</b></td><td>必填</td><td>路口名，如「金海路口」</td></tr>
<tr><td><b>累计里程</b></td><td>必填</td><td>从第一个路口到这里的距离 (m)。用百度/高德地图测距，或现场用测距轮实测</td></tr>
<tr><td><b>绝对零点</b></td><td>必填</td><td>信号周期启动时刻相对于第一个路口的秒数偏移。站在路口看信号灯倒计时牌，记录周期归零时刻，减去第一个路口的归零时刻</td></tr>
<tr><td><b>协调相位</b></td><td>必填</td><td>哪个相位是干线直行方向（0=第一个相位，1=第二个...）</td></tr>
</table>

<h3>Step 3 · 相位编辑</h3>
<p>选中上方交叉口后，编辑该路口的相位。每个相位包含：</p>
<table>
<tr><td><b>名称</b></td><td>必填</td><td>如「东西直行」「南进口」</td></tr>
<tr><td><b>流向</b></td><td>选填</td><td>这个相位放行哪些方向，如「东西直行,东西右转」。多个流向用逗号分隔</td></tr>
<tr><td><b>绿灯</b></td><td>必填</td><td>绿灯时长 (s)。从现场视频逐帧量取，跑2-3个周期互相核对</td></tr>
<tr><td><b>黄灯</b></td><td>必填</td><td>黄灯时长 (s)。通常3s</td></tr>
<tr><td><b>全红</b></td><td>必填</td><td>全红清空时长 (s)。通常2s</td></tr>
</table>

<h3>数据采集提示</h3>
<ul>
<li>信号配时 = 现场视频拍摄信号灯，回放逐相位计时</li>
<li>路口间距 = 百度地图测距工具，或现场卷尺/测距轮</li>
<li>绝对零点 = 选第一个路口为基准（填0），其余路口填相对偏移</li>
<li>每个路口的周期 = 各相位(绿灯+黄灯+全红)之和，软件自动计算</li>
</ul>

<h3>生成的 JSON 可以用于</h3>
<ul>
<li>绿波计算器 — 文件→打开，直接加载</li>
<li>扰动分析 — 加载为基准方案</li>
<li>安全冗余分析 — 自动识别南北独立相位</li>
</ul>
"""


class DataWizardWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self._intersections: list[Intersection] = []
        self._selected_row: int = -1
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        self.setWindowTitle("CircleMind - 数据填表向导")
        self.resize(1100, 750)

        central = QWidget()
        self.setCentralWidget(central)
        hsplit = QSplitter(Qt.Horizontal)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(hsplit)

        # ---- LEFT: Help panel ----
        help_widget = QWidget()
        help_layout = QVBoxLayout(help_widget)
        help_layout.setContentsMargins(0, 0, 0, 0)
        help_label = QLabel("一级数据说明")
        help_label.setStyleSheet("font-weight: bold; font-size: 13px; padding: 4px;")
        help_layout.addWidget(help_label)
        self.help_browser = QTextBrowser()
        self.help_browser.setHtml(HELP_TEXT)
        self.help_browser.setOpenExternalLinks(False)
        help_layout.addWidget(self.help_browser)
        hsplit.addWidget(help_widget)

        # ---- RIGHT: Form panel ----
        form_widget = QWidget()
        form_layout = QVBoxLayout(form_widget)
        form_layout.setContentsMargins(4, 0, 0, 0)

        # Step 1: Arterial info
        step1 = QGroupBox("Step 1 · 干线信息")
        s1 = QVBoxLayout(step1)
        r1 = QHBoxLayout()
        r1.addWidget(QLabel("干线名称："))
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("必填 — 如：环保大道-金海路")
        r1.addWidget(self.name_edit)
        r1.addWidget(QLabel("方向描述："))
        self.direction_edit = QLineEdit()
        self.direction_edit.setPlaceholderText("选填 — 如：西→东 为上行")
        r1.addWidget(self.direction_edit)
        s1.addLayout(r1)
        r2 = QHBoxLayout()
        r2.addWidget(QLabel("设计车速 (km/h)："))
        self.speed_spin = QDoubleSpinBox()
        self.speed_spin.setRange(1, 120)
        self.speed_spin.setValue(45)
        self.speed_spin.setDecimals(1)
        self.speed_spin.setSuffix(" km/h")
        r2.addWidget(self.speed_spin)
        r2.addStretch()
        s1.addLayout(r2)
        form_layout.addWidget(step1)

        # Step 2: Intersections
        step2 = QGroupBox("Step 2 · 交叉口列表")
        s2 = QVBoxLayout(step2)
        btn_row = QHBoxLayout()
        self.add_inter_btn = QPushButton("＋ 添加交叉口")
        self.remove_inter_btn = QPushButton("－ 删除选中")
        self.remove_inter_btn.setEnabled(False)
        btn_row.addWidget(self.add_inter_btn)
        btn_row.addWidget(self.remove_inter_btn)
        btn_row.addStretch()
        s2.addLayout(btn_row)
        self.inter_table = QTableWidget(0, 5)
        self.inter_table.setHorizontalHeaderLabels(
            ["名称 *", "累计里程 (m) *", "绝对零点 (s) *", "协调相位 *", "周期 (s)"]
        )
        self.inter_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.inter_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.inter_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.inter_table.setMinimumHeight(130)
        s2.addWidget(self.inter_table)
        form_layout.addWidget(step2)

        # Step 3: Phases
        step3 = QGroupBox("Step 3 · 相位编辑（选中上方交叉口后编辑）")
        s3 = QVBoxLayout(step3)
        pbtn_row = QHBoxLayout()
        self.add_phase_btn = QPushButton("＋ 添加相位")
        self.remove_phase_btn = QPushButton("－ 删除选中相位")
        self.add_phase_btn.setEnabled(False)
        self.remove_phase_btn.setEnabled(False)
        pbtn_row.addWidget(self.add_phase_btn)
        pbtn_row.addWidget(self.remove_phase_btn)
        pbtn_row.addStretch()
        s3.addLayout(pbtn_row)
        self.phase_table = QTableWidget(0, 5)
        self.phase_table.setHorizontalHeaderLabels(
            ["名称 *", "流向", "绿灯 (s) *", "黄灯 (s) *", "全红 (s) *"]
        )
        self.phase_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.phase_table.setMinimumHeight(100)
        s3.addWidget(self.phase_table)
        form_layout.addWidget(step3)

        # Step 4: Preview + Generate
        step4 = QGroupBox("Step 4 · 预览与生成")
        s4 = QVBoxLayout(step4)
        s4.addWidget(QLabel("JSON 预览（生成前检查格式）："))
        self.preview_browser = QTextBrowser()
        self.preview_browser.setMinimumHeight(120)
        self.preview_browser.setStyleSheet("font-family: Consolas, monospace; font-size: 11px;")
        s4.addWidget(self.preview_browser)
        gen_row = QHBoxLayout()
        self.preview_btn = QPushButton("刷新预览")
        self.generate_btn = QPushButton("▶ 生成 JSON 文件")
        self.generate_btn.setMinimumHeight(32)
        gen_row.addWidget(self.preview_btn)
        gen_row.addWidget(self.generate_btn)
        gen_row.addStretch()
        s4.addLayout(gen_row)
        form_layout.addWidget(step4)

        hsplit.addWidget(form_widget)
        hsplit.setSizes([350, 750])

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪 — 按 Step 1→2→3→4 顺序填写，标 * 为必填")

    def _connect_signals(self) -> None:
        self.add_inter_btn.clicked.connect(self._add_intersection)
        self.remove_inter_btn.clicked.connect(self._remove_intersection)
        self.add_phase_btn.clicked.connect(self._add_phase)
        self.remove_phase_btn.clicked.connect(self._remove_phase)
        self.inter_table.itemSelectionChanged.connect(self._on_inter_selection)
        self.inter_table.cellChanged.connect(self._on_inter_cell_changed)
        self.phase_table.cellChanged.connect(self._on_phase_cell_changed)
        self.preview_btn.clicked.connect(self._on_preview)
        self.generate_btn.clicked.connect(self._on_generate)

    # ---- Intersections ----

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
        self.status_bar.showMessage(f"已添加交叉口「{inter.name}」")

    def _remove_intersection(self) -> None:
        if self._selected_row < 0:
            return
        name = self._intersections[self._selected_row].name
        del self._intersections[self._selected_row]
        self._selected_row = -1
        self._refresh_inter_table()
        self._refresh_phase_table()
        self.status_bar.showMessage(f"已删除交叉口「{name}」")

    def _on_inter_selection(self) -> None:
        rows = set(item.row() for item in self.inter_table.selectedItems())
        self._selected_row = rows.pop() if len(rows) == 1 else -1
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
                inter.distance = float(text) if text else 0
            elif col == 2:
                inter.absolute_zero = float(text) if text else 0
            elif col == 3:
                inter.coordination_phase_index = int(text) if text else 0
        except ValueError:
            pass
        self._set_table_cell(self.inter_table, row, 4, f"{inter.cycle_length:.1f}")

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

    # ---- Phases ----

    def _add_phase(self) -> None:
        if self._selected_row < 0:
            return
        inter = self._intersections[self._selected_row]
        inter.phases.append(Phase(name="新相位", flows=[""], green_time=30, yellow_time=3, all_red_time=2))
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
        if self._selected_row < 0 or self._selected_row >= len(self._intersections):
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
                phase.green_time = float(text) if text else 0
            elif col == 3:
                phase.yellow_time = float(text) if text else 0
            elif col == 4:
                phase.all_red_time = float(text) if text else 0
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

    # ---- Preview & Generate ----

    def _build_arterial(self) -> Arterial:
        return Arterial(
            name=self.name_edit.text().strip(),
            direction_desc=self.direction_edit.text().strip(),
            design_speed=self.speed_spin.value(),
            intersections=list(self._intersections),
        )

    def _validate(self) -> str | None:
        """Return error message if invalid, None if OK."""
        if not self.name_edit.text().strip():
            return "干线名称为必填项。"
        if not self._intersections:
            return "请至少添加一个交叉口。"
        for i, inter in enumerate(self._intersections):
            if not inter.name.strip():
                return f"交叉口 {i + 1} 的名称为必填项。"
            if not inter.phases:
                return f"交叉口「{inter.name}」没有定义相位（至少需要一个相位）。"
            if inter.cycle_length <= 0:
                return f"交叉口「{inter.name}」的周期为 0（相位时长为空）。"
            if inter.coordination_phase_index >= len(inter.phases):
                return f"交叉口「{inter.name}」的协调相位索引超出相位数量。"
        return None

    def _on_preview(self) -> None:
        arterial = self._build_arterial()
        d = arterial.to_dict()
        text = json.dumps(d, ensure_ascii=False, indent=2)
        self.preview_browser.setPlainText(text)

    def _on_generate(self) -> None:
        error = self._validate()
        if error:
            QMessageBox.warning(self, "数据不完整", error)
            return

        arterial = self._build_arterial()
        output_dir = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "output")
        output_dir = os.path.abspath(output_dir)
        os.makedirs(output_dir, exist_ok=True)

        safe_name = arterial.name.replace(" ", "_").replace("/", "-") if arterial.name else "arterial"
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{safe_name}_{ts}.json"
        filepath = os.path.join(output_dir, filename)

        try:
            save_arterial(arterial, filepath)
            self.preview_browser.setPlainText(
                json.dumps(arterial.to_dict(), ensure_ascii=False, indent=2)
            )
            self.status_bar.showMessage(
                f"已生成: {filepath} | "
                f"{len(arterial.intersections)} 个路口, "
                f"公共周期 {arterial.common_cycle:.1f}s"
            )
            QMessageBox.information(
                self, "生成成功",
                f"JSON 文件已保存至：\n{filepath}\n\n"
                f"可在绿波计算器 / 扰动分析 / 安全冗余分析中\n"
                f"通过「文件 → 打开」或「加载 JSON」直接使用。"
            )
        except Exception as e:
            QMessageBox.critical(self, "保存失败", str(e))

    # ---- Helpers ----

    @staticmethod
    def _set_table_cell(table: QTableWidget, row: int, col: int, text: str) -> None:
        item = table.item(row, col)
        if item is None:
            item = QTableWidgetItem(text)
            table.setItem(row, col, item)
        else:
            item.setText(text)
