"""Safety redundancy analysis engine.

Detects north-south independent phases, computes the "safety-for-efficiency"
tradeoff when merging them into simultaneous phases.
"""

from __future__ import annotations

from typing import List, Tuple

from src.core.models import Arterial, Intersection, Phase
from src.modules.calculator.engine import through_band


# ---- Phase detection ----

_SOUTH_KEYWORDS = ["南", "S", "South", "south"]
_NORTH_KEYWORDS = ["北", "N", "North", "north"]
_EXCLUDE_KEYWORDS = ["南北", "SN", "NS", "南+北"]


def _is_phase(name: str, flows: List[str], keywords: List[str]) -> bool:
    """Check if phase name or flows match any keyword."""
    text = name + " " + " ".join(flows)
    # exclude combined phases
    for ex in _EXCLUDE_KEYWORDS:
        if ex in text:
            return False
    for kw in keywords:
        if kw in text:
            return True
    return False


def detect_independent_phases(
    intersection: Intersection,
) -> List[Tuple[int, int]]:
    """Auto-detect N-S independent phase pairs in an intersection.

    Returns list of (south_index, north_index) tuples.
    """
    pairs = []
    south_indices = []
    north_indices = []

    for i, p in enumerate(intersection.phases):
        if _is_phase(p.name, p.flows, _SOUTH_KEYWORDS):
            south_indices.append(i)
        elif _is_phase(p.name, p.flows, _NORTH_KEYWORDS):
            north_indices.append(i)

    # Match nearest pairs (greedy: pair by index proximity)
    used_north = set()
    for si in south_indices:
        phase_s = intersection.phases[si]
        best_ni = None
        best_diff = float("inf")
        for ni in north_indices:
            if ni in used_north:
                continue
            phase_n = intersection.phases[ni]
            diff = abs(phase_s.green_time - phase_n.green_time)
            if diff < best_diff:
                best_diff = diff
                best_ni = ni
        if best_ni is not None:
            used_north.add(best_ni)
            pairs.append((si, best_ni))

    return pairs


# ---- Phase merging ----

def merge_phase_pair(
    intersection: Intersection,
    south_idx: int,
    north_idx: int,
    allocation: str = "coordination",
    custom_split: float | None = None,
) -> Intersection:
    """Create a new Intersection with the specified N-S pair merged.

    allocation: "coordination" (all saved time to coord phase),
                "proportional" (distribute proportionally),
                "custom" (user-specified split).
    """
    ps = intersection.phases[south_idx]
    pn = intersection.phases[north_idx]

    if south_idx > north_idx:
        south_idx, north_idx = north_idx, south_idx
        ps, pn = pn, ps

    merged_green = max(ps.green_time, pn.green_time)
    merged_yellow = max(ps.yellow_time, pn.yellow_time)
    merged_all_red = max(ps.all_red_time, pn.all_red_time)
    saved_time = (ps.total_time + pn.total_time) - (
        merged_green + merged_yellow + merged_all_red
    )

    merged_phase = Phase(
        name=f"{ps.name}+{pn.name}",
        flows=ps.flows + pn.flows,
        green_time=merged_green,
        yellow_time=merged_yellow,
        all_red_time=merged_all_red,
    )

    # Build new phase list (remove s and n, insert merged)
    new_phases = []
    for i, p in enumerate(intersection.phases):
        if i == south_idx:
            new_phases.append(merged_phase)
        elif i == north_idx:
            continue  # skip, already merged into south position
        else:
            new_phases.append(p)

    # Adjust coordination phase index
    coord_idx = intersection.coordination_phase_index
    if coord_idx == north_idx:
        coord_idx = south_idx
    elif coord_idx > north_idx:
        coord_idx -= 1

    # Distribute saved time
    if allocation == "coordination":
        new_phases[coord_idx].green_time += saved_time
    elif allocation == "proportional":
        total_green = sum(p.green_time for p in new_phases)
        for i, p in enumerate(new_phases):
            p.green_time += saved_time * (p.green_time / total_green) if total_green > 0 else 0
    elif allocation == "custom" and custom_split is not None:
        new_phases[coord_idx].green_time += custom_split

    return Intersection(
        name=intersection.name,
        distance=intersection.distance,
        absolute_zero=intersection.absolute_zero,
        coordination_phase_index=coord_idx,
        phases=new_phases,
    )


def create_merged_arterial(
    arterial: Arterial,
    merge_plan: dict,
    allocation: str = "coordination",
    custom_splits: dict | None = None,
) -> Arterial:
    """Create a new Arterial with specified merges applied.

    merge_plan: {intersection_index: (south_phase_idx, north_phase_idx), ...}
    """
    new_intersections = []
    for i, inter in enumerate(arterial.intersections):
        if i in merge_plan:
            s_idx, n_idx = merge_plan[i]
            custom = custom_splits.get(i) if custom_splits else None
            new_inter = merge_phase_pair(inter, s_idx, n_idx, allocation, custom)
            new_intersections.append(new_inter)
        else:
            new_intersections.append(inter)

    return Arterial(
        name=arterial.name,
        direction_desc=arterial.direction_desc,
        design_speed=arterial.design_speed,
        intersections=new_intersections,
    )


# ---- Redundancy metrics ----

def calculate_redundancy(
    original: Arterial,
    merged: Arterial,
) -> dict:
    """Compute safety redundancy metrics: cycle ratio and bandwidth ratio."""
    up_orig = through_band(original, "up")
    up_merged = through_band(merged, "up")

    C_orig = original.common_cycle
    C_merged = merged.common_cycle
    bw_orig = up_orig["bandwidth_seconds"]
    bw_merged = up_merged["bandwidth_seconds"]

    cycle_ratio = ((C_orig - C_merged) / C_merged * 100.0) if C_merged > 0 else 0.0
    bw_ratio = ((bw_merged - bw_orig) / bw_orig * 100.0) if bw_orig > 0 else 0.0

    return {
        "C_original": C_orig,
        "C_merged": C_merged,
        "cycle_redundancy_pct": cycle_ratio,
        "BW_original": bw_orig,
        "BW_merged": bw_merged,
        "BW_gain_pct": bw_ratio,
        "BW_original_pct": up_orig["bandwidth_percent"],
        "BW_merged_pct": up_merged["bandwidth_percent"],
    }


def per_intersection_analysis(
    arterial: Arterial,
    all_pairs: dict,
    allocation: str = "coordination",
) -> List[dict]:
    """Analyze each intersection with independent phases individually.

    all_pairs: {intersection_index: (s_idx, n_idx), ...}
    """
    results = []
    for idx, pair in all_pairs.items():
        merge_plan = {idx: pair}
        merged = create_merged_arterial(arterial, merge_plan, allocation)
        metrics = calculate_redundancy(arterial, merged)
        metrics["intersection_name"] = arterial.intersections[idx].name
        metrics["intersection_index"] = idx
        results.append(metrics)
    return results
