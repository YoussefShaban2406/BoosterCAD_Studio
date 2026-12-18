"""Bolt sets: ISO 4014/4017 hex bolt, ISO 4032 nut, ISO 7089 washers, with real ISO 68-1 threads.
Geometry lives in components/fasteners.py; dimensions in engineering_data/components.json table "bolts"."""
import math
from boostercad.components.fasteners import bolt_set   # noqa: F401  (re-exported for builder / folded chassis)


def bolt_positions(pcd, angles_deg):
    return [(pcd / 2 * math.cos(math.radians(a)), pcd / 2 * math.sin(math.radians(a))) for a in angles_deg]
