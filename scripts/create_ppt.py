"""Generate defense PPT for 环保大道-金海路 course design."""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
import os

OUTPUT = os.path.join(os.path.dirname(__file__), "..", "docs", "答辩PPT.pptx")

prs = Presentation()
prs.slide_width = Inches(13.333)  # 16:9 widescreen
prs.slide_height = Inches(7.5)

# Color palette
DARK_GREEN = RGBColor(0x1B, 0x5E, 0x20)
MID_GREEN = RGBColor(0x2E, 0x7D, 0x32)
LIGHT_GREEN = RGBColor(0xC8, 0xE6, 0xC9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x21, 0x21, 0x21)
GRAY = RGBColor(0x75, 0x75, 0x75)
ACCENT = RGBColor(0xFF, 0x6F, 0x00)


def add_bg(slide, color=DARK_GREEN):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_text_box(slide, left, top, width, height, text, size=18,
                 bold=False, color=WHITE, align=PP_ALIGN.LEFT, font="Microsoft YaHei"):
    txBox = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = color
    p.font.name = font
    p.alignment = align
    return tf


def add_bullet_frame(slide, left, top, width, height, items, size=16,
                     color=WHITE, spacing=Pt(8)):
    txBox = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = txBox.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = item
        p.font.size = Pt(size)
        p.font.color.rgb = color
        p.font.name = "Microsoft YaHei"
        p.space_after = spacing
        p.level = 0
    return tf


def add_footer(slide, text):
    add_text_box(slide, 0.5, 7.0, 12, 0.4, text, size=9, color=GRAY)


def title_slide():
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    add_bg(slide, DARK_GREEN)

    # Decorative line
    shape = slide.shapes.add_shape(
        1, Inches(1.5), Inches(3.0), Inches(10.3), Inches(0.03))
    shape.fill.solid()
    shape.fill.fore_color.rgb = LIGHT_GREEN
    shape.line.fill.background()

    add_text_box(slide, 1.5, 1.5, 10, 1.2, "环保大道-金海路", size=44, bold=True)
    add_text_box(slide, 1.5, 2.5, 10, 0.8, "干线协调控制优化设计", size=32, bold=False, color=LIGHT_GREEN)
    add_text_box(slide, 1.5, 3.3, 10, 1.5,
                 "长沙市环保大道（环保西路—环保中路）\n5 个信号控制交叉口 · 全长 1.2 公里",
                 size=16, color=LIGHT_GREEN)
    add_text_box(slide, 1.5, 5.5, 10, 0.5, "2023 级交通工程专业 · 2026 年 7 月", size=14, color=GRAY)

    # Top bar
    shape = slide.shapes.add_shape(
        1, Inches(1.5), Inches(5.2), Inches(2.5), Inches(0.35))
    shape.fill.solid()
    shape.fill.fore_color.rgb = ACCENT
    shape.line.fill.background()
    tf = shape.text_frame
    tf.paragraphs[0].text = "课程设计答辩汇报"
    tf.paragraphs[0].font.size = Pt(14)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = WHITE
    tf.paragraphs[0].font.name = "Microsoft YaHei"
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER


def section_slide(number, title, subtitle=""):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide, DARK_GREEN)
    add_text_box(slide, 1.5, 2.5, 2, 1.5, f"0{number}", size=72, bold=True, color=LIGHT_GREEN)
    add_text_box(slide, 4, 2.7, 8, 1, title, size=36, bold=True)
    if subtitle:
        add_text_box(slide, 4, 3.7, 8, 0.8, subtitle, size=16, color=LIGHT_GREEN)
    return slide


def content_slide(title, body_items, note=""):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide, WHITE)

    # Title bar
    shape = slide.shapes.add_shape(
        1, Inches(0), Inches(0), Inches(13.333), Inches(1.1))
    shape.fill.solid()
    shape.fill.fore_color.rgb = DARK_GREEN
    shape.line.fill.background()
    tf = shape.text_frame
    tf.paragraphs[0].text = title
    tf.paragraphs[0].font.size = Pt(28)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = WHITE
    tf.paragraphs[0].font.name = "Microsoft YaHei"
    tf.word_wrap = True

    # Body
    add_bullet_frame(slide, 1.0, 1.5, 11.3, 5.3, body_items, size=18, color=DARK, spacing=Pt(10))

    if note:
        add_text_box(slide, 1.0, 6.8, 11.3, 0.4, note, size=10, color=GRAY)

    add_footer(slide, "环保大道-金海路 干线协调控制优化设计")
    return slide


def table_slide(title, headers, rows, note=""):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide, WHITE)

    # Title bar
    shape = slide.shapes.add_shape(
        1, Inches(0), Inches(0), Inches(13.333), Inches(1.1))
    shape.fill.solid()
    shape.fill.fore_color.rgb = DARK_GREEN
    shape.line.fill.background()
    tf = shape.text_frame
    tf.paragraphs[0].text = title
    tf.paragraphs[0].font.size = Pt(28)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = WHITE
    tf.paragraphs[0].font.name = "Microsoft YaHei"

    n_rows = len(rows) + 1
    n_cols = len(headers)
    tbl = slide.shapes.add_table(n_rows, n_cols, Inches(1), Inches(1.5), Inches(11.3), Inches(0.4 * n_rows)).table

    for j, h in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.text = h
        for p in cell.text_frame.paragraphs:
            p.font.size = Pt(12)
            p.font.bold = True
            p.font.color.rgb = WHITE
            p.font.name = "Microsoft YaHei"
        cell.fill.solid()
        cell.fill.fore_color.rgb = DARK_GREEN

    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tbl.cell(i + 1, j)
            cell.text = str(val)
            for p in cell.text_frame.paragraphs:
                p.font.size = Pt(12)
                p.font.color.rgb = DARK
                p.font.name = "Microsoft YaHei"
            if i % 2 == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = LIGHT_GREEN

    if note:
        add_text_box(slide, 1.0, 6.8, 11.3, 0.4, note, size=10, color=GRAY)
    add_footer(slide, "环保大道-金海路 干线协调控制优化设计")
    return slide


def conclusion_slide():
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide, DARK_GREEN)
    add_text_box(slide, 1.5, 1.0, 10, 1, "结论", size=36, bold=True)

    conclusions = [
        "❶  现状带宽 0% → 五个路口从未被当作一条干线设计",
        "❷  等比缩放方案 → 上行带宽 26s (19.1%)，从无到有",
        "❸  双向绿波不可行 → MAXBAND 穷举 32 组合验证",
    ]
    add_bullet_frame(slide, 1.5, 2.5, 10, 3, conclusions, size=22, color=WHITE, spacing=Pt(20))

    add_text_box(slide, 1.5, 5.5, 10, 1.5,
                 "从现场数据出发 → 自主工具计算 → 经典算法校验 → 微观仿真演示\n"
                 "每一步的输出是下一步的输入，形成一个闭环",
                 size=14, color=LIGHT_GREEN)
    add_text_box(slide, 1.5, 6.5, 10, 0.5, "谢谢各位老师", size=28, bold=True)


# ============================================================
# SLIDE 1: Title
# ============================================================
title_slide()

# ============================================================
# SLIDE 2: 研究背景
# ============================================================
content_slide("研究背景与问题", [
    "▎ 核心追问：干线协调控制让主干道直行连续通行，结构性地牺牲支路接入便利性",
    "     → 我们设计的绿波，优化的是谁的延误？牺牲的又是谁的等待？",
    "",
    "▎ 研究对象：长沙市环保大道-金海路（环保西路—环保中路）",
    "     · 全长约 1.2 km，5 个信号控制交叉口",
    "     · 自西向东：汇金城 → 花仙 → 金海（核心） → 兴业 → 创合工业园",
    "     · 周边：金海中学、长郡雨花外国语学校、居民区、产业园区",
    "",
    "▎ 数据来源：2026-06-29 现场视频逐帧提取 + 百度地图测距",
])

# ============================================================
# SLIDE 3: 现状数据
# ============================================================
table_slide("现状信号配时数据",
    ["路口", "周期", "东西直行", "占比", "相位数", "南北结构"],
    [
        ["汇金城", "124s", "64s", "52%", "3", "合并放行"],
        ["花仙", "111s", "36s", "32%", "4", "独立相位"],
        ["金海 ★", "115s", "22s", "19%", "4", "独立相位"],
        ["兴业", "118s", "39.5s", "33%", "4", "独立相位"],
        ["创合工业园", "136s", "35s", "26%", "4", "四进口独立"],
    ],
    "公共周期 = max(124,111,115,118,136) = 136s  |  路段间距 301/285/343/268m  |  设计车速 40 km/h")

# ============================================================
# SLIDE 4: 现状诊断
# ============================================================
content_slide("现状诊断：带宽 0%", [
    "▎ 五个路口周期互质 (124/111/115/118/136s) — 从未被设计为协调系统",
    "",
    "▎ 东西直行绿灯占比悬殊：汇金城 52% → 金海仅 19%",
    "",
    "▎ 三个路口采用南北独立相位 — 安全优先的设计意图明确",
    "",
    "▎ CircleMind 计算结果：现状上行带宽 = 0.0%",
    "     → 不存在任何绿波带",
    "",
    "▎ 诊断结论：各路口是好的独立安全单元，但合在一起不是一条协调通道",
])

# ============================================================
# SLIDE 5: 工具
# ============================================================
content_slide("CircleMind 绿波协调计算软件", [
    "▎ 自主开发 · Python + PyQt5 + matplotlib → 独立 exe",
    "",
    "▎ 设计原则：客观计算器，不做优化",
    "     → 只告诉你现有配时能形成怎样的绿波，不替人做工程判断",
    "",
    "▎ 模块化架构",
    "     core/          数据模型 + IO",
    "     calculator/    绿波计算器 + 时距图",
    "     optimizer/     方案优化 (5 种算法可选)",
    "     perturbation/  扰动分析",
    "     safety/        安全冗余分析",
    "",
    "▎ 五个独立模块通过 JSON 文件交换数据",
])

# ============================================================
# SLIDE 6: 方案设计概览
# ============================================================
content_slide("方案设计：五种优化策略", [
    "▎ 公共周期 136s · 设计车速 40 km/h（现场限速折中）",
    "",
    "A. 仅相位差对齐  →  不改绿灯，只调时钟  →  上行 22s (16.2%)",
    "B. 等比缩放 ★    →  统一周期 + 按实测比例缩放 → 上行 26s (19.1%)  ← 推荐",
    "C. 经验配时      →  干线直行优先 + 最低绿灯 → 上行 35s (25.7%) 假设性较强",
    "D. MAXBAND       →  穷举 32 组合，最大化 min(上,下) → 双向不可行",
    "E. AM-BAND       →  非对称加权 α=0.7 偏上行 → 与 D 同解",
    "",
    "▎ 递进逻辑：无改动 → 保留比例 → 重分配 → 双向约束 → 非对称",
])

# ============================================================
# SLIDE 7: 方案B详解
# ============================================================
table_slide("推荐方案 B：等比缩放 + 相位差对齐",
    ["路口", "原绿灯", "缩放比", "新绿灯", "变化"],
    [
        ["汇金城", "64s", "124→136 (×1.104)", "71s", "+7s"],
        ["花仙", "36s", "111→136 (×1.253)", "45s", "+9s"],
        ["金海 ★", "22s", "115→136 (×1.204)", "26s", "+4s ← 瓶颈抬高"],
        ["兴业", "39.5s", "118→136 (×1.170)", "46s", "+6.5s"],
        ["创合", "35s", "136→136 (×1.000)", "35s", "不变"],
    ],
    "缩放比 = (136 - n×3) / (C_orig - n×3)  |  相位差 = 行驶时间 = 间距 ÷ 40km/h  |  带宽 = min(71,45,26,46,35) = 26s")

# ============================================================
# SLIDE 8: 方案对比
# ============================================================
table_slide("五种方案带宽对比",
    ["方案", "策略", "上行带宽", "下行带宽", "依据强度", "备注"],
    [
        ["A. 仅偏移", "不改绿灯", "22s (16.2%)", "0", "★★★★", "改动最小"],
        ["B. 等比缩放 ★", "实测比例", "26s (19.1%)", "0", "★★★★", "推荐：可溯源"],
        ["C. 经验配时", "干线优先", "35s (25.7%)", "0", "★★", "假设性强"],
        ["D. MAXBAND", "穷举 2^5", "26s (19.1%)", "0", "★★★★★", "双向不可行 †"],
        ["E. AM-BAND", "α=0.7 加权", "26s (19.1%)", "0", "★★★★", "与 D 同解"],
    ],
    "† MAXBAND 穷举 32 组合：上/下行绿波互斥，现有几何条件无法实现双向绿波  |  推荐方案 B：每个数字可溯源至现场视频帧号")

# ============================================================
# SLIDE 9: 仿真
# ============================================================
content_slide("SUMO 微观仿真验证", [
    "▎ 路网：OpenStreetMap → 裁剪至环保大道轴线 → 3 个信号灯控制节点",
    "",
    "▎ TraCI 脚本：自动锁定一辆沿干线往返的金色轿车",
    "     → 镜头跟踪 + 50fps 平滑渲染 + 绿色背景",
    "     → 终端同步输出每路口信号灯状态",
    "",
    "▎ 对比演示",
    "     现状配时：车辆走走停停，每次到金海路口大概率撞红灯",
    "     优化配时 (方案B)：同一辆车一路绿灯通过全程",
    "",
    "▎ 配合 CircleMind 时距图：理论绿波带 vs 实际车辆轨迹",
])

# ============================================================
# SLIDE 10: 结论
# ============================================================
conclusion_slide()

# ============================================================
# SAVE
# ============================================================
prs.save(OUTPUT)
print(f"Saved: {OUTPUT}")
print(f"Slides: {len(prs.slides)}")
