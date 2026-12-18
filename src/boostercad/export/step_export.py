"""Transactional STEP export with round-trip verification and separate engineering status."""
from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

import cadquery as cq


def export_step(assembly, path):
    # Assembly.save is deprecated (FutureWarning) and will be removed; Assembly.export replaces it.
    writer = getattr(assembly, "export", None) or assembly.save
    writer(str(path), exportType="STEP")   # works for .step and .stp


def _is_reference(part):
    """Imported pump geometry is the user's reference CAD: exported as-is, never a reason to refuse export."""
    return getattr(part, "kind", None) == "pump"


def _solid_volume(shape):
    return sum(s.Volume() for s in shape.Solids())


def _temporary_path(target: Path, label: str) -> Path:
    return target.with_name(f".{target.stem}.{label}.{uuid.uuid4().hex}{target.suffix or '.step'}")


def _preflight_built(built):
    if not built:
        return [("ERROR", "no built solids supplied for STEP export")]
    findings = []
    for record in built:
        if len(record) != 3:
            findings.append(("ERROR", "built component record must contain (part, label, shape)"))
            continue
        part, _label, shape = record
        name = getattr(part, "name", "unnamed component")
        sev = "WARNING" if _is_reference(part) else "ERROR"
        try:
            if not shape.isValid():
                findings.append((sev, f"{name}: invalid CAD shape" + (" (imported pump STEP exported unchanged)" if sev == "WARNING" else "")))
            elif not shape.Solids():
                findings.append((sev, f"{name}: no solid geometry (surface/wire-only part)" + (" - imported pump surfaces exported unchanged" if sev == "WARNING" else "")))
        except Exception as exc:
            findings.append(("ERROR", f"{name}: CAD preflight failed: {exc!r}"))
    return findings


def export_booster(assembly, built, path):
    """Export to a temporary file, validate it, then atomically replace the target.

    Nested assembly export is attempted first. If the assembly writer produces an
    incomplete STEP, a validated flat compound is attempted. An invalid input or
    two failed export paths never replace an existing target file.
    Returns ``(mode, [(severity, text)])``.
    """
    target = Path(path)
    preflight = _preflight_built(built)
    if any(sev == "ERROR" for sev, _ in preflight):
        return "failed", preflight
    target.parent.mkdir(parents=True, exist_ok=True)
    findings = list(preflight)

    nested_temp = _temporary_path(target, "assembly")
    try:
        try:
            export_step(assembly, nested_temp)
            if not nested_temp.exists() or nested_temp.stat().st_size <= 2000:
                nested_result = [("ERROR", "nested assembly STEP is missing or too small")]
            else:
                nested_result = verify_export(nested_temp, built)
        except Exception as exc:
            nested_result = [("ERROR", f"assembly export failed: {exc!r}")]
        if not any(sev == "ERROR" for sev, _ in nested_result):
            os.replace(nested_temp, target)
            return "assembly", findings + nested_result
        findings.append(("WARNING", "Nested-assembly export was incomplete: " + "; ".join(
            msg for sev, msg in nested_result if sev == "ERROR"
        )))
    finally:
        nested_temp.unlink(missing_ok=True)

    flat_temp = _temporary_path(target, "flat")
    try:
        try:
            compound = cq.Compound.makeCompound([shape for _, _, shape in built])
            cq.exporters.export(cq.Workplane("XY").newObject([compound]), str(flat_temp), exportType="STEP")
            if not flat_temp.exists() or flat_temp.stat().st_size <= 2000:
                flat_result = [("ERROR", "flat compound STEP is missing or too small")]
            else:
                flat_result = verify_export(flat_temp, built)
        except Exception as exc:
            flat_result = [("ERROR", f"flat compound export failed: {exc!r}")]
        if any(sev == "ERROR" for sev, _ in flat_result):
            return "failed", findings + flat_result
        os.replace(flat_temp, target)
        findings.append(("WARNING", "Fallback: flat compound written (all solids present, assembly hierarchy and names NOT preserved)."))
        return "flat", findings + flat_result
    finally:
        flat_temp.unlink(missing_ok=True)


def verify_export(path, built, tol_rel=0.01):
    """Re-import the STEP and compare solid count, solid volume and overall bounds (all top-level objects)."""
    findings = []
    wp = cq.importers.importStep(str(path))
    objs = wp.vals()
    solids = [solid for obj in objs for solid in obj.Solids()]
    exp_solids = sum(len(shape.Solids()) for _, _, shape in built)
    if len(solids) != exp_solids:
        findings.append(("ERROR", f"re-import solid count {len(solids)} != exported {exp_solids}"))
    v_in = sum(solid.Volume() for solid in solids)
    v_out = sum(_solid_volume(shape) for _, _, shape in built)
    if v_out and abs(v_in - v_out) / v_out > tol_rel:
        # Invalid imported pump solids can change volume on a STEP round trip; the generated parts must not.
        sev = "WARNING" if any(_is_reference(p) and not sh.isValid() for p, _, sh in built) else "ERROR"
        findings.append((sev, f"re-import volume {v_in:.0f} vs expected {v_out:.0f}"))
    if not objs:
        return findings + [("ERROR", "re-import produced no shapes")]
    bb = cq.Compound.makeCompound(objs).BoundingBox()
    boxes = [shape.BoundingBox() for _, _, shape in built]
    lo = [min(b.xmin for b in boxes), min(b.ymin for b in boxes), min(b.zmin for b in boxes)]
    hi = [max(b.xmax for b in boxes), max(b.ymax for b in boxes), max(b.zmax for b in boxes)]
    for actual, expected, name in ((bb.xmin, lo[0], "xmin"), (bb.ymin, lo[1], "ymin"),
                                   (bb.zmin, lo[2], "zmin"), (bb.xmax, hi[0], "xmax"),
                                   (bb.ymax, hi[1], "ymax"), (bb.zmax, hi[2], "zmax")):
        if abs(actual - expected) > 0.5:
            findings.append(("ERROR", f"re-import bbox {name} {actual:.1f} != expected {expected:.1f}"))
    if not any(sev == "ERROR" for sev, _ in findings):
        findings.append(("INFO", f"STEP re-import OK: {len(solids)} valid solids, volume {v_in:.0f} mm3"))
    return findings


def write_export_report(path, mode, findings, *, engineering_status="NOT REVIEWED", engineering_findings=None):
    """Write an auditable report without conflating STEP integrity with engineering approval."""
    target = Path(path)
    cad_failed = any(severity == "ERROR" for severity, _ in findings)
    report = {
        "step_file": target.name,
        "export_mode": mode,
        "cad_integrity_status": "FAILED" if cad_failed or mode == "failed" else "PASSED",
        "cad_findings": [{"severity": severity, "message": message} for severity, message in findings],
        "engineering_review_status": str(engineering_status).upper(),
        "engineering_findings": list(engineering_findings or []),
        "manufacturing_readiness": "NOT DETERMINED BY STEP EXPORT",
    }
    report_path = target.with_suffix(target.suffix + ".review.json")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report_path
