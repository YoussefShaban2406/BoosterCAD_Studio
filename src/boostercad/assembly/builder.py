"""Turns a BoosterPlan into real CAD solids and a nested cq.Assembly.
STATUS: written, NEVER EXECUTED in authoring session (no CadQuery there)."""
from __future__ import annotations
import cadquery as cq
import numpy as np
from boostercad.assembly.tree import build_tree, realize
from boostercad.components import hardware, piping, valves, threaded, accessories, fittings, gf_butterfly, ball_detail, socla_check, zetkama_strainer, tvn_v651, pressure_gauge, gws_vessel, honeywell_check
from boostercad.geometry.cadutil import place

COLORS = {"folded_base": (0.48,0.53,0.58), "mount_bolt": (0.28,0.30,0.32), "panel_post": (0.48,0.53,0.58), "panel_crossbar": (0.48,0.53,0.58), "mock_panel": (0.83,0.85,0.87), "pump": (0.15, 0.35, 0.75), "pipe": (0.6, 0.62, 0.65), "header": (0.55, 0.58, 0.62),
          "flange": (0.45, 0.47, 0.5), "gauge": (0.2, 0.2, 0.2), "bfv": (0.8, 0.2, 0.15), "nrv": (0.9, 0.55, 0.1),
          "bolts": (0.25, 0.25, 0.25), "vessel": (0.1, 0.3, 0.8), "gasket": (0.95, 0.9, 0.3), "hexnipple": (0.7, 0.7, 0.2), "bsp_ball": (0.8, 0.2, 0.15), "heco_r207": (0.73, 0.73, 0.68), "heco_en10241": (0.72, 0.75, 0.78), "honeywell_check": (0.78, 0.58, 0.28), "strainer_192": (0.80, 0.62, 0.26), "dacom_djv2b": (0.58, 0.61, 0.65), "flanged_valve": (0.75, 0.25, 0.2), "flex": (0.15, 0.15, 0.15), "rhs": (0.2, 0.55, 0.3)}


def _world(shape, part):
    return place(shape, part.origin, part.xdir, part.axis)


# Local (unplaced) solids of identical parts, built once per generation and shared by every placement:
# place() uses Shape.moved(), so all copies reference one OpenCascade TShape - one B-rep in memory, one mesh in
# the viewer. Cleared by fitup.resolve() at the start and end of each generation.
_LOCAL = {}


def _freeze(v):
    if isinstance(v, dict): return tuple(sorted((str(k), _freeze(x)) for k, x in v.items()))
    if isinstance(v, (list, tuple)): return tuple(_freeze(x) for x in v)
    if isinstance(v, np.ndarray): return _freeze(v.tolist())
    if isinstance(v, (float, np.floating)): return round(float(v), 9)
    if isinstance(v, np.integer): return int(v)
    return v


def _memo(kind, p, fn):
    """fn(p) -> [(label, local shape)], cached on (kind, params). Callers place the result with _world / moved only."""
    try:
        key = (kind, _freeze(p)); hash(key)
    except TypeError:
        return fn(p)
    hit = _LOCAL.get(key)
    if hit is None:
        hit = _LOCAL[key] = list(fn(p))
    return hit


def clear_cache():
    _LOCAL.clear()


def build_part_shapes(part, pump_shape=None):
    """Return list of (label, world shape) for one planned part."""
    k, p = part.kind, part.params
    if k == "pump":
        return [("", pump_shape.moved(cq.Location(cq.Vector(*part.origin))))]
    if k == "pipe":
        if "saddle_center" in p:
            from boostercad.assembly.connections import saddle_pipe
            return [("", saddle_pipe(part))]
        return [(lbl, _world(sh, part)) for lbl, sh in _memo(k, {"od": p["od"], "wall": p["wall"], "length": p["length"]},
                                                              lambda q: [("", piping.pipe(q["od"], q["wall"], q["length"]))])]
    if k == "header":
        h = _world(piping.pipe(p["od"], p["wall"], p["length"]), part)
        for (pt, d, dia) in p["cuts"]:   # open the header wall where each branch enters
            h = h.cut(cq.Solid.makeCylinder(dia / 2, p["od"], cq.Vector(*pt) - cq.Vector(*d) * p["od"], cq.Vector(*d)))
        return [("", h)]
    if k == "flange":
        return [(lbl, _world(sh, part)) for lbl, sh in _memo(k, p, lambda q: [("", piping.flange(q))])]
    if k in ("folded_base","mount_bolt","panel_post","panel_crossbar","mock_panel"):
        from boostercad.components.folded_chassis import build
        return [(lbl,_world(sh,part)) for lbl,sh in _memo(k, p, lambda q: build(k, q))]
    if k == "rhs":
        return [("", _world(piping.rhs(p["length"], p["v"], p["h"], p["t"]), part))]
    if k == "flex":
        return [(lbl, _world(sh, part)) for lbl, sh in _memo(k, p, piping.flexible_joint)]
    if k == "heco_r207":
        from boostercad.components.manufacturer_threaded import FittingConfig, NIPPLE_KINDS, build_fitting
        fitted = _memo(k, {"dn": int(p["dn"])}, lambda q: list(build_fitting(FittingConfig("Pipe nipple", NIPPLE_KINDS[2], q["dn"], "EN 1.4404 (316L)"))[0].items()))
        return [(lbl, _world(sh, part)) for lbl, sh in fitted]
    if k == "heco_en10241":
        from boostercad.components.manufacturer_threaded import FittingConfig, ADAPTER_KINDS, build_fitting
        fitted = _memo(k, {"dn": int(p["dn"])}, lambda q: list(build_fitting(FittingConfig("Male adapter", ADAPTER_KINDS[0], q["dn"], "EN 1.4404 (316L)"))[0].items()))
        if p.get("plain_end_at_origin"):    # pump-side nipple: weld end on the plain pump nozzle, male R outward
            return [(lbl, _world(sh, part)) for lbl, sh in fitted]
        # The manufacturer builder stores the plain weld end at local Z=0 and
        # the R male thread at the far end. In the booster branch the pump-side
        # female valve/port must meet the male R thread first; reverse the part
        # so the plain weld end faces the manifold branch pipe.
        turn = cq.Location(cq.Vector(0, 0, float(p["L"])), cq.Vector(1, 0, 0), 180)     # = rotate 180 about X, then +L along Z
        return [(lbl, _world(sh.moved(turn), part)) for lbl, sh in fitted]
    if k == "strainer_192":
        from boostercad.components import strainer_192
        return [(lbl, _world(sh, part)) for lbl, sh in _memo(k, p, strainer_192.build)]
    if k == "honeywell_check":
        return [(lbl, _world(sh, part)) for lbl, sh in _memo(k, p, honeywell_check.build)]
    if k == "syveco_1504":
        from boostercad.components import syveco_1504
        return [(lbl, _world(sh, part)) for lbl, sh in _memo(k, p, syveco_1504.build)]
    if k == "dacom_djv2b":
        return [(lbl, _world(sh, part)) for lbl, sh in _memo(k, p, ball_detail.build)]

    if k == "vessel_boss":
        return gws_vessel.boss(part)
    if k == "drain_saddle_tube":
        from boostercad.assembly.connections import saddle_tap
        return [("Saddle-weld tube (DRAFT)", saddle_tap(part))]
    if k == "gauge_boss":
        return pressure_gauge.boss(part)
    if k in ("gauge_nipple", "gauge_adapter"):
        fn = pressure_gauge.nipple if k == "gauge_nipple" else pressure_gauge.adapter
        return [(lbl,_world(sh,part)) for lbl,sh in _memo(k, p, fn)]
    if k == "gauge":
        return [(lbl, _world(sh, part)) for lbl, sh in _memo(k, p, pressure_gauge.build)]
    if k in ("bfv", "nrv"):
        mode = p.get("mode", "draft")
        if k == "bfv":
            lp = _memo(k, p, {"gf039": gf_butterfly.build, "record": valves.butterfly_from_record}[mode])
        else:                       # KSB BOA-RVK wafer lift check (the only wafer check valve in the library)
            from boostercad.components import ksb_boa_rvk
            lp = _memo(k, p, ksb_boa_rvk.build)
        # valve local origin is at the face centre on the flow axis; flow z=0..T
        return [(lbl, _world(sh, part)) for lbl, sh in lp]
    simple = {"vessel": accessories.vessel, "gasket": fittings.gasket, "hexnipple": threaded.hex_nipple, "bsp_ball": threaded.bsp_ball,
              "gauge_isolation": threaded.bsp_ball, "flanged_valve": piping.flanged_valve}
    if k in simple:
        shapes = _memo(k, p, simple[k])
        if k in ("bsp_ball", "gauge_isolation") and p.get("reverse_installation"):
            turn = cq.Location(cq.Vector(0, 0, float(p["L"])), cq.Vector(1, 0, 0), 180)
            shapes = [(lbl, sh.moved(turn)) for lbl,sh in shapes]
        return [(lbl, _world(sh, part)) for lbl, sh in shapes]
    if k == "bolts":
        out = []
        # every bolt of a joint shares the cached bolt-set solids (placed with moved(), no geometry copy)
        flip = cq.Location(cq.Vector(0, 0, float(p["clamp"])), cq.Vector(1, 0, 0), 180) if p.get("flip") else None   # 180 deg about X at clamp/2
        for i, (x, y) in enumerate(hardware.bolt_positions(p["pcd"], p["angles"])):
            for lbl, sh in hardware.bolt_set(p["bolt"], p["L"], p["clamp"]):
                if flip is not None:   # turned round: head on the z<0 (pump) side, nut on the far side
                    sh = sh.moved(flip)
                out.append((f"{lbl}_{i+1}", _world(sh.moved(cq.Location(cq.Vector(x, y, 0))), part)))
        return out
    raise ValueError(f"unknown part kind {k}")


def build_assembly(plan, pump_shape, name=None):
    """Returns (assembly, built) where built = [(part, label, shape)]. The hierarchy is realised BOTTOM-UP (see tree.py)."""
    name = name or ("Booster Set - DRAFT NOT FOR FABRICATION" if plan.draft else "Booster Set")
    built, items = [], []
    from boostercad.assembly.folded_chassis import PANEL_KINDS, finalize_panel_clearance, verify_panel_clearance
    has_panel = any(p.kind in PANEL_KINDS for p in plan.parts)
    envelope_end = None
    for index in range(len(plan.parts)):
        part = plan.parts[index]
        if has_panel and envelope_end is None and part.group.startswith('Steel Chassis'):
            # The planner appends the chassis after all pumps and hydraulics.
            if any(not p.group.startswith('Steel Chassis') for p in plan.parts[index:]):
                raise ValueError('Panel clearance requires all hydraulic parts to be built before the chassis.')
            envelope_end = finalize_panel_clearance(plan, built)
            part = plan.parts[index]
        shapes = build_part_shapes(part, pump_shape)
        if len(shapes) == 1 and shapes[0][0] == "":
            items.append((part.group, part.name, (shapes[0][1], part.kind))); built.append((part, "", shapes[0][1]))
        else:   # multi-solid part: its own sub-assembly so every solid stays identifiable
            for lbl, sh in shapes:
                items.append((f"{part.group}/{part.name}", f"{part.name}_{lbl}", (sh, part.kind))); built.append((part, lbl, sh))
    verify_panel_clearance(plan,built,envelope_end)
    root = realize(build_tree(items, name), lambda n: cq.Assembly(name=n),
                   lambda a, leaf, payload: _add(a, payload[0], leaf, payload[1]), lambda a, child: a.add(child))
    return root, built


def _add(asm, shape, name, kind):
    r, g, b = gws_vessel.color(name) if "GWS_" in name else tvn_v651.color(name) if "V651_" in name else zetkama_strainer.color(name) if "Z821_" in name else socla_check.color(name) if "SOCLA_Stage" in name or "SOCLA_Central" in name else gf_butterfly.color(name) if "GF039" in name else honeywell_check.color(name) if "Honeywell_" in name else __import__("boostercad.components.strainer_192", fromlist=["color"]).color(name) if "Y192_" in name else ball_detail.color(name) if "BV_" in name else __import__("boostercad.components.ksb_boa_rvk", fromlist=["color"]).color(name) if "KSB_BOA_RVK_" in name else __import__("boostercad.components.syveco_1504", fromlist=["color"]).color(name) if "S1504_" in name else pressure_gauge.color(name) if "Gauge" in name else COLORS.get(kind, (0.5, 0.5, 0.5))
    asm.add(shape, name=name, color=cq.Color(r, g, b, pressure_gauge.opacity(name)) if kind=="gauge" else cq.Color(r, g, b))
