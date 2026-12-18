#!/usr/bin/env python3
"""Download official HECO VF.II union STEP files and validate them with CadQuery.

Usage:
  python scripts/download_heco_union_ff.py --sizes all
  python scripts/download_heco_union_ff.py --sizes 15,20,25

Only official HECO download URLs are used. Files are written into the project's
manufacturer_references/cad_cache folder; no generated geometry is substituted.
"""
from __future__ import annotations
import argparse
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from boostercad.components.manufacturer_union import HECO_UNION_FF, cache_dir


def validate_step(path: Path, dn: int) -> None:
    data = path.read_bytes()
    if b"ISO-10303-21" not in data[:4096]:
        raise ValueError(f"Downloaded file is not a STEP exchange file: {path.name}")
    try:
        import cadquery as cq
    except ImportError as exc:
        raise RuntimeError("Run this script with the BoosterCAD CadQuery environment active.") from exc
    imported = cq.importers.importStep(str(path))
    shapes = imported.vals()
    solids = [solid for shape in shapes for solid in shape.Solids()]
    if not solids or any(not shape.isValid() for shape in shapes):
        raise ValueError(f"HECO DN{dn}: invalid or empty STEP geometry")
    # Check the catalogue length is represented on one bounding-box axis.
    nominal, length_mm, _sw, _url, _filename = HECO_UNION_FF[dn]
    compound = cq.Compound.makeCompound(shapes)
    bb = compound.BoundingBox()
    dims = (bb.xlen, bb.ylen, bb.zlen)
    if min(abs(d - length_mm) for d in dims) > 1.0:
        raise ValueError(
            f"HECO DN{dn} STEP does not show the published L={length_mm} mm dimension "
            f"on an axis (nearest={min(dims, key=lambda d: abs(d-length_mm)):.3f} mm)"
        )


def download(dn: int) -> Path:
    _g, _length, _sw, url, filename = HECO_UNION_FF[dn]
    destination_dir = cache_dir()
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / filename
    request = urllib.request.Request(url, headers={"User-Agent": "BoosterCAD-Studio/1.0"})
    with urllib.request.urlopen(request, timeout=45) as response:
        payload = response.read()
    if b"ISO-10303-21" not in payload[:4096]:
        raise ValueError(f"HECO response was not a STEP file for DN{dn}")
    with tempfile.NamedTemporaryFile(dir=destination_dir, suffix=".step.tmp", delete=False) as stream:
        temp_path = Path(stream.name)
        stream.write(payload)
    try:
        validate_step(temp_path, dn)
        temp_path.replace(destination)
    except Exception:
        temp_path.unlink(missing_ok=True)
        raise
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", default="all", help="all or comma-separated DN values, e.g. 15,20,25")
    args = parser.parse_args()
    if args.sizes.strip().lower() == "all":
        sizes = list(HECO_UNION_FF)
    else:
        try:
            sizes = sorted({int(value.strip()) for value in args.sizes.split(",") if value.strip()})
        except ValueError:
            parser.error("--sizes must be 'all' or comma-separated DN integers")
        unknown = sorted(set(sizes) - set(HECO_UNION_FF))
        if unknown:
            parser.error(f"Unsupported HECO VF.II DN sizes: {unknown}")
    failed = False
    for dn in sizes:
        try:
            path = download(dn)
            print(f"OK   DN{dn}: {path.relative_to(ROOT)}")
        except Exception as exc:
            failed = True
            print(f"FAIL DN{dn}: {exc}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
