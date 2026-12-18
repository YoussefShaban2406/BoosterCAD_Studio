"""Shared immutable data contracts."""
from __future__ import annotations
from dataclasses import dataclass
from enum import Enum


class Side(str, Enum):
    SUCTION = "suction"
    DELIVERY = "delivery"


class Configuration(str, Enum):
    SMALL = "small"
    LARGE = "large"


@dataclass(frozen=True)
class Pipe:
    dn: int
    nps: str
    od_mm: float
    wall_mm: float
    standard: str

    @property
    def id_mm(self) -> float:
        return self.od_mm - 2.0 * self.wall_mm


@dataclass(frozen=True)
class PipeSelection:
    side: Side
    flow_m3h: float
    max_velocity_mps: float
    min_bore_mm: float
    pipe: Pipe
    capacity_m3h: float
    actual_velocity_mps: float


class EngineeringError(Exception):
    """Raised when a design cannot be completed reliably. Never swallowed."""
