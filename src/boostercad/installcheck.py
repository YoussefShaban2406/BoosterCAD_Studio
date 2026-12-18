"""Installation check, also for the installed exe:  BoosterCAD.exe --check <pump.step> <out_folder>

Runs the application's own path without the window: import the pump, identify suction/delivery (suction = the
flanged port with the larger bore), generate with every accessory, then Export STEP with its round-trip
verification. Writes check_result.json (and the STEP) into <out_folder>. Exit code 0 = passed.
"""
from __future__ import annotations
import json, sys, time, traceback
from pathlib import Path


def run_check(pump: str, out: str) -> int:
    out_dir = Path(out); out_dir.mkdir(parents=True, exist_ok=True)
    r = {"pump": str(pump), "frozen": bool(getattr(sys, "frozen", False)), "passed": False}
    try:
        from boostercad.core.config import ENGINEERING_DATA_DIR
        from boostercad.assembly import pipeline as pl
        from boostercad.assembly.options import BoosterOptions
        from boostercad.interfaces.workflow import prepare_selected_interface
        from boostercad.engineering.pipe_catalogue import PipeCatalogue
        from boostercad.export.step_export import export_booster
        r["engineering_data"] = str(ENGINEERING_DATA_DIR)
        t = time.perf_counter(); imp = pl.PumpImport(pump); r["import_s"] = round(time.perf_counter() - t, 1)
        flanged = sorted((i for i, p in enumerate(imp.ports) if p.hole_count >= 2 and p.pcd_mm > 0), key=lambda i: -imp.ports[i].bore_dia_mm)
        if len(flanged) < 2: raise RuntimeError("the check needs a pump with two flanged ports")
        si, di = flanged[:2]
        imp.orient(imp.guess_up(si, di)); cat = PipeCatalogue.load()
        s, d = prepare_selected_interface(imp.ports[si], cat), prepare_selected_interface(imp.ports[di], cat)
        s.role, d.role = "suction", "delivery"; s.confirmed_dn, d.confirmed_dn = s.detected_dn, d.detected_dn
        r["ports"] = f"suction P{si} DN{s.confirmed_dn}, delivery P{di} DN{d.confirmed_dn}"
        opts = BoosterOptions(suction_strainer=True, delivery_nrv=True, vessel_litres=24, flex_suction=True, flex_delivery=True)
        t = time.perf_counter(); plan, asm, built = pl.generate(imp, s, d, 40, 2, 1, opts); r["generate_s"] = round(time.perf_counter() - t, 1)
        r["solids"] = len(built); r["invalid"] = [lbl or p.name for p, lbl, sh in built if not sh.isValid()][:10]
        step = out_dir / "check_booster.step"
        t = time.perf_counter(); mode, res = export_booster(asm, built, step); r["export_s"] = round(time.perf_counter() - t, 1)
        r["export_mode"] = mode; r["export_findings"] = [f"[{sev}] {txt}" for sev, txt in res]
        r["step_mb"] = round(step.stat().st_size / 2**20, 1) if step.exists() else 0
        r["passed"] = step.exists() and not any(sev == "ERROR" for sev, _ in res) and not r["invalid"]
    except Exception:
        r["error"] = traceback.format_exc()
    (out_dir / "check_result.json").write_text(json.dumps(r, indent=2), encoding="utf-8")
    return 0 if r["passed"] else 1
