"""将现状配时JSON导出为Excel表格"""

import json
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill, numbers
from openpyxl.utils import get_column_letter

with open("data/环保大道金海路_现状配时.json", encoding="utf-8") as f:
    data = json.load(f)

wb = Workbook()

# ── 通用样式 ────────────────────────────────────────────
thin_border = Border(
    left=Side(style="thin"), right=Side(style="thin"),
    top=Side(style="thin"), bottom=Side(style="thin"))
header_font = Font(name="Microsoft YaHei", bold=True, size=11, color="FFFFFF")
header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
title_font = Font(name="Microsoft YaHei", bold=True, size=14, color="1F4E79")
normal_font = Font(name="Microsoft YaHei", size=10)
bold_font = Font(name="Microsoft YaHei", bold=True, size=10)
center = Alignment(horizontal="center", vertical="center", wrap_text=True)
left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
light_blue = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
light_green = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
light_yellow = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")

def style_header(ws, row, ncols):
    for col in range(1, ncols + 1):
        c = ws.cell(row=row, column=col)
        c.font = header_font
        c.fill = header_fill
        c.alignment = center
        c.border = thin_border

def style_data_row(ws, row, ncols, fill=None):
    for col in range(1, ncols + 1):
        c = ws.cell(row=row, column=col)
        c.font = normal_font
        c.alignment = center
        c.border = thin_border
        if fill:
            c.fill = fill

# ============================================================
# Sheet 1: 干线基本信息
# ============================================================
ws1 = wb.active
ws1.title = "干线基本信息"

ws1.merge_cells("A1:B1")
ws1.cell(row=1, column=1, value="环保大道-金海路 干线信号配时").font = title_font

info_rows = [
    ("干线名称", data["name"]),
    ("行车方向", data["direction_desc"]),
    ("设计车速", f"{data['design_speed']} km/h"),
    ("交叉口数量", f"{len(data['intersections'])} 个"),
]
for i, (k, v) in enumerate(info_rows, start=3):
    ws1.cell(row=i, column=1, value=k).font = bold_font
    ws1.cell(row=i, column=2, value=v).font = normal_font
    for col in [1, 2]:
        ws1.cell(row=i, column=col).border = thin_border
        ws1.cell(row=i, column=col).alignment = left_align

# 交叉口序列
ws1.cell(row=9, column=1, value="交叉口序列（西→东）").font = bold_font
for i, ix in enumerate(data["intersections"]):
    ws1.cell(row=10 + i, column=1, value=f"{i+1}. {ix['name']}").font = normal_font
    ws1.cell(row=10 + i, column=2, value=f"桩号 {ix['distance']:.2f}m").font = normal_font
    for col in [1, 2]:
        ws1.cell(row=10 + i, column=col).border = thin_border

ws1.column_dimensions["A"].width = 28
ws1.column_dimensions["B"].width = 30

# ============================================================
# Sheet 2: 交叉口概况
# ============================================================
ws2 = wb.create_sheet("交叉口概况")

ws2.merge_cells("A1:H1")
ws2.cell(row=1, column=1, value="交叉口信号配时概况").font = title_font

headers2 = ["序号", "交叉口名称", "桩号 (m)", "绝对相位差 (s)",
            "协调相位", "相位数", "周期 (s)", "绿灯总时长 (s)"]
for col, h in enumerate(headers2, 1):
    ws2.cell(row=3, column=col, value=h)
style_header(ws2, 3, len(headers2))

for i, ix in enumerate(data["intersections"]):
    row = 4 + i
    phases = ix["phases"]
    cyc = sum(p["green_time"] + p["yellow_time"] + p["all_red_time"] for p in phases)
    total_green = sum(p["green_time"] for p in phases)
    coord_name = phases[ix["coordination_phase_index"]]["name"]

    vals = [i + 1, ix["name"], ix["distance"], ix["absolute_zero"],
            coord_name, len(phases), cyc, total_green]
    for col, v in enumerate(vals, 1):
        ws2.cell(row=row, column=col, value=v)
    style_data_row(ws2, row, len(headers2),
                   fill=light_blue if i % 2 == 0 else None)

for col, w in enumerate([6, 16, 12, 16, 16, 10, 10, 14], 1):
    ws2.column_dimensions[get_column_letter(col)].width = w

# ============================================================
# Sheet 3: 信号相位配时明细
# ============================================================
ws3 = wb.create_sheet("信号相位配时明细")

ws3.merge_cells("A1:I1")
ws3.cell(row=1, column=1, value="信号相位配时明细表").font = title_font

headers3 = ["交叉口", "相位序号", "相位名称", "放行车流", "绿灯 (s)", "黄灯 (s)",
            "全红 (s)", "相位时长 (s)", "绿信比"]
for col, h in enumerate(headers3, 1):
    ws3.cell(row=3, column=col, value=h)
style_header(ws3, 3, len(headers3))

row = 4
phase_colors = {
    "东西直行": PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid"),
    "东西左转": PatternFill(start_color="BDD7EE", end_color="BDD7EE", fill_type="solid"),
}

for ix in data["intersections"]:
    cyc = sum(p["green_time"] + p["yellow_time"] + p["all_red_time"] for p in ix["phases"])
    for j, p in enumerate(ix["phases"]):
        dur = p["green_time"] + p["yellow_time"] + p["all_red_time"]
        ratio = p["green_time"] / cyc if cyc > 0 else 0
        flows_str = " + ".join(p["flows"])
        is_coord = (j == ix["coordination_phase_index"])

        vals = [ix["name"], j + 1, p["name"], flows_str,
                p["green_time"], p["yellow_time"], p["all_red_time"],
                round(dur, 1), f"{ratio:.1%}"]
        for col, v in enumerate(vals, 1):
            ws3.cell(row=row, column=col, value=v)

        fill = phase_colors.get(p["name"])
        if is_coord:
            fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
        style_data_row(ws3, row, len(headers3), fill=fill)
        row += 1

for col, w in enumerate([16, 10, 14, 22, 10, 10, 10, 14, 10], 1):
    ws3.column_dimensions[get_column_letter(col)].width = w

# ============================================================
# Sheet 4: 各路口相位方案（渠化示意）
# ============================================================
ws4 = wb.create_sheet("渠化与相位方案")

ws4.merge_cells("A1:G1")
ws4.cell(row=1, column=1, value="各交叉口渠化与相位方案").font = title_font

row = 3
for ix_idx, ix in enumerate(data["intersections"]):
    # 路口标题
    ws4.merge_cells(start_row=row, start_column=1, end_row=row, end_column=7)
    cycle_len = sum(p["green_time"] + p["yellow_time"] + p["all_red_time"] for p in ix["phases"])
    ws4.cell(row=row, column=1,
             value=f"{ix_idx+1}. {ix['name']}    桩号: {ix['distance']:.2f}m    绝对相位差: {ix['absolute_zero']}s    周期: {cycle_len}s")
    ws4.cell(row=row, column=1).font = Font(name="Microsoft YaHei", bold=True, size=11, color="1F4E79")
    ws4.cell(row=row, column=1).alignment = left_align
    ws4.cell(row=row, column=1).fill = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
    for c in range(1, 8):
        ws4.cell(row=row, column=c).border = thin_border
    row += 1

    # 相位子表头
    sub_headers = ["相位", "名称", "放行方向", "绿灯(s)", "黄灯(s)", "全红(s)", "小计(s)"]
    for col, h in enumerate(sub_headers, 1):
        ws4.cell(row=row, column=col, value=h)
    style_header(ws4, row, len(sub_headers))
    row += 1

    for j, p in enumerate(ix["phases"]):
        dur = p["green_time"] + p["yellow_time"] + p["all_red_time"]
        coord_mark = " ★协调" if j == ix["coordination_phase_index"] else ""
        flows_str = " + ".join(p["flows"])

        vals = [f"相位{j+1}", p["name"] + coord_mark, flows_str,
                p["green_time"], p["yellow_time"], p["all_red_time"], round(dur, 1)]
        for col, v in enumerate(vals, 1):
            ws4.cell(row=row, column=col, value=v)
        fill = light_green if j == ix["coordination_phase_index"] else None
        style_data_row(ws4, row, len(sub_headers), fill=fill)
        row += 1

    row += 1  # 路口间空行

for col, w in enumerate([10, 18, 22, 10, 10, 10, 10], 1):
    ws4.column_dimensions[get_column_letter(col)].width = w

# ── 保存 ────────────────────────────────────────────────
out = "data/环保大道金海路_现状配时表.xlsx"
wb.save(out)
print(f"已保存: {out}")
