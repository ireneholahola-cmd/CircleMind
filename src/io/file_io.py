"""JSON 文件读写。"""

from __future__ import annotations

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
