"""Calculation engine unit tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.core.models import Arterial, Intersection, Phase
from src.modules.calculator.engine import (
    cycle_length,
    coordination_phase_start,
    coordination_phase,
    travel_time,
    effective_offset,
    through_band,
    time_space_data,
)


# ---- Helpers ----

def _load_fixture(name: str) -> Arterial:
    path = Path(__file__).parent / "fixtures" / name
    with open(path, "r", encoding="utf-8") as f:
        d = json.load(f)
    return Arterial.from_dict(d)


# ---- Data model ----

def test_phase_total_time():
    p = Phase(name="test", green_time=30, yellow_time=3, all_red_time=2)
    assert p.total_time == 35


def test_intersection_cycle_length():
    inter = Intersection(name="X", phases=[
        Phase(name="p1", green_time=44, yellow_time=3, all_red_time=2),
        Phase(name="p2", green_time=26, yellow_time=3, all_red_time=2),
    ])
    assert inter.cycle_length == 80


def test_arterial_common_cycle():
    arterial = _load_fixture("test_case_6.json")
    assert arterial.common_cycle == 80.0


# ---- Engine basics ----

def test_cycle_length():
    inter = Intersection(name="X", phases=[
        Phase(name="p1", green_time=30, yellow_time=3, all_red_time=2),
        Phase(name="p2", green_time=20, yellow_time=3, all_red_time=2),
    ])
    assert cycle_length(inter) == 60


def test_coordination_phase_start():
    inter = Intersection(
        name="X",
        coordination_phase_index=0,
        phases=[
            Phase(name="p1", green_time=40, yellow_time=3, all_red_time=2),
            Phase(name="p2", green_time=30, yellow_time=3, all_red_time=2),
        ],
    )
    assert coordination_phase_start(inter) == 0.0


def test_coordination_phase_start_nonzero():
    inter = Intersection(
        name="X",
        coordination_phase_index=1,
        phases=[
            Phase(name="p1", green_time=40, yellow_time=3, all_red_time=2),
            Phase(name="p2", green_time=30, yellow_time=3, all_red_time=2),
        ],
    )
    assert coordination_phase_start(inter) == 45.0


def test_travel_time():
    assert travel_time(360, 36.0) == pytest.approx(36.0)
    assert travel_time(0, 100) == 0.0
    assert travel_time(100, 0) == float("inf")


def test_effective_offset():
    inter = Intersection(
        name="X",
        absolute_zero=28.8,
        coordination_phase_index=0,
        phases=[
            Phase(name="p1", green_time=48, yellow_time=3, all_red_time=2),
            Phase(name="p2", green_time=22, yellow_time=3, all_red_time=2),
        ],
    )
    assert effective_offset(inter, 80.0) == pytest.approx(28.8)


# ---- Green wave band (upstream) ----

def test_through_band_up():
    arterial = _load_fixture("test_case_6.json")
    result = through_band(arterial, direction="up")

    assert result["common_cycle"] == 80.0
    assert result["bandwidth_seconds"] == pytest.approx(32.0, abs=0.5)
    assert result["bandwidth_percent"] == pytest.approx(40.0, abs=1.0)
    assert result["direction"] == "up"


def test_through_band_down():
    arterial = _load_fixture("test_case_6.json")
    result = through_band(arterial, direction="down")

    assert result["common_cycle"] == 80.0
    assert result["direction"] == "down"


def test_through_band_offsets():
    arterial = _load_fixture("test_case_6.json")
    result = through_band(arterial, direction="up")

    offsets = result["offsets"]
    assert len(offsets) == 6

    # A -> B: 360m / 12.5 m/s = 28.8s
    assert offsets[1]["travel_time_from_prev"] == pytest.approx(28.8, abs=0.1)
    assert offsets[0]["travel_time_from_prev"] == 0.0


def test_feasible_departure_nonempty():
    arterial = _load_fixture("test_case_6.json")
    result = through_band(arterial, direction="up")
    assert len(result["feasible_departures"]) > 0


# ---- Time-space data ----

def test_time_space_data():
    arterial = _load_fixture("test_case_6.json")
    ts = time_space_data(arterial, num_cycles=3)

    assert ts["common_cycle"] == 80.0
    assert ts["total_length"] == 2110.0
    assert len(ts["intersections"]) == 6

    for inter_data in ts["intersections"]:
        assert len(inter_data["green_windows"]) == 3


def test_time_space_data_empty():
    arterial = Arterial(name="empty")
    ts = time_space_data(arterial)
    assert ts["common_cycle"] == 0
    assert ts["total_length"] == 0
    assert len(ts["intersections"]) == 0


# ---- Serialization ----

def test_roundtrip():
    original = _load_fixture("test_case_6.json")
    d = original.to_dict()
    restored = Arterial.from_dict(d)

    assert restored.name == original.name
    assert restored.design_speed == original.design_speed
    assert len(restored.intersections) == len(original.intersections)
    assert restored.common_cycle == original.common_cycle
