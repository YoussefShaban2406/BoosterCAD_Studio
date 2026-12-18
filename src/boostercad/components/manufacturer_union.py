"""HECO VF.II female/female flat-seat union, using the manufacturer's STEP CAD.

No geometry is reconstructed. A size enters the exportable catalogue only after
its individual official HECO STEP file is cached and passes import/solid checks.
"""
from __future__ import annotations
from pathlib import Path


HECO_UNION_URL = (
    "https://www.heco.de/en/stainless-steel/threaded-fittings/unions/"
    "flat-seat/pn-20-iso-4144/f-f.html"
)
HECO_CATALOGUE_URL = (
    "https://www.heco.de/cms/fileadmin/user_upload/"
    "Catalogue_threaded_fittings_EN_03.25_web.pdf"
)

# DN: (nominal G thread, overall length L [mm], nut across-flats SW [mm],
# exact official HECO STEP download URL, official filename).
HECO_UNION_FF = {
    6: ("1/8", 31, 24, "https://www.heco.de/webservice/downloads/3287219/file/heco_VF-018-0II-I.step", "heco_VF-018-0II-I.step"),
    8: ("1/4", 34, 30, "https://www.heco.de/webservice/downloads/3287225/file/heco_VF-014-0II-I.step", "heco_VF-014-0II-I.step"),
    10: ("3/8", 37, 35, "https://www.heco.de/webservice/downloads/3287228/file/heco_VF-038-0II-I.step", "heco_VF-038-0II-I.step"),
    15: ("1/2", 40, 41, "https://www.heco.de/webservice/downloads/3150304/file/heco_VF-012-0II-I.step", "heco_VF-012-0II-I.step"),
    20: ("3/4", 45, 50, "https://www.heco.de/webservice/downloads/3150309/file/heco_VF-034-0II-I.step", "heco_VF-034-0II-I.step"),
    25: ("1", 50, 55, "https://www.heco.de/webservice/downloads/3742755/file/heco_VF-100-0II-I.step", "heco_VF-100-0II-I.step"),
    32: ("1 1/4", 54, 65, "https://www.heco.de/webservice/downloads/3150319/file/heco_VF-114-0II-I.step", "heco_VF-114-0II-I.step"),
    40: ("1 1/2", 58, 72, "https://www.heco.de/webservice/downloads/3150322/file/heco_VF-112-0II-I.step", "heco_VF-112-0II-I.step"),
    50: ("2", 65, 88, "https://www.heco.de/webservice/downloads/3737867/file/heco_VF-200-0II-I.step", "heco_VF-200-0II-I.step"),
    65: ("2 1/2", 75, 110, "https://www.heco.de/webservice/downloads/3150327/file/heco_VF-212-0II-I.step", "heco_VF-212-0II-I.step"),
    80: ("3", 83, 122, "https://www.heco.de/webservice/downloads/3150331/file/heco_VF-300-0II-I.step", "heco_VF-300-0II-I.step"),
    100: ("4", 110, 150, "https://www.heco.de/webservice/downloads/3150333/file/heco_VF-400-0II-I.step", "heco_VF-400-0II-I.step"),
}


def cache_dir() -> Path:
    from boostercad.core.config import ROOT_DIR
    return ROOT_DIR / "manufacturer_references" / "cad_cache" / "heco_union_ff"


def step_path(dn: int) -> Path:
    try:
        return cache_dir() / HECO_UNION_FF[int(dn)][4]
    except KeyError as exc:
        raise ValueError(f"HECO VF.II union is not published for DN{dn}") from exc


def cached_sizes() -> list[int]:
    return [dn for dn in HECO_UNION_FF if step_path(dn).is_file()]


def build_union_ff(dn: int, _values=None):
    """Import original HECO STEP; fail closed if missing or invalid."""
    import cadquery as cq

    path = step_path(dn)
    if not path.is_file():
        raise FileNotFoundError(
            f"HECO VF.II DN{dn} CAD is not cached. Run scripts/download_heco_union_ff.py first."
        )
    imported = cq.importers.importStep(str(path))
    shapes = imported.vals()
    if not shapes:
        raise ValueError(f"HECO STEP contains no importable shapes: {path.name}")
    parts = []
    for index, shape in enumerate(shapes, start=1):
        if not shape.isValid() or not shape.Solids():
            raise ValueError(f"HECO STEP contains invalid/non-solid geometry: {path.name}")
        parts.append((f"HECO_VFII_DN{dn}_Part{index}", shape))
    return parts
