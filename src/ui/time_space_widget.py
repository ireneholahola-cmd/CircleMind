"""Time-space diagram matplotlib widget."""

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


class TimeSpaceWidget(FigureCanvasQTAgg):
    """Time-space diagram embedded in PyQt."""

    def __init__(self, parent=None):
        self.fig = Figure(figsize=(8, 5), dpi=100)
        self.ax = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        self.fig.set_tight_layout(True)

    def save_figure(self, filepath: str) -> None:
        """Save the current time-space diagram to an image file (PNG recommended)."""
        self.fig.savefig(filepath, dpi=150, bbox_inches="tight")

    def plot(self, data: dict) -> None:
        """Plot time-space diagram from time_space_data() output."""
        self.ax.clear()

        intersections = data.get("intersections", [])
        trajectories = data.get("trajectories", [])
        total_length = data.get("total_length", 0)
        common_cycle = data.get("common_cycle", 0)

        if not intersections:
            self.draw()
            return

        bar_width = max(total_length * 0.018, 2.0)

        # Draw signal bars: red background, green overlay
        for inter in intersections:
            x = inter["distance"]
            windows = inter["green_windows"]
            if not windows:
                continue

            min_t = min(w[0] for w in windows)
            max_t = max(w[1] for w in windows)

            # Red background (full bar)
            self.ax.plot([x, x], [min_t, max_t], color="#EF5350",
                         linewidth=bar_width, solid_capstyle="butt")
            # Green segments on top
            for start, end in windows:
                self.ax.plot([x, x], [start, end], color="#66BB6A",
                             linewidth=bar_width, solid_capstyle="butt")

        # Vehicle trajectory lines (band edges)
        for traj in trajectories:
            self.ax.plot([0, total_length], [traj["t0"], traj["t_end"]],
                         color=traj.get("color", "blue"),
                         linestyle=traj.get("linestyle", "-"),
                         linewidth=1.8,
                         alpha=0.85)

        # Intersection name labels
        for inter in intersections:
            self.ax.annotate(
                inter["name"],
                xy=(inter["distance"], 0),
                xytext=(0, -22),
                textcoords="offset points",
                ha="center",
                fontsize=9,
                fontweight="bold",
            )

        self.ax.set_xlabel("距离 (m)")
        self.ax.set_ylabel("时间 (s)")
        self.ax.set_title("时距图")
        self.ax.set_xlim(-30, total_length + 30)
        self.ax.grid(True, alpha=0.25)

        # Y-axis range
        all_starts = [w[0] for inter in intersections for w in inter["green_windows"]]
        all_ends = [w[1] for inter in intersections for w in inter["green_windows"]]
        if all_starts:
            pad = common_cycle * 0.08
            self.ax.set_ylim(min(all_starts) - pad, max(all_ends) + pad)

        self.fig.tight_layout()
        self.draw()
