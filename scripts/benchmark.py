"""Performance benchmark: import, generate, 3D view build, offscreen render, STEP export, clash review, peak RAM.

usage: python scripts/benchmark.py <case> <out.json> [pump.step]
  case = bundled  -> pumps/Pump_1_extracted.step, DN80/65, 2+1 pumps, 40 m3/h, all accessories
  case = nb       -> a Grundfos NB pump STEP (3rd argument), 2+1 pumps, 800 m3/h, all accessories
Each case runs in its own process so the peak working set belongs to that case.
The view phase uses the application's own viewer code (whatever ui.app / ui.viewer provides).
"""
import sys, os, time, json, ctypes, ctypes.wintypes
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def peak_mb():
    class PMC(ctypes.Structure):
        _fields_ = [("cb", ctypes.wintypes.DWORD), ("PageFaultCount", ctypes.wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
    c = PMC(); c.cb = ctypes.sizeof(PMC)
    k32, psapi = ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
    k32.GetCurrentProcess.restype = ctypes.wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [ctypes.wintypes.HANDLE, ctypes.POINTER(PMC), ctypes.wintypes.DWORD]
    if not psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb): raise OSError("GetProcessMemoryInfo failed")
    return round(c.PeakWorkingSetSize / 2**20), round(c.WorkingSetSize / 2**20)


def main():
    case, out = sys.argv[1], Path(sys.argv[2])
    from PySide6 import QtWidgets
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    import vtk
    from boostercad.assembly import pipeline as pl
    from boostercad.assembly.options import BoosterOptions
    from boostercad.interfaces.workflow import prepare_selected_interface
    from boostercad.engineering.pipe_catalogue import PipeCatalogue
    r = {"case": case}
    t = time.perf_counter()
    if case == "bundled":
        imp = pl.PumpImport(ROOT / "pumps" / "Pump_1_extracted.step")
        r["import_s"] = time.perf_counter() - t
        s = next(p for p in imp.ports if abs((p.pcd_mm or 0) - 160) < .5); d = next(p for p in imp.ports if abs((p.pcd_mm or 0) - 145) < .5)
        s.confirmed_dn, d.confirmed_dn = 80, 65; flow = 40
    else:
        imp = pl.PumpImport(sys.argv[3])
        r["import_s"] = time.perf_counter() - t
        cat = PipeCatalogue.load(); imp.orient(imp.guess_up(0, 1))
        s = prepare_selected_interface(imp.ports[0], cat); d = prepare_selected_interface(imp.ports[1], cat)
        s.role, d.role = "suction", "delivery"; s.confirmed_dn, d.confirmed_dn = s.detected_dn, d.detected_dn; flow = 800
    opts = BoosterOptions(suction_strainer=True, delivery_nrv=True, vessel_litres=24, flex_suction=True, flex_delivery=True)
    t = time.perf_counter(); plan, asm, built = pl.generate(imp, s, d, flow, 2, 1, opts); r["generate_s"] = time.perf_counter() - t
    r["solids"] = len(built)
    # 3D view build: the application's own mesh/actor code
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.SetSize(1600, 1000); ren = vtk.vtkRenderer(); rw.AddRenderer(ren)
    t = time.perf_counter()
    from boostercad.ui import app as A
    try:
        from boostercad.ui import viewer as V                      # after the viewer rework
        scene = V.SceneBuilder(ren); scene.build(built); r["view_actors"] = scene.actor_count; r["view_triangles"] = scene.triangle_count
    except ImportError:
        from boostercad.assembly.builder import COLORS
        tris = 0; n = 0
        for part, lbl, sh in built:                                 # same calls as MainWindow._show_assembly
            tol = 2.0 if part.kind == "pump" else 0.15 if part.kind in ("bfv", "bsp_ball") or (part.kind == "flanged_valve" and part.params.get("role") == "ball") else 0.5
            pd = A.MainWindow._poly(None, sh, tol); tris += pd.GetNumberOfPolys()
            m = vtk.vtkPolyDataMapper(); m.SetInputData(pd); a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*A.part_color(part, COLORS, lbl)); ren.AddActor(a); n += 1
        r["view_actors"] = n; r["view_triangles"] = tris
    r["view_build_s"] = time.perf_counter() - t
    ren.ResetCamera()
    t = time.perf_counter(); rw.Render(); r["first_render_s"] = time.perf_counter() - t
    cam = ren.GetActiveCamera(); t = time.perf_counter()
    for _ in range(36): cam.Azimuth(10); rw.Render()
    r["orbit_36_frames_s"] = time.perf_counter() - t; r["orbit_fps"] = 36 / r["orbit_36_frames_s"]
    r["opengl"] = (rw.ReportCapabilities() or "").splitlines()[:3]
    r["peak_mb_after_view"], _ = peak_mb()
    from boostercad.export.step_export import export_booster
    step = out.with_suffix(".step")
    t = time.perf_counter(); mode, res = export_booster(asm, built, step); r["export_s"] = time.perf_counter() - t
    r["step_mb"] = round(step.stat().st_size / 2**20, 1); r["export_mode"] = mode
    if not os.environ.get("BENCH_SKIP_REVIEW"):     # the review alone can take 30 min on the original code
        from boostercad.validation.review import interference_review, status
        t = time.perf_counter(); f = interference_review(plan, built); r["review_s"] = time.perf_counter() - t; r["review_status"] = status(f)
        r["review_errors"] = [x.text[:160] for x in f if x.severity == "ERROR"][:8]; r["review_findings"] = len(f)
    r["peak_mb"], r["end_mb"] = peak_mb()
    r = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()}
    out.write_text(json.dumps(r, indent=2), encoding="utf-8"); print(json.dumps(r, indent=2))
    try: step.unlink()
    except OSError: pass


if __name__ == "__main__":
    main()
