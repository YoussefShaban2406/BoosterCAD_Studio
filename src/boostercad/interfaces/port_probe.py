"""Hover / click port probing: "what port is under the cursor?" (pure geometry - no VTK, no Qt, fully testable).

The viewer picks a surface point and the B-rep face under the cursor; this module turns them into a port:
  1. the point lies in the mouth region of an already detected/defined port (flanged, threaded, tapped opening, spigot) -> that port;
  2. the face is a flat face with circular openings and the point is near one -> that opening (a tapped port that was not auto-detected);
  3. (click only) any other plane / cylinder -> the existing face-click suggestion (`manual_port.derive_from_pick`).
Every result carries a SUGGESTION dict in the format of `derive_from_pick`, so the Define Port window opens pre-filled and the
user only confirms (and chooses suction/delivery). Nothing here decides the hydraulic role or the pressure class.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np
from boostercad.geometry.primitives import PlaneFace, CylFace
from boostercad.interfaces.port_detection import _unit
from boostercad.interfaces.role_hint import role_hint

HOVER_MARGIN_MM = 3.0          # pick tolerance around a port's mouth
OPENING_REACH_MM = 8.0         # how far outside an opening's edge a click still selects it
KIND_NAMES = {"flange": "Measured standard flange pattern", "thread": "User-confirmed threaded port", "plain": "User-confirmed plain pipe end",
              "flange_candidate": "Unclassified flange-like geometry", "thread_candidate": "Possible threaded opening (diameter only)",
              "plain_candidate": "Possible pipe/nozzle stub", "unclassified": "Unclassified opening",
              "profile_candidate": "Non-circular opening candidate"}


@dataclass
class Probe:
    centre: tuple
    normal: tuple
    radius: float                    # radius of the highlight ring (mm)
    label: str                       # text for the tooltip / diagnostics
    suggestion: dict                 # derive_from_pick format: centre, normal, kind, dn, pn, thread, notes
    port_index: int | None = None    # index into the pump's port list when an existing port was hit
    notes: list = field(default_factory=list)


def region_of(port):
    """(centre, unit outward normal, highlight/hit radius, depth behind the mouth) of a port."""
    n = _unit(port.outward_normal); c = np.asarray(port.center, float)
    if port.kind in ("flange", "flange_candidate"):
        R = (port.flange_od_mm / 2.0) if port.flange_od_mm else max(port.bore_dia_mm * 0.8, port.pcd_mm / 2.0 + 25.0)
        depth = max(120.0, (port.flange_thickness_mm or 0.0) + 80.0)
    elif port.kind in ("thread", "thread_candidate"):
        R = max(port.bore_dia_mm / 2.0 + 6.0, 14.0); depth = 60.0
    elif port.kind == "profile_candidate" or (port.source == "manual" and
            (port.opening_width_mm or port.opening_height_mm)):
        R = max(float(port.opening_width_mm or 0.0), float(port.opening_height_mm or 0.0)) / 2.0 + 5.0
        depth = 90.0
    else:
        R = max((port.flange_od_mm or port.bore_dia_mm) / 2.0 + 4.0, 14.0); depth = 90.0
    return c, n, float(R), float(depth)


def hit_port(point, ports, margin=HOVER_MARGIN_MM):
    """Index of the port whose mouth region contains the surface point (nearest axis wins), or None."""
    p = np.asarray(point, float); best = None
    for i, port in enumerate(ports):
        c, n, R, depth = region_of(port)
        d = p - c; ax = float(d @ n); lat = float(np.linalg.norm(d - ax * n))
        if lat <= R + margin and -depth <= ax <= 6.0:
            score = lat / R
            if best is None or score < best[0]: best = (score, i)
    return None if best is None else best[1]


def describe(port, index=None):
    """One-line label, e.g. 'P2 - Threaded G 2 (DN50) - tapped opening, bore 55.6 mm'."""
    tag = f"P{index} - " if index is not None else ""
    if port.kind == "thread":
        what = "tapped opening" if port.source == "opening" else "threaded bore"
        return f"{tag}User-confirmed threaded {port.thread or '?'} (DN{port.thread_dn or '?'}) - {what}, bore {port.bore_dia_mm:.1f} mm"
    if port.kind == "thread_candidate":
        bore = f"bore {port.bore_dia_mm:.1f} mm" if port.bore_dia_mm else "measured opening geometry"
        return f"{tag}Possible threaded opening - {bore} (thread NOT confirmed)"
    if port.kind == "flange_candidate":
        return f"{tag}Unclassified flange-like face/pattern - standard, DN, PN and facing NOT confirmed"
    if port.kind == "profile_candidate":
        return f"{tag}Non-circular opening candidate - {port.opening_shape or 'profile'} {port.opening_width_mm:.1f} x {port.opening_height_mm:.1f} mm (interface NOT confirmed)"
    if port.kind == "plain_candidate":
        return f"{tag}Possible open nozzle - OD {port.flange_od_mm or 0:.1f} mm (connection NOT confirmed)"
    if port.kind == "unclassified":
        return f"{tag}Unclassified opening - measured bore {port.bore_dia_mm:.1f} mm"
    if port.kind == "plain":
        return f"{tag}Plain pipe end / spigot - OD {(port.flange_od_mm or 0):.1f} mm" + (f", bore {port.bore_dia_mm:.1f} mm" if port.bore_dia_mm else ", closed end")
    if port.source == "manual":
        eg = getattr(port, "end_geometry", {}) or {}
        return (f"{tag}User-defined {port.kind} connection - {eg.get('interface_description', 'manufacturer interface not named')}; "
                f"size {eg.get('size_designation', 'not stated')}; source {eg.get('source_document', 'not recorded')}")
    if port.kind == "flange":
        dn = port.confirmed_dn or port.suggested_dn
        m = port.nominal_matches[0] if port.nominal_matches else {}
        return (f"{tag}Flanged port - user-confirmed DN{dn or '?'} {m.get('pn', '')} - {port.hole_count} x {port.hole_dia_mm:.1f} mm on PCD {port.pcd_mm:.1f}").replace("  ", " ")
    return f"{tag}Unclassified geometric candidate ({port.kind}) - no connection standard confirmed"


def suggestion_from_port(port, pipes=None):
    """derive_from_pick-format suggestion for an existing port (so the Define Port window opens pre-filled)."""
    dn = port.confirmed_dn or port.suggested_dn
    if dn is None and port.kind == "plain" and port.flange_od_mm:
        from boostercad.interfaces.manual_port import _nearest_dn_by_od
        from boostercad.engineering.pipe_catalogue import PipeCatalogue
        dn = _nearest_dn_by_od(port.flange_od_mm, pipes if pipes is not None else PipeCatalogue.load().pipes)
    pn = next((m.get("pn") for m in port.nominal_matches if m.get("pn") and m.get("exact_drilling")), None) if port.kind == "flange" else None
    from boostercad.interfaces.manual_port import KINDS
    selected_kind = port.kind if (port.kind in ("flange", "thread", "plain") or
                                  (port.source == "manual" and port.kind in KINDS)) else None
    return {"centre": tuple(port.center), "normal": tuple(port.outward_normal), "kind": selected_kind, "dn": dn if selected_kind else None, "pn": pn,
            "thread": port.thread if selected_kind == "thread" else None, "notes": list(port.notes),
            "opening_shape": port.opening_shape, "opening_width_mm": port.opening_width_mm,
            "opening_height_mm": port.opening_height_mm,
            "interface_description": port.end_geometry.get("interface_description", ""),
            "size_designation": port.end_geometry.get("size_designation", ""),
            "source_document": port.end_geometry.get("source_document", "")}


def _opening_under(point, plane: PlaneFace):
    """Nearest circular opening of a flat face to the point, as (cx, cy, cz, r), or None."""
    p = np.asarray(point, float); best = None
    for o in getattr(plane, "openings", ()) or ():
        c = np.asarray(o[:3], float); r = float(o[3]); d = float(np.linalg.norm(p - c))
        if d <= r + OPENING_REACH_MM and (best is None or d < best[0]): best = (d, o)
    return None if best is None else best[1]


def _with_hint(pr, port, ports, size):
    """Attach the advisory suction/delivery hint (never a decision) to the tooltip label and the Define Port notes."""
    h = role_hint(port, ports, size)
    if h:
        pr.label += "\n" + h; pr.suggestion["notes"] = list(pr.suggestion.get("notes", [])) + [h]
    return pr


def probe(point, face_desc, ports, body_center, threads=None, pipes=None, table=None, strict=False, pump_size=None):
    """What port is at this surface point? Returns a Probe or None. `face_desc` is the PlaneFace/CylFace under the cursor (or None).

    strict=True (hover): only real ports and recognised openings light up, so 'lit' always means 'this is a port'.
    strict=False (click): any flat face or cylinder may still be used to define a port by hand (the old face-click behaviour)."""
    i = hit_port(point, ports)
    if i is not None:
        port = ports[i]; c, n, R, _ = region_of(port)
        return _with_hint(Probe(tuple(port.center), tuple(float(x) for x in n), R, describe(port, i), suggestion_from_port(port, pipes), i), port, ports, pump_size)
    bc = np.asarray(body_center, float)
    if isinstance(face_desc, PlaneFace) and getattr(face_desc, "openings", ()):
        o = _opening_under(point, face_desc)
        if o is not None:
            from boostercad.interfaces.port_openings import opening_to_port
            from boostercad.interfaces.port_detection import load_threads
            threads = threads if threads is not None else load_threads()
            n = _unit(face_desc.normal)
            if float(np.dot(np.asarray(face_desc.center, float) - bc, n)) < 0: n = -n
            c = (o[0], o[1], o[2]); pc = opening_to_port(c, n, o[3], threads)
            if pc is not None:
                return _with_hint(Probe(c, tuple(float(x) for x in n), o[3] + 5.0, describe(pc) + "  (click to define)", suggestion_from_port(pc, pipes)), pc, ports, pump_size)
            sg = {"centre": c, "normal": tuple(float(x) for x in n), "kind": None, "dn": None, "pn": None, "thread": None,
                  "notes": [f"circular opening, measured diameter {2 * o[3]:.1f} mm - no supported thread match; choose the connection from the pump drawing"]}
            return Probe(c, sg["normal"], o[3] + 5.0, f"Opening dia {2 * o[3]:.1f} mm (size not recognised) - click to define", sg)
    if strict: return None
    if isinstance(face_desc, (PlaneFace, CylFace)):
        from boostercad.interfaces.manual_port import derive_from_pick
        try:
            sg = derive_from_pick(face_desc, bc, table, threads, pipes)
        except Exception:
            return None
        if sg.get("centre") is None: return None
        R = (face_desc.outer_r if isinstance(face_desc, PlaneFace) and face_desc.outer_r else getattr(face_desc, "radius", 15.0)) or 15.0
        return Probe(sg["centre"], sg["normal"], float(min(max(R, 10.0), 150.0)), f"{KIND_NAMES.get(sg['kind'], sg['kind'])} face - click to define", sg)
    return None
