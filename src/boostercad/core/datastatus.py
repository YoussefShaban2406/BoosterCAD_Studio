"""Data verification status. Strict mode refuses unverified tables; DRAFT mode allows them but stamps the result."""
import json
from pathlib import Path
from boostercad.core import config
from boostercad.core.models import EngineeringError


class UnverifiedDataError(EngineeringError):
    pass


class VTable(dict):
    def __init__(self, name, data, verified, source):
        super().__init__(data); self.name, self.verified, self.source = name, verified, source


def load_components(path=None):
    path = path or (config.ENGINEERING_DATA_DIR / config.COMPONENTS_FILE)
    raw = json.loads(Path(path).read_text(encoding="utf-8"))["tables"]
    return {k: VTable(k, v["data"], v["verified"], v["source"]) for k, v in raw.items()}


def lookup(table, key, what, allow_unverified=False, used=None):
    """Value for DN/key from a VTable. Records every table touched in `used` (for the verification report)."""
    if used is not None: used[table.name] = (table.verified, table.source)
    if not table.verified and not allow_unverified:
        raise UnverifiedDataError(
            f"{what}: table '{table.name}' is not verified ({table.source}). Supply the real product dimension in Booster Options, "
            "or tick 'Allow unverified values (DRAFT - not for fabrication)'.")
    try:
        f = float(key); k = str(int(f)) if f == int(f) else str(key)
    except (TypeError, ValueError):
        k = str(key)
    if k not in table:
        raise EngineeringError(f"{what}: no data for {k} in '{table.name}' (have {sorted(table, key=lambda x: float(x) if x.replace('.','').isdigit() else 0)}).")
    return table[k]


def lookup_hole(table, hole_dia, what, allow_unverified=False, used=None, tol=0.6):
    """Bolt data for a measured bolt-hole diameter. Accepts the nearest tabulated clearance hole within +-tol mm
    (CAD holes are rarely exactly 14.000 / 18.000); refuses anything further away instead of guessing."""
    if used is not None: used[table.name] = (table.verified, table.source)
    if not table.verified and not allow_unverified:
        raise UnverifiedDataError(f"{what}: table '{table.name}' is not verified ({table.source}).")
    have = sorted(float(k) for k in table)
    near = min(have, key=lambda k: abs(k - float(hole_dia)))
    if abs(near - float(hole_dia)) > tol:
        raise EngineeringError(f"{what}: this port has {float(hole_dia):.1f} mm bolt holes; verified bolt data exists only for holes of "
                               + ", ".join(f"{k:g} mm ({table[str(int(k))]['thread']})" for k in have)
                               + ". Check the port (it may not be a flange) or choose a different port.")
    return table[str(int(near))]


def bolt_by_thread(table, thread):
    for v in table.values():
        if v["thread"] == thread: return v
    raise EngineeringError(f"No verified bolt data for {thread} (have: {', '.join(v['thread'] for v in table.values())}).")


def resolve_port_bolt(table, hole_dia, what, *, pattern_thread=None, override=None, used=None):
    """Resolve a flange fastener without making an unknown STEP pattern fatal.

    Returns ``(bolt_record_or_None, status, explanation)``.  The exact ISO 273
    clearance-hole lookup remains the only automatic VERIFIED route.  Matching
    a complete EN 1092-1 drilling pattern can provide a DRAFT candidate; other
    non-standard patterns can receive a geometric DRAFT candidate only when a
    published bolt record physically clears the measured hole and its published
    washer covers it.  If no candidate is defensible, the caller omits this
    joint's fasteners and continues generating the rest of the booster.
    """
    if used is not None:
        used[table.name] = (table.verified, table.source)
    if not table.verified:
        raise UnverifiedDataError(f"{what}: table '{table.name}' is not verified ({table.source}).")

    try:
        hd = float(hole_dia)
    except (TypeError, ValueError):
        hd = 0.0
    if not (hd > 0.0):
        return None, "NO_CANDIDATE", f"{what}: no valid measured through-hole diameter is available; flange geometry will be generated without fasteners."

    def fit(record, minimum_clearance=0.5, minimum_washer_overlap=4.0):
        clearance = hd - float(record["d"])
        return (clearance >= minimum_clearance
                and float(record["washer_od"]) >= hd + minimum_washer_overlap)

    if override:
        record = bolt_by_thread(table, override)
        if not fit(record):
            clearance = hd - float(record["d"])
            raise EngineeringError(
                f"{what}: selected {override} cannot pass through or is incompatible with the measured {hd:.1f} mm hole "
                f"(shank clearance {clearance:.1f} mm; washer OD {record['washer_od']:g} mm). "
                "Choose the manufacturer-specified thread or return to automatic DRAFT selection."
            )
        return dict(record), "USER_OVERRIDE", f"{what}: {override} selected by user; verify against the pump manufacturer's flange drawing."

    # 1) Exact ISO 273 medium-series clearance-hole match: verified table route.
    try:
        record = lookup_hole(table, hd, what, False, used, tol=0.6)
        if fit(record):
            return dict(record), "ISO273_EXACT", f"{what}: exact ISO 273 medium-series clearance-hole match."
    except EngineeringError:
        pass

    # 2) The complete measured geometry matched a published EN 1092-1 row.
    #    A small measured hole-diameter deviation is retained as DRAFT, never
    #    silently represented as an exact standard hole.
    if pattern_thread:
        try:
            record = bolt_by_thread(table, pattern_thread)
            if fit(record):
                return dict(record), "FLANGE_PATTERN_DRAFT", (
                    f"{what}: {pattern_thread} is a DRAFT candidate from the matched EN 1092-1 drilling pattern; "
                    "measured hole diameter is retained. Confirm the pump manufacturer's bolting."
                )
        except EngineeringError:
            pass

    # 3) Generic fallback for imported pumps from other manufacturers/standards.
    #    Select the largest published metric fastener that has at least 0.5 mm
    #    diametral clearance, no more than 5 mm diametral clearance, and a washer
    #    with at least 4 mm diametral coverage beyond the measured hole. This is
    #    explicitly a geometric layout candidate, not a standards inference.
    candidates = []
    for record in table.values():
        clearance = hd - float(record["d"])
        if 0.5 <= clearance <= 5.0 and fit(record):
            candidates.append((float(record["d"]), record))
    if candidates:
        record = max(candidates, key=lambda item: item[0])[1]
        return dict(record), "GEOMETRIC_DRAFT", (
            f"{what}: no verified flange/clearance-hole match. {record['thread']} is a provisional geometric DRAFT candidate "
            f"for the measured {hd:.1f} mm hole (shank clearance {hd-float(record['d']):.1f} mm); "
            "confirm thread, strength class, washer and mating flange from the manufacturer's drawing."
        )

    return None, "NO_CANDIDATE", (
        f"{what}: no published bolt record safely fits the measured {hd:.1f} mm hole with the available washer data. "
        "The booster layout will continue, but fasteners for this flange joint are omitted and must be specified from the pump drawing."
    )
