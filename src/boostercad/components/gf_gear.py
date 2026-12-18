"""GF 039G reduction gear with handwheel (worm gear operator) on the GF 039 ISO 5211 top flange.

Published (engineering_data/manufacturer_redesign/GF_039G_gear.json): gearbox footprint and height, handwheel
diameter, stem-to-handwheel reach and (DN50-300) handwheel shaft offset - GF DK product range p388 / p385, same
DN350+ values in GF 038/039 datasheet 09/2026-A p31. Mounting on the valve's published ISO 5211 flange (d1/d2/d3,
2026-A p23/25) with ISO 4017 screws and ISO 7089 washers; handwheel retained by an ISO 4032 nut + ISO 7089 washer
(fasteners.py, real threads). Housing walls, worm, worm wheel, handwheel sections and the position indicator are
DRAFT reconstructions sized to fit inside the published envelope: not manufacturer CAD.

Valve frame (gf_butterfly): flow +Z, stem +X, ISO flange face at x = H2, stem at (y=0, z=L/2). Built with the
handwheel on +Y and the worm offset toward +Z; p['gear_turn'] (0/90/180/270) remounts the kit on the 4-bolt flange.
"""
from __future__ import annotations
import math
from functools import lru_cache
import json
from boostercad.core.config import ENGINEERING_DATA_DIR
from boostercad.core.models import EngineeringError

NOTICE = ('GF 039G gear DRAFT: gearbox footprint/height, handwheel diameter and reach from GF DK p388/p385 '
          '(= 2026-A p31 for DN350+); worm, wheel, housing walls, handwheel sections and indicator are reconstructions.')
ISO_4017_LENGTHS = (8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80, 90, 100)
# DRAFT internals per gearbox frame: base flange (floor) t_b, cover t_c, indicator height, wall, worm tip radius,
# wheel module, worm shaft radius, handwheel nut thread, rim section radius
_FRAMES = {"A": dict(t_b=14, t_c=5, ind=7, wall=5, r_wt=11, m=1.5, r_s=6.0, nut="M8", r_r=6.0),
           "B": dict(t_b=14, t_c=6, ind=8, wall=6, r_wt=13, m=2.0, r_s=7.5, nut="M10", r_r=9.0),
           "C": dict(t_b=14, t_c=5, ind=7, wall=5, r_wt=11, m=1.5, r_s=6.0, nut="M8", r_r=6.0),
           "D": dict(t_b=18, t_c=6, ind=8, wall=6, r_wt=12, m=2.0, r_s=7.0, nut="M10", r_r=7.0),
           "E": dict(t_b=20, t_c=8, ind=12, wall=8, r_wt=20, m=3.0, r_s=11.0, nut="M16", r_r=10.0)}


@lru_cache(maxsize=1)
def data():
    return json.loads((ENGINEERING_DATA_DIR / "manufacturer_redesign" / "GF_039G_gear.json").read_text(encoding="utf-8"))


def supported_sizes():
    g = data()
    return sorted(int(k) for k in list(g["rows_dn50_300"]) + list(g["rows_dn350_1200"]))


def record(dn):
    """Published gear row in one form: width W (along the handwheel axis), length Lz (along the pipe), height Hg,
    handwheel diameter Dw, stem axis to handwheel outer face Lw, worm offset (None = not published), stem position."""
    g = data(); k = str(int(dn))
    if k in g["rows_dn50_300"]:
        r = g["rows_dn50_300"][k]
        frame = "A" if r["L1"] == 84 else "B"
        return dict(dn=int(dn), frame=frame, W=float(r["L1"]), Lz=float(r["L4"]), Hg=float(r["H3"]), Dw=float(r["D5"]),
                    Lw=float(r["L2"]), offset=float(r["L3"]), far=0.46, page="GF DK p388 (type 039G med udvekslingsgear)")
    if k in g["rows_dn350_1200"]:
        r = g["rows_dn350_1200"][k]
        frame = {75: "C", 88: "D", 150: "E"}[r["L1"]]
        return dict(dn=int(dn), frame=frame, W=float(r["L1"]), Lz=float(r["L2"]), Hg=float(r["H3"]), Dw=float(r["D3"]),
                    Lw=float(r["L3"]), offset=None, far=0.407, page="GF DK p385 / GF 038/039 09/2026-A p31")
    raise EngineeringError(f"GF 039G: no reduction gear published for DN{dn}")


def _yrot(shape, deg):
    import cadquery as cq
    return shape.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), deg)


def _along_y(shape, x, z):
    """Local +Z axis -> valve +Y, then move the local origin to (x, 0, z)."""
    import cadquery as cq
    return shape.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), -90).translate((x, 0, z))


def build_kit(p, d, z, a):
    """Gear kit parts in the valve frame (see module doc). d = valve dims (H2, H3, H4, d1, d2, d3, d4, S)."""
    import cadquery as cq
    from boostercad.geometry.cadutil import box
    from boostercad.components.valves import _xcyl, rotate_about_x_at
    from boostercad.components import fasteners as F
    g = p["gear"]; f = _FRAMES[g["frame"]]
    H2, H3v, H4 = d["H2"], d["H3"], d["H4"]; r4 = d["d4"] / 2; S = d.get("S")
    W, Lz, Hg, Dw, Lw = g["W"], g["Lz"], g["Hg"], g["Dw"], g["Lw"]
    t_b, t_c, ind, wall, r_wt, m, r_s = (f[k] for k in ("t_b", "t_c", "ind", "wall", "r_wt", "m", "r_s"))
    x_ct = H2 + Hg - ind                     # cover top
    x_c0 = x_ct - t_c                        # cavity top / cover underside
    x_w = (H2 + t_b + x_c0) / 2              # worm and wheel mid-plane
    if x_c0 - (H2 + t_b) < 2 * r_wt + 3: raise EngineeringError(f"GF 039G DN{g['dn']}: worm does not fit the published gear height")
    w_far, w_near = -g["far"] * Lz, (1 - g["far"]) * Lz        # housing extent along the pipe, relative to the stem
    r_gt = W / 2 - wall - 0.8                                   # wheel must turn 90 deg inside the published width
    a_w = g["offset"] if g["offset"] else r_gt + r_wt + 0.3     # worm / handwheel shaft offset from the stem
    r_gt = min(r_gt, a_w - r_wt - 0.3)
    if a_w + r_wt > w_near - wall - 0.5: raise EngineeringError(f"GF 039G DN{g['dn']}: worm does not fit the published gear length")
    r_hh = r4 + max(3.5, 0.25 * r4)                             # wheel hub
    if r_hh > r_gt - 2.25 * m - 1: raise EngineeringError(f"GF 039G DN{g['dn']}: wheel hub larger than the wheel")
    zw = z + a_w

    # housing: base flange = ISO 5211 disc d3 + box W x Lz up to the cover, vertical edges rounded; open cavity
    fr = min(6.0, W / 8)
    hbox = (cq.Workplane("YZ").workplane(offset=H2).center(0, z + (w_far + w_near) / 2).rect(W, Lz).extrude(x_c0 - H2)
            .edges("|X").fillet(fr).val())
    housing = hbox.fuse(_xcyl(d["d3"] / 2, H2, H2 + t_b, 0, z))
    housing = housing.cut(box(x_c0 - (H2 + t_b) + 1, W - 2 * wall, Lz - 2 * wall, cx=(H2 + t_b + x_c0 + 1) / 2, cz=z + (w_far + w_near) / 2))
    housing = housing.cut(_xcyl(r4 + 0.6, H2 - 1, H2 + t_b + 1, 0, z))                     # stem passage
    bore = cq.Solid.makeCylinder(r_s + 0.15, W + 4, cq.Vector(x_w, -W / 2 - 2, zw), cq.Vector(0, 1, 0))
    housing = housing.cut(bore)                                                                # worm shaft bearings
    b = F.nearest_iso(d["d1"] - 1, at_most=d["d1"] - 0.5)                                      # ISO 5211 mounting thread
    hole_dep = t_b - 2.0
    yz45 = [(d["d2"] / 2 * math.cos(math.radians(t)), d["d2"] / 2 * math.sin(math.radians(t))) for t in (45, 135, 225, 315)]
    for yy, zz in yz45:                                                                        # blind tapped holes (major dia + 0.4)
        housing = housing.cut(_xcyl(b["d"] / 2 + 0.2, H2 - 1, H2 + hole_dep, yy, z + zz))
    housing = housing.clean()
    cover = cq.Workplane("YZ").workplane(offset=x_c0).center(0, z + (w_far + w_near) / 2).rect(W, Lz).extrude(t_c).edges("|X").fillet(fr).val()
    cover = cover.cut(_xcyl(r_hh + 0.4, x_c0 - 1, x_ct + 1, 0, z)).clean()

    # worm wheel: hub on the stem drive + toothed sector (quarter turn + 12 deg each end); turned with the disc
    b_w = 1.4 * r_wt
    phi0, phi1 = -102.0, 12.0
    def pt(r, ph): return (-r * math.sin(math.radians(ph)), z + r * math.cos(math.radians(ph)))
    sector = (cq.Workplane("YZ").workplane(offset=x_w - b_w / 2).moveTo(0, z).lineTo(*pt(r_gt, phi0))
              .threePointArc(pt(r_gt, (phi0 + phi1) / 2), pt(r_gt, phi1)).close().extrude(b_w).val())
    z_t = max(12, round(2 * (r_gt - m) / m)); dphi = 360.0 / z_t
    gaps = []
    for k in range(int((phi1 - phi0) / dphi)):
        gap = box(b_w + 2, math.pi * m / 2, 2.25 * m + 1, cx=x_w, cz=z + r_gt - 2.25 * m + (2.25 * m + 1) / 2)
        gaps.append(rotate_about_x_at(gap, z, phi0 + (k + 0.5) * dphi))
    sector = sector.cut(*gaps)
    x_h0 = H2 + t_b + 0.5
    wheel = sector.fuse(_xcyl(r_hh, x_h0, x_ct + 2.0, 0, z))
    drive = (box(x_ct - x_h0 + 4, S + 0.2, S + 0.2, cx=(x_h0 + x_ct) / 2 + 1, cz=z) if S and S < 2 * r4
             else _xcyl(r4 + 0.1, x_h0 - 1, x_ct + 3, 0, z))                                  # keyway not dimensioned
    wheel = wheel.cut(drive).clean()
    x_i1 = x_ct + 2.0 + 0.45 * (ind - 2)                            # indicator dial top; the pointer reaches H2 + Hg
    indicator = (_xcyl(r_hh + 2.0, x_ct + 2.0, x_i1, 0, z)
                 .fuse(box(H2 + Hg - x_i1 + 0.01, 2 * (r_hh + 2.0), max(4.0, 0.3 * r_hh), cx=(x_i1 - 0.01 + H2 + Hg) / 2, cz=z))
                 .cut(_xcyl(r4 + 0.5, x_ct, H2 + Hg + 1, 0, z))).clean()

    # worm + input shaft (+Y), threaded end for the handwheel nut
    nb = F.by_thread(f["nut"]); wt, mh, pch = nb["washer_t"], nb["nut_h"], nb["pitch"]
    r_r = f["r_r"]; y_r = Lw - r_r                                   # rim mid-plane; rim outer face = published reach
    h_cb = wt + mh + 0.5; h_hub = h_cb + max(8.0, nb["d"])
    y_sh = y_r - h_hub                                                # shaft shoulder = hub inner face
    if y_sh < W / 2 + 5: raise EngineeringError(f"GF 039G DN{g['dn']}: handwheel hub collides with the gearbox")
    lw = 2 * min(0.75 * r_gt, W / 2 - wall - 1.5)
    r_wr = r_wt - 2.25 * m; pw = math.pi * m
    prof = [(-lw / 2, 0), (-lw / 2, r_wr)]
    yy = -lw / 2 + 0.25 * pw
    while yy + 0.75 * pw <= lw / 2:
        prof += [(yy, r_wr), (yy + 0.15 * pw, r_wt), (yy + 0.35 * pw, r_wt), (yy + 0.5 * pw, r_wr)]
        yy += pw
    prof += [(lw / 2, r_wr), (lw / 2, 0)]
    worm = cq.Workplane("XY").polyline([(r, y) for y, r in prof]).close().revolve(360, (0, 0, 0), (0, 1, 0)).val()
    worm = worm.translate((x_w, 0, zw))
    y_s0 = -W / 2 + 1.0
    shaft = cq.Solid.makeCylinder(r_s, y_sh - y_s0, cq.Vector(x_w, y_s0, zw), cq.Vector(0, 1, 0))
    y_n0 = y_r - 0.5 - mh                                             # nut bottom; nut top 0.5 below the hub face
    y_te = y_r - 0.5 + 2.5 * pch                                      # 2 threads + chamfer beyond the nut
    st_lo = y_sh - 1.0
    thread_end = _along_y(F.stud(nb, 0.0, y_te - st_lo), x_w, zw).translate((0, st_lo, 0))
    wshaft = worm.fuse(shaft).fuse(thread_end).clean()
    nut = _along_y(F.nut(nb, y_n0 - st_lo, 0.0), x_w, zw).translate((0, st_lo, 0))
    nwasher = _along_y(F.washer(nb, y_n0 - wt - st_lo), x_w, zw).translate((0, st_lo, 0))

    # handwheel: dished spokes from the hub to a round rim, nut recessed in the hub
    R_r = Dw / 2 - r_r; r_cb = max(nb["e"] / 2, nb["washer_od"] / 2) + 1.0; r_hb = r_cb + 4.0
    def ycyl(r, y0, y1): return cq.Solid.makeCylinder(r, y1 - y0, cq.Vector(x_w, y0, zw), cq.Vector(0, 1, 0))
    hw = cq.Solid.makeTorus(R_r, r_r, cq.Vector(x_w, y_r, zw), cq.Vector(0, 1, 0)).fuse(ycyl(r_hb, y_sh, y_r))
    n_sp = 3 if Dw < 200 else 5; r_sp = 0.6 * r_r
    for k in range(n_sp):
        t = math.radians(105 + k * 360 / n_sp); u = (math.cos(t), math.sin(t))     # off the torus seam
        p0 = cq.Vector(x_w + (r_hb - 1) * u[0], y_sh + h_hub / 2, zw + (r_hb - 1) * u[1])
        p1 = cq.Vector(x_w + R_r * u[0], y_r, zw + R_r * u[1])
        hw = hw.fuse(cq.Solid.makeCylinder(r_sp, (p1 - p0).Length + 0.5 * r_r, p0, (p1 - p0).normalized()))
    hw = hw.cut(ycyl(nb["d"] / 2 + 0.25, y_sh - 1, y_r + 1)).cut(ycyl(r_cb, y_r - h_cb, y_r + 1)).clean()

    # ISO 5211 mounting screws (head under the valve top plate) + washers
    wt_m = b["washer_t"]; L_max = wt_m + H3v + hole_dep - 0.5
    Lb = max((v for v in ISO_4017_LENGTHS if v <= L_max), default=None)
    if Lb is None or Lb - wt_m - H3v < 0.8 * b["d"] - 1e-6:
        raise EngineeringError(f"GF 039G DN{g['dn']}: no ISO 4017 {b['thread']} length gives 0.8d engagement in the gear base")
    x_hb = H2 - H3v - wt_m
    screws = []
    for k, (yy, zz) in enumerate(yz45, 1):
        sc = _yrot(F.bolt(b, Lb), -90).translate((x_hb, yy, z + zz))
        wa = _yrot(F.washer(b, -wt_m), -90).translate((x_hb, yy, z + zz))
        screws += [(f"GF039G_MountScrew_{k}_{b['thread']}x{Lb}_ISO4017", sc), (f"GF039G_MountWasher_{k}_ISO7089", wa)]

    turn = float(p.get("gear_turn", 0)) % 360
    rot = lambda s, ang: rotate_about_x_at(s, z, ang) if ang % 360 else s
    parts = [("GF039G_GearHousing_DRAFT", rot(housing, turn)), ("GF039G_GearCover_DRAFT", rot(cover, turn)),
             ("GF039G_WormWheel_DRAFT", rot(wheel, turn + a)), ("GF039G_PositionIndicator_DRAFT", rot(indicator, turn + a)),
             ("GF039G_WormShaft_DRAFT", rot(wshaft, turn)), ("GF039G_Handwheel_DRAFT", rot(hw, turn)),
             (f"GF039G_HandwheelWasher_{nb['thread']}_ISO7089", rot(nwasher, turn)),
             (f"GF039G_HandwheelNut_{nb['thread']}_ISO4032", rot(nut, turn))]
    parts += [(n, s) for n, s in screws]          # 4-bolt pattern is 90 deg symmetric: screws do not move with gear_turn
    out = []
    for n, s in parts:
        if not s.isValid(): s = s.fix()           # occasional OCC boolean tolerance flags on torus/spoke joints
        if not s.isValid() or len(s.Solids()) != 1 or s.Volume() <= 0:
            raise EngineeringError(f"{n}: invalid GF 039G gear geometry DN{g['dn']}")
        out.append((n, s))
    return out


def color(label):
    if "Handwheel_" in label: return (.85, .12, .08)
    if "Indicator" in label: return (.95, .75, .10)
    if any(k in label for k in ("Worm", "Screw", "Washer", "Nut")): return (.68, .72, .76)
    return (.08, .24, .65)
