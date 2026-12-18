"""Pure-Python booster layout planner (no CAD kernel). Produces a list of placed parts.
Frame convention for every Part: local +Z = `axis`, local +X = `xdir`, origin = `origin`.
  flange : sealing face at local z=0, body toward local -Z
  pipe/valve/header/studset : extend toward local +Z from z=0
Rules: pipe, flange and bolt dimensions come from verified tables; positions are calculated from the imported pump's
detected ports; any other real-product dimension must be supplied by the user in BoosterOptions (or DRAFT mode is used)."""
from __future__ import annotations
import math
import copy
from dataclasses import dataclass, field
import numpy as np
from boostercad.components.fasteners import required_length, designation
from boostercad.core import fitting_data as FD
from boostercad.engineering.configuration import select_configuration
from boostercad.core.models import Configuration
from boostercad.assembly.options import BoosterOptions
from boostercad.assembly.valve_records import check_record
from boostercad.components import socla_check, ksb_boa_rvk, zetkama_strainer, tvn_v651, pressure_gauge, gws_vessel
from boostercad.components.ball_detail import threaded_parameters, NOTICE as BALL_NOTICE
from boostercad.components import flanged_ball
from boostercad.core.datastatus import load_components, lookup, lookup_hole, bolt_by_thread, resolve_port_bolt, UnverifiedDataError  # noqa: F401 (re-export)
from boostercad.core.models import EngineeringError, Side
from boostercad.engineering import hydraulics as hyd
from boostercad.interfaces.compatibility import Interface

UP = np.array([0.0, 0.0, 1.0])


@dataclass
class Part:
    name: str
    kind: str
    group: str
    origin: tuple
    axis: tuple
    xdir: tuple
    params: dict = field(default_factory=dict)


@dataclass
class PumpInfo:
    name: str
    bbox_min: tuple
    bbox_max: tuple
    mounting_faces: tuple = ()  # measured planar bottom-face bounding rectangles
    mounting_holes: tuple = ()  # measured x,y,diameter,grip of confirmed through holes


@dataclass
class BoosterPlan:
    parts: list = field(default_factory=list)
    joints: list = field(default_factory=list)
    selections: dict = field(default_factory=dict)
    warnings: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    verification: list = field(default_factory=list)   # data-source report
    draft: bool = False
    pitch_mm: float = 0.0
    row_dir: tuple = (0, 1, 0)
    pump_offsets: list = field(default_factory=list)


def _u(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)


def _t(v):
    return tuple(float(x) for x in v)


def _local_angles(world_angles, axis, n):
    s = 1.0 if float(np.dot(axis, n)) > 0 else -1.0
    return [s * a for a in world_angles]


def _row_direction(n_s, n_d):
    c = np.cross(n_s, n_d)
    if np.linalg.norm(c) > 0.1:
        r = _u(c)
    else:
        r = np.cross(n_s, UP)
        if np.linalg.norm(r) < 0.1:
            r = np.array([1.0, 0, 0]) if abs(n_s[0]) < 0.9 else np.array([0, 1.0, 0])
        r = _u(r)
    if r[int(np.argmax(np.abs(r)))] < 0: r = -r
    return r


def _valve_xdir(axis, row):
    a = _u(axis)
    x = UP - np.dot(UP, a) * a if abs(float(np.dot(a, UP))) < 0.9 else np.cross(a, row)
    return _u(x)


def _disc_protrusion(prm, bpipe):
    """How far an open wafer disc reaches past the valve face. GF 039: disc radius from the published face
    chord Q and length L (R = hypot(Q/2, L/2)); other records: half the pipe bore (conservative)."""
    T = float(prm["T"]); dims = prm.get("dims") or {}
    R = math.hypot(float(dims["Q"]) / 2, T / 2) if dims.get("Q") else float(bpipe.id_mm) / 2
    return max(0.0, R - T / 2)


def _angles_even(n):
    return [180.0 / n + k * 360.0 / n for k in range(n)]


def _flange_row(table, dn, holes=None, hole_dia=None, pcd=None, flange_od=None):
    """Return (mating row, complete geometric pattern match).

    DN, hole count, PCD, hole diameter and flange OD must all agree within
    measurement tolerances before an imported pump is described as matching
    an EN 1092-1 drilling pattern.  Otherwise a PN16 row is used only as a
    dimensional starting point for a DRAFT custom mating flange.
    """
    rows = [f for f in table if f["dn"] == dn and f.get("b")]
    if None not in (holes, hole_dia, pcd, flange_od):
        ex = [f for f in rows
              if f["holes"] == holes
              and abs(float(f["hole_dia"]) - float(hole_dia)) <= 1.5
              and abs(float(f["pcd"]) - float(pcd)) <= 1.5
              and abs(float(f["od"]) - float(flange_od)) <= 2.0]
        if ex:
            ex.sort(key=lambda f: f["pn"] != "PN16")
            return ex[0], True
    en = [f for f in rows if f["pn"] == "PN16"]
    if not en: raise EngineeringError(f"No verified EN 1092-1 PN16 flange (with thickness) for DN{dn}.")
    return en[0], False


def _bolt_fits_two_flange_holes(bolt, hole_a, hole_b):
    """Geometric screening only; does not infer a flange standard or bolting approval."""
    if not bolt or hole_a is None or hole_b is None:
        return False
    try:
        da, db, shank = float(hole_a), float(hole_b), float(bolt["d"])
        washer = float(bolt["washer_od"])
    except (KeyError, TypeError, ValueError):
        return False
    small, large = min(da, db), max(da, db)
    return (small - shank >= 0.5 and large - shank <= 5.0
            and washer >= large + 4.0)


def _threaded_train_port(port, large):
    """Pump connections that get the threaded ball-valve train: threaded openings always;
    non-flanged openings (plain end / unclassified) on a Small booster (both ports <= DN65)."""
    if port.kind in ("thread", "thread_candidate"):
        return True
    return (not large) and port.kind in ("plain", "detected")


def branch_trains(suction, delivery, s_dn, d_dn):
    """The train plan_booster gives each port, for the options window: {"suction": {"train": "threaded"|"flanged", "dn": DN}, ...}."""
    large = select_configuration(s_dn, d_dn) is Configuration.LARGE
    out = {}
    for name, port, dn in (("suction", suction, s_dn), ("delivery", delivery, d_dn)):
        q = copy.copy(port)
        q.kind = {"flange_candidate": "flange", "plain_candidate": "detected", "unclassified": "detected", "profile_candidate": "detected"}.get(port.kind, port.kind)
        out[name] = {"train": "threaded" if _threaded_train_port(q, large) else "flanged", "dn": int(dn)}
    return out


def _threaded_branch(plan, opt, nm, i, P0, n, u, dn, bpipe, side, row, stub, pump_end="female"):
    """Small threaded branch: HECO R.207 / SYVECO 1504 joint / 192 Y-strainer / Honeywell / DACOM / HECO EN 10241.
    Reads the Small-booster switches (small_*, delivery_nrv_small).

    Fittings follow the end genders: every selected product (joint, strainer, check valve, ball valve)
    has FEMALE ends, so a HECO R.207 male x male hex nipple is put in front of each one whose
    neighbour is also female. The train ends with the HECO EN 10241 male R x plain weld nipple
    that is butt-welded to the branch pipe. A plain pump end (pump_end="plain") first receives
    a HECO EN 10241 nipple with its weld end on the pump and its male R thread outward.
    Positions use manufacturer overall lengths; thread engagement is a DRAFT verification item.
    """
    from boostercad.components.manufacturer_threaded import (
        HECO_R207, HECO_R207_URL, HECO_R207_PDF, HECO_PN_URL, HECO_MALE_WELD as HECO_WELD,
    )
    from boostercad.components.honeywell_check import parameters as honeywell_parameters, NOTICE as HONEYWELL_NOTICE
    from boostercad.components.ball_detail import threaded_parameters as dacom_parameters, DJV_2B, NOTICE as DACOM_NOTICE
    from boostercad.components import strainer_192, syveco_1504

    include_flex = opt.small_flex_suction if side is Side.SUCTION else opt.small_flex_delivery
    iso_enabled = opt.small_suction_isolation_valve if side is Side.SUCTION else opt.small_delivery_isolation_valve
    include_nrv = side is Side.DELIVERY and opt.delivery_nrv_small
    include_strainer = side is Side.SUCTION and opt.small_suction_strainer
    g_iso = f"{nm} Assembly/Isolation Valves"
    g_nrv = f"{nm} Assembly/Non-Return Valves"
    g_str = f"{nm} Assembly/Strainers"
    g_br = f"{nm} Assembly/Branch Connections"
    g_flex = f"{nm} Assembly/Flexible Joints"
    cursor = 0.0
    xd = _t(_valve_xdir(n, row))
    base = {"dn": int(dn), "bore": float(bpipe.id_mm), "od": float(bpipe.od_mm)}
    used = []

    def add_part(name, kind, length, params, group, reverse=False, xdir=None):
        nonlocal cursor
        # reverse: the part's local +Z (flow / thread direction) points back toward the pump.
        origin, axis = (P0 + n * (cursor + float(length)), -n) if reverse else (P0 + n * cursor, n)
        plan.parts.append(Part(f"{nm}_{name}_P{i+1}", kind, group, _t(origin), _t(axis), xdir or xd, dict(params)))
        cursor += float(length)

    def hex_nipple(tag):
        if dn not in HECO_R207:
            raise EngineeringError(f"HECO R.207 has no published DN{dn} size; interpolation is prohibited.")
        nominal, length, af, thread_len, bore, pn = HECO_R207[dn]
        add_part(f"HECO_R207_HexNipple{tag}", "heco_r207", length,
                 dict(base, nominal=nominal, L=length, af=af, thread_length=thread_len,
                      through_bore=bore, pn_design_reference=pn, source=HECO_R207_PDF,
                      manufacturer_page=HECO_R207_URL, material="EN 1.4404 / AISI 316L"), g_br)
        used.append("HECO R.207")

    def weld_nipple_params():
        if dn not in HECO_WELD:
            raise EngineeringError(f"HECO EN 10241 has no published DN{dn} welding-nipple size; no interpolation is allowed.")
        nominal, od, wall, weld_length, thread_len = HECO_WELD[dn]
        return weld_length, dict(base, nominal=nominal, L=weld_length, OD=od, wall=wall,
                                 through_bore=od - 2.0 * wall, thread_length=thread_len,
                                 source=HECO_PN_URL, material="EN 1.4404 / 316L",
                                 connection="R male tapered thread x plain tubular weld end")

    # Female-ended products in installation order from the pump outward.
    females = []
    if include_flex:
        fp = syveco_1504.parameters(dn)          # raises outside SYVECO's DN15-DN80
        females.append(("SYVECO_1504_FlexJoint", "syveco_1504", fp["L"], fp, g_flex, False))
        plan.selections[f"threaded_{side.value}_flex"] = fp["model"]
        msg = (f"{fp['model']}: Rc female ends (ISO 7-1), PN16, -10..+100 C, movements axial -{fp['compression']:g}/+{fp['expansion']:g} mm, "
               f"lateral {fp['lateral']:g} mm, angular {fp['angular']:g} deg (SYVECO datasheet; the maxima do not apply together). Unrestrained: anchor the pipe on both sides.")
        if msg not in plan.warnings: plan.warnings.append(msg)
        if syveco_1504.NOTICE not in plan.warnings: plan.warnings.append(syveco_1504.NOTICE)
    if include_strainer:
        sp = strainer_192.parameters(dn)
        females.append(("Y192_YStrainer", "strainer_192", sp["L"], sp, g_str, True))   # suction flow runs toward the pump
        plan.selections["threaded_suction_strainer"] = sp["model"]
    if include_nrv:
        if dn not in (15, 20, 25, 32, 40, 50):
            raise EngineeringError(f"Honeywell Brass PN16 is published only for DN15-DN50; this threaded delivery is DN{dn}. No substitute is selected.")
        hp = honeywell_parameters(dn)
        females.append(("Honeywell_Brass_Check", "honeywell_check", hp["L"], hp, g_nrv, False))
        plan.selections["threaded_delivery_nrv"] = hp["model"]
        if HONEYWELL_NOTICE not in plan.warnings: plan.warnings.append(HONEYWELL_NOTICE)
    if iso_enabled:
        if dn not in DJV_2B:
            raise EngineeringError(f"DACOM DJV-2B has no published threaded size for DN{dn}; no size interpolation is allowed.")
        vp = dacom_parameters(dn)
        females.append(("DACOM_DJV2B_BallValve", "dacom_djv2b", vp["L"], vp, g_iso, False))
        if DACOM_NOTICE not in plan.warnings: plan.warnings.append(DACOM_NOTICE)

    open_end = pump_end                     # gender of the connection the next part screws into
    if pump_end == "plain":
        if not females:                     # nothing to install: the branch pipe is welded straight on
            open_end = "weld"
        else:
            L, wp = weld_nipple_params()
            add_part("HECO_EN10241_PumpWeldNipple", "heco_en10241", L, dict(wp, plain_end_at_origin=True), g_br)
            used.append("HECO EN 10241 (pump side)")
            open_end = "male"
    for k, (name, kind, length, prm, group, reverse) in enumerate(females):
        if open_end == "female":
            hex_nipple(k + 1)
        if kind == "syveco_1504": used.append("HECO R.207")   # R x Rc joint: the nipple threads into the Rc end
        xdir = None
        if kind == "strainer_192":
            # 192 datasheet: on horizontal pipe install with the cap (screen leg, local +X) facing down.
            down = np.array([0.0, 0.0, -1.0]) - np.dot([0.0, 0.0, -1.0], n) * np.asarray(n, float)
            if np.linalg.norm(down) > 0.3:
                xdir = _t(down / np.linalg.norm(down))
            elif "192 Y-strainer is on a vertical pipe" not in " ".join(plan.warnings):
                plan.warnings.append("192 Y-strainer is on a vertical pipe: cap cannot face down; the datasheet recommends a horizontal run.")
        add_part(name, kind, length, prm, group, reverse=reverse, xdir=xdir)
        used.append(prm.get("model", name))
        open_end = "female"
    if open_end == "weld":
        adapter_od, adapter_wall, src = float(bpipe.od_mm), float(bpipe.wall_mm), "pump plain end / branch pipe catalogue"
    else:
        if open_end == "male":              # never happens with the products above; kept explicit for safety
            raise EngineeringError(f"{nm}: male thread end with no female product to receive it.")
        L, wp = weld_nipple_params()
        add_part("HECO_EN10241_MaleWeldNipple", "heco_en10241", L, wp, g_br)
        used.append("HECO EN 10241 welding nipple")
        adapter_od, adapter_wall, src = float(wp["OD"]), float(wp["wall"]), "HECO EN 10241 welding nipple tube OD/wall"
    bore = adapter_od - 2.0 * adapter_wall

    plan.draft = True
    plan.warnings.append(
        f"{nm}: threaded train {' -> '.join(used) or 'branch pipe only'} placed from manufacturer dimensions. "
        "Confirm the pump connection's actual thread standard, gender, tapped depth and sealing method from the pump drawing before ordering; "
        "R (ISO 7-1) male nipples into G (ISO 228) female product ports seal on the thread sealant/face, confirm with the supplier. NOT FOR FABRICATION."
    )
    plan.selections[f"{nm.lower()}_threaded_train"] = used
    plan.parts.append(Part(f"{nm}_BranchPipe_P{i+1}", "pipe", g_br,
                           _t(P0 + n * cursor), _t(n), _t(u),
                           {"od": adapter_od, "wall": adapter_wall, "length": stub,
                            "dimension_source": src,
                            "saddle_stub_status": "DIMENSION_MATCHED_TO_HECO_ADAPTER_DRAFT_WELD"}))
    return cursor + stub, bore


def _wafer_part(plan, opt, comp, flange_row, bolt, used, vk, dn, bpipe, name, group, origin, n, row, record, pcd_override=None, hole_dia_override=None):
    """Wafer valve between two flanges. Uses the imported pump's actual drilling where available."""
    pcd = float(pcd_override if pcd_override is not None else flange_row["pcd"])
    hole_dia = float(hole_dia_override if hole_dia_override is not None else flange_row["hole_dia"])
    # When no fastener can be selected safely, the joint is intentionally left
    # unfastened/DRAFT. Do not abort the whole model: size the valve envelope
    # against the PCD only and report that hardware keep-out is unverified.
    bolt_d = float(bolt["d"]) if bolt is not None else 0.0
    body_od = pcd - bolt_d - 2.0
    if vk == "bfv":
        T = FD.ftf("K1", dn)
        used["valve_face_to_face K1 (EN 558 series 20 wafer butterfly)"] = (True, "flexiblehoses.ch DIN 3202 K1; jrval.com; mirab; Keystone")
        prm = {"dn": dn, "T": T, "body_od": body_od, "bore": bpipe.id_mm, "config": opt.butterfly_config, "angle": opt.valve_angle_deg, "bolt_d": bolt_d}
        if record is not None:
            r = check_record(record, dn, opt.butterfly_config)
            prm.update(mode="record", record=r, manufacturer=record.get("manufacturer"), model=record.get("model"))
            if abs(r["face_to_face_mm"] - T) > 0.5:
                plan.warnings.append(f"Valve record DN{dn} face-to-face {r['face_to_face_mm']} differs from EN 558 series 20 ({T}); record value used.")
            prm["T"] = r["face_to_face_mm"]
            if r["body_od_mm"] > body_od + 1e-6:
                raise EngineeringError(f"Valve record DN{dn}: body OD {r['body_od_mm']} does not fit between studs at PCD {pcd} (max {body_od:.1f}).")
            prm["body_od"] = r["body_od_mm"]
        elif opt.butterfly_model == "gf039" and dn >= 50:
            from boostercad.components.gf_butterfly import parameters, NOTICE
            gp, notes = parameters(dn, opt.butterfly_config, opt.valve_angle_deg, body_od, pcd, hole_dia)
            prm.update(gp)
            for note in notes:
                if note not in plan.notes: plan.notes.append(note)
            if NOTICE not in plan.warnings: plan.warnings.append(NOTICE)
            plan.draft = True
        else:
            raise EngineeringError(f"GF039 has no supported catalogue geometry for DN{dn}")
        return Part(name, "bfv", group, origin, _t(n), _t(_valve_xdir(n, row)), prm)
    pn = 6 if str(flange_row.get("pn", "PN16")).upper() == "PN6" else 16
    kp = ksb_boa_rvk.parameters(dn, pn)
    if kp["centring"] > pcd - bolt_d + 1e-6:
        raise EngineeringError(f"KSB BOA-RVK DN{dn}: centring diameter {kp['centring']:g} mm does not fit inside the bolts (PCD {pcd:g}, bolt {bolt_d:g} mm).")
    used["KSB BOA-RVK face-to-face L (EN 558 series 49)"] = (True, kp["source"])
    for msg in (ksb_boa_rvk.NOTICE, f"{kp['model']}: L {kp['L']:g} mm, centring diameter {kp['centring']:g} mm, {kp['material']} body; centred on the flange bolts. "
                "Modelled with the flow toward the header."):
        if msg not in plan.warnings: plan.warnings.append(msg)
    plan.draft = True
    return Part(name, "nrv", group, origin, _t(n), _t(_valve_xdir(n, row)), dict(kp, T=float(kp["L"]), body_od=body_od, bore=bpipe.id_mm, mode="ksb"))


def plan_booster(pump: PumpInfo, suction, delivery, total_flow_m3h, duty, standby,
                 catalogue, flange_table, comp, design=None, record=None) -> BoosterPlan:
    opt = design if isinstance(design, BoosterOptions) else BoosterOptions.from_design(design)
    # Work on copies: retain the detector's original classifications and dimensions.
    suction, delivery = copy.deepcopy(suction), copy.deepcopy(delivery)
    for port in (suction, delivery):
        if port.confirmed_dn is None:
            port.confirmed_dn = getattr(port, "detected_dn", None) or port.suggested_dn
        if port.kind == "flange_candidate":
            port.kind = "flange"
        elif port.kind in ("plain_candidate", "unclassified", "profile_candidate"):
            port.kind = "detected"
    if duty < 1 or standby < 0: raise EngineeringError("Need at least 1 duty pump.")
    for side_name, port in (("suction", suction), ("delivery", delivery)):
        if port.kind not in ("flange", "plain", "thread", "thread_candidate", "detected"):
            raise EngineeringError(f"{side_name.capitalize()} connection kind '{port.kind}' is not supported by the booster layout generator.")
        if port.kind in ("detected", "thread_candidate") and not (port.confirmed_dn or port.detected_dn):
            raise EngineeringError(f"{side_name.capitalize()} detected interface has no measurable opening size for layout sizing.")
        if port.kind == "thread_candidate" and port.end_geometry.get("connection_gender_candidate") == "male":
            raise EngineeringError(
                f"{side_name.capitalize()} is a possible external/male threaded stub. The selected HECO R.207 / EN 10241 train has male R ends and needs a compatible female port; a female adapter product has not been selected."
            )
    errs = opt.validate()
    if errs: raise EngineeringError("Booster options invalid: " + "; ".join(errs))
    n_pumps = duty + standby
    plan = BoosterPlan(draft=True)  # no current assembly variant carries a complete fabrication-released BOM and manufacturing qualification
    used = {}
    for port, nm in ((suction, "suction"), (delivery, "delivery")):
        if port.confirmed_dn is None:
            raise EngineeringError(f"The {nm} port has no usable layout DN from its measured geometry.")
    large = select_configuration(suction.confirmed_dn, delivery.confirmed_dn) is Configuration.LARGE
    threaded_sides = [name for name, port in (("suction", suction), ("delivery", delivery))
                      if _threaded_train_port(port, large)]
    if threaded_sides:
        plan.notes.append(
            f"Configuration: {'LARGE' if large else 'SMALL'} layout; threaded branches use the approved HECO / Honeywell / DACOM train on: "
            f"{', '.join(threaded_sides)}. Non-threaded branches retain the existing flanged layout rules."
        )
    else:
        plan.notes.append(f"Configuration: {'LARGE (butterfly isolation, existing flanged NRV choices)' if large else 'SMALL (ball isolation, existing flanged NRV choices)'} - rule: both pump connections <= DN65 -> Small.")
    n_s, n_d = _u(suction.outward_normal), _u(delivery.outward_normal)
    row = _row_direction(n_s, n_d)
    if abs(np.dot(row, n_s)) > 0.02 or abs(np.dot(row, n_d)) > 0.02:
        raise EngineeringError("Port axes are not perpendicular to a common row direction; this layout is not supported yet.")
    plan.row_dir = _t(row)

    s_sel, d_sel = hyd.size_booster(catalogue, total_flow_m3h)
    plan.selections = {"suction_header": s_sel, "delivery_header": d_sel}
    q_pump = total_flow_m3h / duty
    sides = {}
    for side, port, sel in ((Side.SUCTION, suction, s_sel), (Side.DELIVERY, delivery, d_sel)):
        dn = port.confirmed_dn
        bpipe = catalogue.by_dn(dn)
        v = hyd.flow_velocity_mps(q_pump, bpipe.id_mm)
        if v > hyd.max_velocity(side) + 1e-9:
            plan.warnings.append(f"{side.value} branch DN{dn}: {v:.2f} m/s at {q_pump:.1f} m3/h per duty pump exceeds {hyd.max_velocity(side)} m/s")
        hpipe = sel.pipe
        if hpipe.dn <= bpipe.dn:
            bigger = [p for p in catalogue.pipes if p.dn > bpipe.dn]
            if not bigger: raise EngineeringError(f"No header larger than branch DN{bpipe.dn} in catalogue.")
            hpipe = bigger[0]
            plan.warnings.append(f"{side.value} header upsized DN{sel.pipe.dn}->DN{hpipe.dn}: a branch needs a header larger than itself (tee/reducer fittings are not modelled)")
        hf = [f for f in flange_table if f["dn"] == hpipe.dn and f["pn"] == "PN16" and f.get("b")]
        if not hf: raise EngineeringError(f"No verified PN16 flange for header DN{hpipe.dn}.")
        sides[side] = dict(port=port, dn=dn, bpipe=bpipe, hpipe=hpipe, hflange=hf[0])
        plan.selections[f"{side.value}_header_used"] = hpipe

    lo, hi = np.array(pump.bbox_min, float), np.array(pump.bbox_max, float)
    extent = float(np.dot(np.abs(row), hi - lo))
    widths = [suction.flange_od_mm or 0, delivery.flange_od_mm or 0] + [sides[s]["bpipe"].od_mm for s in sides]
    for s_, p_ in ((Side.SUCTION, suction), (Side.DELIVERY, delivery)):
        if _threaded_train_port(p_, large) and FD.threaded_available("ball_valve_bsp", p_.confirmed_dn or p_.detected_dn): widths.append(2 * threaded_parameters(p_.confirmed_dn or p_.detected_dn)["handle_height"])
        if p_.kind == "detected":
            widths.append(_flange_row(flange_table, p_.confirmed_dn)[0]["od"])
        elif p_.kind != "thread":
            try: widths.append(_flange_row(flange_table, p_.confirmed_dn, p_.hole_count, p_.hole_dia_mm, p_.pcd_mm, p_.flange_od_mm)[0]["od"])
            except EngineeringError: pass
    if opt.delivery_nrv and opt.nrv_type in ("auto", "socla") and not _threaded_train_port(delivery, large) and delivery.confirmed_dn in socla_check.supported_sizes():
        dd = socla_check.dimensions(delivery.confirmed_dn); widths.append(max(dd['C'], dd['D']))
    for side_, port_, enabled in ((Side.SUCTION,suction,opt.flex_suction),(Side.DELIVERY,delivery,opt.flex_delivery)):
        if enabled and _threaded_train_port(port_, large):
            plan.warnings.append(f"{side_.value}: TVN V651 is the Large-booster (flanged) joint; it does not apply to this threaded branch. "
                                 "Use the Small-booster joint option (SYVECO 1504) for a threaded joint.")
        if enabled and not _threaded_train_port(port_, large):
            widths.append(tvn_v651.dimensions(port_.confirmed_dn)["D"])
    plan.pitch_mm = max(extent, max(widths)) + opt.pump_gap_mm
    plan.pump_offsets = [_t(i * plan.pitch_mm * row) for i in range(n_pumps)]
    for i, off in enumerate(plan.pump_offsets):
        plan.parts.append(Part(f"Pump_{i+1}", "pump", "Pump Assembly", off, (0, 0, 1), (1, 0, 0), {"index": i, "role": "duty" if i < duty else "standby"}))

    gasket_note = False
    for side in (Side.SUCTION, Side.DELIVERY):
        S = sides[side]; port = S["port"]; n = _u(port.outward_normal); u = _u(port.ref_dir)
        dn, bpipe, hpipe, hfl = S["dn"], S["bpipe"], S["hpipe"], S["hflange"]
        nm = "Suction" if side is Side.SUCTION else "Delivery"
        threaded = _threaded_train_port(port, large)
        detected_interface = port.kind == "detected" and not threaded
        if threaded and port.kind in ("plain", "detected"):
            plan.draft = True
            plan.warnings.append(f"{nm}: non-flanged DN{dn} connection on a Small booster -> threaded ball-valve train "
                                 + ("(HECO EN 10241 nipple welded to the plain pump end)." if port.kind == "plain" else
                                    "(the opening is treated as a female thread; confirm thread standard/gender on the pump drawing)."))
        if detected_interface:
            plan.draft = True
            msg = (f"{nm}: interface role was selected by the user, but STEP geometry does not identify its connection standard. "
                   "The booster layout uses the measured port centre/direction and a DN-sized branch; no pump-side thread/flange adapter or pump-side fasteners are asserted.")
            if msg not in plan.warnings: plan.warnings.append(msg)
        if float(np.dot(np.array(port.mating_plane_point) - 0.5 * (lo + hi), n)) <= 0:
            raise EngineeringError(f"{nm} port: outward direction {tuple(round(x,2) for x in n)} points toward the pump centre, so the header would land inside the pump. "
                                   "Choose a different port or check the pump orientation.")
        g_hw, g_br = f"{nm} Assembly/Flanges and Hardware", f"{nm} Assembly/Branch Connections"
        items = []
        socla_row = None
        if threaded and side is Side.DELIVERY and opt.delivery_nrv and not opt.delivery_nrv_small:
            plan.notes.append("Delivery: threaded small branch - the flanged SOCLA NRV option does not apply; tick 'Honeywell Brass PN16 NRV (small threaded booster)' to add a check valve.")
        if not threaded:
            if (opt.flex_suction if side is Side.SUCTION else opt.flex_delivery): items.append("flex")
            if side is Side.SUCTION and opt.suction_strainer: items.append("strainer")
            iso = opt.suction_isolation_valve if side is Side.SUCTION else opt.delivery_isolation_valve
            if side is Side.DELIVERY and opt.delivery_nrv:
                nt = opt.nrv_type
                if nt == "auto":     # SOCLA double check where it is made, KSB BOA-RVK below DN40
                    nt = "socla" if dn in socla_check.supported_sizes() else "ksb" if dn in ksb_boa_rvk.supported_sizes() else None
                    if nt is None:
                        raise EngineeringError(f"No flanged check valve in the library is made in DN{dn} (SOCLA 402B/402 DN{min(socla_check.supported_sizes())}-DN{max(socla_check.supported_sizes())}, "
                                               f"KSB BOA-RVK DN{min(ksb_boa_rvk.supported_sizes())}-DN{max(ksb_boa_rvk.supported_sizes())}); untick the flanged NRV option.")
                if nt == "ksb":
                    ksb_boa_rvk.dimensions(dn)                     # raises outside DN15-DN200
                    items.append("nrv_ksb")
                else:
                    if dn not in socla_check.supported_sizes():
                        raise EngineeringError(f"SOCLA 402B/402 is manufactured DN{min(socla_check.supported_sizes())}-DN{max(socla_check.supported_sizes())} only; this flanged delivery is DN{dn}. "
                                               "Select 'auto' or 'ksb' (KSB BOA-RVK DN15-DN200), or untick the flanged NRV option.")
                    socla_row = socla_check.compatible_pattern(dn, flange_table, port.pcd_mm, port.hole_count, port.hole_dia_mm)
                    socla_matched = socla_row is not None
                    if not socla_matched:
                        socla_row = socla_check.default_pattern(dn, flange_table)
                    items.append("nrv_socla")
            if iso:
                it = opt.isolation_valve_type
                if it == "auto": it = "butterfly" if large else "ball"
                if it == "butterfly" and (not FD.ftf_available("K1", dn) or (record is None and dn < 50)):
                    it = "ball"; plan.notes.append(f"{nm} DN{dn}: GF039 unavailable at this DN -> flanged ball valve (L&T / Genebre) used; verify selection.")
                items.append("bfv" if it == "butterfly" else "ball")
            if detected_interface:
                frow, pattern_match = _flange_row(flange_table, dn)
            else:
                frow, pattern_match = _flange_row(flange_table, dn, port.hole_count, port.hole_dia_mm, port.pcd_mm, port.flange_od_mm)
            if detected_interface:
                plan.draft = True
            elif not pattern_match:
                hole_text = f"{float(port.hole_dia_mm):.1f}" if port.hole_dia_mm is not None else "unknown"
                pcd_text = f"{float(port.pcd_mm):g}" if port.pcd_mm is not None else "unknown"
                od_text = f"{float(port.flange_od_mm):g}" if port.flange_od_mm is not None else "unknown"
                plan.warnings.append(f"{nm}: the complete pump drilling pattern ({port.hole_count}x D{hole_text}, PCD {pcd_text}, flange OD {od_text}) matches no complete EN 1092-1 DN{dn} pattern. A custom/transition mating flange is a DRAFT requirement; measured pump geometry is retained.")
            elif abs(float(port.hole_dia_mm) - float(frow["hole_dia"])) > 0.6:
                plan.warnings.append(f"{nm}: PCD, flange OD and hole count match an EN 1092-1 {frow['pn']} drilling pattern, but measured hole diameter {port.hole_dia_mm:.1f} mm differs from the catalogue {frow['hole_dia']:.1f} mm. Treat flange bolting as DRAFT and confirm manufacturer data.")
            t_f = float(frow["b"]); rf = float(frow.get("rf_f") or 0.0); tf = t_f + rf
            side_override = (opt.suction_bolt_thread_override if side is Side.SUCTION else opt.delivery_bolt_thread_override)
            if side_override is None:
                side_override = opt.bolt_thread_override  # legacy saved projects
            bolt_hole_dia = frow["hole_dia"] if detected_interface else port.hole_dia_mm
            bolt, bolt_status, bolt_explanation = resolve_port_bolt(
                comp["bolts"], bolt_hole_dia, f"{nm} flange bolt data",
                pattern_thread=(frow.get("bolt") if pattern_match else None),
                override=side_override, used=used)
            plan.selections[f"{nm.lower()}_bolt_thread"] = bolt["thread"] if bolt else None
            if bolt_status == "ISO273_EXACT":
                if not pattern_match:
                    plan.draft = True
                    plan.warnings.append(bolt_explanation + " The flange standard/pattern itself is not identified; confirm this is the intended ISO 273 clearance series.")
            elif bolt_status == "FLANGE_PATTERN_DRAFT":
                plan.draft = True; plan.warnings.append(bolt_explanation)
            elif bolt_status == "USER_OVERRIDE":
                plan.draft = True; plan.warnings.append(bolt_explanation)
            elif bolt_status == "GEOMETRIC_DRAFT":
                plan.draft = True; plan.warnings.append(bolt_explanation)
            else:
                plan.draft = True; plan.warnings.append(bolt_explanation)
            if detected_interface:
                pcd, nh, hd, fod = frow["pcd"], frow["holes"], frow["hole_dia"], frow["od"]
                ang_world = _angles_even(nh)          # EN 1092-1 / ISO 7005: holes straddle the centre lines
            else:
                pcd, nh, hd, fod = port.pcd_mm, port.hole_count, port.hole_dia_mm, port.flange_od_mm or frow["od"]
                ang_world = port.hole_angles_deg
            if not frow.get("d1"):
                plan.warnings.append(f"{nm}: slip-on bore d1 for DN{dn} is not in the verified data; the flange bore is set to the pipe OD ({bpipe.od_mm}).")
            plain = port.kind == "plain"
            tp = tf if plain else port.flange_thickness_mm
            if plain:
                plan.warnings.append(f"{nm}: plain pipe end - an EN 1092-1 slip-on flange (DN{dn}, {frow['pn']}) is welded onto the pump nozzle; check the nozzle is long enough.")
            elif not tp and not detected_interface:
                tp = t_f; plan.warnings.append(f"{nm}: pump flange thickness could not be measured from the STEP; assumed equal to the mating flange ({t_f} mm) for bolt length - verify.")
            elif detected_interface:
                tp = t_f
            gk = FD.gasket(dn, frow["pn"]) if opt.gaskets else None
            fdims = lambda bore: {"dn": dn, "od": fod, "pcd": pcd, "bore": bore, "thick": t_f, "n": nh, "hole_dia": hd, "rf_d": frow.get("rf_d"), "rf_f": frow.get("rf_f")}
        cuts = []
        for i, off in enumerate(plan.pump_offsets):
            # Project the bore axis centre onto the sealing plane; a face centroid
            # need not be concentric (e.g. asymmetric drilling).
            c = np.array(port.center, float)
            P0 = c + n * np.dot(np.array(port.mating_plane_point)-c,n) + np.array(off)
            if threaded:
                s_end, threaded_branch_bore = _threaded_branch(plan, opt, nm, i, P0, n, u, dn, bpipe, side, row, opt.branch_stub_mm,
                                                               pump_end="plain" if port.kind == "plain" else "female")
                cuts.append((_t(P0 + n * (s_end + hpipe.od_mm / 2.0)), _t(n), threaded_branch_bore, float(np.dot(P0, row))))
                continue
            if plain:
                plan.parts.append(Part(f"{nm}_PumpFlange_P{i+1}", "flange", g_hw, _t(P0), _t(n), _t(u),
                                       dict(fdims(frow["d1"] or bpipe.od_mm), angles=_local_angles(ang_world, n, n), kind="slip_on")))
            cursor, prev_back, prev_t, k = 0.0, -tp, tp, 0
            last_toward_face = None
            ang_n = _local_angles(ang_world, n, n)
            # A mismatched manufacturer's flanged component must not receive
            # pump-pattern fasteners on either adjacent interface.
            skip_next_flange_fasteners = False
            first_pump_joint = [True]
            pending_angles = [None]               # a 4-hole V651 DN65 on an 8-hole flange: bolt only its own holes at both joints
            def studs(label, clamp, angles=None):
                angles, pending_angles[0] = angles or pending_angles[0] or ang_n, None
                at_pump = first_pump_joint[0]
                if detected_interface and first_pump_joint[0]:
                    first_pump_joint[0] = False
                    return  # no pump-side fasteners are invented for an unclassified opening
                first_pump_joint[0] = False
                if bolt is None:
                    return  # keep the booster layout usable; this interface remains visibly unfastened/DRAFT
                Lnom = FD.commercial_bolt_length(required_length(bolt, clamp))
                plan.parts.append(Part(f"{nm}_Studs_P{i+1}_{label}", "bolts", g_hw, _t(P0 + n * prev_back), _t(n), _t(u),
                                       {"pcd": pcd, "n": len(angles), "angles": angles, "clamp": clamp, "L": Lnom, "bolt": bolt,
                                        "designation": designation(bolt, Lnom), "pump_joint": at_pump}))
            def joint(label, b_name, other_interface=None):
                plan.joints.append((f"{nm} P{i+1} joint {label}", Interface("pump/previous flange", dn, None, None, None, pcd, nh, hd, port.bore_dia_mm),
                                    other_interface or Interface(b_name, dn, None, None, None, pcd, nh, hd, port.bore_dia_mm)))
            def gasket(face, label):
                nonlocal gasket_note
                if gk is None: return 0.0
                plan.parts.append(Part(f"{nm}_Gasket_P{i+1}_{label}", "gasket", g_hw, _t(P0 + n * face), _t(n), _t(u), {"d1": gk["d1"], "d2": gk["d2"], "t": gk["t"]}))
                gasket_note = True
                return gk["t"]
            for idx, it in enumerate(items):
                k += 1
                skip_this_joint_fasteners = skip_next_flange_fasteners
                skip_next_flange_fasteners = False
                if it in ("flex", "ball", "nrv_socla", "strainer"):          # flanged components with their own end flanges
                    if it == "flex": L = FD.flex_length(dn); role, g = "flex", 0.0          # rubber faces: no gasket
                    elif it == "ball": L = flanged_ball.face_to_face(dn); role = "ball"; g = 0.0 if idx and items[idx-1]=="flex" else gasket(cursor, f"{k}")
                    elif it == "nrv_socla": L = socla_check.dimensions(dn)["B"]; role = "socla"; g = 0.0 if idx and items[idx-1]=="flex" else gasket(cursor, f"{k}")
                    else:
                        sd = FD.strainer(dn, opt.strainer_variant, opt.strainer_screen_code)
                        L = float(sd["L"])
                        g = 0.0 if idx and items[idx-1]=="flex" else gasket(cursor, f"{k}")
                        role = "strainer"
                    pn_ = {"dn": dn}
                    clear_od = (pcd - bolt["washer_od"] - 2.0) if bolt is not None else 0.0
                    prm = dict(fdims(bpipe.id_mm), length=L, role=role, angles=ang_n, clear_od=clear_od)
                    component_tf = tf
                    if role == "flex":
                        prm=tvn_v651.parameters(dn,ang_n,pcd,hd)
                        component_tf=prm["thick"]          # rubber face land + flange plate
                        msg=f"{prm['model']} DN{dn} L{prm['BL']}: PN{prm['pressure_bar']}, -10..+90 C; integral rubber faces, no additional gaskets. Unrestrained: pipe anchors must take the pressure thrust; verify nozzle loads."
                        if msg not in plan.warnings: plan.warnings.append(msg)
                        if prm["drilling"] == tvn_v651.PN10_NOTE:
                            plan.draft = True
                            msg=f"{prm['model']} DN{dn}: {prm['drilling']}. Rated PN10 with this drilling; body and L per datasheet."
                            if msg not in plan.warnings: plan.warnings.append(msg)
                        if prm["bolt_angles"]:
                            msg=f"{prm['model']} DN{dn}: {prm['n']}-hole flange (EN 1092-1 DN65 PN16 option) on a {nh}-hole mating flange; bolted through every second hole."
                            if msg not in plan.warnings: plan.warnings.append(msg)
                        if side is Side.SUCTION:
                            msg=f"{prm['model']} DN{dn} suction: datasheet vacuum limit -0.7 bar; confirm minimum suction pressure."
                            if msg not in plan.warnings: plan.warnings.append(msg)
                    if role == "socla":
                        # Same reference frame as the actual mating holes when they match; otherwise the SOCLA keeps its own
                        # EN 1092-2 drilling and the adjacent fasteners are omitted (same rule as a mismatched Y-strainer).
                        prm = socla_check.parameters(dn, socla_row, ang_n if socla_matched else _angles_even(socla_row["holes"]))
                        component_tf = prm["thick"]
                        msg = f"SOCLA DN{dn}: published A/B/C/D, B={L:g} mm, PFA={prm['pfa_bar']} bar; {prm['drilling_proxy']} drilling, confirm exact manufacturer variant."
                        if msg not in plan.warnings: plan.warnings.append(msg)
                        if not socla_matched:
                            skip_this_joint_fasteners = True
                            skip_next_flange_fasteners = True
                            plan.draft = True
                            msg = (f"SOCLA DN{dn}: pump/line drilling ({nh} x D{hd}, PCD {pcd}) does not match the SOCLA EN 1092-2 {socla_row['pn']} drilling "
                                   f"({socla_row['holes']} x D{socla_row['hole_dia']}, PCD {socla_row['pcd']}). The valve is placed with its own drilling; "
                                   "fasteners are omitted at both adjacent joints. A transition/mating flange is required.")
                            if msg not in plan.warnings: plan.warnings.append(msg)
                    if role not in ("flex", "socla"):
                        # Preserve actual bolt-hole clocking when the component
                        # operator/strainer frame is rotated relative to the pump.
                        vx=_valve_xdir(n,row); vy=np.cross(n,vx); uy=np.cross(n,u)
                        prm['angles']=[math.degrees(math.atan2(float(np.dot(u*math.cos(math.radians(a))+uy*math.sin(math.radians(a)),vy)),float(np.dot(u*math.cos(math.radians(a))+uy*math.sin(math.radians(a)),vx)))) for a in ang_world]
                    if role == "ball":
                        prm = flanged_ball.parameters(dn, prm); plan.draft = True
                        if prm["family"] == "LT_1PC_RB":
                            msg = (f"{prm['model']}: L&T publishes ASME B16.5 Class 150 ends only; modelled with the mating EN 1092 flange "
                                   f"(OD {prm['od']:g}, {len(prm['angles'])} x D{prm['hole_dia']:g} on PCD {prm['pcd']:g}). EN drilling is not in the L&T sheet: confirm with L&T (DRAFT).")
                        else:
                            gr = flanged_ball.data()["families"]["GENEBRE_2528"]["rows"][str(dn)]
                            msg = (f"{prm['model']}: standard EN 1092-1 PN{gr['PN']} ends (OD {gr['D']}, {gr['holes'].replace('x', ' x D')}); modelled with the mating flange "
                                   f"(OD {prm['od']:g}, {len(prm['angles'])} x D{prm['hole_dia']:g} on PCD {prm['pcd']:g}). Confirm the drilling with Genebre (DRAFT).")
                        if msg not in plan.warnings: plan.warnings.append(msg)
                    strainer_joint_unmatched = False
                    component_interface = None
                    if role == "strainer":
                        prm.update(strainer_model=opt.strainer_model)
                        plan.selections["y_strainer_model"] = opt.strainer_model
                        # Capture catalogue recognition candidate for diagnostics only.
                        try:
                            from boostercad.interfaces.flange_catalogue import match_flange_patterns
                            cands = match_flange_patterns(pcd_mm=prm.get("mating_pcd", pcd) if prm.get("mating_pcd") is not None else pcd,
                                                          hole_count=prm.get("mating_hole_count", nh),
                                                          hole_dia_mm=prm.get("mating_hole_dia", hd),
                                                          od_mm=prm.get("mating_flange_od", fod), dn=dn)
                            if cands: prm["mating_standard_candidate"] = cands[0]
                        except Exception:
                            pass
                        prm.update(strainer_variant=opt.strainer_variant, strainer_screen_code=opt.strainer_screen_code)
                        plan.selections["y_strainer_variant"] = opt.strainer_variant
                        plan.selections["y_strainer_screen_code"] = opt.strainer_screen_code
                        prm = zetkama_strainer.parameters(prm)
                        common_bolt_ok = _bolt_fits_two_flange_holes(
                            bolt, prm.get("mating_hole_dia"), prm.get("hole_dia"))
                        prm["mating_bolt_compatible"] = bool(common_bolt_ok)
                        prm["mating_fastener_geometry_ok"] = bool(prm.get("mating_pattern_ok") and common_bolt_ok)
                        # A geometric fastener fit is not a verified direct joint. The
                        # legacy direct-joint flag remains False until facing, seal, pressure,
                        # material and manufacturer joint data are all verified.
                        prm["mating_direct_joint_ok"] = False
                        prm["mating_joint_status"] = ("FASTENER_GEOMETRY_ONLY_DRAFT" if prm["mating_fastener_geometry_ok"]
                                                       else "UNMATCHED_FASTENER_GEOMETRY")
                        strainer_joint_unmatched = not prm["mating_fastener_geometry_ok"]
                        if prm["mating_fastener_geometry_ok"] and not prm.get("mating_hole_dia_match", True):
                            hole_msg = (f"{prm.get('model', 'Y-strainer')} DN{dn}: pump and strainer hole diameters differ; "
                                        "selected common bolt/washer passes the geometric fit screen only. Confirm common bolting from manufacturer drawings.")
                            plan.draft = True
                            if hole_msg not in plan.warnings: plan.warnings.append(hole_msg)
                        if strainer_joint_unmatched:
                            skip_this_joint_fasteners = True
                            skip_next_flange_fasteners = True
                            reasons = []
                            if not prm.get("mating_pcd_match"):
                                reasons.append(f"PCD {prm.get('mating_pcd')} mm vs component {prm['pcd']} mm")
                            if not prm.get("mating_count_match"):
                                reasons.append(f"{prm.get('mating_hole_count')} mating holes vs component {prm['n']} holes")
                            if not prm.get("mating_clocking_match"):
                                reasons.append("hole clocking does not fully match")
                            if not prm.get("mating_hole_dia_match"):
                                reasons.append(f"hole diameter {prm.get('mating_hole_dia')} mm vs component {prm.get('hole_dia')} mm")
                            if not common_bolt_ok:
                                reasons.append(f"no listed bolt/washer passes both {prm.get('mating_hole_dia')} mm and {prm.get('hole_dia')} mm holes")
                            detail = "; ".join(reasons) or "full drilling/bolt geometry is not matched"
                            msg = (f"{prm.get('model', 'Y-strainer')} DN{dn}: direct mating joint is NOT verified; manufacturer flange pattern retained unchanged; "
                                   f"fastener geometry is NOT compatible ({detail}). Fasteners are omitted at both adjacent interfaces. "
                                   "Use an engineered transition/mating flange or confirm the manufacturer connection drawing.")
                            plan.draft = True
                            if msg not in plan.warnings: plan.warnings.append(msg)
                        else:
                            msg = (f"{prm.get('model')} DN{dn}: bolt circle/count/clocking and common bolt geometry screen pass. "
                                   "This is not approval of flange standard, pressure class, facing, gasket seat, flange thickness, material or sealing.")
                            plan.draft = True
                            if msg not in plan.warnings: plan.warnings.append(msg)
                            if not prm.get("mating_hole_dia_match", True):
                                hole_msg = (f"{prm.get('model')} DN{dn}: pump and strainer hole diameters differ; "
                                            "selected common bolt/washer passes the geometric fit screen only. Confirm common bolting from manufacturer drawings.")
                                if hole_msg not in plan.warnings: plan.warnings.append(hole_msg)
                        if prm.get("mating_od_match") is False:
                            msg = (f"{prm.get('model')} DN{dn}: pump flange OD {prm.get('mating_flange_od')} mm differs from catalogue flange OD {prm.get('od')} mm; "
                                   "bolt drilling may align, but sealing-land overlap and physical envelope require drawing review.")
                            plan.draft = True
                            if msg not in plan.warnings: plan.warnings.append(msg)
                        # The pump flange standard/class is not inferred from an approximate STEP pattern.
                        if not pattern_match:
                            msg = f"{nm}: pump flange standard/pressure class is not confirmed from STEP; selected strainer class {prm.get('pressure_class')} is not treated as a verified class match."
                            plan.draft = True
                            if msg not in plan.warnings: plan.warnings.append(msg)
                        elif prm.get("nominal_pressure_bar") is not None and prm.get("nominal_pressure_bar") != int(str(frow.get("pn", "PN16")).replace("PN", "")):
                            plan.draft = True
                            msg = (f"{prm.get('model')} DN{dn}: pump-side nominal class {frow.get('pn')} and strainer class {prm.get('pressure_class')} differ; verify pressure-temperature rating and gasket/joint design.")
                            if msg not in plan.warnings: plan.warnings.append(msg)
                        component_interface = Interface(prm.get("model", "ZETKAMA Fig.821"), dn,
                            prm.get("flange_standard"), prm.get("pressure_class"), None,
                            prm.get("pcd"), prm.get("n"), prm.get("hole_dia"), prm.get("bore"))
                    cname = f"{nm}_{ {'flex':'FlexibleJoint','ball':'BallValve','socla':'SOCLA_DoubleCheckValve','strainer':'YStrainer'}[role] }_P{i+1}"
                    cgroup = {"flex": f"{nm} Assembly/Flexible Joints", "ball": f"{nm} Assembly/Isolation Valves", "socla": f"{nm} Assembly/Non-Return Valves", "strainer": f"{nm} Assembly/Strainers"}[role]
                    plan.parts.append(Part(cname, "flex" if role == "flex" else "flanged_valve", cgroup, _t(P0 + n * (cursor + g)), _t(n), _t(_valve_xdir(n, row) if role not in ("flex", "socla") else u), prm))
                    if not skip_this_joint_fasteners:
                        studs(f"{k}", prev_t + g + component_tf, prm.get("bolt_angles") if role == "flex" else None)
                    else:
                        plan.draft = True
                    if role == "flex": pending_angles[0] = prm.get("bolt_angles")
                    joint(f"{k}", cname, component_interface)
                    cursor += g + L; prev_back, prev_t = cursor - component_tf, component_tf
                    last_toward_face = None
                    continue
                vk = "bfv" if it == "bfv" else "nrv"
                vname = f"{nm}_{'ButterflyValve' if vk=='bfv' else 'KSB_LiftCheckValve'}_P{i+1}"
                vgroup = f"{nm} Assembly/" + ("Non-Return Valves" if vk == "nrv" else "Isolation Valves")
                vp = _wafer_part(plan, opt, comp, frow, bolt, used, vk, dn, bpipe, vname, vgroup, _t(P0 + n * cursor), n, row, record, pcd, hd)
                if vk == "bfv" and idx and items[idx-1] in ("nrv_socla", "strainer", "ball"):
                    # An open wafer disc swings past its own faces; keep it out of the check valve / strainer internals
                    # with a flanged spool: BFV face to equipment face >= disc protrusion + 10 mm.
                    prot = _disc_protrusion(vp.params, bpipe)
                    g = gasket(cursor, f"{k}S"); fs = cursor + g
                    sname = f"{nm}_Flange_P{i+1}_{k}S"
                    plan.parts.append(Part(sname, "flange", g_hw, _t(P0 + n * fs), _t(-n), _t(u), dict(fdims(frow["d1"] or bpipe.od_mm), angles=_local_angles(ang_world, -n, n), kind="slip_on")))
                    if not skip_this_joint_fasteners: studs(f"{k}S", prev_t + g + tf)
                    else: plan.draft = True
                    joint(f"{k}S", sname)
                    f2 = fs + max(opt.delivery_spool_mm + tf, 5.0 * math.ceil((prot + 10.0 - g) / 5.0))
                    plan.parts.append(Part(f"{nm}_Spool_P{i+1}_{k}S", "pipe", g_br, _t(P0 + n * fs), _t(n), _t(u), {"od": bpipe.od_mm, "wall": bpipe.wall_mm, "length": f2 - fs}))
                    plan.parts.append(Part(f"{nm}_Flange_P{i+1}_{k}SB", "flange", g_hw, _t(P0 + n * f2), _t(n), _t(u), dict(fdims(frow["d1"] or bpipe.od_mm), angles=ang_n, kind="slip_on")))
                    cursor, prev_back, prev_t = f2, f2 - tf, tf
                    skip_this_joint_fasteners = False
                    vp.origin = _t(P0 + n * cursor)
                    msg = (f"{nm}: the open {vp.params.get('model', 'butterfly valve')} DN{dn} disc reaches {prot:.0f} mm past its face; "
                           f"a {f2 - fs:.0f} mm flanged spool separates it from the {dict(nrv_socla='check valve', strainer='Y-strainer', ball='ball valve')[items[idx-1]]}.")
                    if msg not in plan.notes: plan.notes.append(msg)
                if vp.params.get("mode") == "gf039":
                    # Transform actual pump hole angles into the valve's local frame.
                    vx = np.asarray(vp.xdir); vy = np.cross(n, vx)
                    uy = np.cross(n, u)
                    vp.params.update(pcd=pcd, hole_dia=hd, bolt_angles=[math.degrees(math.atan2(float(np.dot(u*math.cos(math.radians(a))+uy*math.sin(math.radians(a)),vy)),float(np.dot(u*math.cos(math.radians(a))+uy*math.sin(math.radians(a)),vx)))) for a in ang_world])
                plan.parts.append(vp); T = vp.params["T"]; face1 = cursor + T
                fname = f"{nm}_Flange_P{i+1}_{k}A"
                plan.parts.append(Part(fname, "flange", g_hw, _t(P0 + n * face1), _t(-n), _t(u), dict(fdims(frow["d1"] or bpipe.od_mm), angles=_local_angles(ang_world, -n, n), kind="slip_on")))
                if not skip_this_joint_fasteners:
                    studs(f"{k}", prev_t + T + tf)
                else:
                    plan.draft = True
                joint(f"{k}", fname)
                last_toward_face = face1
                if idx < len(items) - 1:
                    gap = opt.delivery_spool_mm + tf
                    if vk == "nrv" and items[idx + 1] == "bfv":
                        # the open butterfly disc must stay clear of the KSB outlet face (same rule as the SOCLA spool)
                        probe = _wafer_part(plan, opt, comp, frow, bolt, used, "bfv", dn, bpipe, "probe", vgroup, _t(P0), n, row, record, pcd, hd)
                        need = 5.0 * math.ceil((_disc_protrusion(probe.params, bpipe) + 10.0 + tf) / 5.0)
                        if need > gap:
                            gap = need
                            plan.notes.append(f"{nm}: spool after the KSB BOA-RVK lengthened to {gap - tf:.0f} mm so the open butterfly disc clears the check valve.")
                    f2 = face1 + gap
                    plan.parts.append(Part(f"{nm}_Spool_P{i+1}_{k}", "pipe", g_br, _t(P0 + n * face1), _t(n), _t(u), {"od": bpipe.od_mm, "wall": bpipe.wall_mm, "length": f2 - face1}))
                    plan.parts.append(Part(f"{nm}_Flange_P{i+1}_{k}B", "flange", g_hw, _t(P0 + n * f2), _t(n), _t(u), dict(fdims(frow["d1"] or bpipe.od_mm), angles=ang_n, kind="slip_on")))
                    cursor, prev_back, prev_t = f2, f2 - tf, tf
                    last_toward_face = None
            if last_toward_face is None:      # mating pipe flange for the last flanged component / the pump flange (gasketed joint)
                g = gasket(cursor, "end") if (items and items[-1] != "flex") or not items else 0.0
                face1 = cursor + g
                fname = f"{nm}_Flange_P{i+1}_end"
                plan.parts.append(Part(fname, "flange", g_hw, _t(P0 + n * face1), _t(-n), _t(u), dict(fdims(frow["d1"] or bpipe.od_mm), angles=_local_angles(ang_world, -n, n), kind="slip_on")))
                if not skip_next_flange_fasteners:
                    studs("end", prev_t + g + tf)
                else:
                    plan.draft = True
                joint("end", fname)
                last_toward_face = face1
            pipe_len = tf + opt.branch_stub_mm
            plan.parts.append(Part(f"{nm}_BranchPipe_P{i+1}", "pipe", g_br, _t(P0 + n * last_toward_face), _t(n), _t(u), {"od": bpipe.od_mm, "wall": bpipe.wall_mm, "length": pipe_len}))
            cuts.append((_t(P0 + n * (last_toward_face + pipe_len + hpipe.od_mm / 2.0)), _t(n), bpipe.id_mm, float(np.dot(P0, row))))

        # Record the actual branch/header mating cylinder. Keep the original
        # tangent station and header centre; the builder extends and saddle-trims
        # each pipe rather than moving the manifold or using a guessed weld gap.
        for i, cut in enumerate(cuts):
            branch = next(p for p in plan.parts if p.name == f"{nm}_BranchPipe_P{i+1}")
            branch.params.update(saddle_center=cut[0], saddle_axis=_t(row), saddle_od=hpipe.od_mm,
                                 saddle_header=f"{nm}_Manifold", saddle_bore=bpipe.id_mm)
        # ---------------- header ----------------
        r_vals = [c[3] for c in cuts]
        E = max(opt.header_overhang_mm, hpipe.od_mm)
        r0, r1 = min(r_vals) - E, max(r_vals) + E
        ves = None
        if side is Side.DELIVERY and opt.vessel_litres:
            ves = FD.vessel(opt.vessel_litres)
            r1 = max(r1, r0 + (max(r_vals) - r0) + 100.0 + ves["D"] + 60.0)
        c0 = np.array(cuts[0][0]); r_ref = cuts[0][3]
        start = c0 + row * (r0 - r_ref); length = r1 - r0
        xh = _u(np.cross(row, n)) if abs(np.dot(row, n)) < 0.9 else _u(u)
        mcuts = [(c[0], c[1], c[2]) for c in cuts]
        t_last = max(r_vals) - r0
        top_pt = lambda t: np.array(start) + row * t + UP * (hpipe.od_mm / 2.0 - 1.0)
        g_inst = f"{nm} Assembly/Instrumentation Connections"
        if opt.drain_valves:
            dp = catalogue.by_dn(15); bn = FD.threaded("hex_nipple", 15); bb = FD.threaded("ball_valve_bsp", 15)
            dpt = np.array(start) + row * 0.4 * E - UP * (hpipe.od_mm / 2.0 - 1.0)
            plan.parts.append(Part(f"{nm}_DrainSaddleTube", "drain_saddle_tube", g_inst, _t(dpt), _t(-UP), _t(row), dict(dn=15, bore=dp.id_mm, od=dp.od_mm, L=bn["A"], tap_center=_t(np.array(start)+row*0.4*E), tap_axis=_t(row), tap_header_od=hpipe.od_mm, tap_header=f"{nm}_Manifold", geometry_status="DRAFT")))
            # Reverse the symmetric coordination valve in its installed frame so
            # its lever points away from the header, not into it. No length change.
            drain_valve_params = threaded_parameters(15)
            drain_valve_params.update(bore=dp.id_mm, od=dp.od_mm, H=bb["H"], reverse_installation=True)
            plan.parts.append(Part(f"{nm}_DrainValve", "bsp_ball", g_inst, _t(dpt - UP * bn["A"]), _t(-UP), _t(-row), drain_valve_params))
            plan.draft = True
            plan.warnings.append(f"{nm} drain: the branch is a DRAFT saddle-weld tube, NOT a manufacturer hex nipple; pipe OD/wall, weld detail and valve connection still require a released drawing. The coordination valve is reversed to point its lever away from the header; verify bidirectional installation and operating clearance.")
            mcuts.append((_t(np.array(start) + row * 0.4 * E), _t(UP), dp.id_mm))
        if ves and ves.get("family") == "GWS PressureWave":
            # One inline tank on delivery manifold at the existing far-end vessel station.
            # R1 male tank needs a female fitting, NOT another male nipple.
            t_v = t_last + 100.0 + ves["D"] / 2.0
            vc = np.array(start) + row * t_v
            face = vc + UP * (hpipe.od_mm/2 + gws_vessel.BOSS_HEIGHT)
            plan.parts.append(Part("Vessel_FemaleSaddleBoss", "vessel_boss", "Pressure Vessel Connection", _t(vc), _t(UP), _t(row), dict(saddle_od=hpipe.od_mm,saddle_axis=_t(row),geometry_status="DRAFT",connection="R1-compatible female proxy")))
            plan.parts.append(Part("Pressure_Vessel", "vessel", "Pressure Vessel Connection", _t(face-UP*gws_vessel.STEM_LENGTH), _t(UP), _t(row), dict(ves)))
            mcuts.append((_t(vc), _t(-UP), gws_vessel.TAP_BORE))
            plan.draft = True
            plan.notes.append(f"Pressure vessel: GWS {ves['model']} {ves['litres']} L, {ves['D']} x {ves['H']} mm, 1 inch BSPT male, top of delivery manifold only. Female saddle socket is DRAFT.")
            plan.warnings.append(gws_vessel.NOTICE)
        elif ves:
            raise EngineeringError("Legacy Zilmet pressure-vessel connection is blocked: the riser still depends on the retired generic hollow-sleeve nipple and no exact female/male adapter drawing is registered. Select a documented GWS variant or provide the exact Zilmet port/adapter GA and section.")
        if side is Side.DELIVERY:
            pg = pressure_gauge
            # Top-entry tap on the connection-end overhang, away from pump branches/vessel.
            # Keep the original header length and all other placements unchanged.
            t_g = E * .5
            gc = np.array(start) + row * t_g
            top = gc + UP * (hpipe.od_mm / 2.0)
            face = top + UP * pg.BOSS_HEIGHT
            gdn = 15; gp = catalogue.by_dn(gdn)
            e = pg.ENGAGEMENT; gn = FD.threaded("hex_nipple", gdn)["A"]
            valve = threaded_parameters(gdn)
            # The gauge dial normal after source normalization is local -Y.
            front = np.cross(row, UP)
            front = _u(front)
            # For a horizontal delivery axis, face away from the pumps.
            if abs(np.dot(n,UP)) < .1 and np.dot(front,n) < 0: front = -front
            gx = _u(np.cross(UP,front))
            plan.parts.append(Part("Delivery_GaugeBoss", "gauge_boss", g_inst, _t(gc), _t(UP), _t(gx), dict(saddle_center=_t(gc),saddle_axis=_t(row),saddle_od=hpipe.od_mm,geometry_status="DRAFT")))
            nipple_start=face-UP*e
            plan.parts.append(Part("Delivery_GaugeNipple", "gauge_nipple", g_inst, _t(nipple_start), _t(UP), _t(gx), dict(dn=gdn,L=gn,engagement=e,geometry_status="DRAFT")))
            valve_base=nipple_start+UP*(gn-e)
            gauge_valve_params = dict(valve)
            gauge_valve_params.update(bore=gp.id_mm, od=gp.od_mm, reverse_installation=True,
                                      port_thread_dia=2 * pg.PIPE_SOCKET_RADIUS, port_thread_depth=e)   # sockets match the nipple/adapter male spigots
            plan.parts.append(Part("Delivery_GaugeIsolationValve", "gauge_isolation", g_inst, _t(valve_base), _t(UP), _t(-row), gauge_valve_params))
            adapter_base=valve_base+UP*(valve['L']-e)
            plan.parts.append(Part("Delivery_GaugeAdapter", "gauge_adapter", g_inst, _t(adapter_base), _t(UP), _t(gx), dict(L=pg.ADAPTER_LENGTH,engagement=e,gauge_engagement=e,geometry_status="DRAFT")))
            gauge_base=adapter_base+UP*(pg.ADAPTER_LENGTH-e)
            plan.parts.append(Part("Delivery_PressureGauge", "gauge", g_inst, _t(gauge_base), _t(UP), _t(gx), dict(pg.metadata(),mounting='delivery_manifold_top',role='pressure_gauge',header_dn=hpipe.dn)))
            # Builder's cutter runs from pt - d*OD to pt: -UP opens TOP wall only.
            mcuts.append((_t(gc), _t(-UP), pg.TAP_BORE))
            plan.draft = True
            plan.notes.append("Pressure gauge: uploaded STEP 4089K16 on DELIVERY manifold only; saddle boss, nipple, isolation valve, adapter and upright gauge. Suction gauge omitted.")
            plan.warnings.append(pg.NOTICE)
        plan.parts.append(Part(f"{nm}_Manifold", "header", f"{nm} Assembly/{nm} Manifold", _t(start), _t(row), _t(xh), {"od": hpipe.od_mm, "wall": hpipe.wall_mm, "length": length, "cuts": mcuts}))
        ht = float(hfl["b"]); hrf = float(hfl["rf_f"] or 0.0); htf = ht + hrf
        ang = [(180.0 / hfl["holes"]) + k2 * 360.0 / hfl["holes"] for k2 in range(hfl["holes"])]
        base_fl = dict(dn=hpipe.dn, od=hfl["od"], pcd=hfl["pcd"], bore=(hfl["d1"] or hpipe.od_mm), thick=ht, n=hfl["holes"], hole_dia=hfl["hole_dia"], rf_d=hfl["rf_d"], rf_f=hfl["rf_f"])
        if not hfl.get("d1"):
            plan.warnings.append(f"{nm} header: slip-on bore d1 for DN{hpipe.dn} is not in the verified data; the flange bore is set to the pipe OD ({hpipe.od_mm}).")
        if opt.header_connection_flange:
            plan.parts.append(Part(f"{nm}_Header_Flange_Connection", "flange", g_hw, _t(start), _t(-row), _t(xh), dict(base_fl, angles=_local_angles(ang, -row, row), kind="slip_on")))
        if opt.header_blind_flange:
            end1 = start + row * length
            hb = _lookup_bolt(comp, hfl["hole_dia"], used, opt, plan, nm)
            gk2 = FD.gasket(hpipe.dn, hfl["pn"]) if opt.gaskets else None
            g2 = gk2["t"] if gk2 else 0.0
            plan.parts.append(Part(f"{nm}_Header_Flange_End", "flange", g_hw, _t(end1), _t(row), _t(xh), dict(base_fl, angles=_local_angles(ang, row, row), kind="slip_on")))
            if gk2: plan.parts.append(Part(f"{nm}_Header_Gasket", "gasket", g_hw, _t(end1), _t(row), _t(xh), {"d1": gk2["d1"], "d2": gk2["d2"], "t": g2}))
            plan.parts.append(Part(f"{nm}_Header_BlindFlange", "flange", g_hw, _t(end1 + row * g2), _t(-row), _t(xh), dict(base_fl, bore=0.0, angles=_local_angles(ang, -row, row), kind="blind", thick_unverified=True)))
            clamp = htf + g2 + htf
            plan.parts.append(Part(f"{nm}_Header_Studs", "bolts", g_hw, _t(end1 - row * htf), _t(row), _t(xh),
                                   {"pcd": hfl["pcd"], "n": hfl["holes"], "angles": _local_angles(ang, row, row), "clamp": clamp,
                                    "L": FD.commercial_bolt_length(required_length(hb, clamp)), "bolt": hb,
                                    "designation": designation(hb, FD.commercial_bolt_length(required_length(hb, clamp)))}))
        plan.notes.append(f"{nm} header: DN{hpipe.dn} EN 1092-1 PN16 slip-on flange at the connection end" + (" and a gasketed blind-flange closure at the far end." if opt.header_blind_flange else "; far end left open."))
    if opt.header_blind_flange:
        plan.warnings.append("Blind flange thickness is not verified in the data set; the slip-on flange thickness is used as a stand-in. Check before ordering.")
    if gasket_note:
        plan.notes.append("Gaskets: EN 1514-1 form IBC diameters (verified). Thickness 2.0 mm is the typical value from the source's ordering example - confirm for your gasket material.")

    if opt.chassis:
        from boostercad.assembly.folded_chassis import append_chassis
        append_chassis(plan,pump,opt,comp,row,suction,delivery)

    plan.verification = ["Hydraulic sizing: calculated (Q = pi/4 x ID^2 x v) against the actual pipe bore (EN 10255 DN15-150, ASME B36.10 DN200-600)",
                         "Pipes: EN 10255 / ASME B36.10 (verified)",
                         "Flange pattern registry: EN 1092-1 and Fig.821-derived EN 1092-2 pattern rows; JIS B 2220 10K is secondary reference-only and ASME B16.5 is partial. A candidate match is not pressure/facing/joint approval.",
                         "Mating flange dimensions: EN 1092-1 PN16 row may be used as a dimensional baseline where a component lacks a published mating-face drawing; custom or proxy drilling remains DRAFT.",
                         "Fastener component dimensions: ISO 4014 / ISO 4032 / ISO 7089 table. Thread selection is VERIFIED only for an exact ISO 273 clearance-hole match; pattern-based, geometric, or user-overridden selections are DRAFT and require manufacturer confirmation.",
                         "Bolt length: smallest standard commercial length covering the calculated grip (verified list) when a fastener candidate exists"]
    for name, (ok, src) in used.items(): plan.verification.append(f"{'VERIFIED' if ok else 'UNVERIFIED (DRAFT)'}: {name} - {src}")
    kinds = {p.kind for p in plan.parts}
    if any(p.kind == "flanged_valve" and p.params.get("role") == "ball" for p in plan.parts):
        plan.verification.append("Flanged ball valve: L&T single-piece regular bore DN15-150 (L&T Process Ball Valves catalogue p8 = 'Flanged Ball Valve.pdf') and "
                                 "Genebre Art. 2528 DN32/125/200 (datasheet p5): face-to-face, bores, operator reach/height, stem height, ISO 5211 base")
    for kd, txt in (("flex", tvn_v651.NOTICE),
                    ("gasket", "Gaskets: EN 1514-1 form IBC d1/d2 (zickwolff.de / Klinger); thickness 2 mm typical"),
                    ("bsp_ball", "Threaded ball valve: DACOM DJV-2B bore, L, C, H from 2BN.pdf; internal/port geometry DRAFT"),
                    ("hexnipple", "Hex nipple: TPMC malleable hexagon nipple (overall length A)"),
                    ("vessel", "Pressure vessel: GWS PressureWave catalogue dimensions/materials (PWB inline); legacy Zilmet envelopes retained for other capacities.")):
        if kd in kinds: plan.verification.append(txt)
    if any(p.kind == "bfv" and p.params.get("mode") == "gf039" for p in plan.parts):
        from boostercad.components.gf_butterfly import NOTICE
        plan.verification.append(NOTICE)
    for has, notice in ((any(p.kind == "bsp_ball" for p in plan.parts), BALL_NOTICE),
                        (any(p.kind == "flanged_valve" and p.params.get("role") == "ball" for p in plan.parts), flanged_ball.NOTICE)):
        if has:
            plan.draft = True
            plan.warnings.append(notice)
            plan.verification.append(notice)
    if any(p.kind == "flanged_valve" and p.params.get("role") == "socla" for p in plan.parts):
        plan.draft = True
        plan.warnings.append(socla_check.NOTICE)
        plan.verification.append(socla_check.NOTICE)
    if any(p.params.get("role") == "strainer" for p in plan.parts):
        plan.draft = True
        plan.warnings.append(zetkama_strainer.NOTICE)
        plan.verification.append(zetkama_strainer.NOTICE)
    if any(p.kind == "flex" for p in plan.parts):
        plan.draft = True
        plan.warnings.append(tvn_v651.NOTICE)
    if opt.allow_unverified:
        plan.draft = True
        plan.warnings.insert(0, "DRAFT: contains unverified engineering data - NOT FOR FABRICATION.")
    plan.notes.append("Not generated: electrical internals, pressure transmitters and anti-vibration pads (not in the library), Y-strainer threaded flange variants. Butt-weld tees/elbows/reducers and the HECO union are in the Component Library but are not placed automatically. Delivery pressure gauge is generated from the uploaded STEP; other instruments remain outside the verified data set.")
    # No current assembly option has a complete, source-controlled, fabrication-
    # released BOM covering all components, interfaces, materials, tolerances,
    # seals, pressure/temperature qualifications and manufacturing instructions.
    # Keep every generated assembly unmistakably in coordination status until a
    # separate controlled release workflow is introduced.
    plan.draft = True
    release_notice = "DRAFT: coordination model only — this assembly has no fully fabrication-released manufacturer BOM and is NOT FOR FABRICATION."
    if release_notice not in plan.warnings:
        plan.warnings.insert(0, release_notice)
    return plan


def _lookup_bolt(comp, hole_dia, used, opt, plan, nm):
    try:
        return lookup_hole(comp["bolts"], hole_dia, f"{nm} header bolt data", opt.allow_unverified, used)
    except UnverifiedDataError:
        raise
    except EngineeringError:
        if not opt.bolt_thread_override: raise
        return bolt_by_thread(comp["bolts"], opt.bolt_thread_override)
