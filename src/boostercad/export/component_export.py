"""Export single components (or batches of sizes) as STEP files."""
from __future__ import annotations
import re
from pathlib import Path
from boostercad.core.models import EngineeringError
from boostercad.components.catalog import Item


def _safe(s):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", str(s)).strip("_")


def file_name(item: Item, size, values, ext="stp"):
    tag = "".join(f"_{_safe(values[p.key])}" for p in item.params if p.kind != "file" and p.key in values)
    pre = {"DRAFT": "DRAFT_", "DATASHEET": "DATASHEET_", "USER-SUPPLIED": "USER_REVIEW_",
           "VERIFIED": "STANDARD_DIM_", "INCOMPLETE": "BLOCKED_", "UNAVAILABLE": "BLOCKED_"}.get(item.status, "REVIEW_")
    return f"{pre}{item.key}_{item.size_label}{size}{tag}.{ext}"


def check_values(item, values):
    miss = [p.label for p in item.params if p.required and values.get(p.key) in (None, "", 0, 0.0)]
    if miss: raise EngineeringError(f"{item.title}: enter {', '.join(miss)}")


def export_component(item: Item, size, values, out_dir, allow_draft=False, ext="stp"):
    """Writes one STEP file and re-imports it to check the solid count. Returns (path, message)."""
    import cadquery as cq
    if item.status in ("UNAVAILABLE", "INCOMPLETE"): raise EngineeringError(item.note)
    if item.status in ("DRAFT", "DATASHEET", "USER-SUPPLIED") and not allow_draft:
        raise EngineeringError(f"{item.title} is {item.status} review/coordination geometry, not fabrication-released; tick 'Allow DRAFT items' only to export a review model.")
    if item.builder is None:
        raise EngineeringError(f"{item.title}: no geometry builder is released. {item.note}")
    check_values(item, values)
    parts = item.builder(size, values)
    if not parts:
        raise EngineeringError(f"{item.title}: geometry builder returned no parts; export blocked.")
    name = file_name(item, size, values, ext)
    asm = cq.Assembly(name=name.rsplit(".", 1)[0])
    for i, (lbl, sh) in enumerate(parts):
        if not sh.isValid(): raise EngineeringError(f"{item.title} {size}: part '{lbl or 'body'}' is not a valid solid")
        if lbl.startswith("GWS_"):
            from boostercad.components.gws_vessel import color
            asm.add(sh, name=f"{lbl}_{i+1}", color=cq.Color(*color(lbl)))
        elif lbl.startswith("V651_"):
            from boostercad.components.tvn_v651 import color
            asm.add(sh, name=f"{lbl}_{i+1}", color=cq.Color(*color(lbl)))
        elif lbl.startswith("GF039_"):
            from boostercad.components.gf_butterfly import color
            asm.add(sh, name=f"{lbl}_{i+1}", color=cq.Color(*color(lbl)))
        elif lbl.startswith("Z821_"):
            from boostercad.components.zetkama_strainer import color
            asm.add(sh, name=f"{lbl}_{i+1}", color=cq.Color(*color(lbl)))
        elif lbl.startswith("SOCLA_"):
            from boostercad.components.socla_check import color
            asm.add(sh, name=f"{lbl}_{i+1}", color=cq.Color(*color(lbl)))
        elif lbl.startswith("Y192_"):
            from boostercad.components.strainer_192 import color
            asm.add(sh, name=f"{lbl}_{i+1}", color=cq.Color(*color(lbl)))
        elif lbl.startswith("BV_"):
            from boostercad.components.ball_detail import color
            asm.add(sh, name=f"{lbl}_{i+1}", color=cq.Color(*color(lbl)))
        else:
            asm.add(sh, name=f"{lbl or 'Part'}_{i+1}")
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True); path = out / name
    from boostercad.export.step_export import export_step
    export_step(asm, path)
    solids = [s for o in cq.importers.importStep(str(path)).vals() for s in o.Solids()]
    exp = sum(len(sh.Solids()) for _, sh in parts)
    if len(solids) != exp: raise EngineeringError(f"{name}: re-import found {len(solids)} solids, expected {exp}")
    status_messages = {
        "VERIFIED": "standard-dimensioned geometry only; dimensional/solid validation is not a complete fabrication release",
        "DATASHEET": "manufacturer table reconstruction; thread gauge/tolerances/material certification and production validation remain open",
        "USER-SUPPLIED": "based on user-entered manufacturer record; independent drawing review and approval remain required",
        "DRAFT": "coordination geometry only; NOT FOR FABRICATION",
    }
    return path, f"{name}: {len(solids)} solid(s) re-imported. STATUS={item.status}. {status_messages.get(item.status, 'engineering review required; not fabrication-released')}"


def export_batch(item, sizes, values, out_dir, allow_draft=False, ext="stp"):
    ok, errs = [], []
    for sz in sizes:
        try: ok.append(export_component(item, sz, values, out_dir, allow_draft, ext))
        except Exception as e: errs.append(f"{item.key} {item.size_label}{sz}: {e}")
    return ok, errs
