"""Non-flanged port detection: tapped openings in flat faces, and plain pipe-end / male-thread spigots.

Learned from real pump STEP files (Grundfos CM 25 / CM 32 "Rp" pumps):
  * the ports are CIRCULAR OPENINGS in one large flat casting face (outer radius >> pipe size), both facing
    the same way; the planar face has the opening as an inner boundary, nothing else says "port";
  * the opening diameter is the TAP-DRILL (core) diameter, about 1.1-1.2 mm UNDER the thread minor diameter
    (CM32: dia 55.6 vs G 2 minor 56.66; CM25: dia 43.6 vs G 1 1/2 minor 44.85);
  * the thread itself is helical/B-spline geometry, so no cylinder with the thread diameter exists.
A detector that needs a bore cylinder or a tolerance of 1.0 mm therefore misses these pumps completely.

Everything returned is a CANDIDATE: the thread designation, the DN and the hydraulic role are confirmed by the user.
"""
from __future__ import annotations
import numpy as np
from boostercad.interfaces.port_detection import PortCandidate, _unit, _basis, _same_port, load_threads

TAP_DRILL_BELOW_MINOR_MM = 1.6   # core-hole diameters sit up to ~1.2 mm under the thread minor diameter
OPENING_MIN_R_MM = 3.0           # retain small instrument/small-pump ports as low-confidence candidates
OPENING_MAX_R_MM = 500.0         # support large split-case/process pump nozzles
SPIGOT_MIN_LENGTH_MM = 12.0
SPIGOT_OD_REL_TOL = 0.012        # measured OD vs catalogue pipe OD
MALE_THREAD_TOL_MM = 0.7         # measured OD vs thread major diameter
SPIGOT_MIN_WALL_MM = 0.8


def match_thread_diameter(dia, threads):
    """BSP threads whose (female) bore could produce this measured diameter, best first.

    Accepts the minor diameter, the tap-drill/core diameter (up to 1.6 mm below the minor) and anything up to the
    major diameter. The windows of neighbouring sizes do not overlap, so the result is unambiguous.
    """
    hits = [t for t in threads if t["minor"] - TAP_DRILL_BELOW_MINOR_MM <= dia <= t["major"] + 0.6]
    return sorted(hits, key=lambda t: min(abs(dia - t["minor"]), abs(dia - (t["minor"] - 1.1)), abs(dia - t["major"])))


def opening_to_port(center, normal, radius, threads, source="opening"):
    """Return a geometry-only candidate for a circular opening, whether or not it resembles BSP.

    BSP diameter matching is only an advisory clue. Every unrecognized opening is
    still retained as an unclassified port candidate so NPT, metric, proprietary,
    sanitary and other pump connections are not silently omitted.
    """
    dia = float(2 * radius)
    matches = match_thread_diameter(dia, threads)
    n = _unit(normal); c = tuple(float(x) for x in center)
    if matches:
        t = matches[0]
        pc = PortCandidate(c, tuple(float(x) for x in n), 0.0, 0, 0.0, dia, None, c,
                           kind="thread_candidate", ref_dir=tuple(float(x) for x in _basis(n)[0]), source=source)
        pc.thread_size_candidates = [dict(name=t["name"], dn=int(t["dn"]), minor_mm=float(t["minor"]), major_mm=float(t["major"])) for t in matches]
        pc.end_geometry = {"connection_gender_candidate": "female", "connection_gender_confirmed": False,
                           "thread_standard_candidate": "BSP screening only", "thread_standard_confirmed": False}
        pc.notes.append(
            f"measured circular opening {dia:.1f} mm is diameter-compatible with BSP screening candidate {t['name']} "
            f"(minor {t['minor']:.1f} / major {t['major']:.1f}); this does NOT establish a BSP thread. "
            "NPT, metric, proprietary or plain-bore interfaces remain possible; confirm standard, designation, gender and seal on exact pump GA/section."
        )
    else:
        pc = PortCandidate(c, tuple(float(x) for x in n), 0.0, 0, 0.0, dia, None, c,
                           kind="unclassified", ref_dir=tuple(float(x) for x in _basis(n)[0]), source=source)
        pc.notes.append(
            f"measured circular opening {dia:.1f} mm; no exact supported BSP size candidate. "
            "Retained as an unclassified connection candidate for model-specific identification from the pump GA/section."
        )
    return pc


def _is_bolt_pattern(openings, r):
    """Conservatively reject repeated equal holes when their radius is small relative to the pattern spread.

    This is only a noise filter. It does not classify any surviving opening as a thread or hydraulic port. Repeated ports on
    a pump head generally occupy a much larger fraction of their spacing than flange bolt holes.
    """
    same = [o for o in openings if abs(o[3] - r) < 0.05]
    if len(same) < 3: return False
    pts = np.array([o[:3] for o in same], float)
    D = float(np.mean(np.linalg.norm(pts - pts.mean(axis=0), axis=1)))
    return r <= 0.3 * D


def detect_opening_ports(planes, existing=(), body_center=None, threads=None):
    """Tapped / bored openings in outward-facing flat faces (the usual way small pumps carry Rp / G ports).

    Coaxial openings (a boss mouth and a deeper bore on one axis) are ONE physical port: the outermost mouth is kept and the
    others are named in its notes, so the result does not depend on the order of faces in the file.
    """
    threads = threads if threads is not None else load_threads()
    bc = None if body_center is None else np.asarray(body_center, float)
    existing = list(existing or ()); cands = []
    for p in planes:
        if not getattr(p, "openings", None): continue
        n = _unit(p.normal)
        if bc is not None and float(np.dot(np.asarray(p.center, float) - bc, n)) <= 0: continue   # a port mouth faces AWAY from the pump
        for cx, cy, cz, r in p.openings:
            if not (OPENING_MIN_R_MM <= r <= OPENING_MAX_R_MM): continue
            if _is_bolt_pattern(p.openings, r): continue                # a bolt-hole pattern, not a port
            c = (cx, cy, cz)
            if any(_same_port(e, c, n) for e in existing): continue
            pc = opening_to_port(c, n, r, threads)
            if pc is not None: cands.append((float(np.dot(c, n)), pc))
    out = []
    for _, pc in sorted(cands, key=lambda t: (-t[0], t[1].center)):      # outermost mouth first, then a stable position order
        twin = next((o for o in out if _same_port(o, pc.center, pc.outward_normal)), None)
        if twin is None: out.append(pc)
        else:
            gap = abs(float(np.dot(np.asarray(twin.center) - np.asarray(pc.center), _unit(twin.outward_normal))))
            twin.notes.append(f"a coaxial opening of {pc.bore_dia_mm:.1f} mm lies {gap:.0f} mm behind this mouth - check the exact connection mouth against the OEM section drawing")
    return out


def detect_profile_ports(planes, existing=(), body_center=None):
    """Return review candidates for non-circular inner profiles on planar faces.

    Captures oval, obround, rectangular and other shaped openings used by pump
    variants that cannot be represented by a circular DN/thread model. These
    are not automatically promoted to ports or connection standards.
    """
    bc = None if body_center is None else np.asarray(body_center, dtype=float)
    existing = list(existing or ())
    out = []
    for plane in planes:
        profiles = getattr(plane, "profiles", ()) or ()
        if not profiles:
            continue
        n = _unit(plane.normal)
        if bc is not None and float(np.dot(np.asarray(plane.center, float) - bc, n)) <= 0:
            continue
        for profile in profiles:
            w = float(profile.span_a); h = float(profile.span_b)
            small, large = min(w, h), max(w, h)
            area = float(profile.area_mm2)
            # Ignore tiny slots/marks and malformed wire records. This is a candidate
            # filter, not a manufacturer size range.
            if not np.all(np.isfinite([w, h, area, profile.perimeter_mm])):
                continue
            if small < 5.0 or large > 2500.0 or area < 50.0:
                continue
            c = tuple(float(x) for x in profile.center)
            if any(_same_port(e, c, n) for e in existing + out):
                continue
            ratio = large / small if small > 0 else float("inf")
            pc = PortCandidate(c, tuple(float(x) for x in n), 0.0, 0, 0.0, 0.0, None, c,
                               kind="profile_candidate", source="profile")
            pc.opening_shape = str(profile.shape)
            pc.opening_width_mm = w
            pc.opening_height_mm = h
            pc.opening_area_mm2 = area
            pc.opening_perimeter_mm = float(profile.perimeter_mm)
            pc.notes.append(
                f"non-circular inner profile detected: {profile.shape}, measured envelope {w:.1f} x {h:.1f} mm, "
                f"area {area:.1f} mm2, perimeter {profile.perimeter_mm:.1f} mm, aspect ratio {ratio:.2f}. "
                "This may be an oval/rectangular hydraulic opening, a coupling interface or a non-hydraulic casting feature; "
                "connection family, flow passage, standard, sealing face and hydraulic role are not inferred. Confirm on the exact pump GA/section."
            )
            out.append(pc)
    return out


def _merge_external(cyls):
    """Coaxial, equal-radius, touching external cylinder faces -> one record per physical cylinder."""
    groups = []
    for c in cyls:
        if c.is_hole or c.radius <= 0: continue
        d = _unit(c.axis); k = int(np.argmax(np.abs(d) > 1e-6))
        if d[k] < 0: d = -d
        o = np.asarray(c.origin, float); t = float(o @ d); perp = o - t * d
        lo, hi = t - abs(c.length) / 2, t + abs(c.length) / 2
        for g in groups:
            if (float(g["d"] @ d) > 0.9995 and abs(g["r"] - c.radius) < 0.05 and np.linalg.norm(g["perp"] - perp) < 0.2
                    and lo <= g["hi"] + 0.1 and hi >= g["lo"] - 0.1):
                g["lo"], g["hi"] = min(g["lo"], lo), max(g["hi"], hi); break
        else:
            groups.append({"d": d, "perp": perp, "r": c.radius, "lo": lo, "hi": hi})
    return groups


def detect_spigot_ports(cyls, planes, existing=(), body_center=None, pipes=None, threads=None):
    """External cylinders ending in an outward flat face: pipe ends (open) and male-threaded stubs (open or closed).

    A pipe-OD match needs an OPEN end (a real bore and wall); a male-thread match is accepted open or closed because a
    plugged stub is a legitimate port. Shafts and bosses of other diameters never match.
    """
    from boostercad.engineering.pipe_catalogue import PipeCatalogue
    pipes = pipes if pipes is not None else PipeCatalogue.load().pipes
    threads = threads if threads is not None else load_threads()
    bc = None if body_center is None else np.asarray(body_center, float)
    existing = list(existing or ()); out = []
    for g in _merge_external(cyls):
        if g["hi"] - g["lo"] < SPIGOT_MIN_LENGTH_MM: continue
        dia = 2 * g["r"]
        pipe = min(pipes, key=lambda p: abs(p.od_mm - dia)); pipe_ok = abs(pipe.od_mm - dia) <= SPIGOT_OD_REL_TOL * dia
        male = [t for t in threads if abs(t["major"] - dia) <= MALE_THREAD_TOL_MM]
        d = g["d"]
        for sign, end in ((1.0, g["hi"]), (-1.0, g["lo"])):
            best = None
            for p in planes:
                pn = _unit(p.normal)
                if float(pn @ (d * sign)) < 0.995: continue
                pc_ = np.asarray(p.center, float); t = float(pc_ @ d)
                lateral = float(np.linalg.norm(pc_ - t * d - g["perp"]))
                if lateral > 2.5 or abs(t - end) > 2.0: continue
                if p.outer_r is not None and abs(p.outer_r - g["r"]) > 0.8: continue
                open_end = p.inner_r is not None and p.outer_r is not None and (p.outer_r - p.inner_r) >= SPIGOT_MIN_WALL_MM and p.inner_r >= 0.3 * p.outer_r
                if not open_end and not male and not pipe_ok: continue   # an unrecognised solid boss is not enough evidence
                if bc is not None and float(np.dot(pc_ - bc, d * sign)) <= 0: continue
                if best is None or p.area > best[0].area: best = (p, open_end)
            if best is None: continue
            p, open_end = best
            centre = tuple(float(x) for x in (g["perp"] + d * end)); normal = tuple(float(x) for x in d * sign)
            if any(_same_port(e, centre, normal) for e in existing + out): continue
            bore = 2 * p.inner_r if open_end else 0.0
            if pipe_ok and male:
                detected_kind = "unclassified"
            elif male:
                detected_kind = "thread_candidate"
            elif open_end and pipe_ok:
                detected_kind = "plain_candidate"
            elif open_end:
                detected_kind = "unclassified"
            else:
                detected_kind = "unclassified"
            pc = PortCandidate(centre, normal, 0.0, 0, 0.0, bore, dia, centre, kind=detected_kind,
                               ref_dir=tuple(float(x) for x in _basis(np.asarray(normal))[0]), source="spigot")
            if male:
                pc.thread_size_candidates = [dict(name=t["name"], dn=int(t["dn"]), minor_mm=float(t["minor"]), major_mm=float(t["major"])) for t in male]
                pc.end_geometry = {"connection_gender_candidate": "male", "connection_gender_confirmed": False,
                                   "thread_standard_candidate": "BSP screening only", "thread_standard_confirmed": False}
            if pipe_ok and male:
                t_names = ", ".join(t["name"] for t in male)
                pc.notes.append(f"ambiguous external stub: OD {dia:.1f} mm matches both pipe DN{pipe.dn} OD and possible thread major-diameter candidate(s) {t_names}; cannot identify plain vs threaded end from this geometry.")
            elif male:
                t_names = ", ".join(t["name"] for t in male)
                pc.notes.append(f"external cylindrical stub OD {dia:.1f} mm is compatible with thread major-diameter candidate(s) {t_names}; thread form, pitch, gender, taper and seal are not proven from this cylinder.")
            elif open_end and pipe_ok:
                pc.notes.append(f"open-ended cylindrical stub OD {dia:.1f} mm is compatible with catalogue pipe DN{pipe.dn} OD {pipe.od_mm:.1f} mm, bore {bore:.1f} mm. It may be a pipe/nozzle, but plain, grooved, bevelled, clamped or proprietary end form, material and preparation are not proven; confirm on pump drawing.")
            elif open_end:
                pc.notes.append(f"open-ended cylindrical stub OD {dia:.1f} mm / ID {bore:.1f} mm is retained as a custom nozzle candidate; it does not match the loaded pipe OD table and is not assigned a DN or end preparation.")
            else:
                pc.notes.append(f"external closed cylindrical stub OD {dia:.1f} mm is a possible connection feature only; there is no matching loaded BSP thread/pipe standard and no bore or thread form is verified.")
            out.append(pc)
    return out
