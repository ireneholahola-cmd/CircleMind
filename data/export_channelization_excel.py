"""Export merged channelization + signal timing to a single-sheet xlsx."""

import os, json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

OUTPUT = os.path.join(os.path.dirname(__file__), "data", "环保大道金海路_完整数据表.xlsx")
JSON_PATH = os.path.join(os.path.dirname(__file__), "data", "环保大道金海路_现状配时.json")

# –– Styles ––
HEADER_FONT = Font(name="Microsoft YaHei", size=10, bold=True, color="FFFFFF")
HEADER_FILL = PatternFill(start_color="1B5E20", end_color="1B5E20", fill_type="solid")
BODY_FONT = Font(name="Microsoft YaHei", size=9)
BOLD_FONT = Font(name="Microsoft YaHei", size=9, bold=True)
ORANGE_FONT = Font(name="Microsoft YaHei", size=9, bold=True, color="FF6F00")
RED_FONT = Font(name="Microsoft YaHei", size=9, bold=True, color="C62828")
GRAY_FONT = Font(name="Microsoft YaHei", size=9, color="757575")
BOTTLENECK_FILL = PatternFill(start_color="FFF3E0", end_color="FFF3E0", fill_type="solid")
STRIPE_FILL = PatternFill(start_color="F5F5F5", end_color="F5F5F5", fill_type="solid")
THIN_BORDER = Border(
    left=Side(style="thin"), right=Side(style="thin"),
    top=Side(style="thin"), bottom=Side(style="thin")
)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="top", wrap_text=True)
LEFT_CENTER = Alignment(horizontal="left", vertical="center", wrap_text=True)

# –– Channelization data ––
CHANNEL = {
    "汇金城路口": {
        "东西": "西: 1左转专用 + 2直行\n东: 1左转专用 + 2直行",
        "南北": "南: 1条（直左+直行+右转 混合）\n北: 1条（直左+直行+右转 混合）",
    },
    "花仙路口": {
        "东西": "西: 1左转专用 + 2直行\n东: 1左转专用 + 2直行",
        "南北": "南: 1直左混合 + 1直右混合\n北: 1直左混合 + 1直右混合",
    },
    "金海路口": {
        "东西": "西: 1左转专用 + 2直行 + 1右转专用 [4车道]\n东: 1左转专用 + 2直行 + 1右转专用 [4车道]",
        "南北": "南: 1左转专用 + 1直行 + 1右转专用 [3车道]\n北: 1左转专用 + 1直行 + 1右转专用 [3车道]",
    },
    "兴业路口": {
        "东西": "西: 1左转专用 + 1直行 + 1直右\n东: 1左转专用 + 1直行 + 1直右",
        "南北": "南: 小路（非正式道路，无明确车道）\n北: 1左转 + 1右转（无直行车道）",
    },
    "创合工业园路口": {
        "东西": "西: 1左转专用 + 1直行 + 1直右\n东: 1左转专用 + 1直行 + 1直右",
        "南北": "南: 1直左混合 + 1直右混合 [2车道]\n北: 1直左混合 + 1直右混合 [2车道]",
    },
}

# –– Intersection notes ––
NOTES = {
    "汇金城路口": "干线优先型；南北合并放行，无独立相位",
    "花仙路口": "南北独立相位（南/北分开放行）",
    "金海路口": "⚠ 瓶颈路口 — 东西直行仅19.1%，北进口41s:南进口21s≈2:1；金海中学·长郡雨花外国语学校位于北侧",
    "兴业路口": "南北独立相位；北进口无直行车道；南为小路非正式道路",
    "创合工业园路口": "⚠ 四进口独立放行，延误最大；无左转专用相位（直左共用绿灯）",
}

with open(JSON_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

# –– Build workbook ––
wb = Workbook()
ws = wb.active
ws.title = "完整数据表"

# –– Column widths ––
widths = [5, 15, 10, 9, 8, 8, 10, 10, 36, 36, 36, 38]
for i, w in enumerate(widths, 1):
    ws.column_dimensions[get_column_letter(i)].width = w

# –– Title row ––
ws.merge_cells("A1:L1")
title_cell = ws.cell(row=1, column=1, value="环保大道-金海路 干线渠化与信号配时完整数据表")
title_cell.font = Font(name="Microsoft YaHei", size=14, bold=True, color="1B5E20")
title_cell.alignment = Alignment(horizontal="left", vertical="center")
ws.row_dimensions[1].height = 32

ws.merge_cells("A2:L2")
ws.cell(row=2, column=1, value="数据来源：2026-06-29 现场视频逐帧提取 + 百度地图测距  |  设计车速：45 km/h  |  公共周期：136s  |  上行方向：西→东").font = Font(name="Microsoft YaHei", size=8, color="757575")

# –– Headers (row 4) ––
headers = [
    "序号", "路口名称", "桩号\n(m)", "间距\n(m)", "周期\n(s)", "相位数",
    "绝对零点\n(s)", "协调相位", "信号相位排表\n（★ = 协调相位）",
    "东西进口车道\n（西 / 东）", "南北进口车道\n（南 / 北）", "关键特征与备注"
]
ws.row_dimensions[4].height = 36
for j, h in enumerate(headers, 1):
    cell = ws.cell(row=4, column=j, value=h)
    cell.font = HEADER_FONT
    cell.fill = HEADER_FILL
    cell.alignment = CENTER
    cell.border = THIN_BORDER

# –– Data rows ––
row_idx = 5
for idx, int_data in enumerate(data["intersections"]):
    name = int_data["name"]
    n_phases = len(int_data["phases"])
    cycle = sum(p["green_time"] + p["yellow_time"] + p["all_red_time"] for p in int_data["phases"])

    # –– Build phase multi-line text ––
    phase_lines = []
    for pi, ph in enumerate(int_data["phases"]):
        star = " ★" if pi == int_data["coordination_phase_index"] else ""
        g = ph["green_time"]
        y = ph["yellow_time"]
        ar = ph["all_red_time"]
        pct = (g + y + ar) / cycle * 100
        flows = " + ".join(ph["flows"]) if isinstance(ph["flows"], list) else ph["flows"]
        phase_lines.append(f"{pi}. {ph['name']}{star}  |  {g}s绿 + {y}s黄  |  {pct:.1f}%  |  → {flows}")
    phase_text = "\n".join(phase_lines)

    # –– Stagger distance ––
    prev_dist = data["intersections"][idx - 1]["distance"] if idx > 0 else 0
    spacing = int_data["distance"] - prev_dist if idx > 0 else "—"

    # –– Coordination phase name ––
    coord_idx = int_data["coordination_phase_index"]
    coord_name = int_data["phases"][coord_idx]["name"]

    # –– Get lane data ––
    ew_lanes = CHANNEL.get(name, {}).get("东西", "")
    ns_lanes = CHANNEL.get(name, {}).get("南北", "")
    note = NOTES.get(name, "")

    # –– Write row ––
    values = [
        idx + 1, name, int_data["distance"], spacing, int(cycle), n_phases,
        int_data["absolute_zero"], coord_name, phase_text, ew_lanes, ns_lanes, note
    ]
    is_bottleneck = (name == "金海路口")
    row_fill = BOTTLENECK_FILL if is_bottleneck else (STRIPE_FILL if idx % 2 == 0 else None)
    row_font = BOLD_FONT if is_bottleneck else BODY_FONT

    # Determine row height: max(lines in multi-line cells) × 14pt + padding
    max_lines = max(phase_text.count("\n") + 1, ew_lanes.count("\n") + 1, ns_lanes.count("\n") + 1, 1)
    ws.row_dimensions[row_idx].height = max(14 * max_lines + 8, 60)

    for j, val in enumerate(values):
        cell = ws.cell(row=row_idx, column=j + 1, value=val)
        cell.font = row_font
        cell.border = THIN_BORDER
        if row_fill:
            cell.fill = row_fill
        # Columns 9/10/11/12 are multi-line text → left+top
        if j >= 8:
            cell.alignment = LEFT
        # Columns 1-4 → center
        elif j <= 3:
            cell.alignment = CENTER
        else:
            cell.alignment = LEFT_CENTER

    # Highlight coordination phase column
    cell = ws.cell(row=row_idx, column=8)
    cell.font = Font(name="Microsoft YaHei", size=9, bold=True, color="FF6F00")

    row_idx += 1

# –– Footer row: diagnosis summary ––
row_idx += 1
ws.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=12)
summary = ("诊断结论：五个路口现状带宽 = 0.0%。周期互质（124/111/115/118/136s），相位结构不统一，"
           "绝对零点不对齐——从未被设计为一条协调干线。金海路口（东西直行仅22s/19.1%）是结构性瓶颈。")
cell = ws.cell(row=row_idx, column=1, value=summary)
cell.font = Font(name="Microsoft YaHei", size=9, bold=True, color="C62828")
cell.alignment = Alignment(horizontal="left", vertical="center")
cell.border = THIN_BORDER
for c in range(2, 13):
    ws.cell(row=row_idx, column=c).border = THIN_BORDER

# –– Freeze panes ––
ws.freeze_panes = "A5"

# –– Print setup ––
ws.sheet_properties.pageSetUpPr = None
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 0

wb.save(OUTPUT)
print(f"Saved: {OUTPUT}")
