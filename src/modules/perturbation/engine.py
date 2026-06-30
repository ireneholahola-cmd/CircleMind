"""Perturbation analysis engine.

Runs green wave bandwidth calculation repeatedly under varying assumptions
(speed reduction, flow increase) to measure how bandwidth degrades.
"""

from __future__ import annotations

from typing import List, Tuple

from src.core.models import Arterial
from src.modules.calculator.engine import through_band


# ---- Speed-flow models ----

def simplified_linear_speed(
    base_speed: float,
    flow_multiplier: float,
    decay_coeff: float = 0.3,
) -> float:
    """Linear decay: v = v_base * (1 - k * (m - 1))."""
    v = base_speed * (1.0 - decay_coeff * (flow_multiplier - 1.0))
    return max(v, 1.0)


def greenshields_speed(
    base_speed: float,
    flow_multiplier: float,
    vf: float,
    q_max: float,
) -> float | None:
    """Greenshields speed-flow model.

    v = vf/2 * (1 + sqrt(1 - q/q_max))
    Returns None if flow exceeds capacity.
    """
    # Compute base flow from base speed
    ratio = 2.0 * base_speed / vf - 1.0
    if abs(ratio) > 1.0:
        return base_speed  # base speed inconsistent with vf, fallback
    q_base = q_max * (1.0 - ratio ** 2)

    q = flow_multiplier * q_base
    if q >= q_max:
        return None  # oversaturated

    v = (vf / 2.0) * (1.0 + (1.0 - q / q_max) ** 0.5)
    return max(v, 1.0)


# ---- Perturbation scenario generation ----

def generate_speed_scenarios(
    start: float,
    end: float,
    step: float,
    manual_speeds: List[float] | None = None,
) -> List[float]:
    """Generate a sorted list of speed values (km/h) for perturbation analysis."""
    speeds = set()
    if step > 0:
        n = max(int(abs(end - start) / step), 1)
        for i in range(n + 1):
            speeds.add(start + i * (end - start) / n)
    if manual_speeds:
        speeds.update(manual_speeds)
    return sorted(speeds, reverse=True)  # high to low


def generate_flow_scenarios(
    start_mult: float,
    end_mult: float,
    step: float,
    base_speed: float,
    model: str,
    model_params: dict,
    manual_mults: List[float] | None = None,
) -> List[Tuple[float, float]]:
    """Generate (flow_multiplier, speed_kmh) pairs for flow perturbation."""
    mults = set()
    if step > 0:
        n = max(int(abs(end_mult - start_mult) / step), 1)
        for i in range(n + 1):
            mults.add(start_mult + i * (end_mult - start_mult) / n)
    if manual_mults:
        mults.update(manual_mults)

    pairs = []
    for m in sorted(mults):
        if model == "greenshields":
            v = greenshields_speed(
                base_speed, m,
                model_params.get("vf", 60.0),
                model_params.get("q_max", 1800.0),
            )
        else:
            v = simplified_linear_speed(
                base_speed, m,
                model_params.get("decay_coeff", 0.3),
            )
        if v is not None:
            pairs.append((m, v))
    return pairs


# ---- Perturbation calculation ----

def _modified_arterial(arterial: Arterial, speed: float) -> Arterial:
    """Return an Arterial copy with a modified design_speed."""
    return Arterial(
        name=arterial.name,
        direction_desc=arterial.direction_desc,
        design_speed=speed,
        intersections=arterial.intersections,
    )


def run_speed_perturbation(
    arterial: Arterial,
    speeds: List[float],
) -> List[dict]:
    """Run through_band for each speed, return bandwidth results."""
    results = []
    for v in speeds:
        ma = _modified_arterial(arterial, v)
        up = through_band(ma, "up")
        down = through_band(ma, "down")
        results.append({
            "perturbation_value": v,
            "perturbation_label": f"{v:.1f} km/h",
            "up_bandwidth_s": up["bandwidth_seconds"],
            "up_bandwidth_pct": up["bandwidth_percent"],
            "down_bandwidth_s": down["bandwidth_seconds"],
            "down_bandwidth_pct": down["bandwidth_percent"],
        })
    return results


def run_flow_perturbation(
    arterial: Arterial,
    flow_pairs: List[Tuple[float, float]],
) -> List[dict]:
    """Run through_band for each flow scenario, return bandwidth results."""
    results = []
    for mult, speed in flow_pairs:
        ma = _modified_arterial(arterial, speed)
        up = through_band(ma, "up")
        down = through_band(ma, "down")
        results.append({
            "perturbation_value": mult,
            "perturbation_label": f"{mult:.2f}x ({speed:.1f} km/h)",
            "flow_multiplier": mult,
            "speed": speed,
            "up_bandwidth_s": up["bandwidth_seconds"],
            "up_bandwidth_pct": up["bandwidth_percent"],
            "down_bandwidth_s": down["bandwidth_seconds"],
            "down_bandwidth_pct": down["bandwidth_percent"],
        })
    return results


# ---- Resilience metrics ----

def resilience_metrics(results: List[dict]) -> dict:
    """Compute half-life threshold and decay area.

    Half-life: perturbation value at which bandwidth first drops below 50% of baseline.
    Decay area: area under bandwidth curve / (baseline * range), normalized to [0,1].
    """
    if not results:
        return {"half_life_up": None, "half_life_down": None,
                "decay_area_up": None, "decay_area_down": None}

    baseline_up = results[0]["up_bandwidth_s"]
    baseline_down = results[0]["down_bandwidth_s"]

    p_values = [r["perturbation_value"] for r in results]
    p_range = abs(p_values[-1] - p_values[0]) if len(p_values) > 1 else 1.0

    # Half-life: first point where bandwidth < 50% of baseline
    half_life_up = None
    half_life_down = None
    for r in results:
        if half_life_up is None and baseline_up > 0 and r["up_bandwidth_s"] < baseline_up * 0.5:
            half_life_up = r["perturbation_value"]
        if half_life_down is None and baseline_down > 0 and r["down_bandwidth_s"] < baseline_down * 0.5:
            half_life_down = r["perturbation_value"]

    # Decay area: trapezoidal integration
    area_up = 0.0
    area_down = 0.0
    for i in range(len(results) - 1):
        dp = abs(results[i + 1]["perturbation_value"] - results[i]["perturbation_value"])
        area_up += (results[i]["up_bandwidth_s"] + results[i + 1]["up_bandwidth_s"]) / 2.0 * dp
        area_down += (results[i]["down_bandwidth_s"] + results[i + 1]["down_bandwidth_s"]) / 2.0 * dp

    norm_area_up = area_up / (baseline_up * p_range) if baseline_up > 0 else 0.0
    norm_area_down = area_down / (baseline_down * p_range) if baseline_down > 0 else 0.0

    return {
        "half_life_up": half_life_up,
        "half_life_down": half_life_down,
        "decay_area_up": norm_area_up,
        "decay_area_down": norm_area_down,
        "baseline_up": baseline_up,
        "baseline_down": baseline_down,
    }
