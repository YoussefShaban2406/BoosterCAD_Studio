"""Export standalone components as STEP files.
  python scripts/export_components.py --list
  python scripts/export_components.py --item flange_slip_on --sizes 65 80 100 --out parts --set variant=PN16
  python scripts/export_components.py --item pipe --sizes 80 --set length=1000 --out parts
  python scripts/export_components.py --all-verified --out parts          (EVERY size of every verified component; --pipe-length 1000 --bolt-length 70)"""
import argparse, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from boostercad.components.catalog import catalogue, by_key

ap = argparse.ArgumentParser()
ap.add_argument("--list", action="store_true"); ap.add_argument("--item"); ap.add_argument("--sizes", nargs="*")
ap.add_argument("--set", nargs="*", default=[]); ap.add_argument("--out", default="components_out")
ap.add_argument("--all-verified", action="store_true"); ap.add_argument("--draft", action="store_true")
ap.add_argument("--pipe-length", default="1000"); ap.add_argument("--bolt-length", default="70")
a = ap.parse_args()
if a.list:
    for it in catalogue():
        print(f"{it.status:12} {it.key:16} {it.title:48} {it.size_label}: {it.sizes}  {it.note}")
    sys.exit(0)
from boostercad.export.component_export import export_batch
vals = dict(kv.split("=", 1) for kv in a.set)
targets = [it for it in catalogue() if it.status == "VERIFIED"] if a.all_verified else [by_key(a.item)]
for it in targets:
    vv = dict(vals)
    for p in it.params:
        if p.default is not None and p.key not in vv: vv[p.key] = p.default
        if p.key == "length" and "length" not in vv: vv["length"] = a.pipe_length if it.key == "pipe" else a.bolt_length
    ok, errs = export_batch(it, [type(it.sizes[0])(s) for s in a.sizes] if a.sizes else it.sizes, vv, a.out, a.draft)
    for _, m in ok: print("OK   ", m)
    for e in errs: print("ERROR", e)
