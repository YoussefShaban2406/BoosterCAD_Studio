"""Conservative pump-port candidate detection from STEP cylinder/plane descriptors.

Standard circular flanges require a matching multi-hole pattern, coaxial bore and
planar face. Two-hole custom patterns require a corroborating bore and mating face,
but are never mapped to a standard DN/PN. Threaded/plain openings are separate
candidate paths. Suction/delivery role is NEVER inferred here.
"""
from __future__ import annotations
import json, math
from dataclasses import dataclass, field
from pathlib import Path
import numpy as np
from boostercad.core import config
from boostercad.geometry.primitives import CylFace, PlaneFace

PCD_FIT_TOL_MM = 0.5
ANGLE_TOL_DEG = 3.0
PARALLEL_TOL = 0.999
AXIS_OFFSET_TOL_MM = 1.0
SAME_FLANGE_AXIAL_TOL_MM = 5.0   # holes of one bolt circle share an axial position
FACE_AXIAL_TOL_MM = 40.0         # flange face must lie within a flange thickness of the holes
BORE_AXIAL_TOL_MM = 120.0        # coaxial bore must be reasonably near the flange
FACE_CENTRE_TOL_MM = 3.0


@dataclass
class PortCandidate:
    center: tuple
    outward_normal: tuple
    pcd_mm: float
    hole_count: int
    hole_dia_mm: float
    bore_dia_mm: float
    flange_od_mm: float | None
    mating_plane_point: tuple
    nominal_matches: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    role: str | None = None   # always None from detection; set only by user confirmation
    ref_dir: tuple = (1.0, 0.0, 0.0)          # unit vector in the flange plane; angle 0 reference
    hole_angles_deg: list = field(default_factory=list)  # world hole angles about outward_normal, from ref_dir
    confirmed_dn: int | None = None           # explicit user confirmation (legacy/manual workflow)
    detected_dn: int | None = None            # automatic layout DN from measured STEP opening geometry
    kind: str = "unclassified"               # defaults safe for older/partial records
    thread: str | None = None                 # e.g. "G 1 1/2" for threaded ports
    thread_dn: int | None = None
    thread_size_candidates: list = field(default_factory=list)  # diameter-screened nominal candidates; never a thread confirmation
    score: int = 0                            # 3 exact standard flange, 2 flange w/ issues or thread, 1 hole-less, 0 other
    source: str = "holes"                     # holes | face | opening | spigot | manual
    flange_thickness_mm: float | None = None  # measured: rear bolt-bearing plane to sealing face
    raised_face_height_mm: float = 0.0
    thread_standard: str | None = None
    thread_gender: str | None = None
    nozzle_od_mm: float | None = None
    wall_thickness_mm: float | None = None
    pressure_class: str | None = None
    end_geometry: dict = field(default_factory=dict)
    opening_shape: str | None = None
    opening_width_mm: float | None = None
    opening_height_mm: float | None = None
    opening_area_mm2: float | None = None
    opening_perimeter_mm: float | None = None

    @property
    def suggested_dn(self):
        # Geometry-only candidates must not silently become a nominal connection.
        # A DN is offered only for an exact standard drilling match or a port
        # explicitly defined/confirmed by the user.
        if self.confirmed_dn is not None:
            return self.confirmed_dn
        if self.kind == "thread":
            return self.thread_dn
        if self.kind != "flange":
            return None
        dns = sorted({m["dn"] for m in self.nominal_matches if m.get("exact_drilling")})
        return dns[0] if len(dns) == 1 else None


def _unit(v):
    """Return a unit vector; reject malformed CAD axes instead of propagating NaNs."""
    vector = np.asarray(v, dtype=float)
    if vector.shape != (3,) or not np.all(np.isfinite(vector)):
        raise ValueError("Expected a finite 3D direction vector.")
    magnitude = float(np.linalg.norm(vector))
    if magnitude <= 1e-12:
        raise ValueError("Cannot normalise a zero-length direction vector.")
    return vector / magnitude


def _valid_direction(v):
    try:
        _unit(v)
        return True
    except (TypeError, ValueError):
        return False


def _basis(d):
    a = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0])
    u = _unit(np.cross(d, a)); return u, np.cross(d, u)


def _fit_circle(xy):
    x, y = xy[:, 0], xy[:, 1]
    A = np.c_[2 * x, 2 * y, np.ones(len(x))]
    sol, *_ = np.linalg.lstsq(A, x**2 + y**2, rcond=None)
    cx, cy = sol[0], sol[1]
    r = math.sqrt(max(sol[2] + cx**2 + cy**2, 0.0))
    resid = np.abs(np.hypot(x - cx, y - cy) - r).max()
    return cx, cy, r, resid


def _evenly_spaced(xy, cx, cy, n):
    ang = np.sort(np.degrees(np.arctan2(xy[:, 1] - cy, xy[:, 0] - cx)))
    gaps = np.diff(np.r_[ang, ang[0] + 360.0])
    return np.abs(gaps - 360.0 / n).max() <= ANGLE_TOL_DEG


def _dist_to_axis(p, o, d):
    w = np.asarray(p) - np.asarray(o); return np.linalg.norm(w - np.dot(w, d) * d)


def load_flange_table(path: Path | None = None):
    path = path or (config.ENGINEERING_DATA_DIR / config.FLANGE_FILE)
    return json.loads(Path(path).read_text(encoding="utf-8"))["flanges"]


def match_nominal(pcd, hole_count, hole_dia, od, table):
    """Match against the standards-separated catalogue; retain the old shape of key fields.

    A profile with incomplete source data or a near hole-diameter match is surfaced
    as a candidate, never as an exact drilling match.
    """
    try:
        from boostercad.interfaces.flange_catalogue import match_flange_patterns
        matches = match_flange_patterns(pcd_mm=pcd, hole_count=hole_count,
                                        hole_dia_mm=hole_dia, od_mm=od)
        out = []
        for m in matches:
            out.append({"dn": m["dn"], "pn": m["pressure_class"],
                        "standard": m["standard"], "exact_drilling": m["exact_drilling"],
                        "match_status": m["match_status"], "issues": list(m["issues"]),
                        "source_status": m["source_status"]})
        return out
    except (FileNotFoundError, KeyError, ValueError, TypeError):
        # Backward-compatible fallback only if the new registry is unavailable.
        out = []
        for f in table:
            if abs(f["pcd"] - pcd) > 1.5: continue
            if od is not None and abs(f["od"] - od) > 2.0: continue
            issues = []
            if f["holes"] != hole_count: issues.append(f"hole count {hole_count} vs standard {f['holes']}")
            if abs(f["hole_dia"] - hole_dia) > 0.5: issues.append(f"hole dia {hole_dia:.1f} vs standard {f['hole_dia']}")
            out.append({"dn": f["dn"], "pn": f["pn"], "exact_drilling": not issues, "issues": issues})
        return out


def detect_ports(cyls, planes, table=None, body_center=None, threads=None, debug=None):
    """Flanged, threaded (bore or tapped opening in a flat face) and plain-spigot port candidates.
    body_center (pump bbox centre) fixes the outward sense."""
    # STEP files occasionally contain degenerate or non-finite analytic faces.
    # Skip only those descriptors; one malformed face must not abort the import.
    cyls = [c for c in cyls if _valid_direction(c.axis) and np.isfinite(c.radius) and c.radius > 0]
    planes = [p for p in planes if _valid_direction(p.normal)]
    fl = detect_flange_ports(cyls, planes, table, body_center, debug)
    custom = detect_two_hole_ports(cyls, planes, fl, body_center, debug)
    custom3 = detect_three_hole_ports(cyls, planes, fl + custom, body_center, debug)
    th = detect_threaded_ports(cyls, planes, fl + custom + custom3, body_center, threads)
    hl = detect_holeless_flange_ports(planes, fl + custom + custom3 + th, body_center, table)
    from boostercad.interfaces.port_openings import detect_opening_ports, detect_spigot_ports, detect_profile_ports   # non-flanged and non-circular ports
    op = detect_opening_ports(planes, fl + custom + custom3 + th + hl, body_center, threads)
    profiles = detect_profile_ports(planes, fl + custom + custom3 + th + hl + op, body_center)
    sp = detect_spigot_ports(cyls, planes, fl + custom + custom3 + th + hl + op + profiles, body_center, threads=threads)
    allp = fl + custom + custom3 + th + hl + op + profiles + sp
    for p in allp:
        p.score = score_port(p)
    return sorted(allp, key=lambda p: -p.score)


def score_port(p):
    # Scores rank review candidates only; they are not probabilities or release status.
    if p.source == "manual": return 3
    if p.kind == "flange_candidate":
        # A full standard drilling match raises review priority, not acceptance.
        return 2 if any(m.get("exact_drilling") for m in p.nominal_matches) else 1
    if p.kind in ("thread_candidate", "plain_candidate", "unclassified", "profile_candidate"):
        return 1
    if p.kind == "thread": return 3
    if p.kind == "plain": return 2
    if p.kind == "flange" and any(m.get("exact_drilling") for m in p.nominal_matches): return 3
    return 1 if p.nominal_matches else 0


def detect_flange_ports(cyls: list[CylFace], planes: list[PlaneFace], table=None, body_center=None, debug=None) -> list[PortCandidate]:
    table = table if table is not None else load_flange_table()
    bc = None if body_center is None else np.asarray(body_center, float)
    dbg = (lambda m: debug.append(m)) if debug is not None else (lambda m: None)
    holes = [c for c in cyls if c.is_hole]
    # dedupe: STEP often splits one hole into two half faces
    uniq, seen = [], []
    for c in holes:
        d = _unit(c.axis)
        key_hit = False
        for (d2, o2, r2) in seen:
            if abs(np.dot(d, d2)) > PARALLEL_TOL and abs(c.radius - r2) < 0.05 \
               and np.linalg.norm(np.asarray(c.origin) - o2) < 0.1:
                key_hit = True; break
        if not key_hit:
            seen.append((d, np.asarray(c.origin, float), c.radius)); uniq.append(c)
    ports, used = [], set()
    for i, c in enumerate(uniq):
        if i in used: continue
        d = _unit(c.axis)
        ax0 = float(np.dot(c.origin, d))
        grp = [j for j, o in enumerate(uniq)
               if abs(np.dot(_unit(o.axis), d)) > PARALLEL_TOL and abs(o.radius - c.radius) < 0.05
               and abs(float(np.dot(o.origin, d)) - ax0) < SAME_FLANGE_AXIAL_TOL_MM]
        if len(grp) < 4: continue
        u, v = _basis(d)
        pts = np.array([uniq[j].origin for j in grp], float)
        xy = np.c_[pts @ u, pts @ v]
        cx, cy, r, resid = _fit_circle(xy)
        if resid > PCD_FIT_TOL_MM or not _evenly_spaced(xy, cx, cy, len(grp)):
            dbg(f"{len(grp)} holes D{2*c.radius:.1f} not on one evenly spaced circle (fit residual {resid:.2f} mm): not a flange")
            continue
        centre_pt = cx * u + cy * v   # in-plane position; axial coordinate resolved below
        # coaxial bore (hole-type cylinder, larger than bolt holes, inside the bolt circle)
        bores = [b for b in cyls if b.is_hole and abs(np.dot(_unit(b.axis), d)) > PARALLEL_TOL
                 and b.radius > c.radius + 1 and b.radius < r - c.radius
                 and np.hypot(np.dot(b.origin, u) - cx, np.dot(b.origin, v) - cy) < AXIS_OFFSET_TOL_MM
                 and max(0.0, abs(float(np.dot(b.origin, d)) - ax0) - b.length / 2.0) < BORE_AXIAL_TOL_MM]
        # flange face: plane perpendicular to d, centred on the port axis
        fp = [p for p in planes if abs(np.dot(_unit(p.normal), d)) > PARALLEL_TOL
              and np.hypot(np.dot(p.center, u) - cx, np.dot(p.center, v) - cy) < FACE_CENTRE_TOL_MM
              and abs(float(np.dot(p.center, d)) - ax0) < FACE_AXIAL_TOL_MM
              and max(p.span_a, p.span_b) > 2 * r - 2 * c.radius]
        notes = []
        if not fp:
            dbg(f"{len(grp)} holes D{2*c.radius:.1f} on PCD {2*r:.1f} at ({cx:.0f},{cy:.0f}) but NO planar flange face found on that axis: rejected")
            continue
        if not bores:
            notes.append("bore is not a plain cylinder (casting transition); the hydraulic opening diameter is not measured and no DN is assigned")
        if bc is not None:   # the sealing face faces AWAY from the pump body; the back face faces into it
            facing_out = [p for p in fp if float(np.dot(np.asarray(p.center) - bc, _unit(p.normal))) > 0]
            if not facing_out:
                notes.append("no outward-facing flange plane found; outward sense inferred from pump centre")
                sgn = 1.0 if float(np.dot(np.asarray(fp[0].center) - bc, d)) > 0 else -1.0
                fp = [PlaneFace(p.center, tuple(sgn * d), p.area, p.span_a, p.span_b) for p in fp]
            else:
                fp = facing_out
        for j in grp: used.add(j)
        face = max(fp, key=lambda p: p.area)
        n_out = _unit(face.normal)
        # Keep the large shoulder for OD/drilling; a smaller coaxial annular
        # sealing face can lie outside it. Require its bore to meet a measured
        # cylinder endpoint, not merely an arbitrary further-out plane.
        shoulder = face
        shoulder_ax = float(np.dot(shoulder.center, n_out))
        raised = []
        for p in planes:
            delta = float(np.dot(p.center, n_out)) - shoulder_ax
            if not (0.05 < delta <= FACE_AXIAL_TOL_MM): continue
            if np.dot(_unit(p.normal), n_out) < PARALLEL_TOL: continue
            if _dist_to_axis(p.center, centre_pt, d) > FACE_CENTRE_TOL_MM: continue
            if p.outer_r is None or p.inner_r is None or not (p.inner_r < p.outer_r <= max(shoulder.span_a, shoulder.span_b)/2 + .1): continue
            if p.outer_r > r - c.radius + .5: continue
            pa = float(np.dot(p.center, d))
            if any(abs(b.radius-p.inner_r) <= .5 and min(abs(pa-(np.dot(b.origin,d)-b.length/2)),abs(pa-(np.dot(b.origin,d)+b.length/2))) <= .5 for b in bores):
                raised.append(p)
        if raised:
            face = max(raised, key=lambda p: float(np.dot(p.center,n_out)))
            notes.append(f"Raised sealing face measured {float(np.dot(face.center,n_out))-shoulder_ax:.3f} mm beyond bolt shoulder")
        axial = float(np.dot(face.center, d))
        centre = tuple(float(x) for x in (centre_pt + axial * d))
        sa, sb = shoulder.span_a, shoulder.span_b
        od = (sa + sb) / 2 if abs(sa - sb) < 1.0 else None
        if od is None:
            notes.append(f"flange face not round (spans {sa:.1f} x {sb:.1f}); OD not assigned")
        bore_d = 2 * face.inner_r if face is not shoulder else (2 * max(b.radius for b in bores) if bores else 0.0)
        uo, _ = _basis(n_out)
        vo = np.cross(n_out, uo)
        c3 = np.asarray(centre)
        angs = []
        for j in grp:
            rel = np.asarray(uniq[j].origin, float) - c3
            angs.append(float(math.degrees(math.atan2(rel @ vo, rel @ uo))))
        pc = PortCandidate(centre, tuple(float(x) for x in n_out), 2 * r, len(grp), 2 * c.radius,
                           bore_d, od, centre, notes=notes)
        pc.ref_dir = tuple(float(x) for x in uo)
        lens = sorted(uniq[j].length for j in grp if uniq[j].length > 5.0)
        pc.raised_face_height_mm = max(0., float(np.dot(face.center,n_out))-shoulder_ax)
        # Hole lengths are plate thickness, not full grip when the face is raised.
        rear = [float(np.dot(uniq[j].origin,n_out))-uniq[j].length/2 for j in grp if uniq[j].length > 5.0]
        pc.flange_thickness_mm = float(np.dot(face.center,n_out))-float(np.median(rear)) if rear else None
        pc.hole_angles_deg = sorted(angs)
        pc.nominal_matches = match_nominal(pc.pcd_mm, pc.hole_count, pc.hole_dia_mm, od, table)
        exact = [m for m in pc.nominal_matches if m.get("exact_drilling")]
        exact_dns = {int(m["dn"]) for m in exact}
        # Even a mathematically exact EN drilling can belong to a motor cover,
        # bearing carrier, foot or auxiliary connection. Only a matched
        # model-specific GA or explicit user definition may promote it to a
        # confirmed pump nozzle.
        pc.kind = "flange_candidate"
        if exact and len(exact_dns) == 1:
            pc.notes.append("bolt pattern exactly matches a standard drilling row, but the STEP geometry alone does not prove this is a hydraulic nozzle; confirm on the exact pump GA/section")
        elif exact:
            pc.notes.append("multiple nominal DN values match the measured drilling; DN remains ambiguous")
        elif not pc.nominal_matches:
            pc.notes.append("no exact standard drilling profile matches PCD/OD/hole count/hole diameter")
        pc.notes.append("flange-like geometry candidate only; no confirmed connection type, PN, facing, material or hydraulic role")
        ports.append(pc)
    return ports


def detect_two_hole_ports(cyls, planes, existing=(), body_center=None, debug=None):
    """Detect a two-bolt custom port only when a central bore and mating face corroborate it.

    Two holes alone are never enough: feet, motor supports and lifting points commonly have
    two-hole patterns.  The returned record is intentionally a custom candidate without a
    standard DN/PN match; the user must confirm the connection drawing.
    """
    dbg = (lambda m: debug.append(m)) if debug is not None else (lambda m: None)
    bc = None if body_center is None else np.asarray(body_center, dtype=float)
    holes = [c for c in cyls if c.is_hole and c.radius > 0 and _valid_direction(c.axis)]
    # STEP can represent one drilled hole as multiple cylindrical half-faces. Collapse those first.
    unique, seen = [], []
    for c in holes:
        d = _unit(c.axis)
        origin = np.asarray(c.origin, dtype=float)
        if not np.all(np.isfinite(origin)) or not np.isfinite(c.length):
            continue
        if any(abs(float(np.dot(d, d2))) > PARALLEL_TOL and abs(c.radius-r2) < 0.05
               and np.linalg.norm(origin-o2) < 0.1 for d2, o2, r2 in seen):
            continue
        seen.append((d, origin, c.radius)); unique.append(c)

    candidates = []
    used = set()
    for i, c in enumerate(unique):
        if i in used:
            continue
        d = _unit(c.axis)
        axial = float(np.dot(c.origin, d))
        group = [j for j, other in enumerate(unique)
                 if abs(float(np.dot(_unit(other.axis), d))) > PARALLEL_TOL
                 and abs(other.radius-c.radius) < 0.05
                 and abs(float(np.dot(other.origin, d))-axial) < SAME_FLANGE_AXIAL_TOL_MM]
        if len(group) != 2:
            continue
        p1, p2 = (np.asarray(unique[j].origin, dtype=float) for j in group)
        delta = p2-p1
        planar_delta = delta - float(np.dot(delta, d))*d
        spacing = float(np.linalg.norm(planar_delta))
        if spacing <= 2*c.radius + 2.0:
            continue
        centre = (p1+p2)/2.0
        # A coaxial central bore is mandatory; the pair midpoint defines the custom port axis.
        bores = [b for b in cyls if b.is_hole and _valid_direction(b.axis)
                 and abs(float(np.dot(_unit(b.axis), d))) > PARALLEL_TOL
                 and b.radius > c.radius+1.0 and b.radius < spacing/2.0-c.radius
                 and _dist_to_axis(b.origin, centre, d) < AXIS_OFFSET_TOL_MM
                 and max(0.0, abs(float(np.dot(b.origin-centre, d)) - 0.0)-abs(b.length)/2.0) < BORE_AXIAL_TOL_MM]
        if not bores:
            dbg(f"two-hole pattern at {tuple(round(x,1) for x in centre)} has no coaxial central bore: not treated as a port")
            continue
        faces = [p for p in planes if _valid_direction(p.normal)
                 and abs(float(np.dot(_unit(p.normal), d))) > PARALLEL_TOL
                 and _dist_to_axis(p.center, centre, d) < FACE_CENTRE_TOL_MM
                 and abs(float(np.dot(np.asarray(p.center)-centre, d))) < FACE_AXIAL_TOL_MM
                 and min(p.span_a, p.span_b) >= spacing + 2*c.radius - 2.0]
        if not faces:
            dbg(f"two-hole pattern at {tuple(round(x,1) for x in centre)} has no sufficiently large planar mating face: rejected")
            continue
        if bc is not None:
            outward = [p for p in faces if float(np.dot(np.asarray(p.center)-bc, _unit(p.normal))) > 0]
            if outward:
                faces = outward
            else:
                face0 = max(faces, key=lambda p:p.area)
                sign = 1.0 if float(np.dot(np.asarray(face0.center)-bc, d)) >= 0 else -1.0
                from boostercad.geometry.primitives import PlaneFace
                faces = [PlaneFace(p.center, tuple(sign*d), p.area, p.span_a, p.span_b,
                                   p.outer_r, p.inner_r, p.openings, p.profiles) for p in faces]
        face = max(faces, key=lambda p:p.area)
        n_out = _unit(face.normal)
        # Stable in-plane reference and measured hole angles for the user's drawing comparison.
        u = _unit(planar_delta)
        if float(np.dot(u, _basis(n_out)[0])) < 0:
            u = -u
        v = np.cross(n_out, u)
        angles = []
        for point in (p1, p2):
            rel = point-centre
            angles.append(float(math.degrees(math.atan2(float(rel@v), float(rel@u))) % 360.0))
        bore = max(bores, key=lambda b:b.radius)
        pc = PortCandidate(tuple(float(x) for x in centre), tuple(float(x) for x in n_out),
                           spacing, 2, 2*c.radius, 2*bore.radius,
                           2*face.outer_r if face.outer_r else None, tuple(float(x) for x in face.center),
                           kind="flange_candidate",
                           notes=["custom two-hole port candidate; PCD is the measured hole-centre spacing",
                                  "no standard drilling / DN / PN or connection type has been assigned; confirm against the exact manufacturer drawing"],
                           source="custom_2hole", ref_dir=tuple(float(x) for x in u),
                           hole_angles_deg=sorted(angles))
        if not any(_same_port(e, pc.center, pc.outward_normal) for e in list(existing)+candidates):
            candidates.append(pc)
        used.update(group)
    return candidates


def detect_three_hole_ports(cyls, planes, existing=(), body_center=None, debug=None):
    """Detect 3-bolt proprietary connection patterns as geometry-only candidates.

    A three-hole pattern is accepted only when all three equal drilled holes fit
    one evenly-spaced bolt circle, a larger coaxial bore exists, and a planar
    outward-facing mating land corroborates the centre. No DN/PN is assigned.
    """
    dbg = (lambda m: debug.append(m)) if debug is not None else (lambda m: None)
    bc = None if body_center is None else np.asarray(body_center, dtype=float)
    holes = [c for c in cyls if c.is_hole and c.radius > 0 and _valid_direction(c.axis)]
    unique, seen = [], []
    for c in holes:
        d = _unit(c.axis); origin = np.asarray(c.origin, dtype=float)
        if not np.all(np.isfinite(origin)) or not np.isfinite(c.length):
            continue
        if any(abs(float(np.dot(d, d2))) > PARALLEL_TOL and abs(c.radius-r2) < 0.05
               and np.linalg.norm(origin-o2) < 0.1 for d2, o2, r2 in seen):
            continue
        seen.append((d, origin, c.radius)); unique.append(c)
    out, used = [], set()
    for i, c in enumerate(unique):
        if i in used: continue
        d = _unit(c.axis); axial = float(np.dot(c.origin, d))
        group = [j for j, other in enumerate(unique)
                 if abs(float(np.dot(_unit(other.axis), d))) > PARALLEL_TOL
                 and abs(other.radius-c.radius) < 0.05
                 and abs(float(np.dot(other.origin, d))-axial) < SAME_FLANGE_AXIAL_TOL_MM]
        if len(group) != 3: continue
        pts = np.array([unique[j].origin for j in group], dtype=float)
        u, v = _basis(d); xy = np.c_[pts @ u, pts @ v]
        cx, cy, radius, residual = _fit_circle(xy)
        if radius <= c.radius + 1.0 or residual > PCD_FIT_TOL_MM or not _evenly_spaced(xy, cx, cy, 3):
            continue
        centre_axis = cx*u + cy*v
        bores = [b for b in cyls if b.is_hole and _valid_direction(b.axis)
                 and abs(float(np.dot(_unit(b.axis), d))) > PARALLEL_TOL
                 and b.radius > c.radius + 1 and b.radius < radius - c.radius
                 and _dist_to_axis(b.origin, centre_axis, d) < AXIS_OFFSET_TOL_MM]
        faces = [p for p in planes if _valid_direction(p.normal)
                 and abs(float(np.dot(_unit(p.normal), d))) > PARALLEL_TOL
                 and _dist_to_axis(p.center, centre_axis, d) < FACE_CENTRE_TOL_MM
                 and abs(float(np.dot(np.asarray(p.center)-centre_axis, d))) < FACE_AXIAL_TOL_MM
                 and max(p.span_a, p.span_b) > 2*radius - 2*c.radius]
        if not bores or not faces:
            dbg("three-hole circular pattern rejected: central bore or corroborating mating plane missing")
            continue
        if bc is not None:
            outward = [p for p in faces if float(np.dot(np.asarray(p.center)-bc, _unit(p.normal))) > 0]
            if outward: faces = outward
            else:
                face0 = max(faces, key=lambda p:p.area)
                sign = 1.0 if float(np.dot(np.asarray(face0.center)-bc, d)) >= 0 else -1.0
                from boostercad.geometry.primitives import PlaneFace
                faces = [PlaneFace(p.center, tuple(sign*d), p.area, p.span_a, p.span_b,
                                   p.outer_r, p.inner_r, p.openings, p.profiles) for p in faces]
        face = max(faces, key=lambda p:p.area); n = _unit(face.normal)
        uo, _ = _basis(n); vo = np.cross(n, uo)
        centre = centre_axis + d*float(np.dot(np.asarray(face.center)-centre_axis, d))
        angles = [float(math.degrees(math.atan2((pt-centre_axis)@vo, (pt-centre_axis)@uo))) for pt in pts]
        bore = max(bores, key=lambda b:b.radius)
        od = float((face.span_a + face.span_b)/2) if abs(face.span_a-face.span_b) < 1.0 else None
        pc = PortCandidate(tuple(float(x) for x in centre), tuple(float(x) for x in n), 2*radius, 3, 2*c.radius,
                           2*bore.radius, od, tuple(float(x) for x in face.center), kind="flange_candidate",
                           notes=["custom three-hole port candidate: measured three-hole bolt circle, coaxial bore and mating plane",
                                  "no standard DN, PN, facing or connection type is assigned; compare the measured pattern with the exact pump GA"],
                           source="custom_3hole", ref_dir=tuple(float(x) for x in uo), hole_angles_deg=sorted(angles))
        if not any(_same_port(e, pc.center, pc.outward_normal) for e in list(existing)+out):
            out.append(pc)
        used.update(group)
    return out


THREAD_TOL_MM = 1.0
MIN_THREAD_BORE_LEN_MM = 5.0


def load_threads(path=None):
    path = path or (config.ENGINEERING_DATA_DIR / "threads_bsp.json")
    return json.loads(Path(path).read_text(encoding="utf-8"))["threads"]


def detect_threaded_ports(cyls, planes, flange_ports, body_center=None, threads=None):
    """Female BSP ports: a hole-type bore whose diameter matches a G thread (minor/pitch/major),
    that ends in an outward-facing planar mouth centred on the bore axis."""
    threads = threads if threads is not None else load_threads()
    bc = None if body_center is None else np.asarray(body_center, float)
    clusters = []
    for c in cyls:
        if not c.is_hole or not (8.0 <= c.radius <= 60.0):
            continue
        d = _unit(c.axis)
        for cl in clusters:
            c0 = cl[0]; d0 = _unit(c0.axis)
            if abs(np.dot(d, d0)) > PARALLEL_TOL and abs(c.radius - c0.radius) < 0.05 \
               and _dist_to_axis(c.origin, c0.origin, d0) < AXIS_OFFSET_TOL_MM:
                cl.append(c); break
        else:
            clusters.append([c])
    ports = []
    for cl in clusters:
        c0 = cl[0]; d = _unit(c0.axis); dia = 2 * c0.radius
        match = [t for t in threads if min(abs(dia - t["minor"]), abs(dia - t["major"]),
                                           abs(dia - (t["major"] + t["minor"]) / 2)) <= THREAD_TOL_MM]
        if not match:
            continue
        if any(abs(fp.bore_dia_mm - dia) < 0.5 and abs(np.dot(_unit(fp.outward_normal), d)) > PARALLEL_TOL
               and _dist_to_axis(fp.center, c0.origin, d) < AXIS_OFFSET_TOL_MM for fp in flange_ports):
            continue                      # that bore already belongs to a flanged port
        ends = [(float(np.dot(c.origin, d)) - c.length / 2, float(np.dot(c.origin, d)) + c.length / 2) for c in cl]
        lo, hi = min(e[0] for e in ends), max(e[1] for e in ends)
        if hi - lo < MIN_THREAD_BORE_LEN_MM:
            continue
        best = None
        for p in planes:
            n = _unit(p.normal)
            if abs(np.dot(n, d)) < PARALLEL_TOL or _dist_to_axis(p.center, c0.origin, d) > FACE_CENTRE_TOL_MM:
                continue
            pa = float(np.dot(p.center, d))
            if abs(pa - hi) < 1.0: out = d
            elif abs(pa - lo) < 1.0: out = -d
            else: continue
            if float(np.dot(n, out)) < PARALLEL_TOL or max(p.span_a, p.span_b) < dia + 4.0:
                continue
            if bc is not None and float(np.dot(np.asarray(p.center) - bc, out)) <= 0:
                continue
            if best is None or p.area > best[0].area:
                best = (p, out)
        if best is None:
            continue
        face, out = best
        t = min(match, key=lambda t: min(abs(dia - t["minor"]), abs(dia - t["major"])))
        uo, _ = _basis(out)
        centre = np.asarray(c0.origin, float) - d * float(np.dot(c0.origin, d)) + d * float(np.dot(face.center, d))
        pc = PortCandidate(tuple(float(x) for x in centre), tuple(float(x) for x in out), 0.0, 0, 0.0, dia, None,
                           tuple(float(x) for x in face.center), kind="thread_candidate",
                           ref_dir=tuple(float(x) for x in uo), source="thread_bore")
        candidates = sorted(match, key=lambda t: min(abs(dia - t["minor"]), abs(dia - t["major"])))
        pc.thread_size_candidates = [dict(name=t["name"], dn=int(t["dn"]), minor_mm=float(t["minor"]), major_mm=float(t["major"])) for t in candidates]
        pc.end_geometry = {"connection_gender_candidate": "female", "connection_gender_confirmed": False,
                           "thread_standard_candidate": "BSP screening only", "thread_standard_confirmed": False}
        pc.notes.append(f"smooth bore {dia:.1f} mm is geometrically compatible with BSP size candidate(s) {', '.join(t['name'] for t in candidates)}; this does NOT prove a thread, thread standard, gender, pitch or sealing form. Confirm on exact pump drawing/section.")
        ports.append(pc)
    return ports


def _same_port(a, center, normal):
    n = _unit(normal)
    # Opposed ports may be coaxial (e.g. inline pumps) but are distinct physical connections.
    if float(np.dot(_unit(a.outward_normal), n)) < PARALLEL_TOL: return False
    d = np.asarray(center, float) - np.asarray(a.center, float)
    return np.linalg.norm(d - np.dot(d, n) * n) < FACE_CENTRE_TOL_MM and abs(np.dot(d, n)) < FACE_AXIAL_TOL_MM


def port_from_plane(p: PlaneFace, body_center=None, table=None, threads=None):
    """Return an annular-face candidate only. OD/bore resemblance is not proof of a flange or thread."""
    table = table if table is not None else load_flange_table()
    threads = threads if threads is not None else load_threads()
    if p.outer_r is None and p.inner_r is None: return None
    n = _unit(p.normal)
    if body_center is not None and float(np.dot(np.asarray(p.center) - np.asarray(body_center, float), n)) < 0:
        n = -n
    uo, _ = _basis(n)
    bore = 2 * p.inner_r if p.inner_r else 0.0
    od = 2 * p.outer_r if p.outer_r else None
    if od:
        m = [f for f in table if abs(f["od"] - od) <= 2.0]
        if m and bore and 0.25 * od <= bore <= 0.8 * od:
            f = min(m, key=lambda f: abs(f["dn"] - bore))
            nh = f["holes"]
            pc = PortCandidate(tuple(float(x) for x in p.center), tuple(float(x) for x in n), 0.0, 0, 0.0, bore, od,
                               tuple(float(x) for x in p.center), kind="flange_candidate", ref_dir=tuple(float(x) for x in uo),
                               hole_angles_deg=[], source="face")
            pc.nominal_matches = [{"dn": f["dn"], "pn": f["pn"], "exact_drilling": False,
                                   "issues": ["bolt holes and PCD are absent: pattern cannot be measured; row shown as a reference only"]}]
            pc.notes.append(f"annular face OD {od:.1f} mm / bore {bore:.1f} mm resembles catalogue flange geometry only; no bolt holes/PCD/pattern measured. No DN/PN assigned.")
            return pc
    if bore:
        from boostercad.interfaces.port_openings import match_thread_diameter   # tap-drill aware (core hole ~1.2 mm under the minor)
        t = match_thread_diameter(bore, threads)
        if t:
            t = t[0]
            pc = PortCandidate(tuple(float(x) for x in p.center), tuple(float(x) for x in n), 0.0, 0, 0.0, bore, None,
                               tuple(float(x) for x in p.center), kind="thread_candidate",
                               ref_dir=tuple(float(x) for x in uo), source="face")
            pc.thread_size_candidates = [dict(name=t["name"], dn=int(t["dn"]), minor_mm=float(t["minor"]), major_mm=float(t["major"]))]
            pc.end_geometry = {"connection_gender_candidate": "female", "connection_gender_confirmed": False,
                               "thread_standard_candidate": "BSP screening only", "thread_standard_confirmed": False}
            pc.notes.append(f"annular opening bore {bore:.1f} mm is compatible with BSP candidate {t['name']} by diameter only; thread is not geometrically proven.")
            return pc
    return None


def detect_holeless_flange_ports(planes, existing, body_center=None, table=None):
    """Flanges whose bolt holes are NOT modelled: an outward-facing circular annulus whose OD equals a standard flange OD."""
    table = table if table is not None else load_flange_table()
    bc = None if body_center is None else np.asarray(body_center, float)
    out = []
    for p in planes:
        if p.outer_r is None or p.inner_r is None: continue
        if bc is not None and float(np.dot(np.asarray(p.center) - bc, _unit(p.normal))) <= 0: continue
        if any(_same_port(e, p.center, p.normal) for e in existing + out): continue
        pc = port_from_plane(p, bc, table, threads=[])
        if pc is not None: out.append(pc)
    return out
