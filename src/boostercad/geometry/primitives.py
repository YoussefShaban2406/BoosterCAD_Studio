"""Kernel-independent geometric descriptors. The CAD adapter produces these; the
detection logic consumes them. This keeps detection testable without OpenCascade."""
from __future__ import annotations
from dataclasses import dataclass

Vec = tuple[float, float, float]


@dataclass(frozen=True)
class CylFace:
    origin: Vec        # point ON the axis at the MIDDLE of the face's axial extent
    axis: Vec          # unit vector
    radius: float
    is_hole: bool      # True if the material is outside the cylinder (concave surface)
    length: float = 0.0  # axial extent of the face


@dataclass(frozen=True)
class OpeningProfile:
    """Measured non-circular (or unresolved) inner wire on a planar CAD face.

    This is topology evidence only. It is deliberately not a connection standard.
    """
    center: Vec
    span_a: float
    span_b: float
    area_mm2: float
    perimeter_mm: float
    shape: str
    edge_types: tuple[str, ...] = ()


@dataclass(frozen=True)
class PlaneFace:
    center: Vec        # face centre of area
    normal: Vec        # unit, pointing OUT of the solid
    area: float
    span_a: float      # in-plane extent along a plane-perpendicular basis vector
    span_b: float      # in-plane extent along the other
    outer_r: float | None = None   # radius of the outer boundary if it is a circle
    inner_r: float | None = None   # smallest circular inner boundary radius (bore), if any
    openings: tuple = ()           # circular inner boundaries: (cx, cy, cz, radius)
    profiles: tuple[OpeningProfile, ...] = ()  # measured non-circular inner boundaries; geometry candidates only
