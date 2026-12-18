"""Reusable interface check. DN/PN labels alone never imply compatibility."""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Interface:
    name: str
    dn: int
    standard: str | None = None       # e.g. "EN 1092-1"
    pressure_class: str | None = None # e.g. "PN16"
    facing: str | None = None         # e.g. "B1"
    pcd_mm: float | None = None
    hole_count: int | None = None
    hole_dia_mm: float | None = None
    bore_mm: float | None = None


@dataclass
class CompatibilityResult:
    ok: bool = True
    errors: list[str] = field(default_factory=list)
    unverified: list[str] = field(default_factory=list)


_STRICT = ("standard", "pressure_class", "facing")
_NUMERIC = (("pcd_mm", 0.5), ("hole_dia_mm", 0.5), ("bore_mm", 1.0))


def check_interfaces(a: Interface, b: Interface) -> CompatibilityResult:
    r = CompatibilityResult()
    if a.dn != b.dn:
        r.errors.append(f"DN mismatch: {a.name} DN{a.dn} vs {b.name} DN{b.dn}")
    for attr in _STRICT:
        va, vb = getattr(a, attr), getattr(b, attr)
        if va is None or vb is None:
            r.unverified.append(f"{attr} not specified on {a.name if va is None else b.name}")
        elif va != vb:
            r.errors.append(f"{attr} mismatch: {va} vs {vb}")
    if a.hole_count is not None and b.hole_count is not None and a.hole_count != b.hole_count:
        r.errors.append(f"bolt-hole count mismatch: {a.hole_count} vs {b.hole_count}")
    elif a.hole_count is None or b.hole_count is None:
        r.unverified.append("bolt-hole count not specified on both sides")
    for attr, tol in _NUMERIC:
        va, vb = getattr(a, attr), getattr(b, attr)
        if va is None or vb is None:
            r.unverified.append(f"{attr} not specified on both sides")
        elif abs(va - vb) > tol:
            r.errors.append(f"{attr} mismatch: {va} vs {vb} (tol {tol})")
    r.ok = not r.errors
    return r
