import math
import cadquery as cq
from boostercad.geometry.cadutil import ring


def pipe(od, wall, length):
    return ring(od / 2, od / 2 - wall, length)


def flange(p):
    """EN 1092-1 type 01 style flange. Sealing face (top of the raised face) at z=0.
    Raised face (dia rf_d, height rf_f) z in [-f,0]; plate (dia od, thickness thick=b) z in [-(f+b), -f]. bore=0 -> blind."""
    b = p["thick"]; f = float(p.get("rf_f") or 0.0); rfd = p.get("rf_d")
    wp = cq.Workplane("XY").workplane(offset=-(f + b)).circle(p["od"] / 2)
    if p["bore"] > 0: wp = wp.circle(p["bore"] / 2)
    body = wp.extrude(b)
    if f > 0 and rfd:
        ring_ = cq.Workplane("XY").workplane(offset=-f).circle(rfd / 2)
        if p["bore"] > 0: ring_ = ring_.circle(p["bore"] / 2)
        body = body.union(ring_.extrude(f))
    pts = [(p["pcd"] / 2 * math.cos(math.radians(a)), p["pcd"] / 2 * math.sin(math.radians(a))) for a in p["angles"]]
    holes = cq.Workplane("XY").workplane(offset=-(f + b) - 1).pushPoints(pts).circle(p["hole_dia"] / 2).extrude(f + b + 2)
    return body.cut(holes).val()


def flexible_joint(p):
    """TVN V651 flexible rubber joint (datasheet dimensions)."""
    from boostercad.components.tvn_v651 import build
    return build(p)


def rhs(length, v, h, t):
    """Rectangular hollow section; local x = vertical dimension v, y = h; z along length."""
    return cq.Workplane("XY").rect(v, h).rect(v - 2 * t, h - 2 * t).extrude(length).val()


def flanged_valve(p):
    """Flanged valve/strainer ENVELOPE: two EN 1092-1 flanges at the datasheet face-to-face length L and a body ring (diameter =
    the smaller of the raised-face diameter and the stud-washer clearance). Strainers add the screen cap (diameter = screen, height H).
    Only L (and H / screen for strainers) are datasheet values; ball/stem/handle are not modelled."""
    if p.get('role') == 'strainer':
        from boostercad.components.zetkama_strainer import build
        return build(p)
    if p.get('role') == 'socla':
        from boostercad.components.socla_check import build
        return build(p)
    if p.get('role') == 'swing':
        from boostercad.core.models import EngineeringError
        raise EngineeringError("Swing check valve envelope generation is blocked: no controlled sectional geometry or manufacturer STEP is available.")
    if p.get('role') == 'ball':
        from boostercad.components.flanged_ball import build
        return build(p)
    L, b, f = p["length"], p["thick"], float(p.get("rf_f") or 0.0)
    tf = b + f
    fa = flange(dict(p, angles=[-a for a in p["angles"]])).rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180)
    fb = flange(p).translate(cq.Vector(0, 0, L))
    cands = [x for x in (p.get("rf_d"), p.get("clear_od")) if x]
    od = min(cands) if cands else p["bore"] + 2 * b
    parts = [("Flange_A", fa), ("Body_Envelope", ring(od / 2, p["bore"] / 2, max(L - 2 * tf, 1.0), tf)), ("Flange_B", fb)]
    return parts
