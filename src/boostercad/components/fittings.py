"""ASME B16.9 butt-weld fittings and EN 1514-1 gaskets, built from the verified tables. Weld ends are plain (no bevel)."""
import cadquery as cq
from boostercad.geometry.cadutil import ring


def gasket(p):
    return [("Gasket", ring(p["d2"] / 2, p["d1"] / 2, p["t"], 0.0))]


def elbow(p):
    """Long-radius elbow: inlet at the origin flowing +Z, outlet at (R,0,R) flowing +X, R = centre-to-end A (90 deg) or the 45 deg turn."""
    ro, ri, R, ang = p["od"] / 2, p["od"] / 2 - p["wall"], p["R"], p["angle"]
    prof = cq.Workplane("XY").circle(ro).circle(ri)
    return [("Elbow", prof.revolve(ang, (R, 0, 0), (R, 1, 0)).val())]


def tee(p):
    """Equal tee: run along z from -C to +C, branch along +x from the axis to M."""
    C, M, ro, ri = p["C"], p["M"], p["od"] / 2, p["od"] / 2 - p["wall"]
    run = cq.Solid.makeCylinder(ro, 2 * C, cq.Vector(0, 0, -C), cq.Vector(0, 0, 1))
    br = cq.Solid.makeCylinder(ro, M, cq.Vector(0, 0, 0), cq.Vector(1, 0, 0))
    body = run.fuse(br)
    bore = cq.Solid.makeCylinder(ri, 2 * C + 2, cq.Vector(0, 0, -C - 1), cq.Vector(0, 0, 1)).fuse(
        cq.Solid.makeCylinder(ri, M + 1, cq.Vector(0, 0, 0), cq.Vector(1, 0, 0)))
    return [("Tee", body.cut(bore))]


def reducer(p):
    """Concentric (or eccentric, flat side on +x) reducer: large end at z=0, small end at z=H."""
    H, roL, riL, roS, riS = p["H"], p["od_l"] / 2, p["od_l"] / 2 - p["wall_l"], p["od_s"] / 2, p["od_s"] / 2 - p["wall_s"]
    sh = (roL - roS) if p.get("ecc") else 0.0
    outer = cq.Workplane("XY").circle(roL).workplane(offset=H).center(sh, 0).circle(roS).loft(combine=True).val()
    inner = cq.Workplane("XY").workplane(offset=-0.01).circle(riL).workplane(offset=H + 0.02).center(sh, 0).circle(riS).loft(combine=True).val()
    return [("Reducer", outer.cut(inner))]
