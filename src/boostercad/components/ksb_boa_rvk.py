"""KSB BOA-RVK wafer-type lift check valve, DN15-DN200, PN6/10/16, between EN 1092 flanges.

Published (KSB 7119.1/16-EN p8): face-to-face L (EN 558 series 49), centring diameter D1 (PN6) / D2 (PN16),
body diameter D3 (DN125-200), lower seat opening do and upper bore d1; p6 sections + parts list (body 100,
plate 198 / valve disc 350, guide pin 563, holder 732, spring 950, joint ring 411). Wall sections, plate/disc
profile, spring wire/coils and the guide details are not dimensioned: they are scaled from the p6/p8 sections
and marked DRAFT. Local frame: flow +Z (inlet face z = 0 at the seat opening do, outlet face z = L).
"""
from __future__ import annotations
import json
from functools import lru_cache
from boostercad.core import config

NOTICE = ("KSB BOA-RVK DRAFT: face-to-face L, centring diameter D1/D2, body D3, seat opening do and bore d1 from KSB "
          "7119.1/16-EN p8; plate/disc, spring, guide pin and holder follow the p6 sections and parts list with "
          "section-scaled sizes. Installed between EN 1092-1 PN6-16 flanges. Not for fabrication.")


@lru_cache(maxsize=1)
def data():
    return json.loads((config.ENGINEERING_DATA_DIR / "check_valves" / "ksb_boa_rvk_dimensions.json").read_text(encoding="utf-8"))


def supported_sizes():
    return sorted(int(r["dn"]) for r in data()["dimensions"])


def dimensions(dn: int) -> dict:
    for r in data()["dimensions"]:
        if int(r["dn"]) == int(dn): return dict(r)
    from boostercad.core.models import EngineeringError
    raise EngineeringError(f"KSB BOA-RVK is made DN{min(supported_sizes())}-DN{max(supported_sizes())} only; DN{dn} has no product.")


def parameters(dn: int, pn: int = 16) -> dict:
    r = dimensions(dn)
    centring = r["D1"] if int(pn) <= 6 else r["D2"]
    return dict(r, dn=int(dn), pn=int(pn), centring=float(centring), model=f"KSB BOA-RVK DN{dn} PN{6 if int(pn) <= 6 else 16}",
                material="CuZn40Pb2 (2.0402)" if int(dn) <= 100 else "EN-GJL-250 (5.1301)",
                source=data()["source_url"], geometry_status="DRAFT", notice=NOTICE)


def _revolve(pts):
    import cadquery as cq
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0)).val()


def _cyl(r, z0, h, x=0.0, y=0.0):
    import cadquery as cq
    return cq.Solid.makeCylinder(r, h, cq.Vector(x, y, z0))


def _spring(r_mean, wire, z0, z1):
    """Closed-coil-end compression spring as a swept helix (wire and coil count are DRAFT)."""
    import cadquery as cq
    h = z1 - z0 - wire
    turns = max(3, round(h / (3.2 * wire)))
    pitch = h / turns
    path = cq.Wire.makeHelix(pitch, h, r_mean, cq.Vector(0, 0, z0 + wire / 2))
    prof = cq.Wire.makeCircle(wire / 2, cq.Vector(r_mean, 0, z0 + wire / 2), cq.Vector(0, 1, 0))
    return cq.Solid.sweep(prof, [], path, isFrenet=True)


def build(p: dict):
    import cadquery as cq
    d = parameters(p["dn"], p.get("pn", 16))
    dn, L, Dc, do, d1 = d["dn"], float(d["L"]), d["centring"], float(d["do"]), float(d["d1"])
    R, ro, r1 = Dc / 2, do / 2, d1 / 2
    parts = []
    if dn <= 100:
        # Brass body (p8 left): centring rim on the outlet face, cylindrical shell, seat land at the inlet bore do
        t_rim = max(2.0, 0.16 * L); w = max(1.6, 0.07 * d1); t_seat = max(2.0, 0.18 * L)
        r_shell = r1 + w
        body = _revolve([(ro, 0), (r_shell, 0), (r_shell, L - t_rim), (R, L - t_rim), (R, L), (r1, L), (r1, t_seat), (ro, t_seat)])
        t_pl = max(1.2, 0.05 * do)                          # plate 198 resting on the seat land
        r_pl = min(r1 - 0.8, ro + 0.45 * (r1 - ro) + 1.0)
        plate = _cyl(r_pl, t_seat, t_pl)
        t_h = max(1.2, 0.06 * L); bar_w = max(3.0, 0.16 * d1)   # holder 732 bridging the outlet bore
        holder = cq.Workplane("XY").box(2 * r1 - 0.6, bar_w, t_h).val().translate((0, 0, L - 0.4 - t_h / 2))
        holder = holder.intersect(_cyl(r1 - 0.3, L - 0.4 - t_h, t_h))
        r_pin = max(0.8, 0.045 * d1)                         # guide pin 563 from the holder down into the plate boss
        z_pin0 = max(0.5, t_seat - 1.5 * t_pl)               # pin passes through the plate bore into the seat opening
        pin = _cyl(r_pin, z_pin0, (L - 0.4 - t_h / 2) - z_pin0)   # riveted: runs half-way into the holder
        holder = holder.fuse(pin).clean()                    # pin is riveted into the holder: one part
        plate = plate.cut(_cyl(r_pin + 0.3, t_seat - 1, t_pl + 2)).clean()  # plate slides on the pin
        wire = max(0.5, 0.025 * d1)
        r_sp = min(r_pl - wire, max(r_pin + 1.2 + wire, 0.42 * r_pl))
        spring = _spring(r_sp, wire, t_seat + t_pl + 0.05, L - 0.4 - t_h - 0.05)
        parts = [("KSB_BOA_RVK_Body_CuZn40Pb2_DRAFT", body), ("KSB_BOA_RVK_Plate_198_DRAFT", plate),
                 ("KSB_BOA_RVK_Holder_732_GuidePin_563_DRAFT", holder), ("KSB_BOA_RVK_Spring_950_DRAFT", spring)]
    else:
        # Cast-iron body (p8 right): centring D at both faces, bulged to D3 between them, seat at do
        R3 = max(float(d["D3"] or Dc), Dc) / 2
        t_f = max(4.0, 0.10 * L); w = max(5.0, 0.06 * d1); t_seat = max(6.0, 0.12 * L)
        r_in = r1
        body = _revolve([(ro, 0), (R, 0), (R, t_f), (R3, 0.30 * L), (R3, 0.70 * L), (R, L - t_f), (R, L), (r_in, L),
                         (r_in, t_seat), (ro, t_seat)])
        # central guide: hub tube on three ribs at the outlet face
        r_hub = max(8.0, 0.09 * d1); r_bore = 0.55 * r_hub; h_hub = 0.55 * L; t_rib = max(4.0, 0.035 * d1)
        hub = _cyl(r_hub, L - h_hub, h_hub).cut(_cyl(r_bore, L - h_hub - 1, h_hub + 2))
        for a in (90, 210, 330):
            rib = cq.Workplane("XY").box(r_in - r_hub + 1.0, t_rib, 0.18 * L).val().translate(((r_in + r_hub) / 2 - 0.5, 0, L - 0.09 * L))
            hub = hub.fuse(rib.rotate((0, 0, 0), (0, 0, 1), a))
        body = body.fuse(hub.intersect(_cyl(r_in + 0.01, 0, L))).clean()
        # valve disc 350: conical disc on the seat with a stem guided in the hub bore
        r_d = ro + 0.55 * (r_in - ro); t_d = max(6.0, 0.08 * L)
        disc = _revolve([(0, t_seat), (r_d, t_seat), (r_d, t_seat + t_d), (r_hub * 1.6, t_seat + t_d + 0.18 * L), (0, t_seat + t_d + 0.18 * L)])
        z_stem0 = t_seat + t_d + 0.18 * L
        disc = disc.fuse(_cyl(r_bore - 0.3, z_stem0 - 0.5, (L - 0.5 * t_f) - z_stem0)).clean()
        wire = max(2.0, 0.02 * d1)
        r_sp = r_hub + 0.6 + wire / 2 + 0.6
        z_sp0, z_sp1 = t_seat + t_d + 0.18 * L, L - 0.18 * L        # around the hub, from the disc to the ribs
        parts = [("KSB_BOA_RVK_Body_ENGJL250_DRAFT", body), ("KSB_BOA_RVK_ValveDisc_350_DRAFT", disc)]
        if z_sp1 - z_sp0 > 4 * wire:
            parts.append(("KSB_BOA_RVK_Spring_950_DRAFT", _spring(r_sp, wire, z_sp0 + 0.05, z_sp1 - 0.05)))
    for name, sh in parts:
        if not sh.isValid() or len(sh.Solids()) != 1 or sh.Volume() <= 0:
            raise RuntimeError(f"KSB BOA-RVK DN{dn}: invalid solid {name}")
    return parts


def color(label: str):
    if "Spring" in label or "Holder" in label: return (0.74, 0.76, 0.78)
    if "Plate" in label: return (0.20, 0.20, 0.22)
    if "CuZn" in label: return (0.78, 0.60, 0.30)
    return (0.16, 0.32, 0.62)     # KSB blue-coated cast iron
