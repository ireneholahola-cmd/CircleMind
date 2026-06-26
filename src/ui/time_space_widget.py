"""时距图 matplotlib 组件。"""

from __future__ import annotations

import matplotlib
import matplotlib.font_manager as fm

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure

# 配置中文字体
_cjk_fonts = [f.name for f in fm.fontManager.ttflist
              if any(k in f.name for k in ("Microsoft YaHei", "SimHei", "SimSun", "WenQuanYi"))]
if _cjk_fonts:
    matplotlib.rcParams["font.sans-serif"] = [_cjk_fonts[0]] + matplotlib.rcParams["font.sans-serif"]
    matplotlib.rcParams["axes.unicode_minus"] = False


class TimeSpaceWidget(FigureCanvasQTAgg):
    """嵌入 PyQt 的时距图绘图组件。"""

    def __init__(self, parent=None):
        self.fig = Figure(figsize=(8, 5), dpi=100)
        self.ax = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        self.fig.set_tight_layout(True)

    def plot(self, data: dict) -> None:
        """根据 time_space_data() 返回的数据绘制时距图。"""
        self.ax.clear()

        intersections = data.get("intersections", [])
        trajectories = data.get("trajectories", [])
        total_length = data.get("total_length", 0)
        common_cycle = data.get("common_cycle", 0)

        if not intersections:
            self.draw()
            return

        # 绘制各路口绿灯/红灯带
        for inter in intersections:
            x = inter["distance"]
            windows = inter["green_windows"]

            all_starts = [w[0] for w in windows]
            all_ends = [w[1] for w in windows]
            if not all_starts:
                continue

            min_t = min(all_starts)
            max_t = max(all_ends)

            # 红灯背景（灰色细线）
            t = min_t
            while t < max_t:
                in_green = any(start <= t < end for start, end in windows)
                if not in_green:
                    next_event = max_t
                    for start, _ in windows:
                        if start > t:
                            next_event = min(next_event, start)
                    self.ax.plot([x, x], [t, next_event], color="#E0E0E0",
                                 linewidth=15, solid_capstyle="butt")
                    t = next_event
                else:
                    t += 0.01

            # 绿灯（绿色粗线）
            for start, end in windows:
                self.ax.plot([x, x], [start, end], color="#4CAF50",
                             linewidth=15, solid_capstyle="butt")

        # 车辆轨迹线
        for traj in trajectories:
            t0 = traj["t0"]
            t_end = traj["t_end"]
            self.ax.plot([0, total_length], [t0, t_end],
                         color=traj.get("color", "blue"),
                         linestyle=traj.get("linestyle", "-"),
                         linewidth=1.5,
                         alpha=0.8)

        # 标注路口名称
        for inter in intersections:
            self.ax.annotate(
                inter["name"],
                xy=(inter["distance"], 0),
                xytext=(0, -18),
                textcoords="offset points",
                ha="center",
                fontsize=9,
            )

        self.ax.set_xlabel("距离 (m)")
        self.ax.set_ylabel("时间 (s)")
        self.ax.set_title("时距图")
        self.ax.set_xlim(-20, total_length + 20)

        # 设置 y 轴范围
        if intersections:
            all_starts = [w[0] for inter in intersections for w in inter["green_windows"]]
            all_ends = [w[1] for inter in intersections for w in inter["green_windows"]]
            if all_starts:
                self.ax.set_ylim(min(all_starts) - common_cycle * 0.1,
                                 max(all_ends) + common_cycle * 0.1)

        self.ax.grid(True, alpha=0.3)
        self.fig.tight_layout()
        self.draw()
