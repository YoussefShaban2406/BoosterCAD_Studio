"""Legacy threaded fitting functions deliberately blocked pending complete manufacturer geometry.

Do not replace these guards with hollow shells or generic envelopes. Use a specific
manufacturer item from components.catalog where its exact dimensions and interface
are published, and keep that item at its documented release status.
"""
from boostercad.core.models import EngineeringError


def hex_nipple(p):
    """Legacy hexnipple part kind -> ISO 49 N8 / EN 10242 malleable hexagon nipple (Livarna Titan ART.280)."""
    from boostercad.components.manufacturer_threaded import build_en10242_hex_nipple
    parts, _ = build_en10242_hex_nipple(int(p["dn"]))
    return list(parts.items())


def bsp_ball(p):
    from boostercad.components.ball_detail import build
    return build(p)


