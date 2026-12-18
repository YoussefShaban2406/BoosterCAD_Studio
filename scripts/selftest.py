"""Self-test of the CAD parts + (optionally) the full pipeline on real pump STEP files.
Usage: python scripts/selftest.py [pump1.stp pump2.stp ...]   Writes selftest_report.txt"""
import sys, pathlib, traceback, io, contextlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
lines = []
def log(s): print(s); lines.append(s)
def step(name, fn):
    try:
        r = fn(); tag = "SKIP" if str(r).startswith("SKIPPED") else "PASS"
        log(f"{tag}  {name}" + (f" -> {r}" if r else "")); return True
    except Exception: log(f"FAIL  {name}\n" + traceback.format_exc()); return False

def components():
    import cadquery as cq
    from boostercad.assembly.planner import load_components
    from boostercad.components import valves, piping, hardware
    from boostercad.assembly import draft_defaults as DD
    comp = load_components(); ok = True
    for dn in (50, 65, 80, 100, 125, 150):
        for cfg in ("lever", "disc", "normal"):
            def f(dn=dn, cfg=cfg):
                from boostercad.components.catalog import build_gf039
                parts = build_gf039(dn,dict(config=cfg,angle=90)); bad = [l for l,s in parts if not s.isValid() or s.Volume()<=0]
                assert not bad, f"invalid: {bad}"
                return f"{len(parts)} solids"
            ok &= step(f"GF039 DRAFT butterfly DN{dn} {cfg}", f)
        def g(dn=dn):
            from boostercad.components import ksb_boa_rvk
            parts = ksb_boa_rvk.build(ksb_boa_rvk.parameters(dn))
            assert all(sh.isValid() for _, sh in parts)
            return f"{len(parts)} solids"
        ok &= step(f"KSB BOA-RVK check valve DN{dn} (DRAFT)", g)
    def sample():
        import cadquery as cq
        asm = cq.Assembly(name="valve_samples")
        for k, cfg in enumerate(("lever", "disc", "normal")):
            dn = 80
            from boostercad.components.catalog import build_gf039
            sub = cq.Assembly(name=f"DN80_{cfg}")
            for lbl, sh in build_gf039(dn,dict(config=cfg,angle=60)): sub.add(sh, name=lbl)
            asm.add(sub, name=f"DN80_{cfg}", loc=cq.Location(cq.Vector(k * 250, 0, 0)))
        out = ROOT / "selftest_valves.step"; asm.save(str(out), exportType="STEP"); return str(out)
    ok &= step("sample valve STEP (DN80 lever/disc/normal, 60 deg)", sample)
    def fl():
        s = piping.flange(dict(thick=18, od=185, bore=76.1, pcd=145, angles=[45, 135, 225, 315], hole_dia=18))
        assert s.isValid() and s.Volume() > 0
    ok &= step("flange", fl)
    def hw():
        for lbl, s in hardware.bolt_set(comp["bolts"]["18"], 70, 40): assert s.isValid(), lbl
    ok &= step("bolt set", hw)
    return ok

def pipeline(path):
    from boostercad.assembly import pipeline as pl
    from boostercad.assembly.options import BoosterOptions
    from boostercad.export.step_export import export_step, verify_export
    imp = pl.PumpImport(path)
    for l in imp.summary(): log("   " + l)
    if len(imp.ports) < 2: raise RuntimeError("fewer than 2 flange ports detected")
    from boostercad.interfaces.datasheet import assign_roles
    si, di, msg = assign_roles(imp.ports, imp.sheet); log("   " + msg)
    if si is None or di is None:          # headless test only: the app always asks the user
        good = [i for i, p in enumerate(imp.ports) if p.suggested_dn is not None and p.score >= 2]
        if len(good) < 2: return "SKIPPED: fewer than two ports with an identifiable standard size (the app would ask the user)"
        si, di = good[0], good[1]; log(f"   (test only) using the two best-scoring ports P{si}/P{di}")
    imp.orient(imp.guess_up(si, di)); log(f"   up-rotation applied: {imp.rotation}")
    s, d = imp.ports[si], imp.ports[di]
    for p in (s, d): p.confirmed_dn = p.suggested_dn
    threaded = s.kind == "thread" or d.kind == "thread"
    plan, asm, built = pl.generate(imp, s, d, 40.0, 2, 1, BoosterOptions())
    log(f"   generated {len(built)} solids from {len(plan.parts)} parts")
    out = ROOT / f"selftest_{pathlib.Path(path).stem}.step"
    from boostercad.export.step_export import export_booster
    mode, res = export_booster(asm, built, out); log(f"   export mode: {mode}")
    for sev, t in res: log(f"   [{sev}] {t}")

def new_components():
    import cadquery as cq
    from boostercad.components import piping, valves
    ok = True
    def flex():
        from boostercad.components.tvn_v651 import parameters, build
        p=parameters(80,length=150);parts=build(p)
        assert all(sh.isValid() and len(sh.Solids())==1 for _,sh in parts)
        assert abs(parts[1][1].BoundingBox().zlen-150)<.01
        return '5 solids; L 150 mm'
    ok &= step("TVN V651 DN80 rubber joint", flex)
    def blind():
        s = piping.flange(dict(thick=20, od=200, pcd=160, bore=0.0, angles=[22.5 + 45 * k for k in range(8)], hole_dia=18, rf_d=138, rf_f=3))
        assert s.isValid() and s.Volume() > 0; bb = s.BoundingBox(); assert abs(bb.zmax) < 1e-6 and abs(bb.zmin + 23) < 0.01, (bb.zmin, bb.zmax)
        return f"depth {-bb.zmin:.1f} (plate 20 + raised face 3)"
    ok &= step("raised-face blind flange", blind)
    def balls():
        from boostercad.components.catalog import build_ball_bsp,build_ball_flanged
        for shapes in (build_ball_bsp(50,{}),build_ball_flanged(25,{})):
            assert len(shapes)==10 and all(sh.isValid() for _,sh in shapes)
        return "10 solids each, threaded and flanged"
    ok &= step("Detailed ball valves",balls)
    def rec():
        r = dict(face_to_face_mm=46, body_od_mm=120, stem_dia_mm=12, neck_dia_mm=30, stem_axis_to_top_of_neck_mm=95, disc_dia_mm=78, disc_thickness_mm=12,
                 stem_protrusion_mm=20, stem_axis_to_top_of_lever_mm=150, lever_length_mm=260, lever_width_mm=25, lever_thickness_mm=6)   # TEST NUMBERS ONLY
        for cfg in ("disc", "normal", "lever"):
            parts = valves.butterfly_from_record(dict(record=r, config=cfg, angle=60, bore=81.5))
            assert all(sh.isValid() for _, sh in parts), cfg
        return "disc/normal/lever from a record"
    ok &= step("butterfly from manufacturer record", rec)
    return ok


def synthetic_booster():
    """Whole-booster build + STEP export WITHOUT a real pump: a plain box stands in for the pump (self-test only)."""
    import cadquery as cq
    from boostercad.assembly.builder import build_assembly
    from boostercad.assembly.options import BoosterOptions
    from boostercad.assembly.planner import PumpInfo, plan_booster, load_components
    from boostercad.engineering.pipe_catalogue import PipeCatalogue
    from boostercad.export.step_export import export_booster
    from boostercad.interfaces.port_detection import PortCandidate, load_flange_table
    from boostercad.validation import checks
    def port(c, n, ref, pcd, k, hd, bore, od, dn):
        p = PortCandidate(c, n, pcd, k, hd, bore, od, c, ref_dir=ref, hole_angles_deg=[45.0 + 360.0 * i / k for i in range(k)]); p.confirmed_dn = dn; return p
    s = port((0, 0, 0), (-1, 0, 0), (0, 1, 0), 160, 4, 18, 80, 200, 80); d = port((100, 0, 225), (0, 0, 1), (1, 0, 0), 145, 4, 18, 65, 185, 65)
    s25 = port((0, 0, 0), (-1, 0, 0), (0, 1, 0), 85, 4, 14, 25, 115, 25); d25 = port((100, 0, 225), (0, 0, 1), (1, 0, 0), 85, 4, 14, 25, 115, 25)
    box = cq.Workplane("XY").box(600, 272, 385).translate((300, 0, 32.5)).val()      # faces at the port planes (x=0, z=225)
    pump = PumpInfo("box", (0, -136, -160), (600, 136, 225)); ok = True
    runs = {"large default": (s, d, BoosterOptions()),
            "large everything": (s, d, BoosterOptions(flex_suction=True, flex_delivery=True, suction_strainer=True, isolation_valve_type="auto", vessel_litres=100)),
            "large ball+KSB check": (s, d, BoosterOptions(isolation_valve_type="ball", delivery_nrv=True, nrv_type="ksb")),
            "small flanged DN25": (s25, d25, BoosterOptions(suction_strainer=True))}
    for name, (ps, pd, opt) in runs.items():
        def f(name=name, opt=opt, ps=ps, pd=pd):
            plan = plan_booster(pump, ps, pd, 40, 2, 1, PipeCatalogue.load(), load_flange_table(), load_components(), opt)
            asm, built = build_assembly(plan, box)
            out = ROOT / f"selftest_booster_{name.replace(' ', '_').replace('+', '_')}.step"
            mode, res = export_booster(asm, built, out)
            bad = [t for sev, t in res if sev == "ERROR"]
            for sev, t in res: log(f"      [{sev}] {t}")
            geo = checks.check_geometry(built)
            for fd in geo:
                if fd.severity != "INFO": log(f"      {fd}")
            assert mode == "assembly", f"fell back to {mode} export"
            assert not bad, "; ".join(bad)
            geo_errors = [str(x) for x in geo if x.severity == "ERROR"]
            assert not geo_errors, f"{len(geo_errors)} geometry errors; STEP export succeeded but engineering validation failed"
            return f"{len(built)} solids, export mode '{mode}', no geometry errors"
        ok &= step(f"synthetic booster [{name}]", f)
    return ok


def manual_port_boosters():
    """Boosters around USER-DEFINED ports (no flange needed on the pump): threaded ports and plain pipe ends. Box stands in for the pump."""
    import cadquery as cq
    from boostercad.assembly.builder import build_assembly
    from boostercad.assembly.options import BoosterOptions
    from boostercad.assembly.planner import PumpInfo, plan_booster, load_components
    from boostercad.engineering.pipe_catalogue import PipeCatalogue
    from boostercad.export.step_export import export_booster
    from boostercad.interfaces.manual_port import build_manual_port
    from boostercad.interfaces.port_detection import load_flange_table
    box = cq.Workplane("XY").box(600, 272, 385).translate((300, 0, 32.5)).val()
    pump = PumpInfo("box", (0, -136, -160), (600, 136, 225)); ok = True
    cases = {"threaded G2 / G1.5": (("thread", 50, None), ("thread", 40, None)), "plain pipe ends DN80 / DN65": (("plain", 80, "PN16"), ("plain", 65, "PN16")),
             "plugged flanges DN100 / DN80": (("flange", 100, "PN16"), ("flange", 80, "PN16"))}
    for name, (sk, dk) in cases.items():
        def f(sk=sk, dk=dk, name=name):
            s = build_manual_port((0, 0, 0), (-1, 0, 0), sk[0], sk[1], sk[2] or "PN16", role="suction", ref_dir=(0, 1, 0))
            d = build_manual_port((100, 0, 225), (0, 0, 1), dk[0], dk[1], dk[2] or "PN16", role="delivery", ref_dir=(1, 0, 0))
            plan = plan_booster(pump, s, d, 15 if sk[0] == "thread" else 60, 1, 1, PipeCatalogue.load(), load_flange_table(), load_components(), BoosterOptions())
            asm, built = build_assembly(plan, box)
            out = ROOT / f"selftest_manual_{name.split()[0]}.step"
            mode, res = export_booster(asm, built, out)
            bad = [t for sev, t in res if sev == "ERROR"]
            assert mode == "assembly" and not bad, f"{mode} {bad}"
            return f"{len(built)} solids, export '{mode}'"
        ok &= step(f"booster around user-defined ports [{name}]", f)
    return ok


def catalogue_exports():
    from boostercad.components.catalog import catalogue
    from boostercad.export.component_export import export_batch
    out = ROOT / "selftest_parts"; ok = True
    for it in catalogue():
        if it.status not in ("VERIFIED", "DATASHEET"): continue
        vals = {p.key: (p.default if p.default is not None else (1000 if p.key == "length" else 0)) for p in it.params}
        if it.key == "bolt_hex": vals["length"] = 70
        sizes = it.sizes[:3] + it.sizes[-1:] if len(it.sizes) > 4 else it.sizes
        def f(it=it, vals=vals, sizes=sizes):
            good, errs = export_batch(it, sizes, vals, out)
            if errs: raise RuntimeError("; ".join(errs))
            return f"{len(good)} files"
        ok &= step(f"export {it.key}", f)
    return ok


if __name__ == "__main__":
    step("import cadquery", lambda: __import__("cadquery").__version__)
    components()
    new_components()
    catalogue_exports()
    synthetic_booster()
    manual_port_boosters()
    for p in sys.argv[1:]:
        if pathlib.Path(p).name.startswith('selftest_'): continue
        step(f"pipeline {p}", lambda p=p: pipeline(p))
    (ROOT / "selftest_report.txt").write_text("\n".join(lines), encoding="utf-8")
    log("\nReport written to selftest_report.txt")
    sys.exit(1 if any(line.startswith("FAIL  ") for line in lines) else 0)
