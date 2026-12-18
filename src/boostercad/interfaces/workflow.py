"""Small helpers for the four-step pump workflow.

The user imports a STEP, the detector reports possible interfaces, the user
assigns suction/delivery, and the layout generator consumes the measured ports.
No pump-model lookup is performed here.
"""
from __future__ import annotations
import math

from boostercad.core.models import EngineeringError


def measured_opening_diameter(port) -> float | None:
    """Return a measured circular/equivalent opening diameter in millimetres."""
    try:
        bore = float(port.bore_dia_mm or 0.0)
    except (TypeError, ValueError):
        bore = 0.0
    if math.isfinite(bore) and bore > 0:
        return bore

    try:
        area = float(port.opening_area_mm2 or 0.0)
    except (TypeError, ValueError):
        area = 0.0
    if math.isfinite(area) and area > 0:
        return math.sqrt(4.0 * area / math.pi)

    try:
        width = float(port.opening_width_mm or 0.0)
        height = float(port.opening_height_mm or 0.0)
    except (TypeError, ValueError):
        width = height = 0.0
    if all(math.isfinite(v) and v > 0 for v in (width, height)):
        # Geometric-equivalent circular diameter from the measured bounding area.
        return math.sqrt(4.0 * width * height / math.pi)
    return None


def effective_layout_dn(port) -> int | None:
    """Return the effective branch DN, preferring the user-confirmed value.

    ``detected_dn`` is the automatic suggestion from STEP geometry.  Once a
    user selects a nominal branch size, ``confirmed_dn`` must take precedence
    everywhere (configuration display, assembly planning and reporting).
    """
    for candidate in (getattr(port, "confirmed_dn", None), getattr(port, "detected_dn", None), getattr(port, "suggested_dn", None)):
        if candidate is None:
            continue
        try:
            value = int(candidate)
        except (TypeError, ValueError):
            continue
        if value > 0:
            return value
    return None


def _near_pattern_dns(matches):
    """DN -> reasons, for patterns whose PCD and hole count match and whose only differences cannot stop the
    standard bolts going in: a hole drilled 0-2 mm larger than the table hole, or a flange OD inside the
    candidate window (the OD does not affect bolt-up; published EN 1092-2 ODs differ between sources).
    The measured bore is not used then: cast casings are often bored larger than the pipe (e.g. 340 mm at a DN300 flange)."""
    import re
    out = {}
    for m in matches:
        issues = m.get("issues") or []
        if m.get("dn") is None or not issues: continue
        why = []
        for issue in issues:
            h = re.match(r"hole dia(?:meter)? ([\d.]+)(?: mm)? vs (?:catalogue|standard) ([\d.]+)", issue)
            o = re.match(r"flange outside diameter differs by ([\d.]+) mm", issue)
            if h and 0 < float(h[1]) - float(h[2]) <= 2.0: why.append(f"holes {float(h[1]):g} mm vs {float(h[2]):g} mm")
            elif o: why.append(f"OD differs by {float(o[1]):g} mm")
            else: break
        else:
            out.setdefault(int(m["dn"]), []).append(" ".join(str(x) for x in (m.get("standard"), m.get("pn")) if x) + f" ({', '.join(why)})")
    return out


def grundfos_outlet_dn(name):
    """Outlet DN read from a Grundfos NB/NBG/NK/NKG (E) model name such as 'NB 250-500_CI_F1...', or None.
    Grundfos type key position 4 = 'Nominal diameter of outlet port (DN)' (NK/E Range 2 Service Kit Catalogue,
    Grundfosliterature-6859727 p4; consistent with the NB 200-450/415 datasheet, outlet DN200). Cross-check only:
    the measured flange and the user's choice stay authoritative."""
    import re
    m = re.search(r"(?<![A-Z])N[BK]G?E?[ _]*0*(\d{2,3})-\d{2,3}(?![-\d])", str(name).upper())   # 3-number ISO 2858 style names are not read
    return int(m[1]) if m else None


def infer_layout_dn(port, pipe_catalogue) -> int:
    """Choose a layout DN from measured STEP opening size, without a user prompt.

    An exact drilling match is preferred when present. Otherwise the measured
    opening/equivalent diameter is compared with the published pipe internal
    diameters. This is a layout-size selection only; it does not identify a
    thread, pressure class, or pump model.
    """
    exact = sorted({int(m["dn"]) for m in (port.nominal_matches or ())
                    if m.get("exact_drilling") and m.get("dn") is not None})
    if len(exact) == 1:
        return exact[0]
    near = _near_pattern_dns(port.nominal_matches or ())
    if len(near) == 1:
        dn, why = near.popitem()
        port.notes.append(f"DN{dn} taken from the bolt pattern: PCD and hole count match {'; '.join(why)}. "
                          "This is a near match, not an exact standard match: the standard bolts fit; confirm the flange on the pump datasheet.")
        return dn

    diameter = measured_opening_diameter(port)
    if diameter is None:
        raise EngineeringError(
            "The selected detected interface has no measurable opening size, so a booster branch size cannot be calculated."
        )
    pipes = list(pipe_catalogue.pipes)
    if not pipes:
        raise EngineeringError("The pipe catalogue is empty; a branch DN cannot be selected.")
    nearest = min(pipes, key=lambda pipe: abs(float(pipe.id_mm) - diameter))
    return int(nearest.dn)


def prepare_selected_interface(port, pipe_catalogue):
    """Prepare a selected geometric candidate for the booster layout.

    A measured multi-hole interface stays a flange candidate and uses its
    measured drilling. Other detected openings remain generic detected
    interfaces; they are not relabelled as BSP/NPT/plain ends.
    """
    if port.kind == "thread_candidate" and port.thread_size_candidates:
        # The selected candidate remains a candidate. The closest published-size
        # screening result is used only to size the small-branch layout; it does
        # not establish the pump's thread standard, pitch, gender or sealing form.
        candidate = port.thread_size_candidates[0]
        dn = int(candidate["dn"])
        port.end_geometry = dict(port.end_geometry or {})
        port.end_geometry.setdefault("connection_gender_candidate", "female" if port.source != "spigot" else "male")
        port.end_geometry["layout_size_candidate"] = candidate["name"]
        port.end_geometry["layout_size_is_confirmed"] = False
        port.notes.append(
            f"Selected interface is a possible threaded opening. DN{dn} ({candidate['name']}) is used as a layout-size candidate only; "
            "the pump thread standard, pitch, gender and sealing form remain unconfirmed."
        )
    else:
        dn = infer_layout_dn(port, pipe_catalogue)
    port.detected_dn = dn
    if port.kind == "flange_candidate" and port.hole_count >= 2 and port.pcd_mm > 0:
        port.kind = "flange"
    elif port.kind == "thread_candidate":
        # Preserve this candidate class so the assembly planner can select the
        # threaded branch family without adding another user workflow step.
        pass
    elif port.kind not in ("flange", "plain", "thread"):
        port.kind = "detected"
        port.notes.append(
            "Selected detected interface: centre, outward direction and opening size are taken from STEP geometry. "
            "No standard threaded/flanged connection or pump-side fitting is inferred."
        )
    return port
