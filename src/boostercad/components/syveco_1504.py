"""SYVECO / SFERACO Ref. 1504 threaded rubber expansion joint (EPDM double wave, galvanised cast iron unions).

Datasheet REF. 1504 Rev.09 (03/26) p3 gives L, L1, bore P, end hexagon W, union nut hexagon W1 and the union
thread DN1 for 1/2"-3"; p4 gives Rc female ends (ISO 7-1), PN16 and the movements. Union nut length, collar
length, wave OD/wall and bead section are not published: they are scaled from the p3 drawing and marked DRAFT.
Local frame: flow +Z, end faces at z = 0 and z = L.
"""
from __future__ import annotations
import json
from functools import lru_cache
from boostercad.core import config

NOTICE = ("SYVECO 1504 threaded rubber joint DRAFT: L, L1, bore, hexagons W/W1, union thread DN1, Rc ends and PN16 "
          "from the SYVECO datasheet Rev.09 p3-p4; union nut length, wave diameter/wall and bead section are scaled "
          "from the datasheet drawing. Thread ports are smooth ISO 7-1 coordination bores. Not for fabrication.")


@lru_cache(maxsize=1)
def data():
    return json.loads((config.ENGINEERING_DATA_DIR / "syveco_1504.json").read_text(encoding="utf-8"))


def supported_sizes():
    return sorted(int(k) for k in data()["rows"])


def parameters(dn: int) -> dict:
    row = data()["rows"].get(str(int(dn)))
    if row is None:
        from boostercad.core.models import EngineeringError
        raise EngineeringError(f"SYVECO 1504 threaded rubber joint is made 1/2\"-3\" (DN15-DN80) only; DN{dn} has no product.")
    from boostercad.components.manufacturer_threaded import R_THREADS
    major, tpi, gauge = R_THREADS[row["inch"]]
    mv = data()["movements_mm"]
    return dict(row, dn=int(dn), model=f"SYVECO 1504 Rc {row['inch']}", rc_major=major, rc_gauge=gauge,
                compression=float(mv["axial_compression"]), expansion=float(mv["axial_expansion"]), lateral=float(mv["lateral"]),
                angular=float(mv["angular_deg"][str(int(dn))]),
                source=data()["source_url"], geometry_status="DRAFT", notice=NOTICE)


def _hex(af, z0, length):
    import cadquery as cq
    return cq.Workplane("XY").polygon(6, af / 0.8660254037844386).extrude(length).val().translate((0, 0, z0))


def _cyl(r, z0, length):
    import cadquery as cq
    return cq.Solid.makeCylinder(r, length, cq.Vector(0, 0, z0))


def _revolve(pts):
    """Closed (r, z) polyline revolved about Z."""
    import cadquery as cq
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0)).val()


def build(p: dict):
    import math
    import cadquery as cq
    d = parameters(p["dn"])
    L, L1, P, W, W1, DN1 = (float(d[k]) for k in ("L", "L1", "P", "W", "W1", "DN1"))
    e = (L - L1) / 2                              # end-piece hexagon length (published L - L1)
    n_len = 0.14 * L                              # union nut length (drawing-scaled DRAFT)
    lip_t = max(3.0, 0.12 * n_len)
    bead_t = max(3.0, 0.15 * n_len)
    c_len = n_len - lip_t - bead_t                # end-piece collar under the nut
    r_bore = P / 2
    r_t = 0.78 * W / 2                            # rubber tube outside radius (DRAFT)
    r_c = 0.89 * W / 2                            # wave crest radius (DRAFT)
    wall = r_t - r_bore
    r_col = DN1 / 2 - 0.1                         # union thread proxy: 0.1 mm radial clearance, no coincident faces
    port_r, port_depth = d["rc_major"] / 2, d["rc_gauge"] + 3.0

    def end_piece(mirror):
        sh = _hex(W, 0, e).fuse(_cyl(r_col, e, c_len))
        sh = sh.cut(_cyl(port_r, -1, port_depth + 1)).cut(_cyl(r_bore, -1, e + c_len + 2)).clean()
        return sh.mirror("XY", (0, 0, L / 2)) if mirror else sh

    def union_nut(mirror):
        sh = _hex(W1, e, n_len).cut(_cyl(DN1 / 2, e - 1, n_len - lip_t + 1)).cut(_cyl(r_t + 0.6, e - 1, n_len + 2)).clean()
        return sh.mirror("XY", (0, 0, L / 2)) if mirror else sh

    # EPDM body: bead in each nut, straight tube through the nut lips, two waves in the free length
    zb0, zb1 = e + c_len, e + n_len - lip_t       # bead between collar face and nut lip
    zw0, zw1 = e + n_len + 1.0, L - e - n_len - 1.0
    k = 48
    outer, inner = [], []
    for i in range(k + 1):
        z = zw0 + (zw1 - zw0) * i / k
        bump = (r_c - r_t) * 0.5 * (1 - math.cos(4 * math.pi * i / k))   # two full waves
        outer.append((r_t + bump, z)); inner.append((r_bore + bump, z))
    r_bead = DN1 / 2 - 0.4
    pts = [(r_bore, zb0), (r_bead, zb0), (r_bead, zb1), (r_t, zb1)] + outer + \
          [(r_t, L - zb1), (r_bead, L - zb1), (r_bead, L - zb0), (r_bore, L - zb0)] + inner[::-1]
    rubber = _revolve(pts)
    parts = [("S1504_EndPiece_A_GalvCastIron_DRAFT", end_piece(False)), ("S1504_UnionNut_A_GalvCastIron_DRAFT", union_nut(False)),
             ("S1504_Body_EPDM_DoubleWave_DRAFT", rubber),
             ("S1504_UnionNut_B_GalvCastIron_DRAFT", union_nut(True)), ("S1504_EndPiece_B_GalvCastIron_DRAFT", end_piece(True))]
    assert wall > 1.0, f"SYVECO 1504 DN{d['dn']}: rubber wall {wall:.2f} mm"
    for name, sh in parts:
        if not sh.isValid() or len(sh.Solids()) != 1 or sh.Volume() <= 0:
            raise RuntimeError(f"SYVECO 1504 DN{d['dn']}: invalid solid {name}")
    return parts


def color(label: str):
    if "EPDM" in label: return (0.10, 0.10, 0.10)
    return (0.70, 0.72, 0.74)      # galvanised cast iron
