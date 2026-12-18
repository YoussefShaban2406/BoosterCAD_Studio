"""Run on a machine with CadQuery:  python scripts/diagnose_pump.py pump.stp [more.stp ...]
Prints units/solids/bounding box and flange-port candidates. Send the output back."""
import sys, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from boostercad.geometry import step_reader as sr
from boostercad.interfaces.port_detection import detect_ports

for p in sys.argv[1:]:
    print("=" * 70, "\n", p)
    try:
        wp = sr.import_step(p); solids = sr.solids_of(wp)
        print("solids:", len(solids))
        for i, s in enumerate(solids):
            bb = s.BoundingBox()
            print(f"  solid {i}: valid={s.isValid()} vol={s.Volume():.0f} "
                  f"bbox=({bb.xmin:.1f},{bb.ymin:.1f},{bb.zmin:.1f})-({bb.xmax:.1f},{bb.ymax:.1f},{bb.zmax:.1f}) "
                  f"size=({bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f})")
        allbb = wp.val().BoundingBox()
        print(f"overall size: {allbb.xlen:.1f} x {allbb.ylen:.1f} x {allbb.zlen:.1f} mm")
        cyls, planes = sr.extract_descriptors(solids)
        print(f"cylinders={len(cyls)} (holes={sum(c.is_hole for c in cyls)}) planes={len(planes)}")
        ports = detect_ports(cyls, planes)
        print("flange port candidates:", len(ports))
        for k, pc in enumerate(ports):
            print(f" [{k}] centre={tuple(round(x,1) for x in pc.center)} outward={tuple(round(x,2) for x in pc.outward_normal)}")
            print(f"     PCD={pc.pcd_mm:.1f} holes={pc.hole_count} x D{pc.hole_dia_mm:.1f} bore={pc.bore_dia_mm:.1f} OD={pc.flange_od_mm}")
            print("     nominal:", json.dumps(pc.nominal_matches), "notes:", pc.notes)
    except Exception as e:
        import traceback; traceback.print_exc()
