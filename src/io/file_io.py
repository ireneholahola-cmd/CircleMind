"""JSON file I/O and CSV export."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from src.models.arterial import Arterial


def save_arterial(arterial: Arterial, filepath: str | Path) -> None:
    """Save arterial data to JSON file."""
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(arterial.to_dict(), f, ensure_ascii=False, indent=2)


def load_arterial(filepath: str | Path) -> Arterial:
    """Load arterial data from JSON file."""
    with open(filepath, "r", encoding="utf-8") as f:
        d = json.load(f)
    return Arterial.from_dict(d)


def export_offsets_csv(result_up: dict, result_down: dict, filepath: str | Path) -> None:
    """Export offset details as CSV."""
    with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Direction", "Intersection", "Distance (m)", "Segment (m)",
                     "Travel Time (s)", "Effective Offset (s)"])
        for label, band in [("Upstream", result_up), ("Downstream", result_down)]:
            for off in band.get("offsets", []):
                w.writerow([
                    label, off["name"], f"{off['distance']:.0f}",
                    f"{off['segment_length']:.0f}", f"{off['travel_time_from_prev']:.1f}",
                    f"{off['effective_offset']:.1f}",
                ])


def export_timespace_csv(ts_data: dict, filepath: str | Path) -> None:
    """Export time-space diagram data as CSV."""
    with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Intersection", "Distance (m)", "Cycle #",
                     "Green Start (s)", "Green End (s)"])
        for inter in ts_data.get("intersections", []):
            for k, (start, end) in enumerate(inter["green_windows"]):
                w.writerow([inter["name"], f"{inter['distance']:.0f}", k,
                            f"{start:.2f}", f"{end:.2f}"])
