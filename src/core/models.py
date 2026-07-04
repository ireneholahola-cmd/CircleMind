from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class Phase:
    name: str
    flows: List[str] = field(default_factory=list)
    green_time: float = 0.0
    yellow_time: float = 0.0
    all_red_time: float = 0.0

    @property
    def total_time(self) -> float:
        return self.green_time + self.yellow_time + self.all_red_time

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "flows": self.flows,
            "green_time": self.green_time,
            "yellow_time": self.yellow_time,
            "all_red_time": self.all_red_time,
        }

    @staticmethod
    def from_dict(d: dict) -> Phase:
        return Phase(
            name=d["name"],
            flows=d.get("flows", []),
            green_time=d["green_time"],
            yellow_time=d["yellow_time"],
            all_red_time=d["all_red_time"],
        )


@dataclass
class Intersection:
    name: str
    distance: float = 0.0
    absolute_zero: float = 0.0
    coordination_phase_index: int = 0
    phases: List[Phase] = field(default_factory=list)

    @property
    def cycle_length(self) -> float:
        return sum(p.total_time for p in self.phases)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "distance": self.distance,
            "absolute_zero": self.absolute_zero,
            "coordination_phase_index": int(self.coordination_phase_index),
            "phases": [p.to_dict() for p in self.phases],
        }

    @staticmethod
    def from_dict(d: dict) -> Intersection:
        return Intersection(
            name=d["name"],
            distance=d["distance"],
            absolute_zero=d["absolute_zero"],
            coordination_phase_index=int(d.get("coordination_phase_index", 0)),
            phases=[Phase.from_dict(p) for p in d.get("phases", [])],
        )


@dataclass
class Arterial:
    name: str
    direction_desc: str = ""
    design_speed: float = 45.0
    intersections: List[Intersection] = field(default_factory=list)

    @property
    def common_cycle(self) -> float:
        if not self.intersections:
            return 0.0
        return max(i.cycle_length for i in self.intersections)

    @property
    def total_length(self) -> float:
        if not self.intersections:
            return 0.0
        return self.intersections[-1].distance

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "direction_desc": self.direction_desc,
            "design_speed": self.design_speed,
            "intersections": [i.to_dict() for i in self.intersections],
        }

    @staticmethod
    def from_dict(d: dict) -> Arterial:
        return Arterial(
            name=d["name"],
            direction_desc=d.get("direction_desc", ""),
            design_speed=d.get("design_speed", 45.0),
            intersections=[Intersection.from_dict(i) for i in d.get("intersections", [])],
        )
