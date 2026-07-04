"""Generate presentation script DOCX for 环保大道-金海路 course design."""

from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
import os

OUTPUT = os.path.join(os.path.dirname(__file__), "..", "docs", "汇报讲稿.docx")

doc = Document()

# -- Page setup --
for section in doc.sections:
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

style = doc.styles["Normal"]
style.font.name = "微软雅黑"
style.font.size = Pt(11)
style.paragraph_format.line_spacing = 1.5
style.paragraph_format.space_after = Pt(4)
style.element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

# -- Helper functions --
def add_title(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(48)
    p.paragraph_format.space_after = Pt(12)
    run = p.add_run(text)
    run.font.size = Pt(20)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0x1B, 0x5E, 0x20)
    run.font.name = "微软雅黑"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

def add_subtitle(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(text)
    run.font.size = Pt(13)
    run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    run.font.name = "微软雅黑"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

def add_heading(text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.name = "微软雅黑"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    return h

def add_body(text):
    p = doc.add_paragraph(text)
    p.paragraph_format.first_line_indent = Cm(0.7)
    for run in p.runs:
        run.font.name = "微软雅黑"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    return p

def add_bullet(text):
    p = doc.add_paragraph(text, style="List Bullet")
    for run in p.runs:
        run.font.name = "微软雅黑"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    return p

def add_time_hint(text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.size = Pt(9)
    run.font.italic = True
    run.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
    run.font.name = "微软雅黑"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    return p

# ============================================================
# TITLE PAGE
# ============================================================
add_title("环保大道-金海路")
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("干线协调控制优化设计")
run.font.size = Pt(18)
run.font.bold = True
run.font.name = "微软雅黑"
run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")

doc.add_paragraph()
add_subtitle("课程设计答辩汇报讲稿")
add_subtitle("2023 级交通工程专业")
add_subtitle("2026 年 7 月")

doc.add_page_break()

# ============================================================
# SECTION 1
# ============================================================
add_time_hint("【约 1 分钟】")
add_heading("一、研究背景与问题提出")

add_body(
    "各位老师好。我这次课程设计的题目是长沙市环保大道-金海路干线协调控制优化设计。"
    "在开始之前，我想先说明一下这个选题背后的思考——它不是一个随机选定的路口，"
    "而是从我三年本科学习中的一个困惑出发的。"
)

add_body(
    "三年里我们反复使用'交通系统'这个词，但我始终有一个疑问："
    "当我们在说'系统'的时候，它真的是一个客观存在的、独立于我们描述方式的实体吗？"
    "还是说——'系统'这个名字本身，就是我们为了方便控制和管理而强加在杂乱车流之上的一种打包？"
    "这个问题不是哲学课上用来消磨时间的话题——它在工程上有一个非常具体的版本："
    "干线协调控制的目标是让主干道直行车流一路绿灯。这天然地意味着支路接入的车辆要多等。"
    "那么，我们设计的绿波，优化的是谁的延误？牺牲的又是谁的等待时间？"
    "这个追问贯穿了我整个课程设计。"
)

add_body(
    "研究范围选定了环保大道-金海路轴线，环保西路至环保中路，全长约 1.2 公里，"
    "包含五个信号控制交叉口，自西向东依次为：汇金城路口、花仙路口、金海路口、兴业路口、"
    "创合工业园路口。其中金海路口邻近金海中学和长郡雨花外国语学校，是整条干线的核心节点。"
)

# ============================================================
# SECTION 2
# ============================================================
add_time_hint("【约 1.5 分钟】")
add_heading("二、现场数据采集与现状诊断")

add_body(
    "6 月 29 日进行实地踏勘。数据采集以视频录制为主——这样做的好处是可以逐帧回放核实，"
    "比当场手写记录更不容易漏记错记。从视频中提取了五个路口每个相位的绿灯和黄灯时长，"
    "统一确认黄灯为 3 秒、全红时间为 0。路口间距使用百度地图测距工具逐段量取。"
)

add_body(
    "数据拿回来之后的第一件事，不是直接做优化——而是先诊断现状。这是我认为整个设计中最关键的一步。"
    "我把五个路口的配时输入自主开发的绿波计算软件 CircleMind，出来的结果是——"
)

add_bullet("五个路口周期互质：124s、111s、115s、118s、136s——从未被设计为一个协调系统")
add_bullet("东西直行绿灯占比从汇金城的 52% 骤降到金海路口的仅 19%")
add_bullet("花仙、金海、兴业三个路口采用南北独立相位——南进口放行时北进口红灯，安全优先的设计意图非常明确")
add_bullet("CircleMind 计算结果：现状上行带宽 0.0%——不存在任何绿波")

add_body(
    "0% 这个数字本身就是一个诊断结论：这五个路口在信号时序层面从来没有被当作一条干线来对待。"
    "它们各自是很好的独立安全单元，但合在一起不是一条协调的通道。"
    "这个发现为后续的方案设计提供了明确的基线：我们要从 0 往上建。"
)

# ============================================================
# SECTION 3
# ============================================================
add_time_hint("【约 1 分钟】")
add_heading("三、工具开发：CircleMind 绿波协调计算软件")

add_body(
    "为了支撑方案设计阶段的计算，我自主开发了一款桌面端绿波协调计算软件，命名为 CircleMind。"
    "技术栈是 Python 加 PyQt5 加 matplotlib，打包为独立的 exe 可执行文件。"
)

add_body(
    "这个软件有一个明确的设计原则：客观计算器，不做优化。"
    "它不告诉你'应该设什么配时'——它只告诉你，你现在的配时能形成怎样的绿波。"
    "诊断先于处方，描述先于改进——这个立场和我一开始对'量化是否必然是权力工具'的追问是同一种自觉的第二次落地。"
)

add_body(
    "软件采用模块化架构：core 层存放共享的数据模型和文件 IO，"
    "modules 层下挂载计算器、方案优化、扰动分析和安全冗余分析四个独立模块，"
    "通过 JSON 文件交换数据。方案优化模块集成了五种可选的优化算法，"
    "从简单的相位差对齐到经典的 MAXBAND 数值解法。"
)

# ============================================================
# SECTION 4
# ============================================================
add_time_hint("【约 2 分钟】")
add_heading("四、方案设计：五种优化策略")

add_body(
    "优化方案的公共周期取五个路口的最大值 136 秒。设计车速取 40 公里每小时——"
    "这是现场限速牌的综合折中：汇金城路口附近 40、金海路口附近 30。"
    "方案 A 到 E 形成了一条从保守到激进、从简单到学术的递进线。"
)

add_heading("方案 A：仅相位差对齐", level=2)
add_body(
    "最简单的做法：绿灯一个不动，只把五个路口的时钟按行驶时间对齐。"
    "汇金城为基准零点，花仙滞后 27.1 秒，金海滞后 52.8 秒，依次类推。"
    "上行带宽 22 秒，占 16.2%。瓶颈在金海路口——东西直行只有 22 秒。"
    "好处是改动最小，现场实施只调控制器时钟参数。"
)

add_heading("方案 B：等比缩放（推荐方案）", level=2)
add_body(
    "方案 A 的问题是周期不统一。方案 B 先把周期统一拉到 136 秒，"
    "再按各路口现状绿灯的比例缩放。以金海路口为例：原周期 115 秒，东西直行占 19.1%。"
    "统一到 136 秒后，东西直行按比例拉到 26 秒——比现状多了 4 秒。"
    "所有路口缩放完成后，再按方案 A 的方式排好相位差。"
    "上行带宽 26 秒，占比 19.1%。"
)

add_body(
    "选择方案 B 作为推荐方案的理由不是它带宽最高——方案 C 更高——"
    "而是它的依据链条最完整。从现场视频的逐帧提取，到百度地图的间距测距，"
    "到等比缩放公式的每一步取整，每一个数字都能在答辩时被追问下溯源回去。"
)

add_heading("方案 C：经验配时", level=2)
add_body(
    "如果不受现状比例的约束会怎样？方案 C 做了这个探索。"
    "干线直行绿灯不低于'行驶时间加 5 秒安全冗余'，左转不低于 15 秒，"
    "支路按原权重分配剩余时间。金海路口东西直行直接从 22 秒跳到 36 秒——增加了 64%。"
    "上行带宽冲到了 35 秒，占 25.7%。但 36 秒这个数字没有流量数据支撑——"
    "这是方案 C 和方案 B 的本质区别。"
)

add_heading("方案 D 和 E：MAXBAND 和 AM-BAND", level=2)
add_body(
    "前三个方案都在优化上行方向。方案 D 用了 Little 在 1966 年提出的 MAXBAND 算法——"
    "每个路口可以选择'照顾上行'或'照顾下行'两种时钟偏移模式，总共 32 种组合全部穷举。"
    "结果发现：在现有几何和绿信比条件下，没有任何组合能同时让两个方向产生绿波。"
    "上行和下行是一组互斥约束。方案 E 的 AM-BAND 改用非对称加权评分——"
    "明确说了'如果双向不可兼得，我选上行优先'——结果与 MAXBAND 一致。"
)

add_body(
    "这个'0%'不是一个失败——它是一个经过穷举验证的工程结论："
    "这条干线在当前条件下只能实现单方向绿波。"
)

# ============================================================
# SECTION 5
# ============================================================
add_time_hint("【约 0.5 分钟】")
add_heading("五、SUMO 微观仿真验证")

add_body(
    "为了直观展示优化效果，使用 SUMO 搭建了研究区域的微观仿真模型。"
    "路网数据来自 OpenStreetMap，裁剪到环保大道轴线范围，"
    "配置了三个主要路口的信号灯控制。开发了车辆追踪可视化脚本——"
    "镜头自动锁定一辆沿干线往返的金色轿车，50 帧每秒平滑渲染，"
    "绿色背景配合真实车形。终端同步输出经过每个路口时的信号灯状态。"
    "配合 CircleMind 计算出的时距图，可以直观对比现状的'走走停停'和优化方案的'一路绿灯'。"
)

# ============================================================
# SECTION 6
# ============================================================
add_time_hint("【约 0.5 分钟】")
add_heading("六、结论与展望")

add_body(
    "总结三点核心结论——"
)

add_body(
    "第一，环保大道-金海路干线现状不存在绿波，带宽为零。"
    "五个路口的信号配时从未以干线协调为目标进行设计——周期互质、相位结构不统一、"
    "东西直行占比悬殊。这不是算法算不出绿波，而是物理上就没有为绿波预留条件。"
)

add_body(
    "第二，通过统一周期并等比缩放绿灯，上行带宽从零提升至 26 秒，占 19.1%。"
    "推荐方案 B 的依据链条完整——从视频帧号到缩放公式的每一步都可以溯源。"
    "金海路口东西直行 26 秒是整条干线的结构性瓶颈——它只有五个路口中最窄的绿窗。"
)

add_body(
    "第三，在当前几何和绿信比条件下，双向绿波不可行。"
    "这不是我们算法的局限——是用 MAXBAND 穷举了全部 32 种可能组合后得到的客观结论。"
    "上行和下行在这条干线上是一组互斥的约束，优化一个必然牺牲另一个。"
)

add_body(
    "回看整个课程设计，我觉得比最终那组数字更重要的，是一套工作方法的确立："
    "从现场数据出发，用自主开发的工具做计算，用文献中的经典算法做校验，"
    "用微观仿真做演示——每一步的输出都是下一步的输入，形成一个闭环。"
    "CircleMind 作为'客观计算器'的设计立场——不做优化，只做计算——"
    "是我在这三年所学到的'量化工具不必然走向权力'这个抽象判断的、具体得可以运行的工程兑现。"
)

add_body("谢谢各位老师。")

# ============================================================
# SAVE
# ============================================================
doc.save(OUTPUT)
print(f"Saved: {OUTPUT}")
