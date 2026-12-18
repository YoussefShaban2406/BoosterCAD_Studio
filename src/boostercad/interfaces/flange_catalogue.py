"""Standards-separated flange-pattern catalogue.

A detected dimensional pattern is evidence for recognition only. It does not
certify flange type, pressure-temperature rating, facing, materials or a joint.
Reference-only and partial profiles can never be returned as exact matches.
"""
from __future__ import annotations
import json
from functools import lru_cache
from pathlib import Path
from boostercad.core import config


@lru_cache(maxsize=1)
def load_catalogue():
    path = config.ENGINEERING_DATA_DIR / "flange_standards.json"
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema_version") != 2 or not isinstance(data.get("profiles"), list):
        raise ValueError("Unsupported flange catalogue schema")
    return data


def profiles(standard=None):
    rows = load_catalogue()["profiles"]
    return [dict(r) for r in rows if standard is None or r.get("standard") == standard]


def available_standards():
    return [dict(s) for s in load_catalogue().get("standards", [])]


def match_flange_patterns(*, pcd_mm, hole_count, hole_dia_mm=None, od_mm=None,
                          dn=None, standard=None, pcd_tol=None, od_tol=None,
                          hole_tol=None):
    """Return ranked known patterns. Partial rows are candidates, never exact.

    Hole diameter is intentionally checked independently from PCD / bolt count;
    a 1 mm near-match is not silently promoted to a standard match.
    """
    cfg = load_catalogue(); tol = cfg.get("match_tolerances_mm", {})
    pcd_tol = float(tol.get("pcd", 1.5) if pcd_tol is None else pcd_tol)
    od_tol = float(tol.get("outside_diameter", 2.0) if od_tol is None else od_tol)
    # Keep nearby manufacturer patterns visible for review; never promote them
    # to exact matches when OD lies outside the strict tolerance.
    od_candidate_window = float(tol.get("outside_diameter_candidate_window", 25.0))
    hole_tol = float(tol.get("hole_diameter", 0.5) if hole_tol is None else hole_tol)
    pcd = float(pcd_mm); count = int(hole_count)
    hd = None if hole_dia_mm is None else float(hole_dia_mm)
    od = None if od_mm is None else float(od_mm)
    out = []
    for row in cfg["profiles"]:
        if standard and row.get("standard") != standard: continue
        if dn is not None and int(row.get("dn", -1)) != int(dn): continue
        rp = float(row["pcd_mm"]); ro = float(row["od_mm"])
        dp, do = abs(rp-pcd), (None if od is None else abs(ro-od))
        if dp > pcd_tol: continue
        if do is not None and do > od_candidate_window: continue
        issues = []
        if do is None:
            issues.append("measured flange outside diameter unavailable")
        elif do > od_tol:
            issues.append(f"flange outside diameter differs by {do:g} mm (strict tolerance {od_tol:g} mm)")
        if int(row["hole_count"]) != count:
            issues.append(f"hole count {count} vs catalogue {row['hole_count']}")
        rh = row.get("hole_dia_mm")
        if rh is None:
            issues.append("catalogue reference does not publish clearance-hole diameter")
        elif hd is None:
            issues.append("measured hole diameter unavailable")
        elif abs(float(rh)-hd) > hole_tol:
            issues.append(f"hole diameter {hd:g} mm vs catalogue {float(rh):g} mm")
        status = str(row.get("status", "UNKNOWN"))
        # Only primary-source engineering tables or manufacturer-published drilling
        # rows may be elevated to an exact *drilling-pattern* match. Secondary web
        # transcriptions remain review-only even when all numbers happen to agree.
        exact_source_statuses = {"SOURCE_TABLE", "MANUFACTURER_PUBLISHED_PATTERN_ONLY"}
        exact = not issues and status in exact_source_statuses and rh is not None and do is not None
        if exact:
            match_status = "EXACT_PATTERN"
        elif status.startswith("PARTIAL") or status in {
            "REFERENCE_REVIEW_REQUIRED", "SECONDARY_REFERENCE_REVIEW_REQUIRED",
            "NOT_YET_POPULATED", "GEOMETRY_ONLY"
        }:
            match_status = "PARTIAL_REFERENCE"
        else:
            match_status = "NEAR_PATTERN"
        out.append({
            "standard": row.get("standard"), "dn": row.get("dn"),
            "pressure_class": row.get("pressure_class"),
            "nps": row.get("nps"),
            "bolt_size_in": row.get("bolt_size_in"),
            "flange_type": row.get("flange_type"),
            "od_mm": ro, "pcd_mm": rp, "hole_count": int(row["hole_count"]),
            "hole_dia_mm": None if rh is None else float(rh),
            "measured_hole_dia_mm": hd,
            "bolt_thread": row.get("bolt_thread"),
            "thickness_mm": row.get("thickness_mm"), "facing": row.get("facing"),
            "source_status": status, "source": row.get("edition_or_source"),
            "match_status": match_status, "exact_drilling": bool(exact),
            "issues": issues, "pcd_delta_mm": round(dp, 4),
            "od_delta_mm": None if do is None else round(do, 4),
            "hole_dia_delta_mm": None if rh is None or hd is None else round(abs(float(rh)-hd), 4),
        })
    priority = {"EXACT_PATTERN": 0, "NEAR_PATTERN": 1, "PARTIAL_REFERENCE": 2}
    out.sort(key=lambda r: (priority[r["match_status"]], not r["exact_drilling"],
                           r["pcd_delta_mm"], r["od_delta_mm"] or 0.0,
                           r["standard"], r["pressure_class"]))
    return out
