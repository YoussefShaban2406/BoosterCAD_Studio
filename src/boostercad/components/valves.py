"""Generic parametric wafer valves. Local frame: flow axis +z (0..T), stem axis +x, centre on origin.
NOT manufacturer-exact: dimensions are standard envelopes (EN 558) + generic internals."""
import cadquery as cq
from boostercad.core.models import EngineeringError
from boostercad.geometry.cadutil import cylinder, ring


def _xcyl(r, x0, x1, y=0.0, z=0.0):
    """cylinder along +x from x0 to x1."""
    return cq.Solid.makeCylinder(r, x1 - x0, cq.Vector(x0, y, z), cq.Vector(1, 0, 0))


def _xring(ro, ri, x0, x1, z=0.0):
    outer = _xcyl(ro, x0, x1, 0, z); inner = _xcyl(ri, x0 - 1, x1 + 1, 0, z)
    return outer.cut(inner)


def rotate_about_x_at(shape, zc, deg):
    return shape.rotate(cq.Vector(0, 0, zc), cq.Vector(1, 0, zc), deg)


def butterfly_from_record(p):
    """Built ONLY from numbers typed from a manufacturer drawing (valve_records). Simple solids, no invented detail."""
    r, cfg, ang, bore = p["record"], p["config"], p["angle"], p["bore"]
    T, od = r["face_to_face_mm"], r["body_od_mm"]; zc = T / 2.0
    sd, nd, top = r["stem_dia_mm"], r["neck_dia_mm"], r["stem_axis_to_top_of_neck_mm"]
    body = ring(od / 2, bore / 2, T, 0.0).fuse(_xring(nd / 2, 0.01, od / 2 - 2.0, top, zc)).cut(cylinder(bore / 2 - 0.01, T + 2, -1.0))
    disc = cylinder(r["disc_dia_mm"] / 2, r["disc_thickness_mm"], zc - r["disc_thickness_mm"] / 2)
    disc = rotate_about_x_at(disc, zc, ang)
    top_stem = top if cfg == "disc" else top + r["stem_protrusion_mm"]
    parts = [("Body", body), ("Disc", disc), ("Stem", _xcyl(sd / 2, -od / 2, top_stem, 0, zc))]
    if cfg == "lever":
        xl = r["stem_axis_to_top_of_lever_mm"] - r["lever_thickness_mm"]
        bar = cq.Solid.makeBox(r["lever_length_mm"], r["lever_width_mm"], r["lever_thickness_mm"], cq.Vector(0, -r["lever_width_mm"] / 2, 0))
        bar = bar.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), -90)                     # bar along +z, thickness along x
        bar = bar.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), ang - 90).translate(cq.Vector(xl, 0, zc))
        parts.append(("Lever", bar))
    return parts


