"""ISO metric fasteners: hex bolt (ISO 4014 / ISO 4017), hex nut (ISO 4032), plain washer (ISO 7089),
ISO 261 coarse pitch, ISO 68-1 basic thread profile.  One geometry source for every bolt/nut in the app.

Threads are real helical solids.  The nut's internal thread is cut with the same helix as the bolt
(phase-aligned) and a modelling clearance, so bolt and nut mesh without touching faces.
Dimension data: engineering_data/components.json table "bolts" (sources recorded there).
"""
from __future__ import annotations
import math
from functools import lru_cache

COS30 = math.cos(math.radians(30)); TAN30 = math.tan(math.radians(30))
PROTRUSION_PITCHES = 2      # threads projecting beyond the nut (bolt must extend completely through the nut, ASME B31.3 335.2.3)


def by_thread(thread):
    """ISO record (components.json "bolts") for a thread designation such as "M16"."""
    from boostercad.core.datastatus import load_components, bolt_by_thread
    return bolt_by_thread(load_components()["bolts"], thread)


def nearest_iso(d_nominal, at_most=None):
    """ISO record whose nominal diameter is closest to d_nominal (not above at_most when given)."""
    from boostercad.core.datastatus import load_components
    recs = [r for r in load_components()["bolts"].values() if at_most is None or r["d"] <= at_most]
    return min(recs, key=lambda r: abs(r["d"] - d_nominal))


def _key(b):
    return tuple(sorted((k, v) for k, v in b.items() if isinstance(v, (int, float, str))))


def clearance_hole(b):
    """ISO 273 medium clearance hole diameter for this record (the key of the components.json table)."""
    from boostercad.core.datastatus import load_components
    return next(float(k) for k, v in load_components()["bolts"].items() if v["thread"] == b["thread"])


def clearance(p):
    """Axial flank / radial crest modelling gap between bolt and nut threads (stands in for ISO 965 6g/6H allowances)."""
    return max(0.05, 0.04 * p)


def thread_length(b, L):
    """ISO 4014 reference thread length b (2d+6 / 2d+12 / 2d+25); fully threaded (ISO 4017) when L <= b + 2P."""
    d = b["d"]
    ref = 2 * d + 6 if L <= 125 else 2 * d + 12 if L <= 200 else 2 * d + 25
    return float(L) if L <= ref + 2 * b["pitch"] else float(ref)


def required_length(b, clamp):
    """Grip + two washers + nut + projection of PROTRUSION_PITCHES threads and the end chamfer."""
    return clamp + 2 * b["washer_t"] + b["nut_h"] + (PROTRUSION_PITCHES + 1) * b["pitch"]


def designation(b, L, clamp=None):
    std = "ISO 4017" if thread_length(b, L) >= L else "ISO 4014"
    return f"{b['thread']}x{b['pitch']:g}x{L:g} {std}"


def _ridge(r_root, r_crest, half_root, half_crest, pitch, length, z0):
    """Helical trapezoid ridge built from ruled faces between four exact helices (root/crest, both flanks),
    closed by planar end caps.  Profile in the XZ plane at angle 0, helix start z0 (phase reference).
    Pipe sweeps were unreliable: long helices failed or silently lost ridge volume in the Boolean fuse."""
    import cadquery as cq
    from OCP.BRepFill import BRepFill
    spec = (("rl", r_root, -half_root), ("cl", r_crest, -half_crest), ("ch", r_crest, half_crest), ("rh", r_root, half_root))
    e = {k: cq.Wire.makeHelix(pitch, length, r, center=cq.Vector(0, 0, z0 + dz)).Edges()[0] for k, r, dz in spec}
    ruled = lambda a, b: cq.Face(BRepFill.Face_s(e[a].wrapped, e[b].wrapped))
    faces = [ruled("rl", "cl"), ruled("cl", "ch"), ruled("ch", "rh"), ruled("rh", "rl")]
    for end in (0, 1):
        faces.append(cq.Face.makeFromWires(cq.Wire.makePolygon([e[k].positionAt(end) for k, _, _ in spec], close=True)))
    return cq.Solid.makeSolid(cq.Shell.makeShell(faces)).fix()


def _precise_volume(shape):
    """OCC's default Volume() is a few % off on long helical spline faces; integrate tightly for acceptance checks."""
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    g = GProp_GProps(); BRepGProp.VolumeProperties_s(shape.wrapped, g, 1e-7, True)
    return g.Mass()


def _ridge_volume(r_in, r_out, half_in, half_out, pitch, length):
    """Analytic volume of the trapezoid ridge between radii r_in..r_out over an axial length (Pappus, helical path)."""
    area = (half_in + half_out) * (r_out - r_in)
    rc = r_in + (r_out - r_in) * (half_in + 2 * half_out) / (3 * (half_in + half_out))
    return area * (length / pitch) * math.hypot(2 * math.pi * rc, pitch)


def _external(b, z_lo, z_hi, z_phase):
    """External thread solid (core + ridge) occupying z_lo..z_hi; helix phase referenced to z_phase."""
    import cadquery as cq
    d, p = b["d"], b["pitch"]
    r3 = (d - 1.22687 * p) / 2                      # ISO 68-1 external minor (d3)
    sink = 0.1 * p
    h_crest = p / 16
    half = lambda r: h_crest + TAN30 * (d / 2 - r)
    n0 = math.floor((z_lo - z_phase) / p) - 1
    zs = z_phase + n0 * p
    r_maj = d / 2 - (0.015 + 0.011 * p)              # ISO 965 6g upper deviation es ~ -(15+11P) um, as a radius
    ridge = _ridge(r3 - sink, r_maj, half(r3 - sink), h_crest, p, (z_hi - zs) + 2 * p, zs)
    core = cq.Solid.makeCylinder(r3, (z_hi - zs) + 2.5 * p, cq.Vector(0, 0, zs - 0.5 * p))   # ends off helix end planes
    out = core.fuse(ridge).intersect(cq.Solid.makeCylinder(d / 2 + 1, z_hi - z_lo, cq.Vector(0, 0, z_lo)))
    gain = _precise_volume(out) - math.pi * r3 * r3 * (z_hi - z_lo)
    want = _ridge_volume(r3, r_maj, half(r3), h_crest, p, z_hi - z_lo)
    if len(out.Solids()) != 1 or not out.isValid() or abs(gain / want - 1) > 0.03:
        raise RuntimeError(f"{b['thread']} external thread modelling failed (thread volume {gain:.0f} vs {want:.0f} mm3)")
    return out


def _internal_cutter(b, z_lo, z_hi, z_phase):
    """Tool removed from a nut: D1 bore + widened ridge, same helix as the bolt, so the threads mesh."""
    import cadquery as cq
    d, p = b["d"], b["pitch"]; c = clearance(p)
    r1 = (d - 1.08253 * p) / 2                      # ISO 68-1 internal minor (D1)
    h_crest = p / 16 + c
    r_top = d / 2 + c
    half = lambda r: h_crest + TAN30 * (d / 2 - r)
    n0 = math.floor((z_lo - z_phase) / p) - 1
    zs = z_phase + n0 * p
    ridge = _ridge(r1 - 0.1 * p, r_top, half(r1 - 0.1 * p), h_crest, p, (z_hi - zs) + 2 * p, zs)
    cut = cq.Solid.makeCylinder(r1, (z_hi - zs) + 2.5 * p, cq.Vector(0, 0, zs - 0.5 * p)).fuse(ridge)   # ends off helix end planes
    if len(cut.Solids()) != 1: raise RuntimeError(f"{b['thread']} internal thread cutter failed")
    return cut


def _chamfered_hex(s, e, h, z0, both=False, dw=None):
    """Hex prism (across flats s) with the ISO 30 deg chamfer on the top face (and the bottom face when both)."""
    import cadquery as cq
    prism = cq.Workplane("XY").workplane(offset=z0).polygon(6, s / COS30).extrude(h).val()
    r0 = (dw or 0.95 * s) / 2; rb = e / 2 + 1.0; dz = (rb - r0) * TAN30
    z1 = z0 + h
    lo = [(0, z0), (r0, z0), (rb, z0 + dz)] if both else [(0, z0 - 1), (rb, z0 - 1)]
    prof = lo + [(rb, z1 - dz), (r0, z1), (0, z1)]
    keep = cq.Workplane("XZ").polyline(prof).close().revolve(360, (0, 0, 0), (0, 1, 0)).val()
    out = prism.intersect(keep).clean()
    if len(out.Solids()) != 1: raise RuntimeError("hex chamfer modelling failed")
    return out


def _bolt_geom(b, L):
    """Bolt along -Z from the head bearing face at z=0 to the tip at z=-L; head above z=0. Thread phase ref = tip."""
    import cadquery as cq
    d, p = b["d"], b["pitch"]
    bt = thread_length(b, L); tip = -float(L)
    head = _chamfered_hex(b["nut_af"], b["e"], b["head_h"], 0.0, dw=b["dw"])
    parts = [head]
    if bt < L:
        parts.append(cq.Solid.makeCylinder(d / 2, L - bt + 0.5, cq.Vector(0, 0, tip + bt)))   # 0.5 mm into the head
    thr = _external(b, tip, tip + bt, tip)
    ch = 0.6 * p   # 45 deg end chamfer (ISO 4753)
    thr = thr.intersect(cq.Solid.makeCone(d / 2 - ch, d / 2 - ch + bt + 2, bt + 2, cq.Vector(0, 0, tip)))
    parts.append(thr)
    if bt >= L:   # fully threaded (ISO 4017): thread core reaches into the head
        parts.append(cq.Solid.makeCylinder((d - 1.22687 * p) / 2, 0.5, cq.Vector(0, 0, -0.01)))
    out = parts[0]
    for sh in parts[1:]: out = out.fuse(sh)
    out = out.clean()
    if len(out.Solids()) != 1: raise RuntimeError(f"{b['thread']}x{L:g} bolt did not fuse into one solid")
    return out


def _nut_geom(b, z0, z_phase):
    """ISO 4032 nut occupying z0..z0+m, internal thread phase-matched to a bolt whose helix starts at z_phase."""
    m = b["nut_h"]
    blank = _chamfered_hex(b["nut_af"], b["e"], m, z0, both=True, dw=b["dw"])
    out = blank.cut(_internal_cutter(b, z0, z0 + m, z_phase)).clean()
    d, p = b["d"], b["pitch"]; c = clearance(p); r1 = (d - 1.08253 * p) / 2
    half = lambda r: p / 16 + c + TAN30 * (d / 2 - r)
    removed = _precise_volume(blank) - _precise_volume(out)
    want = math.pi * r1 * r1 * m + _ridge_volume(r1, d / 2 + c, half(r1), p / 16 + c, p, m)
    if len(out.Solids()) != 1 or not out.isValid() or abs(removed / want - 1) > 0.03:
        raise RuntimeError(f"{b['thread']} nut thread modelling failed (removed {removed:.0f} vs {want:.0f} mm3)")
    return out


def washer(b, z0):
    import cadquery as cq
    return cq.Solid.makeCylinder(b["washer_od"] / 2, b["washer_t"], cq.Vector(0, 0, z0)).cut(
        cq.Solid.makeCylinder(b["washer_id"] / 2, b["washer_t"] + 2, cq.Vector(0, 0, z0 - 1)))


@lru_cache(maxsize=256)
def _set_cached(key, L, clamp):
    b = dict(key)
    wt, m = b["washer_t"], b["nut_h"]
    top = clamp + wt
    bl = bolt(b, L).translate((0, 0, top))   # noqa: cached
    tip = top - L
    return (("Bolt", bl),
            ("Washer_head", washer(b, clamp)),
            ("Washer_nut", washer(b, -wt)),
            ("Nut", nut(b, -wt - m, tip)))


def bolt_set(b, L, clamp):
    """Local frame: clamp stack z in [0, clamp]; head + washer on top, washer + nut below z=0."""
    import cadquery as cq
    if L < required_length(b, clamp) - 1e-6:
        from boostercad.core.models import EngineeringError
        raise EngineeringError(f"{b['thread']} bolt {L:g} mm is shorter than grip + washers + nut + {PROTRUSION_PITCHES} threads")
    key = tuple(sorted((k, v) for k, v in b.items() if isinstance(v, (int, float, str))))
    # new wrappers sharing the cached B-rep (TShape): place them with .moved(); a geometry copy per bolt is not needed
    return [(lbl, sh.moved(cq.Location())) for lbl, sh in _set_cached(key, float(L), float(clamp))]


def _stud_geom(b, z_lo, z_hi):
    """Fully threaded stud / tie rod z_lo..z_hi (thread phase reference = z_lo), chamfered ends."""
    import cadquery as cq
    d, p = b["d"], b["pitch"]; ch = 0.6 * p
    thr = _external(b, z_lo, z_hi, z_lo)
    L = z_hi - z_lo
    mid = L / 2
    lower = cq.Solid.makeCone(d / 2 - ch, d / 2 - ch + mid + 1, mid + 1, cq.Vector(0, 0, z_lo))
    upper = cq.Solid.makeCone(d / 2 - ch + mid + 1, d / 2 - ch, mid + 1, cq.Vector(0, 0, z_lo + mid - 1))
    return thr.intersect(lower.fuse(upper)).clean()


@lru_cache(maxsize=512)
def _cached(kind, key, *args):
    b = dict(key)
    return {"bolt": _bolt_geom, "nut": _nut_geom, "stud": _stud_geom}[kind](b, *args)


def bolt(b, L):
    """ISO 4014/4017 bolt, head bearing face at z=0, tip at z=-L (cached; returns a copy)."""
    return _cached("bolt", _key(b), float(L)).copy()


def nut(b, z0, z_phase):
    """ISO 4032 nut z0..z0+m, thread phase-matched to a bolt/stud whose helix reference is z_phase (cached copy).
    Only the phase offset matters, so geometry is cached at z0 = 0 and translated."""
    ph = (float(z_phase) - float(z0)) % b["pitch"]
    return _cached("nut", _key(b), 0.0, round(ph, 6)).translate((0, 0, float(z0)))


def stud(b, z_lo, z_hi):
    """Fully threaded stud / tie rod z_lo..z_hi, thread phase reference = z_lo (cached copy)."""
    return _cached("stud", _key(b), 0.0, round(float(z_hi) - float(z_lo), 6)).translate((0, 0, float(z_lo)))
