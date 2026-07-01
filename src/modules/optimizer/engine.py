"""Signal plan optimizer — three strategy options for green wave design.

Methods:
  A: offset_only — keep original greens, only realign absolute_zeros
  B: scale       — unify cycle, scale greens proportionally, align offsets
  C: heuristic   — unify cycle, favor arterial through, lane-count minimums
"""

from __future__ import annotations

import copy
from typing import List

from src.core.models import Arterial, Intersection, Phase


def _compute_offsets(arterial: Arterial, design_speed: float) -> List[float]:
    """Compute absolute_zeros to form a green wave along the arterial."""
    v_ms = design_speed / 3.6
    offsets = [0.0]
    for i in range(1, len(arterial.intersections)):
        seg = arterial.intersections[i].distance - arterial.intersections[i - 1].distance
        offsets.append(offsets[-1] + seg / v_ms)
    return offsets


def _method_offset_only(arterial: Arterial, design_speed: float) -> Arterial:
    """A: Keep all greens unchanged. Only realign absolute_zeros."""
    opt = copy.deepcopy(arterial)
    opt.name = arterial.name + "（相位差对齐）"
    opt.design_speed = design_speed
    offsets = _compute_offsets(arterial, design_speed)
    for inter, off in zip(opt.intersections, offsets):
        inter.absolute_zero = off
    return opt


def _method_scale(arterial: Arterial, design_speed: float) -> Arterial:
    """B: Unify cycle, scale greens proportionally, align offsets."""
    opt = copy.deepcopy(arterial)
    opt.name = arterial.name + "（等比缩放）"
    opt.design_speed = design_speed
    C = arterial.common_cycle

    for inter in opt.intersections:
        n = len(inter.phases)
        yellow = n * 3.0
        orig_green = inter.cycle_length - yellow
        new_green = C - yellow
        scale = new_green / max(orig_green, 1)
        new_greens = [round(p.green_time * scale) for p in inter.phases]
        new_greens[-1] = int(new_green) - sum(new_greens[:-1])
        for j, g in enumerate(new_greens):
            inter.phases[j].green_time = float(g)

    offsets = _compute_offsets(arterial, design_speed)
    for inter, off in zip(opt.intersections, offsets):
        inter.absolute_zero = off
    return opt


def _method_heuristic(arterial: Arterial, design_speed: float) -> Arterial:
    """C: Unify cycle, favor arterial through, protect minimums on side streets.

    Rules:
      - Coordination phase (EW through): max(original, travel_time_to_next + 5, 25s)
      - Left-turn phases: max(original scaled, 15s)
      - Side-street phases: remaining time, proportional to their original weights
    """
    opt = copy.deepcopy(arterial)
    opt.name = arterial.name + "（经验配时）"
    opt.design_speed = design_speed
    C = arterial.common_cycle
    v_ms = design_speed / 3.6

    for i, inter in enumerate(opt.intersections):
        n = len(inter.phases)
        yellow_budget = n * 3.0
        green_budget = C - yellow_budget

        coord_idx = inter.coordination_phase_index

        # Travel time to next intersection (for spacing-based minimum)
        if i < len(opt.intersections) - 1:
            next_dist = opt.intersections[i + 1].distance - inter.distance
            travel_min = next_dist / v_ms + 5  # clear segment + safety margin
        else:
            travel_min = 25.0

        # Assigned greens
        assigned = [0.0] * n

        # 1. Coordination phase: max(original, travel_min, 25)
        orig_coord = inter.phases[coord_idx].green_time
        assigned[coord_idx] = max(orig_coord, travel_min, 25.0)

        # 2. Left-turn phases (those with "左转" in name): max(original, 15)
        for j, p in enumerate(inter.phases):
            if j == coord_idx:
                continue
            if "左转" in p.name:
                assigned[j] = max(p.green_time, 15.0)

        # 3. Remaining budget for unassigned phases
        remaining = green_budget - sum(assigned)
        unassigned = [j for j in range(n) if assigned[j] == 0.0]

        if unassigned and remaining > 0:
            # Proportional to original green weights
            orig_sum = sum(max(inter.phases[j].green_time, 1) for j in unassigned)
            for j in unassigned:
                weight = max(inter.phases[j].green_time, 1) / orig_sum
                assigned[j] = max(remaining * weight, 15.0)

        # Normalize to fit green_budget (round and adjust)
        total = sum(assigned)
        if total > 0:
            scale = green_budget / total
            assigned = [round(g * scale) for g in assigned]
            assigned[-1] = int(green_budget) - sum(assigned[:-1])

        for j, g in enumerate(assigned):
            inter.phases[j].green_time = float(max(g, 10))

    offsets = _compute_offsets(arterial, design_speed)
    for inter, off in zip(opt.intersections, offsets):
        inter.absolute_zero = off
    return opt


_METHODS = {
    "offset_only": (_method_offset_only, "相位差对齐"),
    "scale": (_method_scale, "等比缩放"),
    "heuristic": (_method_heuristic, "经验配时"),
}


def optimize(arterial: Arterial, design_speed: float = 40.0,
             method: str = "scale") -> dict:
    """Run optimization and return result dict.

    Args:
        arterial: field-observed Arterial
        design_speed: design speed in km/h
        method: "offset_only" | "scale" | "heuristic"

    Returns dict with keys:
        arterial, common_cycle, design_speed, method, offsets,
        before_up, after_up, before_down, after_down
    """
    from src.modules.calculator.engine import through_band

    before_up = through_band(arterial, "up")
    before_down = through_band(arterial, "down")

    if method not in _METHODS:
        raise ValueError(f"Unknown method '{method}'. Choose from: {list(_METHODS.keys())}")

    func, label = _METHODS[method]
    opt = func(arterial, design_speed)

    after_up = through_band(opt, "up")
    after_down = through_band(opt, "down")
    offsets = [inter.absolute_zero for inter in opt.intersections]

    return {
        "arterial": opt,
        "common_cycle": opt.common_cycle,
        "design_speed": design_speed,
        "method": method,
        "method_label": label,
        "offsets": offsets,
        "before_up": before_up,
        "after_up": after_up,
        "before_down": before_down,
        "after_down": after_down,
    }


def method_options() -> List[tuple]:
    """Return list of (key, label) for UI dropdown."""
    return [(k, v[1]) for k, v in _METHODS.items()]
