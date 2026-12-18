"""192 brass Y-strainer, female x female ISO 228 G threads, for small threaded boosters.

Source: manufacturer datasheet 'Small Booster STRAINERS_en.pdf' (192 series):
  A = overall length end-to-end, B = pipe axis to top of the end adapter (cap),
  C = overall height (bottom of the end hexagon to top of the cap), so C - B is half the
  end-hexagon height.  PN20 DN8-50, PN16 DN65-100; -20..110 C (no steam).
  BOM: 1 body brass CW617N (DN8-50) / CB753S (DN65-100), 2 strainer AISI 304
  (500 um DN8-50, 800 um DN65-100), 3 O-ring NBR, 4 end adapter brass CW617N.
Local frame: flow +Z from 0 to A, strainer leg at 45 degrees in +X leaning downstream
(the planner orients +X downward so the cap faces down on horizontal pipe, as the datasheet recommends).
A/B/C, materials and the leg angle come from the datasheet; wall thickness, end-hexagon
length and internal passages are DRAFT reconstructions.
"""
from __future__ import annotations
import math
from boostercad.core.models import EngineeringError

SOURCE = "Small Booster STRAINERS_en.pdf - 192 Y strainer (overall dimensions p.2, materials p.3-4)"
NOTICE = ("192 brass Y-strainer DRAFT: datasheet A/B/C, PN, filtration and 4-part BOM modelled; "
          "wall thickness, end-hexagon length and internal passages are reconstructions. Female ISO 228 G threads are smooth bores.")
# DN: (inch, A, B, C, PN bar, code, Kv)
DIMENSIONS = {
    8: ("1/4", 55.0, 40.0, 49.4, 20, "1920014500", 2.2),
    10: ("3/8", 55.0, 40.0, 51.0, 20, "1920038500", 3.4),
    15: ("1/2", 58.0, 40.0, 53.0, 20, "1920012500", 3.8),
    20: ("3/4", 70.0, 48.0, 65.4, 20, "1920034500", 7.2),
    25: ("1", 87.0, 56.0, 76.0, 20, "1920100500", 11.0),
    32: ("1 1/4", 96.0, 64.0, 88.0, 20, "1920114500", 13.0),
    40: ("1 1/2", 106.0, 73.0, 100.0, 20, "1920112500", 15.0),
    50: ("2", 126.0, 88.5, 122.0, 20, "1920200500", 28.0),
    65: ("2 1/2", 150.0, 105.0, 147.0, 16, "1920212800", 77.0),
    80: ("3", 169.0, 119.0, 169.0, 16, "1920300800", 93.0),
    100: ("4", 219.0, 162.0, 225.0, 16, "1920400800", 146.0),
}
# ISO 228-1 internal thread minor diameter D1 [mm]
G_MINOR = {"1/4": 11.445, "3/8": 14.950, "1/2": 18.631, "3/4": 24.117, "1": 30.291, "1 1/4": 38.952,
           "1 1/2": 44.845, "2": 56.656, "2 1/2": 72.226, "3": 84.926, "4": 110.072}


def supported_sizes():
    return sorted(DIMENSIONS)


def parameters(dn):
    if int(dn) not in DIMENSIONS:
        raise EngineeringError(f"192 Y-strainer is published DN8-DN100 only; DN{dn} is unsupported (no interpolation).")
    inch, A, B, C, pn, code, kv = DIMENSIONS[int(dn)]
    small = int(dn) <= 50
    return {"dn": int(dn), "thread": f"G {inch} female (ISO 228)", "inch": inch, "L": A, "A": A, "B": B, "C": C,
            "pn_bar": pn, "code": code, "kv": kv, "model": "192 brass Y-strainer",
            "filtration_um": 500 if small else 800,
            "materials": {"Body": "Brass CW617N" if small else "Brass CB753S", "Strainer": "Stainless steel AISI 304",
                          "O-ring": "NBR", "End adapter": "Brass CW617N"},
            "source": SOURCE, "geometry_status": "DATASHEET_DRAFT"}


def color(label):
    if "Screen" in label: return (.78, .80, .82)
    if "ORing" in label: return (.05, .05, .05)
    return (.80, .62, .26)


def build(p):
    import cadquery as cq
    V = cq.Vector
    A, B, C = float(p["A"]), float(p["B"]), float(p["C"])
    h_end = C - B                                   # axis to bottom of end hexagon
    af = 2.0 * h_end                                # end hexagon across flats (flats top/bottom as drawn)
    d1 = G_MINOR[p["inch"]]
    if af - d1 < 3.0: raise EngineeringError(f"192 DN{p['dn']}: end hexagon too small for the G thread")
    e = 0.19 * A                                    # end-hexagon length (drawing proportion)
    r_mid = 0.5 * (d1 / 2 + h_end)                  # mid-body barrel radius
    r_leg = max(0.62 * h_end, 0.20 * A)             # screen chamber outer radius (datasheet drawing: chamber ~0.4 A wide)
    r_cap = 1.06 * r_leg                            # end adapter across-corners radius
    s45 = math.sin(math.radians(45))
    leg_len = B / s45 - r_cap * 1.0                 # cap top corner reaches B above the axis
    z0 = A - leg_len * s45 - r_cap * s45 - 0.5      # leg root on the axis so the cap stays inside A
    if z0 < e * 0.6: raise EngineeringError(f"192 DN{p['dn']}: leg does not fit the published A/B")
    axis = V(s45, 0, s45)
    hexw = lambda across_flats, length, z: (cq.Workplane("XY").polygon(6, across_flats / math.cos(math.pi / 6))
                                            .extrude(length).val().rotate(V(0, 0, 0), V(0, 0, 1), 30).translate(V(0, 0, z)))
    cap_h = 0.16 * B; leg_body = leg_len - cap_h
    body = hexw(af, e, 0).fuse(hexw(af, e, A - e)).fuse(cq.Solid.makeCylinder(r_mid, A - 2 * e + 2, V(0, 0, e - 1)))
    body = body.fuse(cq.Solid.makeCylinder(r_leg, leg_body, V(0, 0, z0), axis))
    w = max(1.6, 0.12 * h_end)                       # brass wall (reconstruction)
    r_in = r_leg - w
    body = body.cut(cq.Solid.makeCylinder(d1 / 2, A + 2, V(0, 0, -1)))
    body = body.cut(cq.Solid.makeCylinder(r_in, leg_body + 1, V(0, 0, z0), axis))
    body = body.clean()
    if not body.isValid(): raise EngineeringError(f"192 DN{p['dn']}: invalid body")
    top = V(0, 0, z0) + axis * leg_body
    # 4: end adapter (blind cap) with wrench hexagon, sits on the leg end face
    cap = (cq.Workplane("XY").polygon(6, 2 * r_cap).extrude(cap_h).val())
    cap = cap.cut(cq.Solid.makeCylinder(r_in - 0.3, cap_h * 0.55, V(0, 0, -0.01)))
    cap = cap.rotate(V(0, 0, 0), V(0, 1, 0), 45).translate(top)
    # 3: NBR O-ring sealing the cap, inside the leg bore just below the cap face
    o_t = max(1.0, 0.05 * r_in)
    oring = cq.Solid.makeCylinder(r_in - 0.05, o_t, top - axis * (o_t + 0.2), axis).cut(
        cq.Solid.makeCylinder(r_in - 0.05 - 1.5 * o_t, o_t + 2, top - axis * (o_t + 1.2), axis))
    # 2: AISI 304 perforated screen tube along the leg, from the leg root to the O-ring
    s_ro = r_in - 1.5 * o_t - 0.4; s_t = max(0.5, 0.04 * s_ro)
    s_start = V(0, 0, z0) + axis * (d1 / 2 + 0.5)
    s_len = (leg_body - (d1 / 2 + 0.5)) - o_t - 0.6
    if s_len <= 2 or s_ro - s_t <= 0: raise EngineeringError(f"192 DN{p['dn']}: screen does not fit")
    screen = cq.Solid.makeCylinder(s_ro, s_len, s_start, axis).cut(cq.Solid.makeCylinder(s_ro - s_t, s_len + 2, s_start - axis, axis))
    return [("Y192_Body_Brass", body), ("Y192_Screen_AISI304", screen), ("Y192_ORing_NBR", oring), ("Y192_EndAdapter_Brass", cap)]
