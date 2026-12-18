"""Typed access to the verified fitting/valve tables in engineering_data/. Every accessor raises a clear EngineeringError
when a size is outside the verified range - the program never extrapolates or guesses."""
from __future__ import annotations
import json
from functools import lru_cache
from pathlib import Path
from boostercad.core import config
from boostercad.core.models import EngineeringError


@lru_cache(maxsize=None)
def _load(name):
    return json.loads(Path(config.ENGINEERING_DATA_DIR / name).read_text(encoding="utf-8"))


def _need(table, key, what, unit="DN"):
    k = str(key)
    if k not in table:
        have = sorted(table, key=lambda x: float(x))
        raise EngineeringError(f"{what}: no verified data for {unit}{k} (verified: {unit}{have[0]} to {unit}{have[-1]}: {', '.join(have)}).")
    return table[k]


def ftf(series, dn):
    t = _load("valve_face_to_face.json")["series"][series]
    return float(_need(t["L"], dn, f"face-to-face {series} ({t['use']})"))


def ftf_available(series, dn):
    return str(dn) in _load("valve_face_to_face.json")["series"][series]["L"]


def fitting(dn):
    for f in _load("fittings_asme_b16_9.json")["fittings"]:
        if f["dn"] == dn: return f
    raise EngineeringError(f"butt-weld fittings: no verified ASME B16.9 data for DN{dn}.")


def gasket(dn, pn):
    pn = "PN10" if pn.startswith("PN10") else ("PN16" if pn == "PN16" else pn.replace("/", ""))
    data = _load("gaskets_en1514_1.json")
    for g in data["gaskets"]:
        if g["dn"] == dn:
            if pn not in g["d2"]: raise EngineeringError(f"gasket EN 1514-1: no {pn} column.")
            return {"d1": float(g["d1"]), "d2": float(g["d2"][pn]), "t": float(data["thickness"]["value_mm"])}
    raise EngineeringError(f"gasket EN 1514-1: verified only DN10-DN1000 (DN{dn} requested).")


def strainer(dn, variant="A-PN16", screen_code="AUTO"):
    """ZETKAMA Fig.821 published option data, separated by material/pressure variant.

    The source publishes the body envelope and flange drilling. It does not publish
    complete flange thickness/facing geometry or a fully dimensioned casting model.
    """
    data = _load("y_strainers.json")
    dn = int(dn); variant = str(variant or data.get("legacy_default_variant", "A-PN16"))
    variants = data.get("variants", {})
    if variant not in variants:
        raise EngineeringError(f"ZETKAMA Fig.821: unknown material/pressure variant {variant!r}; available: {', '.join(variants)}.")
    v = dict(variants[variant])
    if dn not in [int(x) for x in v.get("available_dn", [])]:
        sizes = v.get("available_dn", [])
        raise EngineeringError(f"ZETKAMA Fig.821 {variant}: DN{dn} is not listed for this variant (available: DN{min(sizes)}-DN{max(sizes)}).")
    dim = dict(data["shared_dimensions"][str(dn)])
    pat = dict(data["flange_patterns"][f"{v['pressure_class']}:{dn}"])
    available_codes = v.get("screen_options", {})
    code = str(screen_code or "AUTO")
    if code == "AUTO":
        code = "50" if dn <= 50 else "49" if dn <= 80 else "43"
    if code not in available_codes or not isinstance(available_codes[code], list) or dn not in available_codes[code]:
        valid = [c for c, sizes in available_codes.items() if isinstance(sizes, list) and dn in sizes]
        raise EngineeringError(f"ZETKAMA Fig.821 {variant} DN{dn}: screen code {code} is unavailable (valid codes: {', '.join(valid)}).")
    # Screen code suffixes (-D epoxy / -H hydrogen) inherit the base mesh dimensions.
    base_code = code.split("-")[0]
    screen = dict(data["screens"].get(base_code, {}))
    if not screen:
        # Magnetic insert codes 63/69/70 map to the standard F15/F28/F45 screening aperture.
        magnetic_base = {"70": "50", "69": "49", "63": "43"}.get(base_code)
        screen = dict(data["screens"].get(magnetic_base, {})) if magnetic_base else {}
    if not screen:
        raise EngineeringError(f"ZETKAMA Fig.821: screen dimensions are not present for code {code}.")
    # Published catalogue standard screen dimensions are repeated for all available DNs.
    dim.update(screen_d=float(dim["screen_d"]), screen_len=float(dim["screen_len"]),
               mesh_mm=float(screen["mesh_mm"]), mesh_per_cm2=float(screen["mesh_per_cm2"]))
    pt = data.get("pressure_temperature", {}).get(variant)
    option_notes = []
    if code.endswith("-D"):
        option_notes.append("Epoxy-painted C variant; manufacturer catalogue limits maximum operating temperature to 80°C.")
    if code.endswith("-H"):
        option_notes.append("Hydrogen service screen code; confirm full product suitability and all wetted materials with manufacturer.")
    if base_code in ("63", "69", "70"):
        option_notes.append("Magnetic insert/filter option code; magnet assembly geometry and pressure-loss characteristics are not reconstructed in this CAD model.")
    return {**dim, **pat, "od": float(pat["od_mm"]), "pcd": float(pat["pcd_mm"]),
            "n": int(pat["hole_count"]), "hole_dia": float(pat["hole_dia_mm"]),
            "pn": v["pressure_class"], "mesh_mm": float(screen["mesh_mm"]),
            "mesh_per_cm2": float(screen["mesh_per_cm2"]),
            "variant_id": variant, "material_code": v["material_code"],
            "body_material": v["material"], "pressure_code": v["pressure_code"],
            "pressure_class": v["pressure_class"], "nominal_pressure_bar": int(v["pressure_class"].replace("PN", "")),
            "flange_standard": v["flange_standard"], "max_temperature_C": v["max_temperature_C"],
            "pressure_temperature": pt, "screen_code": code, "screen_designation": screen.get("designation"),
            "screen_status": "MANUFACTURER_PUBLISHED_MESH_DATA" if base_code in ("50", "49", "43", "44", "45", "46", "47", "48") else "CATALOGUE_SCREEN_FAMILY_CODE_REVIEW",
            "screen_option_notes": option_notes, "materials": dict(data.get("materials", {})), "source": data["source"],
            "source_edition": data["edition"], "face_thickness_status": "NOT_PUBLISHED_IN_FIG821_PATTERN_TABLE",
            "facing_status": "NOT_PUBLISHED_IN_FIG821_PATTERN_TABLE", "geometry_status": "DRAFT"}


def strainer_variants():
    return {k: dict(v) for k, v in _load("y_strainers.json").get("variants", {}).items()}


def strainer_sizes(variant="A-PN16"):
    v = strainer_variants().get(str(variant))
    if not v: raise EngineeringError(f"Unknown ZETKAMA Fig.821 variant {variant!r}.")
    return [int(x) for x in v.get("available_dn", [])]


def strainer_screen_codes(variant="A-PN16", dn=None):
    v = strainer_variants().get(str(variant))
    if not v: raise EngineeringError(f"Unknown ZETKAMA Fig.821 variant {variant!r}.")
    opts = v.get("screen_options", {})
    return [c for c, sizes in opts.items() if c == "AUTO" or (isinstance(sizes, list) and (dn is None or int(dn) in sizes))]



def flex_length(dn):
    from boostercad.components.tvn_v651 import dimensions
    return float(dimensions(dn)["BL"])


def vessel(litres):
    gws = _load("vessels_gws_pressurewave.json")["vessels"]
    if str(litres) in gws: return dict(gws[str(litres)])
    return dict(_need(_load("vessels_zilmet_vertical.json")["vessels"], litres, "pressure vessel", unit=""), family="Legacy Zilmet envelope", litres=int(litres))


def vessel_sizes():
    return sorted({int(k) for table in ("vessels_gws_pressurewave.json", "vessels_zilmet_vertical.json") for k in _load(table)["vessels"]})


def threaded(family, dn):
    return _need(_load("threaded_fittings.json")["families"][family]["data"], dn, f"threaded {family}")


def threaded_available(family, dn):
    return str(dn) in _load("threaded_fittings.json")["families"][family]["data"]


@lru_cache(maxsize=None)
def bolt_lengths():
    return tuple(_load("bolt_lengths.json")["lengths"])


def commercial_bolt_length(required):
    """Smallest standard bolt length >= required (ISO 4014 commercial lengths)."""
    for L in bolt_lengths():
        if L >= required: return float(L)
    raise EngineeringError(f"bolt length {required:.0f} mm exceeds the verified standard length list (max {bolt_lengths()[-1]}).")


def bfv_operator(dn):
    """Operator bounding envelope (H, K) for a wafer butterfly valve, or None when the datasheet has no value for this size."""
    return _load("butterfly_operator_envelope.json")["operator"].get(str(dn))
