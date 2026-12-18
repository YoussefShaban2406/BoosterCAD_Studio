"""Conservative manufacturer-datasheet matching for imported pump ports.

A family or nominal DN alone is not enough. Automatic role suggestions require
one unique port whose measured flange drilling and outside diameter match the
model-specific drawing. Threaded ports and equal-size ports remain manual until
an exact thread/interface geometry profile is available.
"""
from __future__ import annotations
import json
import re
from pathlib import Path
from boostercad.core import config


def load_sheets(path=None):
    path = path or (config.ENGINEERING_DATA_DIR / "pump_datasheets.json")
    return json.loads(Path(path).read_text(encoding="utf-8"))["pumps"]


def find_sheet(filename, sheets=None):
    sheets = sheets if sheets is not None else load_sheets()
    matches = [k for k in sheets if k.lower() in str(filename).lower()]
    if not matches:
        return None, None
    longest = max(len(k) for k in matches)
    best = [k for k in matches if len(k) == longest]
    return (best[0], sheets[best[0]]) if len(best) == 1 else (None, None)


def _parse_holes(value):
    """Parse explicit strings such as '4xD18'; reject compound/ambiguous text."""
    if not value:
        return None, None
    m = re.fullmatch(r"\s*(\d+)\s*[xX×]\s*[dD]\s*(\d+(?:\.\d+)?)\s*", str(value))
    return (int(m.group(1)), float(m.group(2))) if m else (None, None)


def _model_dimensions_match(port, spec):
    """Compare all manufacturer-published flange dimensions; DN alone is never proof."""
    count, hole_dia = _parse_holes(spec.get("holes"))
    required = (spec.get("dn"), spec.get("od"), spec.get("pcd"), count, hole_dia)
    if any(x is None for x in required):
        return False
    vals = (port.flange_od_mm, port.pcd_mm, port.hole_count, port.hole_dia_mm)
    if any(x is None for x in vals) or float(port.bore_dia_mm or 0) <= 0:
        return False
    return (abs(float(vals[0]) - float(spec["od"])) <= 0.5
            and abs(float(vals[1]) - float(spec["pcd"])) <= 0.5
            and int(vals[2]) == count
            and abs(float(vals[3]) - hole_dia) <= 0.25)


def _measured_match(port, spec):
    """Exact manufacturer/standard connection comparison; never match on DN alone."""
    if port.kind != "flange" or port.source == "face":
        return False
    if not _model_dimensions_match(port, spec):
        return False
    # Accept either an exact standard drilling profile or a model-specific
    # exact drawing marker created only after comparing every published value.
    return any(m.get("exact_drilling") for m in port.nominal_matches)


def assign_roles(ports, sheet):
    """-> (suction_index|None, delivery_index|None, message).

    Exact connection matches may suggest a role from a model-specific source;
    ambiguous or non-flanged ports are deliberately left for user selection.
    """
    if not sheet:
        return None, None, "No exact pump-model datasheet matched this STEP file; choose suction/delivery from the manufacturer's GA/section drawing."
    ds, dd = sheet["suction"], sheet["delivery"]
    if int(ds.get("dn", -1)) == int(dd.get("dn", -2)):
        return None, None, f"Datasheet {sheet.get('type','pump')}: both connections are DN{ds.get('dn')}; geometry cannot identify flow direction. {sheet.get('note','')}"

    def unique_match(spec):
        hits = [i for i, p in enumerate(ports) if _measured_match(p, spec)]
        return hits[0] if len(hits) == 1 else None

    s = unique_match(ds)
    d = unique_match(dd)
    msg = f"Model-specific drawing says suction DN{ds.get('dn')} / delivery DN{dd.get('dn')}. "
    if s is None or d is None or s == d:
        return None, None, msg + "No unique, complete measured drilling match for both ports; select each port from the drawing manually. " + sheet.get("note", "")
    return s, d, msg + f"Unique exact geometric matches found (P{s}, P{d}); confirm roles against the pump flow arrow / GA before continuing."
