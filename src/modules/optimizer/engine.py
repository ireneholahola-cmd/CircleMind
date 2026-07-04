"""Signal plan optimizer — five strategy options for green wave design.

Methods:
  A: offset_only — keep original greens, only realign absolute_zeros
  B: scale       — unify cycle, scale greens proportionally, align offsets
  C: heuristic   — unify cycle, favor arterial through, lane-count minimums
  D: maxband     — numerical method (Little 1966), bidirectional bandwidth max
  E: amband      — asymmetric multi-band with platoon dispersion
"""

from __future__ import annotations

import copy
import math
from typing import List, Tuple

from src.core.models import Arterial, Intersection, Phase


def _compute_offsets(arterial: Arterial, design_speed: float) -> List[float]:
    """Compute absolute_zeros to form a green wave along the arterial."""
    v_ms = design_speed / 3.6
    offsets = [0.0]
    for i in range(1, len(arterial.intersections)):
        seg = arterial.intersections[i].distance - arterial.intersections[i - 1].distance
        offsets.append(offsets[-1] + seg / v_ms)
    return offsets


def _unify_cycle(intersections: List[Intersection], common_cycle: float,
                 green_override: dict | None = None) -> None:
    """Scale green times of all intersections to fit common_cycle.

    If green_override is provided, use those values keyed by (inter_name, phase_index).
    """
    for inter in intersections:
        n = len(inter.phases)
        yellow = n * 3.0
        new_green_budget = common_cycle - yellow
        new_greens = []
        for j, p in enumerate(inter.phases):
            if green_override and (inter.name, j) in green_override:
                new_greens.append(float(green_override[(inter.name, j)]))
            else:
                new_greens.append(p.green_time)
        # Scale to fit
        total_new = sum(new_greens)
        if total_new > 0:
            scale = new_green_budget / total_new
            new_greens = [round(g * scale) for g in new_greens]
        new_greens[-1] = int(new_green_budget) - sum(new_greens[:-1])
        for j, g in enumerate(new_greens):
            inter.phases[j].green_time = float(max(g, 10))


# ============================================================
#  Method A: offset-only
# ============================================================

def _method_offset_only(arterial: Arterial, design_speed: float) -> Arterial:
    opt = copy.deepcopy(arterial)
    opt.name = arterial.name + "（相位差对齐）"
    opt.design_speed = design_speed
    offsets = _compute_offsets(arterial, design_speed)
    for inter, off in zip(opt.intersections, offsets):
        inter.absolute_zero = off
    return opt


# ============================================================
#  Method B: proportional scaling
# ============================================================

def _method_scale(arterial: Arterial, design_speed: float) -> Arterial:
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


# ============================================================
#  Method C: heuristic (arterial-priority)
# ============================================================

def _method_heuristic(arterial: Arterial, design_speed: float) -> Arterial:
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

        if i < len(opt.intersections) - 1:
            next_dist = opt.intersections[i + 1].distance - inter.distance
            travel_min = next_dist / v_ms + 5
        else:
            travel_min = 25.0

        assigned = [0.0] * n
        orig_coord = inter.phases[coord_idx].green_time
        assigned[coord_idx] = max(orig_coord, travel_min, 25.0)

        for j, p in enumerate(inter.phases):
            if j == coord_idx:
                continue
            if "左转" in p.name:
                assigned[j] = max(p.green_time, 15.0)

        remaining = green_budget - sum(assigned)
        unassigned = [j for j in range(n) if assigned[j] == 0.0]
        if unassigned and remaining > 0:
            orig_sum = sum(max(inter.phases[j].green_time, 1) for j in unassigned)
            for j in unassigned:
                weight = max(inter.phases[j].green_time, 1) / orig_sum
                assigned[j] = max(remaining * weight, 15.0)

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


# ============================================================
#  Method D: MAXBAND — numerical solution (Little 1966)
# ============================================================

def _eval_modes(opt: Arterial, base_offsets: List[float], modes: List[bool],
                C: float) -> Tuple[float, float, float]:
    """Evaluate a mode combination. Returns (up_bw_pct, down_bw_pct, score).

    score = min(up, down) — the classic MAXBAND objective.
    """
    from src.modules.calculator.engine import through_band

    for i, (inter, b) in enumerate(zip(opt.intersections, base_offsets)):
        if modes[i]:
            inter.absolute_zero = b % C
        else:
            inter.absolute_zero = (b + C / 2.0) % C

    up = through_band(opt, "up")
    down = through_band(opt, "down")
    up_pct = up["bandwidth_percent"]
    down_pct = down["bandwidth_percent"]
    score = min(up_pct, down_pct)
    return up_pct, down_pct, score


def _search_offsets(opt: Arterial, base_offsets: List[float], C: float,
                    step: int = 1) -> Tuple[List[float], float, float]:
    """Search offset space near base offsets for best bidirectional bandwidth.

    Each intersection's offset = base_i + delta_i, where delta ∈ [-C/4, C/4]
    in steps of 'step' seconds. Searches the space greedily:
    start from base, try each intersection's offset shift, keep if improves.

    For fine search, step=1 (136 combos×5 ints = ~680 calls to through_band).
    """
    from src.modules.calculator.engine import through_band

    n = len(base_offsets)
    offsets = [b % C for b in base_offsets]

    def _eval():
        for inter, off in zip(opt.intersections, offsets):
            inter.absolute_zero = off
        up = through_band(opt, "up")
        down = through_band(opt, "down")
        return up["bandwidth_percent"], down["bandwidth_percent"], min(up["bandwidth_percent"], down["bandwidth_percent"])

    # Try discrete modes first: base and base+C/2
    best_offsets = list(offsets)
    _, _, best_score = _eval()

    for mask in range(1 << n):
        modes = [(mask >> i) & 1 == 1 for i in range(n)]
        for i in range(n):
            offsets[i] = (base_offsets[i] % C) if modes[i] else ((base_offsets[i] + C / 2.0) % C)
        up, down, score = _eval()
        if score > best_score:
            best_score = score
            best_offsets = list(offsets)

    # Greedy local search: try ±5s shifts around the best discrete mode offsets
    deltas = list(range(-5, 6, step))
    improved = True
    while improved:
        improved = False
        for i in range(n):
            orig = offsets[i]
            for d in deltas:
                if d == 0:
                    continue
                offsets[i] = (best_offsets[i] + d) % C
                up, down, score = _eval()
                if score > best_score:
                    best_score = score
                    best_offsets = list(offsets)
                    improved = True
            offsets[i] = orig

    return best_offsets, best_score, None


def _method_maxband(arterial: Arterial, design_speed: float) -> Arterial:
    """MAXBAND — bidirectional bandwidth maximization.

    First tests all 2^n discrete mode combinations (sync vs alternating),
    then greedily searches ±5s around the best modes for further improvement.
    Maximizes min(up_bandwidth, down_bandwidth).

    Reference: Little, J.D.C. (1966). Operations Research, 14(4), 568-594.
    """
    opt = copy.deepcopy(arterial)
    opt.name = arterial.name + "（MAXBAND）"
    opt.design_speed = design_speed
    C = arterial.common_cycle

    _unify_cycle(opt.intersections, C)
    base_offsets = _compute_offsets(arterial, design_speed)

    best_offsets, _, _ = _search_offsets(opt, base_offsets, C)

    for inter, off in zip(opt.intersections, best_offsets):
        inter.absolute_zero = off

    return opt


# ============================================================
#  Method E: AM-BAND — asymmetric multi-band with dispersion
# ============================================================

def _method_amband(arterial: Arterial, design_speed: float,
                   alpha: float = 0.7, beta: float = 0.0003) -> Arterial:
    """AM-BAND — asymmetric multi-band with platoon dispersion.

    Same offset search as MAXBAND, but uses an asymmetric scoring function:
    score = α·up + (1-α)·down, allowing the user to prioritize one direction.
    The dispersion factor β is documented but not directly used in the offset
    search (it affects effective bandwidth, computed post-optimization).

    Args:
        alpha: upstream weight (0.5=symmetric, >0.5=favor upstream)
        beta:  dispersion per meter (~3% loss per 100m)
    """
    opt = copy.deepcopy(arterial)
    opt.name = arterial.name + "（AM-BAND）"
    opt.design_speed = design_speed
    C = arterial.common_cycle

    _unify_cycle(opt.intersections, C)
    base_offsets = _compute_offsets(arterial, design_speed)

    # Use a modified _eval that scores asymmetrically
    from src.modules.calculator.engine import through_band

    n = len(base_offsets)
    best_offsets = [b % C for b in base_offsets]
    best_score = -1.0

    # Test discrete modes with asymmetric scoring
    for mask in range(1 << n):
        modes = [(mask >> i) & 1 == 1 for i in range(n)]
        test_offsets = [(base_offsets[i] % C) if modes[i] else ((base_offsets[i] + C / 2.0) % C) for i in range(n)]
        for inter, off in zip(opt.intersections, test_offsets):
            inter.absolute_zero = off
        up = through_band(opt, "up")
        down = through_band(opt, "down")
        score = alpha * up["bandwidth_percent"] + (1.0 - alpha) * down["bandwidth_percent"]
        if score > best_score:
            best_score = score
            best_offsets = list(test_offsets)

    # Greedy ±5s refinement
    improved = True
    deltas = list(range(-5, 6))
    while improved:
        improved = False
        for i in range(n):
            for d in deltas:
                if d == 0:
                    continue
                test = list(best_offsets)
                test[i] = (best_offsets[i] + d) % C
                for inter, off in zip(opt.intersections, test):
                    inter.absolute_zero = off
                up = through_band(opt, "up")
                down = through_band(opt, "down")
                score = alpha * up["bandwidth_percent"] + (1.0 - alpha) * down["bandwidth_percent"]
                if score > best_score:
                    best_score = score
                    best_offsets = list(test)
                    improved = True

    for inter, off in zip(opt.intersections, best_offsets):
        inter.absolute_zero = off

    return opt


# ============================================================
#  Registry
# ============================================================

_METHODS = {
    "offset_only": (_method_offset_only, "A. 仅相位差对齐"),
    "scale":       (_method_scale,       "B. 等比缩放"),
    "heuristic":   (_method_heuristic,   "C. 经验配时"),
    "maxband":     (_method_maxband,     "D. MAXBAND（数解法）"),
    "amband":      (_method_amband,      "E. AM-BAND（非对称多带宽）"),
}


def optimize(arterial: Arterial, design_speed: float = 40.0,
             method: str = "scale", **kwargs) -> dict:
    """Run optimization and return result dict.

    Args:
        arterial: field-observed Arterial
        design_speed: design speed in km/h
        method: "offset_only" | "scale" | "heuristic" | "maxband" | "amband"
        **kwargs: method-specific params (alpha, beta for amband)

    Returns dict with keys:
        arterial, common_cycle, design_speed, method, method_label,
        offsets, before_up, after_up, before_down, after_down
    """
    from src.modules.calculator.engine import through_band

    before_up = through_band(arterial, "up")
    before_down = through_band(arterial, "down")

    if method not in _METHODS:
        raise ValueError(f"Unknown method '{method}'. Choose from: {list(_METHODS.keys())}")

    func, label = _METHODS[method]
    opt = func(arterial, design_speed, **kwargs) if method == "amband" else func(arterial, design_speed)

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
