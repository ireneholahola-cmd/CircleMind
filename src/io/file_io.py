"""JSON 文件读写与 CSV 导出。"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from src.models.arterial import Arterial


def save_arterial(arterial: Arterial, filepath: str | Path) -> None:
    """保存干线数据到 JSON 文件。"""
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(arterial.to_dict(), f, ensure_ascii=False, indent=2)


def load_arterial(filepath: str | Path) -> Arterial:
    """从 JSON 文件加载干线数据。"""
    with open(filepath, "r", encoding="utf-8") as f:
        d = json.load(f)
    return Arterial.from_dict(d)


def export_offsets_csv(result_up: dict, result_down: dict, filepath: str | Path) -> None:
    """导出相位差详情为 CSV。"""
    with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["方向", "路口", "累计里程(m)", "路段间距(m)", "行程时间(s)", "有效偏移(s)"])
        for label, band in [("上行", result_up), ("下行", result_down)]:
            for off in band.get("offsets", []):
                w.writerow([
                    label, off["name"], f"{off['distance']:.0f}",
                    f"{off['segment_length']:.0f}", f"{off['travel_time_from_prev']:.1f}",
                    f"{off['effective_offset']:.1f}",
                ])


def export_timespace_csv(ts_data: dict, filepath: str | Path) -> None:
    """导出时距图数据为 CSV。"""
    with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["路口", "距离(m)", "周期序号", "绿灯开始(s)", "绿灯结束(s)"])
        for inter in ts_data.get("intersections", []):
            for k, (start, end) in enumerate(inter["green_windows"]):
                w.writerow([inter["name"], f"{inter['distance']:.0f}", k,
                            f"{start:.2f}", f"{end:.2f}"])
