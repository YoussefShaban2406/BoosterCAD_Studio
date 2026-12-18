"""Manufacturer valve records: every dimension is typed in from the manufacturer's drawing. Nothing is defaulted."""
import json
from pathlib import Path
from boostercad.core.models import EngineeringError

COMMON = ("face_to_face_mm", "body_od_mm", "stem_dia_mm", "neck_dia_mm", "stem_axis_to_top_of_neck_mm", "disc_dia_mm", "disc_thickness_mm")
NORMAL = COMMON + ("stem_protrusion_mm",)
LEVER = NORMAL + ("stem_axis_to_top_of_lever_mm", "lever_length_mm", "lever_width_mm", "lever_thickness_mm")
FIELDS = {"disc": COMMON, "normal": NORMAL, "lever": LEVER, "gear": NORMAL}   # gear: shaft end only (gearbox modelled for GF 039 only)


def load_record(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def check_record(record, dn, config):
    r = (record.get("sizes") or {}).get(str(dn))
    if r is None:
        raise EngineeringError(f"Valve record '{record.get('model') or record.get('manufacturer') or '?'}' has no DN{dn} entry.")
    miss = [k for k in FIELDS[config] if r.get(k) in (None, "", 0)]
    if miss:
        raise EngineeringError(f"Valve record DN{dn} is missing {', '.join(miss)} (needed for the '{config}' option). Fill them from the manufacturer drawing.")
    return r


