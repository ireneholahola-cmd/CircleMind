"""Safety redundancy visualization charts."""

from __future__ import annotations

import matplotlib
import matplotlib.font_manager as fm
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure

# CJK font setup
_cjk_fonts = [f.name for f in fm.fontManager.ttflist
              if any(k in f.name for k in ("Microsoft YaHei", "SimHei", "SimSun", "WenQuanYi"))]
if _cjk_fonts:
    matplotlib.rcParams["font.sans-serif"] = [_cjk_fonts[0]] + matplotlib.rcParams["font.sans-serif"]
    matplotlib.rcParams["axes.unicode_minus"] = False


class RedundancyChartWidget(FigureCanvasQTAgg):
    """Combined redundancy comparison chart (cycle + bandwidth)."""

    def __init__(self, parent=None):
        self.fig = Figure(figsize=(9, 8), dpi=100)
        self.ax1 = self.fig.add_subplot(211)  # cycle comparison
        self.ax2 = self.fig.add_subplot(212)  # bandwidth comparison
        super().__init__(self.fig)
        self.setParent(parent)
        self.fig.set_tight_layout(True)

    def save_figure(self, filepath: str) -> None:
        self.fig.savefig(filepath, dpi=150, bbox_inches="tight")

    def plot(self, full: dict, per: list) -> None:
        self.ax1.clear()
        self.ax2.clear()

        if not per:
            self.draw()
            return

        # --- Chart 1: Cycle time comparison ---
        names = [r["intersection_name"] for r in per]
        x = range(len(names))
        width = 0.35

        orig_c = [r["C_original"] for r in per]
        merged_c = [r["C_merged"] for r in per]

        bars1 = self.ax1.bar([i - width/2 for i in x], orig_c, width,
                             label="原始周期", color="#EF5350", alpha=0.85)
        bars2 = self.ax1.bar([i + width/2 for i in x], merged_c, width,
                             label="合并后周期", color="#66BB6A", alpha=0.85)

        # Annotate with values and percentage change
        for i in x:
            pct = (orig_c[i] - merged_c[i]) / merged_c[i] * 100
            self.ax1.annotate(
                f"-{pct:.1f}%",
                xy=(i, orig_c[i]),
                xytext=(0, 8), textcoords="offset points",
                ha="center", fontsize=9, fontweight="bold", color="#C62828",
            )

        self.ax1.set_xticks(x)
        self.ax1.set_xticklabels(names)
        self.ax1.set_ylabel("周期 (s)")
        self.ax1.set_title("周期对比：独立相位 vs 合并放行")
        self.ax1.legend(fontsize=8)
        self.ax1.grid(True, alpha=0.25, axis="y")

        # --- Chart 2: Bandwidth comparison ---
        orig_bw = [r["BW_original"] for r in per]
        merged_bw = [r["BW_merged"] for r in per]

        self.ax2.bar([i - width/2 for i in x], orig_bw, width,
                     label="原始带宽", color="#FF9800", alpha=0.85)
        self.ax2.bar([i + width/2 for i in x], merged_bw, width,
                     label="合并后带宽", color="#2196F3", alpha=0.85)

        for i in x:
            gain = (merged_bw[i] - orig_bw[i]) / orig_bw[i] * 100 if orig_bw[i] > 0 else 0
            self.ax2.annotate(
                f"+{gain:.1f}%",
                xy=(i, merged_bw[i]),
                xytext=(0, 8), textcoords="offset points",
                ha="center", fontsize=9, fontweight="bold", color="#1565C0",
            )

        self.ax2.set_xticks(x)
        self.ax2.set_xticklabels(names)
        self.ax2.set_ylabel("绿波带宽 (s)")
        self.ax2.set_title("带宽对比：独立相位 vs 合并放行")
        self.ax2.legend(fontsize=8)
        self.ax2.grid(True, alpha=0.25, axis="y")

        self.fig.tight_layout()
        self.draw()
