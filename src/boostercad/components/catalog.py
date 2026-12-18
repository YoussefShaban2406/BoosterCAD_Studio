"""Standalone component catalogue. Each item states its standard, its sizes, the inputs YOU must give, and whether
every dimension in it is verified. Items without a verified source are marked unavailable (or DRAFT-only)."""
from __future__ import annotations
from dataclasses import dataclass, field
from boostercad.core import config
from boostercad.core.models import EngineeringError
from boostercad.core import fitting_data as FD
from boostercad.core.datastatus import load_components, lookup
from boostercad.engineering.pipe_catalogue import PipeCatalogue
from boostercad.interfaces.port_detection import load_flange_table


@dataclass
class Param:
    key: str
    label: str
    kind: str = "float"          # float | choice | file
    choices: tuple = ()
    required: bool = True
    default: object = None
    unit: str = "mm"


@dataclass
class Item:
    key: str
    title: str
    standard: str
    sizes: list
    size_label: str = "DN"
    status: str = "VERIFIED"     # VERIFIED | USER-SUPPLIED | DRAFT | UNAVAILABLE
    params: list = field(default_factory=list)
    note: str = ""
    builder: object = None       # fn(size, values) -> [(label, shape)] ; lazily imports cadquery


def _flange_rows():
    return [f for f in load_flange_table() if f.get("b")]


def _row(dn, variant):
    rows = [f for f in _flange_rows() if f["dn"] == dn and f["pn"] == variant]
    if not rows: raise EngineeringError(f"No verified {variant} flange for DN{dn}.")
    return rows[0]


def _angles(n):
    return [180.0 / n + k * 360.0 / n for k in range(n)]


def build_pipe(dn, v):
    from boostercad.components import piping
    p = PipeCatalogue.load().by_dn(dn)
    return [("", piping.pipe(p.od_mm, p.wall_mm, float(v["length"])))]


def build_flange(dn, v):
    from boostercad.components import piping
    r = _row(dn, v["variant"])
    return [("", piping.flange(dict(dn=dn, od=r["od"], pcd=r["pcd"], bore=(r["d1"] or PipeCatalogue.load().by_dn(dn).od_mm), thick=r["b"], n=r["holes"], hole_dia=r["hole_dia"],
                                    angles=_angles(r["holes"]), rf_d=r["rf_d"], rf_f=r["rf_f"])))]


def build_blind(dn, v):
    from boostercad.components import piping
    r = _row(dn, "PN16")
    return [("", piping.flange(dict(dn=dn, od=r["od"], pcd=r["pcd"], bore=0.0, thick=r["b"], n=r["holes"], hole_dia=r["hole_dia"],
                                    angles=_angles(r["holes"]), rf_d=r["rf_d"], rf_f=r["rf_f"])))]


def _bolt(size):
    for v in load_components()["bolts"].values():
        if v["thread"] == size: return v
    raise EngineeringError(f"No verified bolt data for {size}.")


def build_bolt(size, v):
    from boostercad.components import fasteners
    b = _bolt(size); L = float(v["length"])
    return [(fasteners.designation(b, L), fasteners.bolt(b, L))]


def build_nut(size, v):
    from boostercad.components import fasteners
    b = _bolt(size); return [(f"{b['thread']}x{b['pitch']:g} ISO 4032", fasteners.nut(b, 0.0, 0.0))]


def build_washer(size, v):
    from boostercad.components import fasteners
    b = _bolt(size); return [(f"{b['thread']} ISO 7089", fasteners.washer(b, 0.0))]


def _valve_common(dn, need_ftf=True):
    comp = load_components(); r = _row(dn, "PN16"); pipe = PipeCatalogue.load().by_dn(dn)
    bolt = comp["bolts"][str(r["hole_dia"])]
    T = float(lookup(comp["butterfly_wafer_ftf_en558_s20"], dn, "face-to-face")) if need_ftf else 0.0
    return dict(dn=dn, T=T, body_od=r["pcd"] - bolt["d"] - 2.0, bore=pipe.id_mm, bolt_d=bolt["d"])


def build_gf039(dn, v):
    from boostercad.components import gf_butterfly
    row=_row(dn,"PN16"); bolt=load_components()["bolts"][str(row["hole_dia"])]
    p,_=gf_butterfly.parameters(dn,v.get("config","lever"),v.get("angle",90),row["pcd"]-bolt["d"]-2,row["pcd"],row["hole_dia"],_angles(row["holes"]))
    return gf_butterfly.build(p)


def build_bfv_record(dn, v):
    from boostercad.components import valves
    from boostercad.assembly.valve_records import load_record, check_record
    rec = load_record(v["record_file"]); cfg = v["config"]
    p = _valve_common(dn); r = check_record(rec, dn, cfg)
    p.update(mode="record", record=r, config=cfg, angle=float(v.get("angle", 90)), T=r["face_to_face_mm"], body_od=r["body_od_mm"])
    return valves.butterfly_from_record(p)


def _flanged_params(dn, L, role, extra=None):
    """Parameters for a flanged valve/strainer/flex body at face-to-face L, with the EN 1092-1 PN16 flange of that DN."""
    comp = load_components(); r = _row(dn, "PN16"); pipe = PipeCatalogue.load().by_dn(dn)
    bolt = comp["bolts"][str(r["hole_dia"])]
    p = dict(dn=dn, od=r["od"], pcd=r["pcd"], bore=pipe.id_mm, thick=r["b"], n=r["holes"], hole_dia=r["hole_dia"], angles=_angles(r["holes"]),
             rf_d=r["rf_d"], rf_f=r["rf_f"], length=float(L), role=role, clear_od=r["pcd"] - bolt["washer_od"] - 2.0)
    p.update(extra or {}); return p


def build_ball_bsp(dn, v):
    from boostercad.components.ball_detail import build, threaded_parameters
    return build(threaded_parameters(dn))


def build_ball_flanged(dn, v):
    from boostercad.components import piping, flanged_ball
    return piping.flanged_valve(flanged_ball.parameters(dn, _flanged_params(dn, flanged_ball.face_to_face(dn), "ball")))


def build_socla(dn, v):
    from boostercad.components import socla_check
    pn = v.get('variant', 'AUTO')
    row = socla_check.default_pattern(dn, _flange_rows()) if pn == 'AUTO' else next(
        (r for r in socla_check.patterns(dn, _flange_rows()) if r['pn'] == pn), None)
    if row is None: raise EngineeringError(f'SOCLA DN{dn}: no {pn} EN 1092-2 drilling row')
    return socla_check.build(socla_check.parameters(dn, row, _angles(row['holes'])))


def build_strainer(dn, v):
    from boostercad.components import piping
    variant = str(v.get("variant", "A-PN16")); screen_code = str(v.get("screen_code", "AUTO"))
    sd = FD.strainer(dn, variant, screen_code)
    from boostercad.components.zetkama_strainer import parameters
    p = _flanged_params(dn, sd["L"], "strainer")
    p.update(od=sd["od_mm"], pcd=sd["pcd_mm"], n=sd["hole_count"], hole_dia=sd["hole_dia_mm"],
             angles=_angles(sd["hole_count"]), bore=float(dn), strainer_variant=variant,
             strainer_screen_code=screen_code)
    shaped = parameters(p)
    return piping.flanged_valve(shaped)


def build_flex(dn, v):
    from boostercad.components import piping
    from boostercad.components.tvn_v651 import parameters
    L = v.get("length", "shortest")
    return piping.flexible_joint(parameters(dn, length=None if L == "shortest" else int(L)))


def build_gasket(dn, v):
    from boostercad.components import fittings
    pn = v.get("pn", "PN16"); return fittings.gasket(FD.gasket(dn, pn) | {"dn": dn})


def _pipe_for(dn):
    pipe = PipeCatalogue.load().by_dn(dn); f = FD.fitting(dn)
    return f["od_bevel"], pipe.wall_mm, f


def build_elbow90(dn, v):
    from boostercad.components import fittings
    od, wall, f = _pipe_for(dn); return fittings.elbow(dict(od=od, wall=wall, R=f["elbow90_lr_A"], angle=90.0))


def build_elbow45(dn, v):
    import math
    from boostercad.components import fittings
    od, wall, f = _pipe_for(dn)
    return fittings.elbow(dict(od=od, wall=wall, R=f["elbow45_lr_B"] / math.tan(math.radians(22.5)), angle=45.0))   # R chosen so the centre-to-end equals table B


def build_tee(dn, v):
    from boostercad.components import fittings
    od, wall, f = _pipe_for(dn); return fittings.tee(dict(od=od, wall=wall, C=f["tee_CM"], M=f["tee_CM"]))


def _small_dn(dn, v):
    sizes = [f["dn"] for f in _fittings_all() if f["reducer_H"]]
    smaller = [d for d in sizes if d < dn]
    sel = str(v.get("small_dn", "next"))
    if not smaller: raise EngineeringError(f"DN{dn}: no smaller verified reducer size.")
    return smaller[-1] if sel in ("next", "") else int(sel)


def _fittings_all():
    from boostercad.core.fitting_data import _load
    return _load("fittings_asme_b16_9.json")["fittings"]


def build_reducer(dn, v, ecc=False):
    from boostercad.components import fittings
    sm = _small_dn(dn, v)
    if sm >= dn: raise EngineeringError("The small end must be smaller than the large end.")
    f = FD.fitting(dn)
    if not f["reducer_H"]: raise EngineeringError(f"DN{dn}: no verified reducer length (B16.9 reducers start at NPS 3/4).")
    od_l, wall_l, _ = _pipe_for(dn); od_s, wall_s, _ = _pipe_for(sm)
    return fittings.reducer(dict(H=f["reducer_H"], od_l=od_l, wall_l=wall_l, od_s=od_s, wall_s=wall_s, ecc=ecc))


def build_reducer_ecc(dn, v):
    return build_reducer(dn, v, ecc=True)


def build_hex_nipple(dn, v):
    from boostercad.components.manufacturer_threaded import build_en10242_hex_nipple, EN10242_FINISHES
    parts, _ = build_en10242_hex_nipple(int(dn), str(v.get("finish", EN10242_FINISHES[1])))
    return list(parts.items())


def build_npt_nipple(nps, v):
    from boostercad.components.manufacturer_threaded import build_npt_nipple as b, NPT_SCHEDULES
    length = str(v.get("length", "close"))
    parts, _ = b(str(nps), None if length == "close" else float(length) * 25.4, str(v.get("schedule", NPT_SCHEDULES[0])))
    return list(parts.items())


def build_strainer_192(dn, v):
    from boostercad.components import strainer_192
    return strainer_192.build(strainer_192.parameters(int(dn)))


def _build_manufacturer_threaded(dn, values, kind, family="Pipe nipple"):
    """Build a fully sourced size; the geometry module rejects unlisted sizes/materials."""
    from boostercad.components import manufacturer_threaded
    material = str(values.get("material", "EN 1.4404 (316L)"))
    cfg = manufacturer_threaded.FittingConfig(family=family, kind=kind, dn=int(dn), material=material)
    parts, _details = manufacturer_threaded.build_fitting(cfg)
    return list(parts.items())


def build_dh_nhp_hex_nipple(dn, v):
    from boostercad.components.manufacturer_threaded import NIPPLE_KINDS
    return _build_manufacturer_threaded(dn, v, NIPPLE_KINDS[0])


def build_heco_barrel_nipple(dn, v):
    from boostercad.components.manufacturer_threaded import NIPPLE_KINDS
    return _build_manufacturer_threaded(dn, v, NIPPLE_KINDS[1])


def build_heco_weld_nipple(dn, v):
    from boostercad.components.manufacturer_threaded import ADAPTER_KINDS
    return _build_manufacturer_threaded(dn, v, ADAPTER_KINDS[0], family="Male adapter")



def build_heco_r207_hex_nipple(dn, v):
    from boostercad.components.manufacturer_threaded import build_fitting, FittingConfig
    from boostercad.components.manufacturer_threaded import NIPPLE_KINDS
    parts, details = build_fitting(FittingConfig("Pipe nipple", NIPPLE_KINDS[2], int(dn), "EN 1.4404 (316L)"))
    return list(parts.items())


def build_honeywell_check(dn, v):
    from boostercad.components.honeywell_check import build, parameters
    return build(parameters(int(dn)))


def _ksb_sizes():
    from boostercad.components.ksb_boa_rvk import supported_sizes
    return supported_sizes()


def _ksb_notice():
    from boostercad.components.ksb_boa_rvk import NOTICE
    return NOTICE


def build_ksb(dn, v):
    from boostercad.components import ksb_boa_rvk
    return ksb_boa_rvk.build(ksb_boa_rvk.parameters(dn, 6 if v.get("pn") == "PN6" else 16))


def _syveco_sizes():
    from boostercad.components.syveco_1504 import supported_sizes
    return supported_sizes()


def _syveco_notice():
    from boostercad.components.syveco_1504 import NOTICE
    return NOTICE


def build_syveco(dn, v):
    from boostercad.components import syveco_1504
    return syveco_1504.build(syveco_1504.parameters(dn))


def build_heco_union_ff(dn, v):
    from boostercad.components.manufacturer_union import build_union_ff
    return build_union_ff(int(dn), v)


def build_vessel(litres, v):
    from boostercad.components import accessories
    d = FD.vessel(litres); return accessories.vessel(d)


def catalogue():
    pipe_sizes = [p.dn for p in PipeCatalogue.load().pipes]
    fl = sorted({f["dn"] for f in _flange_rows() if f["pn"] == "PN16"})
    wafer = sorted(int(k) for k in load_components()["butterfly_wafer_ftf_en558_s20"])
    BOLTS = [v["thread"] for v in load_components()["bolts"].values()]
    cfg = Param("config", "Valve option", "choice", tuple(config.ALLOWED_BUTTERFLY), default="lever")
    dns = lambda ser: sorted(int(k) for k in FD._load("valve_face_to_face.json")["series"][ser]["L"])
    fit_dns = [f["dn"] for f in _fittings_all()]
    red_dns = [f["dn"] for f in _fittings_all() if f["reducer_H"]]
    thr = lambda fam: sorted(int(k) for k in FD._load("threaded_fittings.json")["families"][fam]["data"])
    gk_dns = sorted(g["dn"] for g in FD._load("gaskets_en1514_1.json")["gaskets"])
    strn = FD.strainer_sizes("A-PN16")
    from boostercad.components.tvn_v651 import supported_sizes, records as v651_records
    flex = supported_sizes()
    flex_lengths = sorted({L for r in v651_records() for L in r["lengths"]})
    small = Param("small_dn", "Small end", "choice", ("next",) + tuple(str(d) for d in red_dns), default="next", required=False)
    V, DS = "VERIFIED", "DATASHEET"
    from boostercad.components.manufacturer_union import HECO_UNION_FF, cached_sizes as heco_union_cached_sizes
    cached_union_sizes = heco_union_cached_sizes()
    heco_union_sizes = cached_union_sizes or list(HECO_UNION_FF)
    heco_union_status = DS if cached_union_sizes else "UNAVAILABLE"
    heco_union_note = (
        "Official HECO VF.II flat-seat F/F union. Source CAD files available for each size; "
        "only locally cached, validated manufacturer STEP files are exportable. Run "
        "python scripts/download_heco_union_ff.py --sizes all from the BoosterCAD environment. "
        "Material AISI 316 / 1.4408, PTFE seal, ISO 4144, parallel female G threads ISO 228-1. "
        "Published L and SW dimensions are in engineering_data/manufacturer_threaded_fittings.json. "
        "Use as a complete matched unit; thread tolerances limit interchangeability. "
        f"Cached validated sizes: {cached_union_sizes or 'none'}. Source: "
        "https://www.heco.de/en/stainless-steel/threaded-fittings/unions/flat-seat/pn-20-iso-4144/f-f.html"
    )
    from boostercad.components import flanged_ball as FB
    items = [
        Item("pipe", "Pipe", "EN 10255 medium DN15-150 / ASME B36.10 STD DN200-600", pipe_sizes, params=[Param("length", "Length")], builder=build_pipe),
        Item("flange_slip_on", "EN 1092-1 Type 01 plate flange - incomplete dimensional reconstruction", "EN 1092-1 selected drilling rows", fl,
             status="DRAFT", params=[Param("variant", "Standard", "choice", ("PN10", "PN16", "PN25", "PN40", "PN10-DIN"), default="PN16")], builder=build_flange,
             note="Renamed: Type 01 is modelled as a plate flange, not a generic slip-on flange. DN10-DN600 source rows are incomplete: bore d1 is verified only for PN16 DN50-150, other sizes use pipe-OD proxy; PN40 DN450-600 thickness is missing. Not fabrication geometry."),
        Item("gasket", "Flat ring gasket, form IBC - DRAFT thickness basis", "EN 1514-1", gk_dns, status="DRAFT", params=[Param("pn", "PN", "choice", ("PN10", "PN16", "PN25", "PN40"), default="PN16")], builder=build_gasket,
             note="Diameter series is source-backed; 2.0 mm thickness is a typical ordering example, not established for every material/size/PN. Material, compressed thickness and manufacturer-specific sealing surface are not qualified."),
        Item("bolt_hex", "Hex bolt ISO 4014 / ISO 4017 - real ISO 68-1 coarse thread", "ISO 4014 / 4017, ISO 261 pitch, ISO 68-1 profile", BOLTS, status="DRAFT", size_label="Thread", params=[Param("length", "Nominal length")], builder=build_bolt,
             note="Chamfered hex head (s, e, k, dw per ISO 4014), plain shank, helical thread of ISO 4014 length b (fully threaded ISO 4017 when L <= b + 2P), 45 deg point. Property class, material, coating and 6g tolerance zone are not modelled."),
        Item("nut_hex", "Hex nut ISO 4032 - real ISO 68-1 internal thread", "ISO 4032 s / e / m, ISO 261 pitch", BOLTS, status="DRAFT", size_label="Thread", builder=build_nut,
             note="Hex with 30 deg chamfers both faces and a helical internal thread (D1 minor) with a 0.04P modelling clearance in place of the 6H tolerance zone. Property class and material not modelled."),
        Item("washer", "Plain washer ISO 7089", "ISO 7089 d1 / d2 / h", BOLTS, status="DRAFT", size_label="Thread", builder=build_washer,
             note="ISO 7089 normal series annulus; chamfer, hardness class, material and coating are not represented."),
        Item("elbow90", "Butt-weld elbow 90 deg long radius - dimensional envelope", "ASME B16.9 centre-to-end basis", fit_dns, status="DRAFT", builder=build_elbow90,
             note="Centre-to-end / nominal OD envelope only; no manufacturer-specific formed wall profile, end bevel, ovality or dimensional tolerance. Not weld/fabrication CAD."),
        Item("elbow45", "Butt-weld elbow 45 deg long radius - dimensional envelope", "ASME B16.9 centre-to-end basis", fit_dns, status="DRAFT", builder=build_elbow45,
             note="Dimensional envelope only; no manufacturer-specific formed wall profile, end bevel, ovality or dimensional tolerance. Not weld/fabrication CAD."),
        Item("tee", "Butt-weld equal tee - dimensional envelope", "ASME B16.9 centre-to-end basis", fit_dns, status="DRAFT", builder=build_tee,
             note="Dimensional envelope only; branch reinforcement, crotch profile, wall thickness transition and end bevel/tolerances are not established. Not fabrication CAD."),
        Item("reducer_conc", "Butt-weld concentric reducer - dimensional envelope", "ASME B16.9 centre-to-end basis", red_dns, status="DRAFT", params=[small], builder=build_reducer,
             note="Standard centre-to-end envelope only. Formed cone profile, end wall thickness, bevel, material and tolerances need size-specific manufacturer data."),
        Item("reducer_ecc", "Butt-weld eccentric reducer - dimensional envelope", "ASME B16.9 centre-to-end basis", red_dns, status="DRAFT", params=[small], builder=build_reducer_ecc,
             note="Standard centre-to-end envelope only. Eccentric orientation, formed profile, end wall thickness, bevel, material and tolerances need size-specific manufacturer data."),
        Item("ball_flanged", "Flanged ball valve - L&T single-piece RB / Genebre Art. 2528 DRAFT", "L&T Process Ball Valves p8 (DN15-150); Genebre Art. 2528 p5 (DN32, 125, 200); EN 1092-1 PN16 mating flanges", FB.supported_sizes(),
             status="DRAFT", builder=build_ball_flanged, note=FB.NOTICE),
        Item("check_lift_ksb_boa_rvk", "KSB BOA-RVK wafer-type lift check valve - datasheet DRAFT", "KSB 7119.1/16-EN p6/p8; EN 558 series 49; DN15-DN200",
             _ksb_sizes(), status="DRAFT", params=[Param("pn", "Centring for", "choice", ("PN16", "PN6"), default="PN16", required=False)], builder=build_ksb,
             note=_ksb_notice() + " Face-to-face L, centring D1/D2, body D3, seat do and bore d1 exact; plate/disc, spring, guide pin and holder DRAFT. Source: https://marcomplet.cz/docs/KSB/ksb_BOA-RVK_en.pdf"),
        Item("y_strainer", "ZETKAMA Fig.821 - multi-variant DRAFT", "ZETKAMA official catalogue 01/2026: material/pressure variants, EN 1092-1/-2 drilling and screen options", strn,
             params=[Param("variant", "Body material / pressure class", "choice", ("A-PN6", "A-PN16", "C-PN16", "C-PN25", "F-PN40", "I-PN40"), default="A-PN16"),
                     Param("screen_code", "Screen / filter code", "choice", ("AUTO", "50", "49", "43", "44", "45", "46", "47", "48", "50-D", "49-D", "43-D", "50-H", "49-H", "43-H", "70", "69", "63"), default="AUTO")],
             status="DRAFT", builder=build_strainer,
             note="Manufacturer-published size envelope, material/pressure variants, D/K/n×d flange drilling and screen mesh data. Flange thickness/facing and casting/internal geometry are not fully dimensioned in the brochure; this is not fabrication CAD."),
        Item("flex_joint", "TVN V651 flexible rubber joint - EPDM, galvanised steel rotary flanges", "TVN V651 datasheet pp.179-182; DIN 30680; drilling EN 1092-1 / ISO 7005-1", flex, status=DS, builder=build_flex,
             params=[Param("length", "Face-to-face L (mm)", "choice", ("shortest",) + tuple(str(L) for L in flex_lengths), default="shortest", required=False)],
             note="D, k, n x d, b, L, PN from the TVN datasheet (PN16 DN25-350, PN10 DN400-1000). Rubber section scaled from the datasheet's true-scale DN100 section. Lengths offered per DN are listed in engineering_data/tvn_v651.json."),
        Item("heco_union_ff", "HECO VF.II flat-seat union - female x female (manufacturer STEP)", "HECO ISO 4144; G female threads ISO 228-1; PN20 at -20 to 40 C", heco_union_sizes,
             status=heco_union_status, builder=build_heco_union_ff if cached_union_sizes else None, note=heco_union_note),
        Item("hex_nipple", "Hexagon nipple ISO 49 N8 / EN 10242 (Livarna Titan ART.280) - R male x R male", "Livarna Titan ART.280; ISO 49 / EN 10242 N8; ISO 7-1 R taper threads", [10, 15, 20, 25, 32, 40, 50, 65, 80, 100],
             status="DATASHEET", params=[Param("finish", "Finish", "choice", ("Hot-dip galvanised malleable iron EN-GJMB-350-10", "Black malleable iron EN-GJMB-350-10"), default="Hot-dip galvanised malleable iron EN-GJMB-350-10")], builder=build_hex_nipple,
             note="Completed legacy hex nipple. Published overall length a and hexagon across-flats s (Livarna Titan ART.280, same lengths as Jinan Meide Fig.280 BS EN 10242). Real ISO 7-1 55-degree R threads, ISO 7-1 useful thread length at each end; bore derived (not published). PN25 malleable iron. Source: https://livarna-titan.eu/en/project/280-iso-n8/"),
        Item("dh_nhp_hex_nipple", "DH Stainless NHP hex nipple - R male x R male (316L)", "DH Stainless NHP; ISO 7-1 / EN 10226 R tapered threads", sorted([6, 8, 10, 15, 20, 25, 32, 40, 50, 65, 80]),
             status=DS, params=[Param("material", "Material", "choice", ("EN 1.4404 (316L)",), default="EN 1.4404 (316L)")], builder=build_dh_nhp_hex_nipple,
             note="Manufacturer dimensions by DN: overall L, both thread lengths, through-bore and hex across-flats. The 55-degree R thread is modelled from ISO 7-1 basic geometry. Design-pressure figures are reference values, not a pressure-system rating. Thread gauge/tolerance, certificates and service conditions still require verification. Source: https://dhstainless.co.uk/products/bsp-threaded-fittings/bsp-nords-high-pressure/nhp-hex-nipple/"),
        Item("heco_barrel_nipple", "HECO EN 10241 barrel nipple - R male x R male", "HECO EN 10241; ISO 7-1 R tapered threads", sorted([6, 8, 10, 15, 20, 25, 32, 40, 50, 65, 80, 100]),
             status=DS, params=[Param("material", "Material", "choice", ("EN 1.4307 (304L)", "EN 1.4404 (316L)", "EN 1.4571 (316Ti)"), default="EN 1.4404 (316L)")], builder=build_heco_barrel_nipple,
             note="HECO table publishes R size, total length, thread length at both ends, tube OD and wall. Bore is derived as OD - 2s, not an independent catalogue dimension. Thread gauge/tolerance and pressure-temperature certification of the installed fitting remain verification holds. Source: https://www.heco.de/cms/fileadmin/user_upload/Catalogue_threaded_fittings_EN_03.25_web.pdf"),
        Item("heco_weld_nipple", "HECO EN 10241 AN welding nipple - R male x plain weld end", "HECO EN 10241; ISO 7-1 R tapered thread", sorted([6, 8, 10, 15, 20, 25, 32, 40, 50, 65, 80, 100]),
             status=DS, params=[Param("material", "Material", "choice", ("EN 1.4307 (304L)", "EN 1.4404 (316L)", "EN 1.4571 (316Ti)"), default="EN 1.4404 (316L)")], builder=build_heco_weld_nipple,
             note="Selected male-weld adapter. HECO publishes R thread size, tube OD, wall, total length and thread length. Manufactured from longitudinally welded EN 10217-7 tube; 1.4307/1.4404/1.4571 options; ISO 7-1 R male thread. Thread gauge, weld-end compatibility, weld procedure and pressure-temperature qualification remain verification holds. Source: https://www.heco.de/en/stainless-steel/threaded-fittings/fittings/pn-16-20-iso-4144/nipples/welding-nipples/en-10241.html"),
        Item("ball_bsp", "Threaded ball valve - DACOM DJV-2B detailed DRAFT", "DACOM 2BN.pdf p1; L, D, C, H, F, G and 14-item BOM", thr("ball_valve_bsp"), status="DRAFT", builder=build_ball_bsp, note="Manufacturer external dimensions L/D/C/H/F/G and material BOM are included. Section-derived internals and smooth female-thread interface proxies remain DRAFT; exact end variant (NPT/BSPT/ISO 228) must be confirmed for the ordered SKU."),
        Item("strainer_192", "192 brass Y-strainer - female x female ISO 228 (small booster)", "Manufacturer datasheet 'Small Booster STRAINERS_en.pdf': 192 series A/B/C, materials, PN20/PN16", [8, 10, 15, 20, 25, 32, 40, 50, 65, 80, 100],
             status="DATASHEET", builder=build_strainer_192,
             note="Body brass CW617N (DN8-50) / CB753S (DN65-100), AISI 304 screen 500 um (DN8-50) / 800 um (DN65-100), NBR O-ring, CW617N end adapter (blind cap). Female/female ISO 228 G threads. Datasheet A/B/C overall dimensions controlled; wall and internal passages are DRAFT."),
        Item("flex_threaded_syveco_1504", "SYVECO 1504 threaded rubber expansion joint - Rc female (small booster)", "SYVECO/SFERACO Ref.1504 datasheet Rev.09 03/26; Rc ends ISO 7-1; PN16",
             _syveco_sizes(), status="DRAFT", builder=build_syveco,
             note=_syveco_notice() + " L, L1, P, W, W1, DN1 exact; rubber wave profile and wall sections DRAFT. Source: https://www.syveco.com/media/documentation/tds/technical_datasheet_expansion_joint_epdm_threaded_bsp.pdf"),
        Item("vessel", "GWS PressureWave PWB inline - detailed DRAFT", "GWS Water Movement pp6-7, 1 inch BSPT male", sorted(int(k) for k in FD._load("vessels_gws_pressurewave.json")["vessels"]), size_label="L", status="DRAFT", builder=build_vessel, note="Catalogue D/H and materials; unpublished geometry, smooth thread and shell thickness are DRAFT only."),
        Item("vessel_legacy", "Legacy Zilmet vessel - envelope only", "Zilmet legacy catalogue", [5,100,200,300,500], size_label="L", status="DRAFT", builder=build_vessel, note="Retained legacy capacities, not GWS inline designs. Support not qualified."),
        Item("bfv_record", "Wafer butterfly valve - from manufacturer record", "numbers typed from the manufacturer drawing", wafer, status="USER-SUPPLIED",
             params=[cfg, Param("angle", "Disc angle", default=90.0, unit="deg"), Param("record_file", "Valve record (.json)", "file")], builder=build_bfv_record,
             note="See engineering_data/valve_records/TEMPLATE_butterfly_wafer_lever.json"),
        Item("blind_flange", "Blind flange (DRAFT thickness)", "EN 1092-1 PN16 drilling; thickness NOT verified", fl, status="DRAFT", builder=build_blind,
             note="Plate thickness taken from the slip-on flange; verify before ordering."),
    ]
    from boostercad.core.manufacturer_redesign import manufacturer_record
    gf = manufacturer_record("GF_038_039")
    # Actual exportable GF coordination model, distinct from incomplete exact record.
    from boostercad.components.gf_butterfly import supported_sizes, NOTICE
    from boostercad.components.manufacturer_threaded import HECO_R207, HECO_R207_PDF, HECO_R207_URL
    from boostercad.components.honeywell_check import DIMENSIONS as HONEYWELL_CHECK_DIMENSIONS, SOURCE as HONEYWELL_CHECK_SOURCE, NOTICE as HONEYWELL_CHECK_NOTICE
    items.extend([
        Item("heco_r207_hex_nipple", "HECO R.207 AISI316L hexagon nipple - manufacturer-dimensioned", HECO_R207_URL,
             sorted(HECO_R207), status="DATASHEET", builder=build_heco_r207_hex_nipple,
             note="Official R.207 product sheet: L, SW, l1, bore d and design pressure by size; solid-machined 1.4404/AISI316L; male tapered R threads ISO 7-1. External thread geometry is generated from ISO 7-1 basic profile; gauge/tolerance verification remains required. Source PDF: " + HECO_R207_PDF),
        Item("honeywell_brass_check_pn16", "Honeywell Brass Check Valve PN16 - section-derived DRAFT", HONEYWELL_CHECK_SOURCE,
             sorted(HONEYWELL_CHECK_DIMENSIONS), status="DRAFT", builder=build_honeywell_check,
             note=HONEYWELL_CHECK_NOTICE + " Manufacturer external dimensions L/H/E/D, SKU and 8-part material BOM are captured. Exact thread variant/gender and individual internal dimensions are not specified by the accessible datasheet."),
    ])
    # DJV-2B remains source-backed for its envelope and full BOM; internal geometry is not fully dimensioned.
    # Keep its original component key and export path; the builder creates all BOM pieces as separate solids.
    items.insert(0, Item("gf039_coordination", "GF 039 wafer butterfly valve - 3D coordination DRAFT", gf["revision"],
                         [dn for dn in supported_sizes() if dn <= 600], status="DRAFT", params=[cfg, Param("angle", "Disc angle", default=90.0, unit="deg", required=False)],
                         builder=build_gf039, note=NOTICE))
    so = manufacturer_record("SOCLA_402B_402")
    items.append(Item("socla_double_check", "SOCLA 402B/402 flanged double check valve - datasheet DRAFT",
                      "SOCLA 402B/402 datasheet (Retaining Valve(1).pdf): A/B/C/D, PFA, materials; EN 1092-2 drilling", [r["dn"] for r in so["records"]], status="DRAFT",
                      params=[Param("variant", "Flange drilling", "choice", ("AUTO", "PN10", "PN16"), default="AUTO", required=False)], builder=build_socla,
                      note="Two spring-loaded check modules bolted in series (blue epoxy cast-iron bodies, central clamp joint with tie rods). Datasheet A (bore) / B (length) / C (body width) / D (flange OD) and PFA are exact; casting walls, seats, shutters, springs and drilling variant are DRAFT reconstructions."))
    ni = manufacturer_record("HONGXIN_NPT_NIPPLES")
    from boostercad.components.manufacturer_threaded import NPT_SCHEDULES
    items.append(Item("hongxin_npt_nipple", "Steel pipe nipple NPT x NPT (Hongxin) - ASME B1.20.1 threads",
                      ni["thread_standard_as_published"] + "; ASME B36.19M walls", [r["nps"] for r in ni["records"]], size_label="NPS ", status="DATASHEET",
                      params=[Param("length", "Length (inch, close = shortest)", "choice", ("close", "1.5", "2", "2.5", "3", "3.5", "4", "4.25", "5", "5.5", "6", "7", "8", "9", "10", "11", "12"), default="close", required=False),
                              Param("schedule", "Wall schedule", "choice", NPT_SCHEDULES, default=NPT_SCHEDULES[0], required=False)],
                      builder=build_npt_nipple,
                      note="Hongxin chart: pipe OD, close and commercial lengths, ASTM A312 304/316. Completed with ASME B1.20.1 E0/L2 (formula), 8-27 TPI, 60-degree truncated NPT thread, 1:16 taper, and ASME B36.19M Sch 40S/80S wall. NPT is NOT BSP. Source: https://hxpipefittings.com/steel-pipe-nipple-chart01/"))
    return items


def by_key(key):
    for it in catalogue():
        if it.key == key: return it
    raise KeyError(key)
