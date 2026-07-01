"""Signal plan optimizer — common cycle + proportional scaling + phase offset alignment.

Input: an Arterial with field-observed signal timings.
Output: an optimized Arterial with unified cycle, scaled greens, and aligned absolute zeros.
"""

from __future__ import annotations

import copy
from typing import List

from src.core.models import Arterial, Intersection, Phase


def _scale_greens(intersection: Intersection, common_cycle: float) -> List[float]:
    """Scale green times proportionally to fit common_cycle, keeping yellows unchanged."""
    n = len(intersection.phases)
    yellow_budget = n * 3.0
    orig_green = intersection.cycle_length - yellow_budget
    new_green_budget = common_cycle - yellow_budget

    if orig_green <= 0:
        return [new_green_budget / n] * n

    scale = new_green_budget / orig_green
    new_greens = [round(p.green_time * scale) for p in intersection.phases]
    # Adjust last phase to hit exact total
    new_greens[-1] = int(new_green_budget) - sum(new_greens[:-1])
    return [float(g) for g in new_greens]


def _compute_offsets(arterial: Arterial, design_speed: float) -> List[float]:
    """Compute absolute_zero for each intersection to form a green wave.

    Vehicle departs intersection[0] at its green start, travels at design_speed,
    and should arrive at each subsequent intersection at its green start.
    """
    v_ms = design_speed / 3.6
    offsets = [0.0]
    for i in range(1, len(arterial.intersections)):
        seg = arterial.intersections[i].distance - arterial.intersections[i - 1].distance
        offsets.append(offsets[-1] + seg / v_ms)
    return offsets


def optimize(arterial: Arterial, design_speed: float = 40.0) -> dict:
    """Run optimization and return result dict.

    Returns:
        {
            "arterial": Arterial,        # optimized data model
            "common_cycle": float,
            "design_speed": float,
            "green_scales": [...],       # per-intersection scale factor
            "offsets": [...],            # per-intersection absolute_zero
            "before_up": dict,           # original upstream band
            "after_up": dict,            # optimized upstream band
        }
    """
    from src.modules.calculator.engine import through_band

    # Original bandwidth
    before_up = through_band(arterial, "up")
    before_down = through_band(arterial, "down")

    # Deep copy and modify
    opt = copy.deepcopy(arterial)
    opt.name = arterial.name + "（优化方案）"
    opt.design_speed = design_speed
    common_cycle = arterial.common_cycle

    # Scale green times
    green_scales = []
    for inter in opt.intersections:
        new_greens = _scale_greens(inter, common_cycle)
        scale = (common_cycle - len(inter.phases) * 3) / max(inter.cycle_length - len(inter.phases) * 3, 1)
        green_scales.append(scale)
        for j, g in enumerate(new_greens):
            inter.phases[j].green_time = g

    # Align offsets
    offsets = _compute_offsets(arterial, design_speed)
    for inter, off in zip(opt.intersections, offsets):
        inter.absolute_zero = off

    # Optimized bandwidth
    after_up = through_band(opt, "up")
    after_down = through_band(opt, "down")

    return {
        "arterial": opt,
        "common_cycle": common_cycle,
        "design_speed": design_speed,
        "green_scales": green_scales,
        "offsets": offsets,
        "before_up": before_up,
        "after_up": after_up,
        "before_down": before_down,
        "after_down": after_down,
    }
