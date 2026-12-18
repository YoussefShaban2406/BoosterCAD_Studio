"""Honeywell PN16 brass check valve reconstruction from its dimensioned data sheet.

The published data control L/H/E/D, size, materials and an 8-item section/BOM.
The source does NOT publish individual internal part dimensions or a complete
casting CAD model.  Accordingly this is a detailed SECTION-DERIVED DRAFT model,
not a fabrication-qualified replacement.  Flow axis is local +Z; bonnet is +X.
"""
from __future__ import annotations

SOURCE = (
    "https://prod-edam.honeywell.com/content/dam/honeywell-edam/hbt/en-us/"
    "documents/literature-and-specs/datasheets/manual-valves-datasheets/"
    "BA-BMS-Brass-CheckValve-ProductDatasheet.pdf"
)
NOTICE = (
    "Honeywell Brass PN16: manufacturer L/H/E/D dimensions and 8-part material "
    "BOM modelled. The datasheet does not dimension the casting wall profile, "
    "disc/pin/plug details, individual seal cross-sections or exact thread variant; "
    "internal geometry is section-derived DRAFT and not for fabrication."
)

# DN: (inch, L, H, E, D, Honeywell SKU)
DIMENSIONS = {
    15: ("1/2", 46.0, 34.5, 10.5, 13.0, "V3-CHV-B150-B015N"),
    20: ("3/4", 56.0, 38.5, 13.5, 17.0, "V3-CHV-B150-B020N"),
    25: ("1", 63.5, 45.0, 14.5, 21.0, "V3-CHV-B150-B025N"),
    32: ("1 1/4", 67.5, 51.0, 14.0, 29.0, "V3-CHV-B150-B032N"),
    40: ("1 1/2", 82.0, 56.6, 17.0, 33.0, "V3-CHV-B150-B040N"),
    50: ("2", 94.0, 65.5, 19.0, 42.5, "V3-CHV-B150-B050N"),
}
MATERIALS = {
    "Body": "Forged brass", "Cap": "Forged brass", "Disc": "Forged brass",
    "Pin": "SS304", "Plug": "C38000 architectural bronze",
    "O-ring": "NBR", "Gasket": "NBR", "Washer ring": "PTFE",
}


def parameters(dn: int) -> dict:
    if int(dn) not in DIMENSIONS:
        raise ValueError(f"Honeywell Brass PN16 has manufacturer data for DN15-DN50 only; DN{dn} is unsupported")
    inch, L, H, E, D, sku = DIMENSIONS[int(dn)]
    return {
        "dn": int(dn), "thread_inch": inch, "L": L, "H": H, "E": E, "D": D,
        "sku": sku, "source": SOURCE, "model": "Honeywell Brass Check Valve PN16",
        "rating": "PN16 from 0-100 degC; water or non-corrosive liquid",
        "thread_description": "drawing calls out BSPP / BSPT / G (2x); the individual SKU thread variant is not separately specified",
        "materials": dict(MATERIALS), "geometry_status": "SECTION_DERIVED_DRAFT",
        "notice": NOTICE,
    }


def _cyl(radius: float, length: float, start, direction=(0, 0, 1)):
    import cadquery as cq
    return cq.Solid.makeCylinder(float(radius), float(length), cq.Vector(*start), cq.Vector(*direction))


def _ring(outer: float, inner: float, length: float, start, direction=(0, 0, 1)):
    import cadquery as cq
    axis = cq.Vector(*direction); base = cq.Vector(*start)
    return _cyl(outer, length, start, direction).cut(
        cq.Solid.makeCylinder(inner, length + 0.2, base - axis * 0.1, axis)
    ).clean()


def build(p: dict):
    import cadquery as cq
    dn = int(p["dn"])
    d = parameters(dn)
    L, H, E, D = d["L"], d["H"], d["E"], d["D"]

    # Envelope L and bonnet height H are exact manufacturer dimensions.
    # External transverse casting/hex sizes are inferred from the published section.
    body_r = max(D * 0.88, H * 0.36)
    end_r = max(D * 0.73, body_r * 0.72)
    end_len = min(E, L * 0.28)
    chamber_r = min(body_r * 0.78, D * 1.18)
    chamber_cz = L * 0.50

    # Forged-brass body: central cast chamber + two end connection bosses.
    body = _cyl(body_r, L - 2 * end_len, (0, 0, end_len))
    boss_af = end_r * 2.15  # transverse wrench/profile size is section-derived, not dimensioned
    for z0 in (0.0, L - end_len):
        boss = cq.Workplane("XY").polygon(6, boss_af / 0.866025403784).extrude(end_len).val().translate((0, 0, z0))
        body = body.fuse(boss)
    # Bonnet neck and top cap are kept as separate solids.
    bonnet_r = max(D * 0.42, 3.2)
    cap_h = max(4.0, D * 0.24)
    bonnet_start_x = body_r * 0.47
    bonnet_end_x = H - cap_h
    if bonnet_end_x <= bonnet_start_x:
        bonnet_end_x = bonnet_start_x + cap_h
    body = body.fuse(_cyl(bonnet_r, bonnet_end_x - bonnet_start_x,
                          (bonnet_start_x, 0, chamber_cz), (1, 0, 0)))
    # Flow bore and larger internal chamber; these are section-derived internal profiles.
    body = body.cut(_cyl(D / 2, L + 2, (0, 0, -1)))
    body = body.cut(cq.Solid.makeSphere(chamber_r, cq.Vector(0, 0, chamber_cz)))
    body = body.clean()

    # Forged-brass bonnet cap, scaled to the exact published top height H.
    cap = _cyl(bonnet_r * 1.08, cap_h, (bonnet_end_x, 0, chamber_cz), (1, 0, 0))
    cap = cap.fuse(cq.Workplane("YZ").polygon(6, bonnet_r * 2.3).extrude(cap_h * 0.22).val()
                   .translate((H - cap_h * 0.22, 0, chamber_cz)))
    cap = cap.cut(_cyl(max(1.2, D * 0.08), cap_h + 1,
                       (bonnet_end_x - 0.5, 0, chamber_cz), (1, 0, 0))).clean()

    # Swing disc, pivot pin, bronze plug and seals follow the manufacturer section/BOM.
    # Their individual dimensions are inferred from the section illustration.
    disc_r = D * 0.66
    disc_t = max(1.4, D * 0.10)
    disc_z = chamber_cz - disc_t / 2
    disc = _cyl(disc_r, disc_t, (0, 0, disc_z))
    disc = disc.rotate((0, 0, chamber_cz), (0, 1, chamber_cz), 13.0).clean()

    pin_r = max(1.0, D * 0.075)
    pin = _cyl(pin_r, body_r * 1.30, (-body_r * 0.65, 0, chamber_cz + disc_r * 0.68), (1, 0, 0))
    plug_r = max(2.2, D * 0.16)
    plug = cq.Workplane("XY").polygon(6, plug_r * 2.3).extrude(max(2.0, D * 0.16)).val()
    plug = plug.translate((0, -body_r * 0.72, chamber_cz - D * 0.35)).clean()

    seal_r = max(0.9, D * 0.035)
    o_ring = cq.Solid.makeTorus(bonnet_r * 0.82, seal_r).rotate((0, 0, 0), (0, 1, 0), 90)
    o_ring = o_ring.translate((bonnet_end_x - 0.5, 0, chamber_cz)).clean()
    gasket = _ring(bonnet_r * 1.12, bonnet_r * 0.72, max(0.6, D * 0.04),
                   (bonnet_start_x - 0.8, 0, chamber_cz), (1, 0, 0))
    washer = _ring(pin_r * 2.1, pin_r * 1.08, max(0.5, D * 0.035),
                   (-body_r * 0.68, 0, chamber_cz + disc_r * 0.68), (1, 0, 0))

    parts = [
        ("Honeywell_Body_Forged_Brass_DRAFT", body),
        ("Honeywell_Cap_Forged_Brass_DRAFT", cap),
        ("Honeywell_Disc_Forged_Brass_DRAFT", disc),
        ("Honeywell_Pin_SS304_DRAFT", pin),
        ("Honeywell_Plug_C38000_DRAFT", plug),
        ("Honeywell_ORing_NBR_DRAFT", o_ring),
        ("Honeywell_Gasket_NBR_DRAFT", gasket),
        ("Honeywell_WasherRing_PTFE_DRAFT", washer),
    ]
    for name, shape in parts:
        if not shape.isValid() or len(shape.Solids()) != 1 or shape.Volume() <= 0:
            raise RuntimeError(f"Honeywell DN{dn}: invalid component solid {name}")
    return parts


def color(label: str):
    text = label.lower()
    if "oring" in text or "gasket" in text: return (0.12, 0.12, 0.12)
    if "washerring" in text: return (0.88, 0.88, 0.78)
    if "pin" in text: return (0.72, 0.75, 0.78)
    if "plug" in text: return (0.68, 0.48, 0.25)
    if "disc" in text: return (0.76, 0.53, 0.25)
    return (0.78, 0.58, 0.28)
