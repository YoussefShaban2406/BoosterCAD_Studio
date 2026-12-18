#!/usr/bin/env python3
"""Create a source/status audit of every component exposed in BoosterCAD."""
from __future__ import annotations
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from boostercad.components.catalog import catalogue  # noqa: E402


def main() -> int:
    items = catalogue()
    entries = []
    for item in items:
        entries.append({
            "key": item.key,
            "title": item.title,
            "status": item.status,
            "standard_or_source": item.standard,
            "supported_sizes": list(item.sizes),
            "size_label": item.size_label,
            "builder_available": item.builder is not None,
            "parameters": [
                {"key": p.key, "label": p.label, "kind": p.kind, "required": p.required,
                 "default": p.default, "unit": p.unit, "choices": list(p.choices)}
                for p in item.params
            ],
            "evidence_note": item.note,
            "fabrication_release": False,
        })
    counts = Counter(row["status"] for row in entries)
    payload = {
        "audit_date": "2026-12-08",
        "project": "BoosterCAD Studio",
        "scope": "Every component exposed by boostercad.components.catalog.catalogue()",
        "release_policy": {
            "VERIFIED": "Standard-dimensional geometry only; not a complete fabrication approval or material certificate.",
            "DATASHEET": "Manufacturer dimensional table / OEM CAD based; remaining thread, material, tolerance, pressure or manufacturing qualifications are stated per item.",
            "USER-SUPPLIED": "Record entered from user-provided manufacturer data; requires independent source drawing review.",
            "DRAFT": "Coordination geometry only. Not for fabrication.",
            "INCOMPLETE": "Builder disabled. Geometry or source information is insufficient for a truthful product model.",
            "UNAVAILABLE": "No released builder or locally validated manufacturer CAD asset.",
            "fabrication_release": "No component in this audit is declared fully fabrication-released."
        },
        "status_counts": dict(counts),
        "component_count": len(entries),
        "components": entries,
    }
    out = ROOT / "engineering_data" / "component_release_audit.json"
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {out}")
    print(f"Components: {len(entries)}")
    for status, count in sorted(counts.items()):
        print(f"{status:14s} {count:2d}")
    for row in entries:
        print(f"{row['key']:28s} {row['status']:14s} builder={'yes' if row['builder_available'] else 'no'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
