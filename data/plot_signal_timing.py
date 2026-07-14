"""环保大道金海路 - 信号配时可视化（各路口独立周期）"""

import json
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

with open("data/环保大道金海路_现状配时.json", encoding="utf-8") as f:
    data = json.load(f)

intersections = data["intersections"]
n = len(intersections)

# 各路口独立周期
cycle_lengths = []
for ix in intersections:
    total = sum(p["green_time"] + p["yellow_time"] + p["all_red_time"] for p in ix["phases"])
    cycle_lengths.append(total)
max_cycle = max(cycle_lengths)

PHASE_COLORS = {
    "东西直行": "#2ecc71",
    "东西左转": "#3498db",
    "南北通行": "#e67e22",
    "南进口": "#e67e22",
    "北进口": "#f39c12",
    "东进口": "#e74c3c",
    "西进口": "#9b59b6",
}
YELLOW_C = "#ffe066"
RED_C = "#e74c3c"

CYCLES = 4
FIG_W = 20
FIG_H = 10
DPI = 150

fig, ax = plt.subplots(figsize=(FIG_W, FIG_H))
fig.patch.set_facecolor("white")
ax.set_facecolor("#fdfdfd")

bar_h = 1.2
row_spacing = 2.0
total_x = max_cycle * CYCLES

for i, ix in enumerate(intersections):
    y = (n - 1 - i) * row_spacing
    offset = ix["absolute_zero"]
    phases = ix["phases"]
    cyc = cycle_lengths[i]  # 该路口自己的周期

    # 灰底背景（自己周期长度）
    for c in range(CYCLES):
        ax.barh(y, cyc, left=c * cyc, height=bar_h, color="#f0f0f0",
                edgecolor="#cccccc", linewidth=0.5, zorder=1)
        ax.axvline(x=c * cyc + offset, color="#e74c3c", linestyle="--",
                   linewidth=0.8, alpha=0.4, zorder=5)

    # 绘制相位
    for cyc_start in np.arange(0, total_x, cyc):
        if cyc_start + cyc > total_x:
            break
        t = cyc_start + offset
        for j, p in enumerate(phases):
            dur = p["green_time"] + p["yellow_time"] + p["all_red_time"]
            g, yt, ar = p["green_time"], p["yellow_time"], p["all_red_time"]
            name = p["name"]
            color = PHASE_COLORS.get(name, "#95a5a6")

            ax.barh(y, g, left=t, height=bar_h, color=color, edgecolor="white", linewidth=0.5, zorder=3, alpha=0.92)
            if yt > 0:
                ax.barh(y, yt, left=t + g, height=bar_h, color=YELLOW_C, edgecolor="white", linewidth=0.5, zorder=3, alpha=0.85)
            if ar > 0:
                ax.barh(y, ar, left=t + g + yt, height=bar_h, color=RED_C, edgecolor="white", linewidth=0.5, zorder=3, alpha=0.4)

            if cyc_start == 0:
                fs = 8.5 if dur > 8 else 7
                ax.text(t + dur / 2, y, name, ha="center", va="center", fontsize=fs, fontweight="bold",
                        color="white", fontfamily="Microsoft YaHei", zorder=6)
                ax.text(t + g / 2, y - bar_h * 0.52, f"{g:.0f}s", ha="center", va="top",
                        fontsize=6.5, color="#444444", fontfamily="Microsoft YaHei", zorder=6)
            t += dur

    # 路口名 + 周期标注
    ax.text(-2.5, y, ix["name"], ha="right", va="center", fontsize=11,
            fontweight="bold", color="#2c3e50", fontfamily="Microsoft YaHei")
    ax.text(-2.5, y + bar_h * 0.52, f"{ix['distance']:.0f}m  周期{cyc}s", ha="right", va="center",
            fontsize=7, color="#95a5a6", fontfamily="Microsoft YaHei")
    ax.text(offset + 0.5, y + bar_h * 0.52, f"偏距{offset}s", ha="left", va="center",
            fontsize=7.5, color="#e74c3c", fontweight="bold", fontfamily="Microsoft YaHei")

ax.set_xlim(-17, total_x + 2)
ax.set_ylim(-0.8, (n - 1) * row_spacing + 1.2)
ax.set_yticks([])
ax.set_xlabel("时间 (s)", fontsize=11, fontfamily="Microsoft YaHei", labelpad=8)
ax.set_title(
    f"环保大道-金海路 干线信号配时图 ({CYCLES}周期)   上行(西→东)   设计车速={data['design_speed']}km/h",
    fontsize=15, fontweight="bold", fontfamily="Microsoft YaHei", pad=16)

ax.set_xticks(range(0, int(total_x) + 1, 20))
ax.set_xticklabels([str(x) for x in range(0, int(total_x) + 1, 20)], fontsize=7)
ax.xaxis.set_minor_locator(plt.MultipleLocator(10))
ax.grid(axis="x", which="major", alpha=0.3, linestyle="-", linewidth=0.5)
ax.grid(axis="x", which="minor", alpha=0.1, linestyle=":")

legend_items = [
    mpatches.Patch(color="#2ecc71", label="协调相位 (东西直行)"),
    mpatches.Patch(color="#3498db", label="东西左转"),
    mpatches.Patch(color="#e67e22", label="南北通行"),
    mpatches.Patch(color="#f39c12", label="单方向支路"),
    mpatches.Patch(color=YELLOW_C, label="黄灯 (3s)"),
    mpatches.Patch(color=RED_C, label="全红"),
]
ax.legend(handles=legend_items, loc="upper right", fontsize=8, framealpha=0.9,
          ncols=2, prop={"family": "Microsoft YaHei"})

plt.tight_layout(pad=1.0)
plt.savefig("data/信号配时图.png", dpi=DPI, bbox_inches="tight", facecolor="white")
plt.savefig("data/信号配时图.pdf", bbox_inches="tight", facecolor="white")
print("已保存: data/信号配时图.png 和 data/信号配时图.pdf")
