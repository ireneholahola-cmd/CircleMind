"""Green wave coordination calculation engine.

All calculations are based on primary data (cycle/phase/absolute time/spacing)
from the Arterial data model. No traffic volume or optimization algorithms.
"""

from __future__ import annotations

from typing import List, Tuple

from src.models.arterial import Arterial, Intersection


def cycle_length(intersection: Intersection) -> float:
    """Cycle length of a single intersection (seconds)."""
    return sum(p.total_time for p in intersection.phases)


def coordination_phase(intersection: Intersection):
    """Return the coordination phase object."""
    return intersection.phases[intersection.coordination_phase_index]


def coordination_phase_start(intersection: Intersection) -> float:
    """Start offset of the coordination phase within the cycle (seconds)."""
    offset = 0.0
    for i, p in enumerate(intersection.phases):
        if i == intersection.coordination_phase_index:
            break
        offset += p.total_time
    return offset


def travel_time(distance: float, speed_kmh: float) -> float:
    """Travel time (seconds)."""
    if speed_kmh <= 0:
        return float("inf")
    return distance / (speed_kmh / 3.6)


def effective_offset(intersection: Intersection, common_cycle: float) -> float:
    """Position of the coordination phase green start within the common cycle.

    delta = (absolute_zero + phase_start_offset) % common_cycle
    """
    o = coordination_phase_start(intersection)
    return (intersection.absolute_zero + o) % common_cycle


def _feasible_departure_segments(
    intersection: Intersection,
    cumulative_distance: float,
    speed_ms: float,
    common_cycle: float,
) -> List[Tuple[float, float]]:
    """For a vehicle departing from the origin and traveling cumulative_distance
    to reach this intersection, compute the departure time intervals (mod common_cycle)
    that allow arrival during the coordination phase green.

    Returns a list of non-wrapping intervals.
    """
    o_i = coordination_phase_start(intersection)
    g_i = coordination_phase(intersection).green_time
    t_i = intersection.absolute_zero

    delta = (t_i + o_i - cumulative_distance / speed_ms) % common_cycle
    right = delta + g_i

    if right <= common_cycle:
        return [(delta, right)]
    else:
        return [(delta, common_cycle), (0.0, right - common_cycle)]


def _intersect_segments(
    a: List[Tuple[float, float]],
    b: List[Tuple[float, float]],
) -> List[Tuple[float, float]]:
    """Intersect two lists of non-wrapping intervals."""
    result = []
    for l1, r1 in a:
        for l2, r2 in b:
            left = max(l1, l2)
            right = min(r1, r2)
            if left < right - 1e-9:
                result.append((left, right))
    return result


def through_band(arterial: Arterial, direction: str = "up") -> dict:
    """Calculate green wave bandwidth and phase offsets.

    direction: "up" (from first intersection) or "down" (from last intersection).
    """
    C = arterial.common_cycle
    if C == 0 or not arterial.intersections:
        return {
            "bandwidth_seconds": 0.0,
            "bandwidth_percent": 0.0,
            "feasible_departures": [],
            "offsets": [],
            "common_cycle": C,
        }

    v_ms = arterial.design_speed / 3.6

    if direction == "down":
        total_d = arterial.total_length
        intersections = list(reversed(arterial.intersections))
        cumulative_distances = [total_d - inter.distance for inter in intersections]
    else:
        intersections = arterial.intersections
        cumulative_distances = [inter.distance for inter in intersections]

    feasible = None
    for inter, d in zip(intersections, cumulative_distances):
        segs = _feasible_departure_segments(inter, d, v_ms, C)
        if feasible is None:
            feasible = segs
        else:
            feasible = _intersect_segments(feasible, segs)
        if not feasible:
            break

    if feasible is None:
        feasible = []

    bandwidth = sum(r - l for l, r in feasible)

    offsets = []
    for i, inter in enumerate(intersections):
        if direction == "up":
            actual_distance = inter.distance
            prev_d = 0.0 if i == 0 else intersections[i - 1].distance
        else:
            total_d = arterial.total_length
            actual_distance = total_d - inter.distance
            prev_d = 0.0 if i == 0 else total_d - intersections[i - 1].distance

        segment_length = actual_distance - prev_d
        travel_t = travel_time(segment_length, arterial.design_speed)
        effective_off = effective_offset(inter, C)
        offsets.append({
            "name": inter.name,
            "distance": actual_distance,
            "segment_length": segment_length if i > 0 else 0.0,
            "travel_time_from_prev": travel_t if i > 0 else 0.0,
            "effective_offset": effective_off,
            "offset_from_first": (inter.absolute_zero - intersections[0].absolute_zero) % C,
        })

    return {
        "direction": direction,
        "common_cycle": C,
        "design_speed": arterial.design_speed,
        "bandwidth_seconds": bandwidth,
        "bandwidth_percent": (bandwidth / C * 100.0) if C > 0 else 0.0,
        "feasible_departures": feasible,
        "offsets": offsets,
    }


def time_space_data(arterial: Arterial, num_cycles: int = 3) -> dict:
    """Generate data for time-space diagram plotting.

    Returns a dict with intersection green windows, band-edge trajectories, and metadata.
    """
    C = arterial.common_cycle
    if C == 0 or not arterial.intersections:
        return {"intersections": [], "trajectories": [], "common_cycle": 0, "total_length": 0}

    v_ms = arterial.design_speed / 3.6
    ref_time = arterial.intersections[0].absolute_zero

    data = {
        "intersections": [],
        "trajectories": [],
        "common_cycle": C,
        "total_length": arterial.total_length,
        "ref_time": ref_time,
    }

    for inter in arterial.intersections:
        o_i = coordination_phase_start(inter)
        g_i = coordination_phase(inter).green_time
        t_i = inter.absolute_zero

        windows = []
        for k in range(num_cycles):
            start = t_i + k * C + o_i - ref_time
            end = start + g_i
            windows.append((start, end))

        data["intersections"].append({
            "name": inter.name,
            "distance": inter.distance,
            "green_windows": windows,
        })

    for direction, color, ls in [("up", "#2196F3", "-"), ("down", "#FF5722", "--")]:
        band = through_band(arterial, direction)
        for left, right in band["feasible_departures"]:
            t0_left = left - ref_time
            t0_right = right - ref_time

            for t0 in [t0_left, t0_right]:
                data["trajectories"].append({
                    "t0": t0,
                    "t_end": t0 + arterial.total_length / v_ms,
                    "color": color,
                    "linestyle": ls,
                    "label": f"{direction} band edge",
                })

    return data
