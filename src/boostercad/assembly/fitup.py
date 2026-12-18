"""Fit-up: the moves a fitter makes on site when one part would hit another.

Runs after the first build (pipeline.generate). A clash is cleared with a real installation move, not by
failing the model; each move is logged in plan.notes. A clash that no allowed move clears stays in the model
and is reported as a WARNING (the full interference check still lists it).

1. Pump-flange bolting. Pump castings may leave little room behind the flange. When the nut, washer and
   thread end behind the pump flange hit the casing, the bolts of that joint are turned round (head and
   washer on the pump side, nut on the free side). The straight path to push the bolts in from the pump
   side is checked as well and reported when the casing blocks it.
2. Valve operators. A lever, handle, T-wrench or shaft end that hits another part is moved, smallest move first:
   a. the lever/handle is mounted the other way round on its stem (180 deg about the stem axis; GF 039 hand lever
      left/right mounting per the GF manual 3.1, ball-valve levers and handles); the valve body stays put;
   b. if that does not clear it (or the operator is a symmetric T-wrench), the whole valve is turned about the
      pipe axis, trying both lever sides at each step: GF 039 wafer and flanged ball valves in whole bolt
      pitches, so every stud stays in its hole, stem never below horizontal; threaded ball valves (DACOM DJV-2B:
      drain, gauge isolation, threaded isolation) in 15 degree steps on the thread;
   c. otherwise the clash stays and is reported as a WARNING.
   A GF 039G reduction gear is remounted on the 4-bolt ISO 5211 flange in 90 deg steps (handwheel to the other
   side, or along the pipe) in place of the lever reversal; the valve turn of step b tries every gear position.
   Valves covered: GF 039 (lever kit or 039G gear), flanged ball valves (L&T / Genebre lever, tube handle, T-wrench) and the
   DACOM DJV-2B handle. No other component in the library has a separately turnable operator.
"""
from __future__ import annotations
import copy
import math
import re
import numpy as np

CLASH_MM3 = 0.01              # same threshold as validation.checks.INTERFERENCE_MIN_MM3
OPERATOR_LABELS = ("GF039_Lever_DRAFT", "GF039_Lever_Grip_DRAFT", "GF039_Shaft_DRAFT", "GF039_IndexPlate_DRAFT", "GF039_Latch_DRAFT",
                   "BV_Handle_SS304_DRAFT", "BV_HandleSleeve_Plastic_DRAFT", "BV_Wrench_DRAFT")
UP = np.array((0.0, 0.0, 1.0))


def _is_operator(lbl):
    return lbl in OPERATOR_LABELS or lbl.startswith("GF039G_")


def _rot(v, axis, deg):
    """Rotate v about the unit vector axis by deg (right hand)."""
    v, k = np.asarray(v, float), np.asarray(axis, float) / np.linalg.norm(axis)
    t = math.radians(deg)
    return v * math.cos(t) + np.cross(k, v) * math.sin(t) + k * np.dot(k, v) * (1 - math.cos(t))


_PIECES = {}  # id(shape) -> (shape, its solids)
_BOXES = {}   # id(shape) -> (shape, box): bounding boxes of helical bolts are slow; resolve() clears it


def _bbox(sh):
    hit = _BOXES.get(id(sh))
    if hit is not None and hit[0] is sh:
        return hit[1]
    b = sh.BoundingBox()
    box = np.array((b.xmin, b.ymin, b.zmin)), np.array((b.xmax, b.ymax, b.zmax))
    _BOXES[id(sh)] = (sh, box)
    return box


def _overlap(a, b):
    return bool(np.all(a[1] >= b[0]) and np.all(b[1] >= a[0]))


def _pieces(other, bb):
    """The solids of other whose boxes overlap bb (a pump STEP is hundreds of solids; testing only the
    nearby ones keeps the exact Boolean fast)."""
    hit = _PIECES.get(id(other))
    if hit is None or hit[0] is not other:
        hit = _PIECES[id(other)] = (other, other.Solids())
    subs = hit[1]
    return [x for x in subs if _overlap(bb, _bbox(x))] if len(subs) > 1 else [other]


def _first_hit(shapes, others):
    """(part name, volume) of the first exact positive-volume overlap between shapes and others, else None."""
    for sh in shapes:
        bb = _bbox(sh)
        for part, lbl, other in others:
            if not _overlap(bb, _bbox(other)):
                continue
            v = sum(sh.intersect(x).Volume() for x in _pieces(other, bb))
            if v > CLASH_MM3:
                return f"{part.name} {lbl}".strip(), v
    return None


def _clear_depth(part, pump_w):
    """Axial room behind the pump flange at the nuts: distance from the flange back face to the nearest casing material."""
    env = _placed(_bolt_envelopes(part, "nut_pump"), part)
    o, n, depth = np.asarray(part.origin, float), np.asarray(part.axis, float), None
    for e in env:
        bb = _bbox(e)
        for x in _pieces(pump_w, bb):
            c = e.intersect(x)
            if c.Volume() > CLASH_MM3:
                lo, hi = _bbox(c)
                corners = np.array([[a, b_, cc] for a in (lo[0], hi[0]) for b_ in (lo[1], hi[1]) for cc in (lo[2], hi[2])])
                d = -float(np.max((corners - o) @ n))
                depth = d if depth is None else min(depth, d)
    return depth


def _pump_world(plan, part, pump_shape):
    import cadquery as cq
    m = re.search(r"_P(\d+)_", part.name)
    pump = next((p for p in plan.parts if p.kind == "pump" and m and p.name == f"Pump_{m[1]}"), None)
    return None if pump is None else (pump, pump_shape.moved(cq.Location(cq.Vector(*pump.origin))))


def _bolt_envelopes(part, region):
    """Keep-out solids in the stud set's local frame (clamp stack z in [0, clamp]) at every hole.
    region: 'nut_pump' (normal set, pump side), 'head_pump' (turned round, pump side),
    'insert' (straight path to push a turned-round bolt in from the pump side),
    'nut_far' (turned round, free side)."""
    import cadquery as cq
    from boostercad.geometry.cadutil import cylinder, hex_prism
    from boostercad.components import hardware
    p = part.params; b = p["bolt"]; c, L = float(p["clamp"]), float(p["L"])
    wt, m, hh, af, d = b["washer_t"], b["nut_h"], b["head_h"], b["nut_af"], b["d"]
    r_w, r_e = b["washer_od"] / 2, b.get("e", af / math.cos(math.radians(30))) / 2
    if region == "nut_pump":
        tip = c + wt - L
        solids = [cylinder(r_w, wt, -wt), hex_prism(af, m, -wt - m), cylinder(d / 2, -wt - m - tip, tip)]
    elif region == "head_pump":
        solids = [cylinder(r_w, wt, -wt), hex_prism(af, hh, -wt - hh)]
    elif region == "insert":
        solids = [cylinder(r_e, L, -wt - hh - L)]
    else:   # nut_far: head bearing face at -wt, so the tip is at L - wt
        solids = [cylinder(r_w, wt, c), hex_prism(af, m, c + wt), cylinder(d / 2, max(0.1, L - wt - c - wt - m), c + wt + m)]
    out = []
    for x, y in hardware.bolt_positions(p["pcd"], p["angles"]):
        for s in solids:
            out.append(s.translate(cq.Vector(x, y, 0)))
    return out


def _placed(shapes, part):
    from boostercad.geometry.cadutil import place
    return [place(s, part.origin, part.xdir, part.axis) for s in shapes]


def orient_pump_bolts(plan, built, pump_shape):
    """Turn pump-joint bolts round when the nut side hits the casing. Returns the names of changed parts."""
    changed, cache = [], {}
    for part in plan.parts:
        if part.kind != "bolts" or not part.params.get("pump_joint") or part.params.get("flip"):
            continue
        pw = _pump_world(plan, part, pump_shape)
        if pw is None:
            continue
        pump, pump_w = pw
        key = (part.name.split("_P")[0], tuple(np.round(np.subtract(part.origin, pump.origin), 3)), tuple(np.round(part.axis, 6)))
        if key not in cache:
            others = [(pump, "", pump_w)]
            if _first_hit(_placed(_bolt_envelopes(part, "nut_pump"), part), others) is None:
                cache[key] = None
            else:
                head = _first_hit(_placed(_bolt_envelopes(part, "head_pump"), part), others)
                far = insert = None
                if head is None:
                    near = [(q, lbl, sh) for q, lbl, sh in built if q is not part and q.kind != "pump"]
                    far = _first_hit(_placed(_bolt_envelopes(part, "nut_far"), part), near)
                    insert = _first_hit(_placed(_bolt_envelopes(part, "insert"), part), others)
                cache[key] = (head, far, insert, _clear_depth(part, pump_w) if head is not None else None)
        res = cache[key]
        if res is None:
            continue
        head, far, insert, depth = res
        b = part.params["bolt"]
        if head is None and far is None:
            part.params["flip"] = True
            changed.append(part.name)
            msg = (f"{part.name}: the nut, washer and thread end behind the pump flange hit the pump casing; "
                   f"bolts turned round (head on the pump side, nut on the free side), {part.params['designation']}.")
            plan.notes.append(msg)
            if insert is not None:
                plan.warnings.append(f"{part.name}: with the heads on the pump side, the straight path to push the "
                                     f"{b['thread']} bolts in from behind the pump flange is blocked by the casing in the pump STEP "
                                     f"(the STEP may be simplified). Check the pump GA drawing; studs or a different bolting may be needed.")
        else:
            if head is not None:
                room = f"about {depth:.1f} mm" if depth is not None else "too little room"
                plan.warnings.append(f"{part.name}: the pump STEP leaves {room} behind the pump flange at the {b['thread']} nuts; "
                                     f"nut + washer + 2 threads need {b['nut_h'] + b['washer_t'] + 2 * b['pitch']:g} mm and a turned-round "
                                     f"head + washer {b['head_h'] + b['washer_t']:g} mm, so neither fits. Check the pump GA drawing "
                                     "(the supplier STEP may be simplified; studs in tapped holes or spot faces may apply).")
            else:
                plan.warnings.append(f"{part.name}: the pump-side nuts hit the casing; turned round, the free-side nuts would hit "
                                     f"{far[0]}. Check the pump GA drawing for the bolting space.")
    return changed


def _hole_angles(part):
    return part.params.get("bolt_angles") if part.kind == "bfv" else part.params.get("angles") if part.kind == "flanged_valve" else None


def _operator_steps(part):
    """Candidate turns of the whole valve about the pipe axis, smallest first. Flanged/wafer valves turn in whole
    bolt pitches that map every hole onto a hole; their stem never points below horizontal. Threaded valves: 15 deg."""
    flanged = part.kind == "bfv" or (part.kind == "flanged_valve" and part.params.get("role") == "ball")
    if flanged and _hole_angles(part):
        holes = _hole_angles(part); pitch = 360.0 / len(holes)
    elif part.kind in ("bsp_ball", "gauge_isolation", "dacom_djv2b"):
        holes, pitch = None, 15.0
    else:
        return []
    steps = []
    for k in range(1, int(180 // pitch) + 1):
        for sgn in (1, -1):
            t = sgn * k * pitch
            if abs(t) <= 180 + 1e-9 and t not in steps:
                steps.append(t)
    if holes:
        steps = [t for t in steps if all(min(abs((a + t - b + 180.0) % 360.0 - 180.0) for b in holes) < 0.5 for a in holes)]
    if flanged:
        steps = [t for t in steps if np.dot(_rot(part.xdir, part.axis, t), UP) >= -1e-6]
    return steps


def _can_reverse(part):
    """True when the operator can be mounted the other way round on its stem (180 deg about the stem axis):
    GF 039 hand lever left/right mounting (GF manual 3.1), ball-valve levers and handles. A T-wrench is symmetric."""
    if part.kind == "bfv":
        return part.params.get("mode") == "gf039" and part.params.get("config") == "lever"
    if part.kind == "flanged_valve":
        return part.params.get("role") == "ball" and part.params.get("op") != "wrench"
    return part.kind in ("bsp_ball", "gauge_isolation", "dacom_djv2b")


def _mounts(part):
    """(params key, positions with the current one first) for remounting the operator on its stem."""
    if part.kind == "bfv" and part.params.get("mode") == "gf039" and part.params.get("config") == "gear":
        m0 = float(part.params.get("gear_turn", 0)) % 360
        return "gear_turn", [m0] + [(m0 + k) % 360 for k in (180, 90, 270)]
    if _can_reverse(part):
        f0 = bool(part.params.get("lever_flip"))
        return "lever_flip", [f0, not f0]
    return None, [None]


def _turned(part, theta, flip=None, key="lever_flip"):
    q = copy.copy(part)
    q.params = dict(part.params)
    q.xdir = tuple(float(x) for x in _rot(part.xdir, part.axis, theta))
    for k in ("bolt_angles", "angles"):
        if theta and q.params.get(k):
            # local hole angles shift by -theta so every stud keeps its world position
            q.params[k] = [a - theta for a in part.params[k]]
    if flip is not None:
        q.params[key] = flip
    return q


def clock_operators(plan, built, pump_shape):
    """Clear an operator clash with the smallest real move: (1) reverse the lever/handle on its stem; (2) turn the
    whole valve about the pipe axis (bolt pitches / 15 deg), trying both lever sides at each step. Returns the
    names of changed parts."""
    from boostercad.assembly.builder import build_part_shapes
    changed = []
    pumps = {p.name: p for p in plan.parts if p.kind == "pump"}
    done = {}
    for idx, part in enumerate(plan.parts):
        steps = _operator_steps(part)
        mkey, mounts = _mounts(part)
        if not steps and mkey is None:
            continue
        ops = [sh for q, lbl, sh in built if q is part and _is_operator(lbl)]
        if not ops:
            continue
        m = re.search(r"_P(\d+)", part.name)
        pump = pumps.get(f"Pump_{m[1]}") if m else None
        key = None if pump is None else (re.sub(r"_P\d+", "", part.name), tuple(np.round(np.subtract(part.origin, pump.origin), 3)),
                                         tuple(np.round(part.axis, 6)), tuple(np.round(part.xdir, 6)))
        if key is not None and key in done and done[key] is None:
            continue    # an identical copy beside another pump was already clear
        others = [(q, lbl, sh) for q, lbl, sh in built if q is not part]
        hit = _first_hit(ops, others)
        if key is not None:
            done[key] = hit
        if hit is None:
            continue
        flip0 = mounts[0]
        moves = [(0.0, m) for m in mounts[1:]] + [(t, m) for t in steps for m in mounts]
        for theta, flip in moves:
            trial = _turned(part, theta, flip, mkey)
            trial_ops = [sh for lbl, sh in build_part_shapes(trial, pump_shape) if _is_operator(lbl)]
            if _first_hit(trial_ops, others) is None:
                plan.parts[idx] = trial
                changed.append(trial.name)
                lever = "T-wrench" if part.params.get("op") == "wrench" else "lever" if part.kind in ("bfv", "flanged_valve") else "handle"
                if mkey == "gear_turn":
                    lever = "gearbox/handwheel"
                    turn = f"gearbox remounted {(flip - flip0) % 360:.0f} deg on the 4-bolt ISO 5211 flange"
                    plan.notes.append(f"{part.name}: the {lever} hit {hit[0]} ({hit[1]:.0f} mm3); " + (
                        f"{turn}; the valve body was not moved." if not theta else
                        f"the valve was turned {theta:+.0f} deg about the pipe axis ({abs(theta) / (360.0 / len(_hole_angles(part))):.0f} bolt pitch(es), "
                        f"the studs stay in their holes)" + (f"; {turn}." if flip != flip0 else ".")))
                elif not theta:
                    plan.notes.append(f"{part.name}: the {lever} hit {hit[0]} ({hit[1]:.0f} mm3); {lever} mounted the other way round on the stem "
                                      "(turned 180 deg about the stem axis); the valve body was not moved.")
                else:
                    how = (f"{abs(theta) / (360.0 / len(_hole_angles(part))):.0f} bolt pitch(es), the studs stay in their holes"
                           if _hole_angles(part) else "turned on its thread")
                    first = (f"reversing the {lever} on the stem did not clear it, so " if mkey else
                             f"the {lever} is symmetric and cannot be reversed, so ")
                    plan.notes.append(f"{part.name}: the {lever} hit {hit[0]} ({hit[1]:.0f} mm3); {first}the valve was turned {theta:+.0f} deg "
                                      f"about the pipe axis ({how}){'; lever mounted the other way round' if flip != flip0 else ''}.")
                break
        else:
            plan.warnings.append(f"{part.name}: the operator hits {hit[0]} with the lever either way round and in every allowed valve position; "
                                 "move the valve or change the layout.")
    return changed


def resolve(plan, pump_shape):
    """Build, apply the fit-up moves, rebuild when anything moved. Returns (assembly, built)."""
    from boostercad.assembly.builder import build_assembly, clear_cache
    _BOXES.clear(); _PIECES.clear(); clear_cache()
    asm, built = build_assembly(plan, pump_shape)
    changed = orient_pump_bolts(plan, built, pump_shape)
    if changed:
        asm, built = build_assembly(plan, pump_shape)
    moved = clock_operators(plan, built, pump_shape)
    if moved:
        asm, built = build_assembly(plan, pump_shape)
    _BOXES.clear(); _PIECES.clear(); clear_cache()
    return asm, built
