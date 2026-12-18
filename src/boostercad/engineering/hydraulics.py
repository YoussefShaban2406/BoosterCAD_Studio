"""Standalone hydraulic engine: velocity-limited header sizing from actual pipe ID."""
from __future__ import annotations
import math
from boostercad.core import config
from boostercad.core.models import EngineeringError, PipeSelection, Side
from boostercad.engineering.pipe_catalogue import PipeCatalogue


def min_bore_mm(flow_m3h: float, velocity_mps: float) -> float:
    if flow_m3h <= 0 or velocity_mps <= 0:
        raise EngineeringError("Flow and velocity must be positive.")
    return math.sqrt(4.0 * flow_m3h / (3600.0 * math.pi * velocity_mps)) * 1000.0


def pipe_capacity_m3h(id_mm: float, velocity_mps: float) -> float:
    return (math.pi / 4.0) * (id_mm / 1000.0) ** 2 * velocity_mps * 3600.0


def flow_velocity_mps(flow_m3h: float, id_mm: float) -> float:
    return flow_m3h / 3600.0 / ((math.pi / 4.0) * (id_mm / 1000.0) ** 2)


def max_velocity(side: Side) -> float:
    return (config.MAX_VELOCITY_SUCTION_MPS if side is Side.SUCTION
            else config.MAX_VELOCITY_DELIVERY_MPS)


def select_header(catalogue: PipeCatalogue, flow_m3h: float, side: Side) -> PipeSelection:
    """Smallest manufactured pipe whose real ID capacity >= flow. Never undersized,
    never defaults to the largest; fails loudly if the catalogue is exhausted."""
    v = max_velocity(side)
    d_min = min_bore_mm(flow_m3h, v)
    for pipe in catalogue.pipes:  # ascending by ID
        cap = pipe_capacity_m3h(pipe.id_mm, v)
        if cap >= flow_m3h:
            return PipeSelection(side, flow_m3h, v, d_min, pipe, cap,
                                 flow_velocity_mps(flow_m3h, pipe.id_mm))
    raise EngineeringError(
        f"{side.value}: {flow_m3h} m3/h needs ID >= {d_min:.1f} mm; largest pipe in "
        f"'{catalogue.standard}' is DN{catalogue.pipes[-1].dn}. Add a larger verified "
        f"standard (e.g. ASME B36.10 / EN 10220) to engineering_data.")


def size_booster(catalogue: PipeCatalogue, total_flow_m3h: float):
    return (select_header(catalogue, total_flow_m3h, Side.SUCTION),
            select_header(catalogue, total_flow_m3h, Side.DELIVERY))
