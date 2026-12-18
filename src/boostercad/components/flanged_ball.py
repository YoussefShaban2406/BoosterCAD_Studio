"""Flanged ball valves (engineering_data/flanged_ball_valves.json).

L&T single-piece regular-bore ball valve (ISO 17292, user datasheet 'Flanged Ball Valve.pdf' p8) for DN15-150, and
Genebre Art. 2528 two-piece full-bore ball valve (EN 1092-1 ends, datasheet p5) for DN32, DN125 and DN200, which
L&T does not make flanged. Published: face-to-face, bores (L&T C/D), operator reach and top height, stem/pad heights
(L&T E, Genebre H/h), ISO 5211 base, Genebre stem square. The end flanges follow the mating EN 1092 flange (user
decision 2026-12-11). Casting, ball, seats, stem section, packing stack and lever/wrench sections are DRAFT
reconstructions, not manufacturer CAD. Local frame: flow +Z (sealing faces z=0 and z=L), stem +X, centre z=L/2.
"""
import json
import math
from functools import lru_cache
from boostercad.core.models import EngineeringError

NOTICE = ("Flanged ball valve DRAFT: L&T single-piece RB (DN15-150) / Genebre Art. 2528 (DN32, 125, 200). Face-to-face, "
          "bores, operator reach/height, stem height and ISO 5211 base from the datasheets; casting, ball, seats, stem section and "
          "lever/wrench section reconstructed. EN 1092 drilling on the L&T body is not in the L&T sheet (ASME B16.5 ends): confirm with L&T.")


@lru_cache(maxsize=None)
def data():
    from boostercad.core import config
    return json.loads((config.ENGINEERING_DATA_DIR / "flanged_ball_valves.json").read_text(encoding="utf-8"))


def family(dn):
    f = data()["families"]
    if str(int(dn)) in f["LT_1PC_RB"]["rows"]:
        return "LT_1PC_RB"
    return "GENEBRE_2528" if int(dn) in f["GENEBRE_2528"]["used_for_dn"] else None


def supported_sizes():
    f = data()["families"]
    return sorted({int(k) for k in f["LT_1PC_RB"]["rows"]} | set(f["GENEBRE_2528"]["used_for_dn"]))


def face_to_face(dn):
    fam = family(dn)
    if fam is None:
        raise EngineeringError(f"Flanged ball valve DN{dn}: no product in the library (L&T single-piece RB DN15-20-25-40-50-65-80-100-150, "
                               f"Genebre Art. 2528 DN32/125/200). Choose a listed DN or a butterfly valve.")
    row = data()["families"][fam]["rows"][str(int(dn))]
    return float(row["A"] if fam == "LT_1PC_RB" else row["L"])


def parameters(dn, flange):
    """flange: the mating EN 1092 flange the valve ends copy (od, pcd, angles, hole_dia, thick, rf_d, rf_f, bore)."""
    dn = int(dn); L = face_to_face(dn); fam = family(dn); f = data()["families"]
    row = f[fam]["rows"][str(dn)]; gr = f["GENEBRE_2528"]["rows"]
    # stem square (DRAFT stand-in): Genebre C x C of the full-bore size that carries the same ball bore (L&T: largest DN <= D)
    g = gr[str(dn)] if fam == "GENEBRE_2528" else gr[str(max([d for d in map(int, gr) if d <= row["D"]] or [15]))]
    if fam == "LT_1PC_RB":
        stem_sq = g["CxC"]
        op = "lever" if row["G"] is not None else "wrench"
        p = dict(port_bore=float(row["C"]), ball_bore=float(row["D"]), reach=float(row["F"]), op_top=float(row["G"] if op == "lever" else row["E"]),
                 stem_end=float(row["E"]) if op == "lever" else None, pad_top=None, iso=row["iso5211"],
                 model=f"L&T single-piece regular bore DN{dn} (ISO 17292, Class 150 body)", manufacturer=f[fam]["manufacturer"])
    else:
        op = "lever" if dn <= 50 else "tube"
        bore = float(flange["bore"])
        p = dict(port_bore=bore, ball_bore=bore, reach=float(g["M"]), op_top=float(g["A"]), stem_end=float(g["H"] + g["h"]), pad_top=float(g["H"]),
                 iso=g["iso5211"], model=f"Genebre Art. 2528 DN{dn} two-piece full bore", manufacturer=f[fam]["manufacturer"])
    p.update({k: flange[k] for k in ("od", "pcd", "angles", "hole_dia", "thick", "rf_d", "rf_f", "bore") if k in flange})
    p.update(dn=dn, L=L, length=L, family=fam, op=op, stem_sq=float(g["CxC"] if fam == "GENEBRE_2528" else stem_sq), role="ball", geometry_status="DRAFT",
             source=f[fam]["source"], source_page=f[fam]["source_page"])
    return p


def build(p):
    import cadquery as cq
    from boostercad.geometry.cadutil import cylinder, ring, box
    from boostercad.components.valves import _xcyl, _xring, rotate_about_x_at
    from boostercad.components.piping import flange
    dn = int(p["dn"]); L = float(p["length"]); z = L / 2
    tf = float(p["thick"]) + float(p.get("rf_f") or 0.0)
    r, rp = p["ball_bore"] / 2, p["port_bore"] / 2
    one_piece = p["family"] == "LT_1PC_RB"
    gap = max(.15, r * .005)
    ball_r = min(max(1.45 * r, r + 5.0), z - tf - 3.0)
    if ball_r < r + 2:
        raise EngineeringError(f"Ball valve DN{dn}: face-to-face {L:g} leaves no room for the ball")
    seat_r = min(ball_r * .92, r + max(3.0, .18 * r))
    s0 = math.sqrt((ball_r + gap) ** 2 - seat_r ** 2)                 # seat face on the ball cavity
    s1 = math.sqrt((ball_r + gap) ** 2 - r * r) + max(1.5, .1 * r)    # seat back face
    # cavity bore the ball is loaded through: L&T from the inlet end (threaded insert), Genebre from the outlet end (cap spigot)
    r_ins = max(ball_r + gap + .5, rp + max(3.0, .08 * rp)) if one_piece else ball_r + gap + .5
    wall = max(4.0, .14 * ball_r); shell = max(ball_r + gap, r_ins) + wall
    endr = max(rp + max(4.0, .12 * rp), r_ins + max(3.0, .08 * r_ins))
    rf_d = float(p.get("rf_d") or p["od"])
    if one_piece and r_ins > rf_d / 2 - 2:
        raise EngineeringError(f"L&T DN{dn}: seat insert {2 * r_ins:.0f} mm does not leave a gasket face on the mating raised face {rf_d:g}")
    if z - s1 < tf + 1 or endr > float(p["od"]) / 2 - 2:
        raise EngineeringError(f"Ball valve DN{dn}: body does not fit between the end flanges")

    def cone(r1, r2, a, b):
        return cq.Solid.makeCone(r1, r2, b - a, cq.Vector(0, 0, a), cq.Vector(0, 0, 1)) if abs(r1 - r2) > 1e-6 else cylinder(r1, b - a, a)

    # --- stem stack heights (DRAFT sections; published heights are honoured exactly) ---
    S = p["stem_sq"]; sr = .65 * S; ds = 2 * sr; op = p["op"]; reach = float(p["reach"]); top = float(p["op_top"])
    pads = [data()["iso5211"][k] for k in p["iso"].split("/")]
    pad_d = max(x["d1"] for x in pads); pad_t = max(6.0, .1 * pad_d)
    pad_hw = max(x["d3"] / 2 / math.sqrt(2) + x["thread"] / 2 + max(4.0, .8 * x["thread"]) for x in pads)   # square pad, holes on the diagonals
    h_p = max(1.5, .25 * ds); crown = max(.6, .1 * ds); rc = 1.6 * sr
    x_c0 = max(ball_r + gap, r_ins) + .3; collar_r = 1.3 * sr; collar_h = max(2.0, .3 * ds); tw = max(.8, .08 * ds)
    t_l = min(8.0, max(3.0, .025 * reach)) if op == "lever" else 0.0
    st = dict(proud=1.0, bw=max(.8, .08 * ds), hub=t_l, sw=max(1.0, .1 * ds), nut=max(2.0, .3 * ds), lock=max(.8, .06 * ds)) if op == "lever" \
        else dict(proud=1.0, bw=max(.8, .08 * ds))
    if op == "lever":
        stem_end = p["stem_end"]
        if p["pad_top"] is not None:     # Genebre: pad top H and stem end H + h are both published; fit the stack in h
            k = min(1.0, (stem_end - p["pad_top"]) / sum(st.values())); st = {a: b * k for a, b in st.items()}
            pad_top = p["pad_top"]
        else:
            pad_top = stem_end - sum(st.values())
    elif op == "tube":
        pad_top, stem_end = p["pad_top"], p["stem_end"]
    else:   # L&T wrench: only the wrench top E is published; shortest neck that houses the packing
        pad_top = max(shell + pad_t, x_c0 + collar_h + tw + 2 + 2 * h_p + .2 + crown) + max(8.0, .5 * ds)
        stem_end = pad_top + st["proud"] + st["bw"] + 1.6 * S
    cb0 = pad_top - (2 * h_p + .2 + crown)                         # packing counterbore bottom
    if cb0 < x_c0 + collar_h + tw + 2 or pad_top - pad_t < shell:
        raise EngineeringError(f"Ball valve DN{dn}: published stem height leaves no room for the stem seals")
    neck_r = max(rc + max(3.0, .4 * sr), .3 * pad_d)

    # --- body: integral flanges, cast neck and ISO 5211 pad ---
    mid = max(tf + 1.0, z - .75 * ball_r); high = L - mid
    outer = cylinder(shell, high - mid, mid).fuse(cone(endr, shell, tf, mid)).fuse(cone(shell, endr, high, L - tf))
    blind = dict(p, bore=0)
    outer = outer.fuse(flange(dict(blind, angles=[-a for a in p["angles"]])).rotate((0, 0, 0), (1, 0, 0), 180)).fuse(flange(blind).translate((0, 0, L)))
    pad = box(pad_t, 2 * pad_hw, 2 * pad_hw, cx=pad_top - pad_t / 2, cz=z).intersect(_xcyl(pad_d / 2, pad_top - pad_t - 1, pad_top + 1, 0, z))
    outer = outer.fuse(_xcyl(neck_r, shell * .8, pad_top - pad_t, 0, z)).fuse(pad)
    for x in pads:                      # dual-drilled pad: both ISO 5211 patterns on the diagonals
        for a in range(4):
            t = math.radians(45 + 90 * a); y0, z0 = x["d3"] / 2 * math.cos(t), z + x["d3"] / 2 * math.sin(t)
            outer = outer.cut(_xcyl(x["thread"] / 2, pad_top - pad_t - 1, pad_top + 1, y0, z0))
    outer = (outer.cut(cq.Workplane("XY").sphere(ball_r + gap).val().translate((0, 0, z)))
             .cut(_xcyl(sr + gap, ball_r * .5, pad_top + 1, 0, z))
             .cut(_xcyl(collar_r + gap, ball_r * .5, x_c0 + collar_h + tw, 0, z))   # blow-out-proof shoulder above the collar
             .cut(_xcyl(rc, cb0, pad_top + 1, 0, z)))                              # packing counterbore
    seat_in = cylinder(seat_r, s1 - s0, z - s1); seat_out = cylinder(seat_r, s1 - s0, z + s0)
    if one_piece:
        outer = outer.cut(cylinder(r_ins, z - s0 + 1, -1)).cut(seat_out).cut(cylinder(r, s1 + 1, z)).cut(cone(r, rp, z + s1, L + 1))
        insert = (cylinder(r_ins, z - s0 - .5, .5).cut(cone(rp, r, -.1, z - s1)).cut(seat_in).cut(cylinder(r, s1, z - s1 - .1))).clean()
        body, second = outer.clean(), ("BV_Insert_DRAFT", insert)
    else:
        # body/cap joint outside the neck and pad; the cap spigot carries the outlet seat
        zs, seam = z + max(s1 + 2.0, neck_r + 2.0, pad_hw + 2.0), .2
        if zs > L - tf - 3.0:
            raise EngineeringError(f"Genebre DN{dn}: no room for the body/cap joint inside face-to-face {L:g}")
        outer = outer.cut(cylinder(rp, L + 2, -1)).cut(seat_in)
        ext = 4 * max(L, top, p["od"])
        body = outer.intersect(box(ext, ext, zs - seam / 2 + 2, cz=(zs - seam / 2 - 2) / 2)).cut(cylinder(r_ins, zs - z + 1, z)).clean()
        cap = (outer.intersect(box(ext, ext, L - zs - seam / 2 + 2, cz=(L + zs + seam / 2 + 2) / 2))
               .fuse(cylinder(r_ins - .1, zs - (z + s0 - .5) + seam, z + s0 - .5))
               .cut(cq.Workplane("XY").sphere(ball_r + gap).val().translate((0, 0, z))).cut(seat_out).cut(cylinder(rp, L + 2, -1)))
        second = ("BV_Cap_DRAFT", cap.clean())

    # --- ball, seats ---
    slot_d = max(2.0, .12 * ball_r); w_t = .5 * S
    ball = (cq.Workplane("XY").sphere(ball_r).val().translate((0, 0, z)).cut(cylinder(r, L + 2, -1))
            .cut(box(slot_d + 2, 2 * (.9 * sr + .2), w_t + .2, cx=ball_r - slot_d + (slot_d + 2) / 2, cz=z))).clean()
    sphere_gap = cq.Workplane("XY").sphere(ball_r + gap).val().translate((0, 0, z))
    seats = [(f"BV_Seat_{nm}_PTFE_DRAFT", ring(seat_r, r, s1 - s0, a).cut(sphere_gap).clean()) for nm, a in (("Inlet", z - s1), ("Outlet", z + s0))]

    # --- stem: tang in the ball slot, blow-out collar, round shank, square drive (+ thread for the nut on lever valves) ---
    x_h0 = pad_top + st["proud"] + st["bw"]                         # underside of the operator
    def square(x0, x1, grow=0.0):
        s = box(x1 - x0, S + 2 * grow, S + 2 * grow, cx=(x0 + x1) / 2, cz=z)
        return s.intersect(_xcyl(sr + grow, x0 - 1, x1 + 1, 0, z))
    r_th = .45 * S
    stem = (box(x_c0 - (ball_r - slot_d + .2), 2 * .9 * sr, w_t, cx=(x_c0 + ball_r - slot_d + .2) / 2, cz=z)
            .fuse(_xcyl(collar_r, x_c0, x_c0 + collar_h, 0, z)).fuse(_xcyl(sr, x_c0 + collar_h, x_h0 - .5, 0, z)))
    if op == "lever":
        x_top_sq = x_h0 + st["hub"]
        stem = stem.fuse(square(x_h0 - .5, x_top_sq)).fuse(_xcyl(r_th, x_top_sq, stem_end, 0, z))
    else:
        stem = stem.fuse(square(x_h0 - .5, stem_end))
    stem = stem.clean()
    thrust = _xring(collar_r, sr + gap, x_c0 + collar_h, x_c0 + collar_h + tw, z)
    pk0 = cb0 + .1
    packings = [(f"BV_StemPacking_{i + 1}_PTFE_DRAFT", _xring(rc, sr, pk0 + i * (h_p + .2), pk0 + i * (h_p + .2) + h_p, z)) for i in range(2)]
    gland = _xring(rc, sr + gap, pk0 + 2 * h_p + .2, pad_top + st["proud"], z)
    belleville = _xring(min(1.9 * sr, neck_r), sr + gap, pad_top + st["proud"], x_h0, z)
    parts = [("BV_Body_DRAFT", body), second, ("BV_Ball_DRAFT", ball), *seats, ("BV_Stem_SS316_DRAFT", stem),
             ("BV_StemThrustSeal_PTFE_DRAFT", thrust.clean()), *[(n, s.clean()) for n, s in packings],
             ("BV_Gland_SS304_DRAFT", gland.clean()), ("BV_BellevilleWasher_DRAFT", belleville.clean())]

    # --- operator, pointing upstream (-Z) in the open position ---
    hole = square(x_h0 - 2, stem_end + .3, grow=gap)
    ops = []
    if op == "lever":
        w = min(50.0, max(14.0, .13 * reach)); hub_r = max(.707 * S + 3.0, .6 * w); t = st["hub"]
        arm_top = top - .7; arm_bot = arm_top - t
        if arm_bot < x_h0 + t:
            raise EngineeringError(f"Ball valve DN{dn}: published lever height is below the stem stack")
        arm = (cq.Workplane("XZ").polyline([(x_h0, z), (x_h0, z - hub_r), (arm_bot, z - .4 * reach), (arm_bot, z - reach + .7),
                                            (arm_top, z - reach + .7), (arm_top, z - .4 * reach), (x_h0 + t, z - hub_r), (x_h0 + t, z)])
               .close().extrude(w / 2, both=True).val())
        handle = _xcyl(hub_r, x_h0, x_h0 + t, 0, z).fuse(arm).cut(hole).clean()
        g_len = .45 * reach
        sleeve = box(t + 1.4, w + 2, g_len, cx=top - (t + 1.4) / 2, cz=z - reach + g_len / 2).cut(handle).clean()
        xs = x_h0 + t
        washer = _xring(min(2.2 * r_th, hub_r), r_th + gap, xs, xs + st["sw"], z)
        xn = xs + st["sw"]; af = 3.0 * r_th
        nut = (cq.Workplane("YZ").polygon(6, af / math.cos(math.radians(30))).extrude(st["nut"]).val().translate((xn, 0, z))
               .cut(_xcyl(r_th, xn - .1, xn + st["nut"] + .1, 0, z)))
        lock = _xring(min(2.2 * r_th, hub_r), r_th + gap, xn + st["nut"], stem_end, z)
        ops = [("BV_Handle_SS304_DRAFT", handle), ("BV_HandleSleeve_Plastic_DRAFT", sleeve)]
        parts += [("BV_StemWasher_SS304_DRAFT", washer.clean()), ("BV_StemNut_SS304_DRAFT", nut.clean()), ("BV_LockWasher_SS304_DRAFT", lock.clean())]
    elif op == "tube":     # Genebre 2 1/2"-8": cast body handle on the stem square + handle tube with vinyl sleeve
        head_r = .707 * S + max(4.0, .25 * S)
        tube_d = min(max(22.0, min(42.0, .055 * reach)), 1.8 * head_r); xc = top - 1.5 - tube_d / 2
        if top - 1.5 < stem_end + 1 or xc - tube_d / 2 < x_h0:
            raise EngineeringError(f"Ball valve DN{dn}: published handle height does not cover the stem")
        # the tube enters the side of the cast head, level with the stem top (Genebre p4 section)
        tube = cq.Solid.makeCylinder(tube_d / 2, reach - 1.5 - .75 * head_r, cq.Vector(xc, 0, z - reach + 1.5), cq.Vector(0, 0, 1))
        handle = _xcyl(head_r, x_h0, top - 1.5, 0, z).fuse(tube).cut(hole).clean()
        g_len = .35 * reach
        sleeve = (cq.Solid.makeCylinder(tube_d / 2 + 1.5, g_len, cq.Vector(xc, 0, z - reach), cq.Vector(0, 0, 1))
                  .cut(cq.Solid.makeCylinder(tube_d / 2, g_len - 1.5, cq.Vector(xc, 0, z - reach + 1.5), cq.Vector(0, 0, 1))))
        ops = [("BV_Handle_SS304_DRAFT", handle), ("BV_HandleSleeve_Plastic_DRAFT", sleeve.clean())]
    else:                  # L&T DN80-150 T-wrench: span F across the pipe axis, top at E
        bar_d = max(16.0, min(30.0, .035 * reach)); xb = top - bar_d / 2
        if xb - bar_d / 2 < stem_end + 2:
            raise EngineeringError(f"Ball valve DN{dn}: published wrench height is below the stem end")
        socket = box(xb - x_h0, 1.7 * S, 1.7 * S, cx=(x_h0 + xb) / 2, cz=z)
        bar = cq.Solid.makeCylinder(bar_d / 2, reach, cq.Vector(xb, 0, z - reach / 2), cq.Vector(0, 0, 1))
        ops = [("BV_Wrench_DRAFT", socket.fuse(bar).cut(hole).clean())]
    if p.get("lever_flip"):     # handle mounted the other way round on its square (180 deg about the stem)
        ops = [(n, rotate_about_x_at(s, z, 180)) for n, s in ops]
    parts += ops
    for name, s in parts:
        if not s.isValid() or len(s.Solids()) != 1 or s.Volume() <= 0:
            raise EngineeringError(f"{name} DN{dn}: invalid ball-valve solid")
    return parts
