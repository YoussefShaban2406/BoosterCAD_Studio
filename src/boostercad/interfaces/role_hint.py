"""Hydraulic-role hints are intentionally disabled for geometry-only inference.

There is no universal geometric rule that classifies pump suction vs delivery.
End-suction, in-line, vertical multistage, submersible, vertical turbine,
self-priming, split-case and positive-displacement pumps use different port
arrangements; even one manufacturer's family can have multiple connection
variants. A role may be suggested only by an exact manufacturer model drawing
and measured port match, or it must be assigned by the engineer.
"""
from __future__ import annotations


def pump_axis(size):
    """Deprecated: bounding-box major axis is not a validated pump shaft axis."""
    raise RuntimeError("Pump shaft axis cannot be inferred from the longest bounding-box dimension.")


def classify(port, axis):
    """Deprecated: axial/radial classification needs a model-defined shaft axis."""
    raise RuntimeError("Axial/radial classification requires a manufacturer-defined pump axis.")


def role_hint(port, others, size=None):
    """Return no geometry-only suction/delivery hint; use exact datasheet evidence instead."""
    return None
