"""User-defined pump ports based on an exact manufacturer drawing.

The detector supplies geometric evidence only. The engineer records the connection
family, exact size/designation, source revision, and suction/delivery role explicitly.
Non-EN, sanitary, grooved, union, auto-coupling and proprietary ports are storable
as references but are not automatically assembly-compatible.
"""
from __future__ import annotations
import copy
import math
import re
import numpy as np
from boostercad.core.models import EngineeringError
from boostercad.geometry.primitives import CylFace, PlaneFace
from boostercad.interfaces.port_detection import (PortCandidate, _basis, _unit, load_flange_table, load_threads, port_from_plane)

KINDS = ("flange", "thread", "plain", "other_flange", "grooved", "sanitary", "union", "auto_coupling", "profile", "custom")
THREAD_STANDARDS = {
    "ISO 228-1 (BSPP)": "ISO 228-1",
    "ISO 7-1 (BSPT)": "ISO 7-1",
    "ASME B1.20.1 (NPT)": "ASME B1.20.1",
    "ISO 261 (Metric)": "ISO 261",
    "Manufacturer-specific / Other": "CUSTOM",
}
THREAD_SEAL_METHODS = (
    "Manufacturer drawing / specification",
    "Thread sealant / compound",
    "Gasket or face seal",
    "O-ring seal",
    "Metal-to-metal / taper interference",
    "Other (documented)",
)
HOLE_MODES = {"straddle": "holes straddle the horizontal/vertical axes (standard)", "on_axis": "a hole sits on the reference axis"}


def standard_hole_angles(n, mode="straddle"):
    base = 180.0 / n if mode == "straddle" else 0.0
    return [base + k * 360.0 / n for k in range(n)]


def available_pns(dn, table=None):
    table = table if table is not None else load_flange_table()
    return sorted({f["pn"] for f in table if f["dn"] == dn})


def build_manual_port(centre, normal, kind, dn, pn=None, thread=None, hole_mode="straddle", role=None,
                      flange_thickness_mm=None, ref_dir=None, table=None, threads=None,
                      thread_gender=None, thread_standard=None, seal_method=None, source_document=None,
                      interface_description=None, size_designation=None,
                      opening_width_mm=None, opening_height_mm=None) -> PortCandidate:
    if kind not in KINDS: raise EngineeringError(f"unknown connection kind '{kind}'")
    n = _unit(normal); u = _unit(ref_dir) if ref_dir is not None else _basis(n)[0]
    c = tuple(float(x) for x in centre); nt = tuple(float(x) for x in n)
    source_document = str(source_document or "").strip()
    if not source_document:
        raise EngineeringError("Enter the pump manufacturer drawing/datasheet document number and revision used to define this port.")
    if kind == "thread":
        threads = threads if threads is not None else load_threads()
        designation = str(thread or "").strip()
        standard = THREAD_STANDARDS.get(str(thread_standard or "").strip())
        if not designation:
            raise EngineeringError("Enter the exact thread designation shown on the pump manufacturer's drawing.")
        if standard is None:
            raise EngineeringError("Select the thread standard from the pump manufacturer's drawing.")
        if str(thread_gender or "").lower() not in ("male", "female"):
            raise EngineeringError("Select whether the pump port thread is male or female from the manufacturer drawing.")
        if seal_method not in THREAD_SEAL_METHODS:
            raise EngineeringError("Select the thread sealing method from the manufacturer specification.")
        t = next((x for x in threads if x["name"].replace(" ", "").upper() == designation.replace(" ", "").upper()), None) if standard == "ISO 228-1" else None
        if int(dn) <= 0:
            raise EngineeringError("Nominal DN must be positive and must come from the manufacturer drawing.")
        if standard == "ISO 228-1" and t is None:
            raise EngineeringError(f"'{designation}' is not an exact designation in the loaded ISO 228-1 (BSPP) thread table.")
        if standard == "ISO 7-1" and not re.fullmatch(r"(?:R|Rp|Rc)\s*\d+(?:\s+\d+/\d+)?", designation, re.IGNORECASE):
            raise EngineeringError("ISO 7-1 designation must be R, Rp or Rc followed by the nominal size shown in the drawing (example: R 1 1/2).")
        if standard == "ASME B1.20.1" and not re.fullmatch(r"(?:NPT\s*)?(?:\d+/\d+|\d+(?:\.\d+)?(?:\s+\d+/\d+)?)(?:\s*NPT)?", designation, re.IGNORECASE):
            raise EngineeringError("NPT designation must include a nominal size (example: 1/2 NPT).")
        if standard == "ISO 261" and not re.fullmatch(r"M\s*\d+(?:\s*[xX]\s*\d+(?:\.\d+)?)?", designation, re.IGNORECASE):
            raise EngineeringError("Metric thread designation must use the M-size form shown on the drawing (example: M20x1.5).")
        if standard == "ISO 228-1" and int(t["dn"]) != int(dn):
            raise EngineeringError(f"Thread {designation} is DN{t['dn']}, but the selected nominal port size is DN{dn}.")
        bore = float(t["minor"]) if t is not None else 0.0
        pc = PortCandidate(c, nt, 0.0, 0, 0.0, bore, None, c, kind="thread", thread=designation, thread_dn=int(dn), ref_dir=tuple(float(x) for x in u), source="manual")
        pc.thread_standard = standard
        pc.thread_gender = str(thread_gender).lower()
        pc.end_geometry = {"thread_standard": standard, "thread_gender": pc.thread_gender,
                           "thread_designation": designation, "connection_method": "threaded",
                           "seal_method": seal_method, "source_document": source_document,
                           "geometry_release": "USER-DEFINED / NOT GAUGE-VALIDATED"}
        pc.notes.append(f"user-defined {pc.thread_gender} {designation} thread ({standard}), nominal DN{dn}; sealing: {seal_method}; source drawing: {source_document}. Thread form, pitch, taper, engagement and mating fit remain unverified unless the cited manufacturer drawing is attached and checked.")
        pc.confirmed_dn = int(dn)
    elif kind not in ("flange", "plain"):
        description = str(interface_description or "").strip()
        if len(description) < 8:
            raise EngineeringError("Enter a precise interface description (at least 8 characters) from the manufacturer drawing, not a generic label such as 'grooved'.")
        if dn is not None and int(dn) <= 0:
            raise EngineeringError("Nominal DN, when supplied, must be positive.")
        try:
            width = None if opening_width_mm in (None, "") else float(opening_width_mm)
            height = None if opening_height_mm in (None, "") else float(opening_height_mm)
        except (TypeError, ValueError):
            raise EngineeringError("Non-circular opening width and height must be numeric millimetres.")
        if (width is None) != (height is None):
            raise EngineeringError("Enter both measured opening width and height, or leave both blank.")
        if width is not None and (not all(math.isfinite(v) for v in (width, height)) or min(width, height) <= 0):
            raise EngineeringError("Measured opening width and height must be finite positive dimensions in mm.")
        pc = PortCandidate(c, nt, 0.0, 0, 0.0, 0.0, None, c, kind=kind,
                           ref_dir=tuple(float(x) for x in u), source="manual")
        pc.confirmed_dn = int(dn) if dn is not None else None
        pc.opening_width_mm = width
        pc.opening_height_mm = height
        pc.end_geometry = {"connection_method": kind, "interface_description": description,
                           "size_designation": str(size_designation or "").strip(),
                           "opening_width_mm": width, "opening_height_mm": height,
                           "source_document": source_document,
                           "geometry_release": "USER-DEFINED REFERENCE ONLY / NOT PARAMETRICALLY MODELLED"}
        pc.notes.append(f"user-defined {kind} interface: {description}; manufacturer size: {size_designation or 'not stated'}; source drawing: {source_document}. Exact mating dimensions, sealing surfaces, retention details, pressure rating and assembly method must be verified from the cited OEM document. The current booster assembly generator does not build this connection family.")
    else:
        if dn is None or int(dn) <= 0:
            raise EngineeringError("Select the nominal DN from the exact pump manufacturer drawing.")
        if pn is None:
            raise EngineeringError("Select the flange pressure class from the exact pump drawing. PN16 is never assumed.")
        table = table if table is not None else load_flange_table()
        rows = [f for f in table if f["dn"] == dn and f["pn"] == pn]
        if not rows: raise EngineeringError(f"No verified {pn} flange for DN{dn} (available: {', '.join(available_pns(dn, table)) or 'none'}).")
        r = rows[0]
        pc = PortCandidate(c, nt, float(r["pcd"]), int(r["holes"]), float(r["hole_dia"]), float(dn), float(r["od"]), c, kind=kind,
                           ref_dir=tuple(float(x) for x in u), hole_angles_deg=standard_hole_angles(r["holes"], hole_mode), source="manual",
                           flange_thickness_mm=flange_thickness_mm)
        pc.nominal_matches = [{"dn": dn, "pn": pn, "exact_drilling": True, "issues": []}]
        pc.confirmed_dn = dn
        pc.end_geometry = {"connection_method": "flanged" if kind == "flange" else "welded_flange",
                           "standard": "EN 1092-1", "pressure_class": pn,
                           "hole_rotation": HOLE_MODES[hole_mode], "source_document": source_document,
                           "geometry_release": "USER-DEFINED / STANDARD DIMENSIONS; OEM PORT MATCH NOT VERIFIED"}
        pc.pressure_class = pn
        pc.notes.append(("user-defined flanged port" if kind == "flange" else "user-defined plain pipe end: an EN 1092-1 slip-on flange is welded on at the nozzle")
                        + f" DN{dn} {pn}; drilling from the EN 1092-1 table, hole rotation: {HOLE_MODES[hole_mode]}; source drawing: {source_document}. Confirm exact OEM nozzle interface and facing.")
    pc.score = 3; pc.role = role
    return pc


def _nearest_dn_by_od(od, pipes, tol=0.03):
    best = min(pipes, key=lambda p: abs(p.od_mm - od))
    return best.dn if abs(best.od_mm - od) <= tol * od else None


def derive_from_pick(desc, body_center, table=None, threads=None, pipes=None):
    """Return only measured pick location/direction plus candidate evidence.

    A cylindrical diameter is not proof of a thread or a pipe schedule. A planar
    annulus is not proof of a flange. Connection kind and dimensions are selected
    from the exact pump drawing in the Define Port dialog.
    """
    table = table if table is not None else load_flange_table()
    threads = threads if threads is not None else load_threads()
    bc = np.asarray(body_center, float)
    out = {"centre": None, "normal": None, "kind": None, "dn": None, "pn": None, "thread": None, "notes": []}
    if isinstance(desc, PlaneFace):
        n = _unit(desc.normal)
        if float(np.dot(np.asarray(desc.center) - bc, n)) < 0:
            n = -n
            out["notes"].append("direction normal was reversed to point away from the pump body; confirm against model coordinates")
        out["centre"], out["normal"] = tuple(float(x) for x in desc.center), tuple(float(x) for x in n)
        pc = port_from_plane(desc, bc, table, threads)
        if pc is not None:
            out["notes"].extend(pc.notes)
        if desc.outer_r is not None:
            out["notes"].append(f"measured planar circular-face OD: {2*desc.outer_r:.2f} mm")
        if desc.inner_r is not None:
            out["notes"].append(f"measured planar circular-opening diameter: {2*desc.inner_r:.2f} mm")
        out["notes"].append("connection type, standard, DN, pressure class and facing are not inferred from this face")
    elif isinstance(desc, CylFace):
        d = _unit(desc.axis)
        o = np.asarray(desc.origin, float)
        out_dir = d if float(np.dot(o - bc, d)) >= 0 else -d
        centre = o + out_dir * (desc.length / 2.0)
        out["centre"], out["normal"] = tuple(float(x) for x in centre), tuple(float(x) for x in out_dir)
        out["notes"].append(f"measured cylindrical surface diameter: {2*desc.radius:.2f} mm; axial length: {abs(desc.length):.2f} mm")
        out["notes"].append("cylindrical geometry alone cannot distinguish a port bore, thread, nozzle, shaft or casting feature; select from manufacturer drawing")
        out["notes"].append("mouth point is a geometric estimate from the selected cylinder; adjust X/Y/Z if needed")
    else:
        raise EngineeringError("Click a flat face or cylindrical surface associated with the pump connection.")
    return out


def confirm_port_candidate(candidate: PortCandidate, role: str, dn: int | None = None, *,
                           end_type: str = "detected", connection_method: str | None = None,
                           bore_id_mm: float | None = None, nozzle_od_mm: float | None = None,
                           wall_thickness_mm: float | None = None, thread_designation: str | None = None,
                           thread_gender: str | None = None, pressure_class: str | None = None) -> PortCandidate:
    """Apply the user's explicit connection decision to a detected geometric candidate.

    The bore diameter is never used to invent a thread designation or connection type.
    A smooth/unknown candidate must be explicitly confirmed as threaded or plain.
    """
    if role not in ("suction", "delivery"):
        raise EngineeringError("Select whether this connection is suction or delivery.")
    result = copy.deepcopy(candidate)
    result.role = role
    if dn is not None:
        dn = int(dn)
        if dn <= 0:
            raise EngineeringError("Nominal size must be a positive DN.")
        result.confirmed_dn = dn

    if end_type == "detected":
        if candidate.kind not in ("flange", "thread", "plain"):
            raise EngineeringError("Unknown smooth port geometry. Select Threaded or Plain explicitly.")
        if result.kind == "flange" and result.source == "custom_2hole":
            result.notes.append("custom two-hole pattern remains non-standard; pressure class and mating drawing require confirmation")
        return result

    if end_type == "plain":
        if connection_method not in ("butt_weld", "welded_flange"):
            raise EngineeringError("Please choose Direct butt-weld or Welded flange as the connection method.")
        try:
            bore = float(bore_id_mm); od = float(nozzle_od_mm); wall = float(wall_thickness_mm)
        except (TypeError, ValueError):
            raise EngineeringError("Enter the measured bore ID, nozzle OD and wall thickness.")
        if not all(math.isfinite(v) for v in (bore, od, wall)) or min(bore, od, wall) <= 0 or od <= bore:
            raise EngineeringError("Plain-end dimensions must be positive and the nozzle OD must exceed the bore ID.")
        if wall >= od/2 or abs((od-2*wall)-bore) > 0.25:
            raise EngineeringError("The entered ID, OD and wall thickness are inconsistent (OD - 2 x wall must equal ID).")
        if connection_method == "welded_flange" and not pressure_class:
            raise EngineeringError("Select a flange pressure class before confirming a welded flange.")
        result.kind = "plain"
        result.source = "manual"
        result.bore_dia_mm = bore
        result.flange_od_mm = od
        result.nozzle_od_mm = od
        result.wall_thickness_mm = wall
        result.pressure_class = pressure_class if connection_method == "welded_flange" else None
        result.end_geometry = {"weld_method": connection_method, "weld_end": "plain",
                               "pressure_class": result.pressure_class}
        result.notes.append(f"user-confirmed plain pipe end: OD {od:g} mm, ID {bore:g} mm, wall {wall:g} mm, method {connection_method}")
        return result

    if end_type == "thread":
        designation = str(thread_designation or "").strip()
        if not designation:
            raise EngineeringError("Select a thread designation from the manufacturer's drawing.")
        gender = str(thread_gender or "").strip().lower()
        if gender not in ("male", "female"):
            raise EngineeringError("Please select male or female thread gender.")
        if re.match(r"^(R|Rp)\s", designation, re.IGNORECASE):
            standard = "ISO 7-1"
        elif re.match(r"^G\s", designation, re.IGNORECASE):
            standard = "ISO 228-1"
        elif re.match(r"^NPT\s", designation, re.IGNORECASE):
            standard = "ASME B1.20.1"
        else:
            raise EngineeringError(f"Unsupported thread designation '{designation}'; enter a published R, Rp, G or NPT size.")
        result.kind = "thread"
        result.source = "manual"
        result.thread = designation
        result.thread_standard = standard
        result.thread_gender = gender
        result.thread_dn = dn
        result.end_geometry = {"connection_method": "threaded", "thread_standard": standard,
                               "thread_gender": gender, "thread_designation": designation}
        result.notes.append(f"user-confirmed {gender} {designation} thread ({standard}); verify mating thread and seal method")
        return result

    raise EngineeringError(f"Unknown port end type '{end_type}'.")
