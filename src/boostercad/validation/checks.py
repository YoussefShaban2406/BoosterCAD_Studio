"""Post-generation validation. Every finding is reported; nothing is silently accepted."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from boostercad.interfaces.compatibility import check_interfaces

# Numerical screening thresholds, NOT approved manufacturing clearances.
INTERFERENCE_MIN_MM3 = 0.01
BOLT_AUDIT = "BOLT AUDIT: "   # prefix of audit errors stored in plan.warnings by pipeline.generate
VENDOR_MODEL_KINDS = {"gauge"}   # parts placed as the supplier's own multi-solid STEP
CONTACT_GAP_MM = 0.05
WELD_FITUP_REVIEW_MM = 1.0


@dataclass
class Finding:
    severity: str   # ERROR | WARNING | INFO
    text: str
    parts: tuple = ()
    volume_mm3: float | None = None
    location_mm: tuple | None = None

    def __str__(self): return f"[{self.severity}] {self.text}"


def check_plan(plan):
    out = []
    for label, a, b in plan.joints:
        r = check_interfaces(a, b)
        for e in r.errors: out.append(Finding("ERROR", f"{label}: {e}"))
    out.append(Finding("INFO", "Joint standard / pressure class / facing of the pump flange cannot be read from STEP: "
                       "compatibility verified by DN, PCD, hole count and hole diameter only."))
    for part in plan.parts:
        if part.kind == "flex" and not part.params.get("mating_pattern_ok",False):
            out.append(Finding("ERROR", f"{part.name}: TVN V651 datasheet drilling {part.params['n']} holes, PCD {part.params['pcd']} vs branch {part.params['mating_hole_count']} holes, PCD {part.params['mating_pcd']}; not an approved mating joint."))
        if part.params.get("role") == "strainer":
            p = part.params
            fastener_ok = bool(p.get("mating_fastener_geometry_ok", p.get("mating_direct_joint_ok", False)))
            if not fastener_ok:
                reasons = []
                if not p.get("mating_pcd_match", False):
                    reasons.append(f"PCD {p.get('mating_pcd')} mm vs {p.get('pcd')} mm")
                if not p.get("mating_count_match", False):
                    reasons.append(f"{p.get('mating_hole_count')} mating holes vs {p.get('n')} manufacturer holes")
                if not p.get("mating_clocking_match", False):
                    reasons.append("hole clocking differs")
                if not p.get("mating_hole_dia_match", False):
                    reasons.append(f"hole diameter {p.get('mating_hole_dia')} mm vs manufacturer {p.get('hole_dia')} mm")
                if not p.get("mating_bolt_compatible", False):
                    reasons.append("no common listed bolt/washer passes both hole diameters")
                detail = "; ".join(reasons) or "full flange drilling/fastener geometry is not matched"
                out.append(Finding("ERROR", f"{part.name}: {p.get('model', 'Y-strainer')} flange geometry is retained unchanged, but compatible fastener geometry is NOT established ({detail}). Fasteners are omitted at both adjacent interfaces; use an engineered transition or matching mating flange."))
            else:
                out.append(Finding("WARNING", f"{part.name}: common fastener geometry is only a DRAFT layout check. Direct joint compatibility is NOT verified for flange standard, pressure class, facing, sealing land, gasket, flange thickness, material or pressure-temperature suitability."))
                if not p.get("mating_hole_dia_match", True):
                    out.append(Finding("WARNING", f"{part.name}: pump and {p.get('model', 'Y-strainer')} hole diameters differ; selected common bolt/washer passes only a geometric fit screen. Confirm common bolting from manufacturer drawings."))
                if p.get("mating_od_match") is False:
                    out.append(Finding("WARNING", f"{part.name}: pump flange OD {p.get('mating_flange_od')} mm differs from catalogue flange OD {p.get('od')} mm; bolt drilling may align, but sealing-land overlap and physical envelope require drawing review."))
    for w in plan.warnings: out.append(Finding("ERROR" if w.startswith(BOLT_AUDIT) else "WARNING", w))
    for n in plan.notes: out.append(Finding("INFO", n))
    return out


def audit_bolted_joints(plan):
    """Nut-to-flange arithmetic for every bolt set: length, thread under the nut, gasket inside the bolts."""
    from boostercad.components.fasteners import required_length, thread_length
    out, sets, bolts, bad = [], 0, 0, 0
    gaskets = {p.name.replace("_Gasket", "_Studs"): p for p in plan.parts if p.kind == "gasket"}
    for part in plan.parts:
        if part.kind != "bolts": continue
        p = part.params; b = p["bolt"]; L, clamp = float(p["L"]), float(p["clamp"])
        sets += 1; bolts += int(p["n"])
        need = required_length(b, clamp)
        if L < need - 1e-6:
            bad += 1; out.append(Finding("ERROR", f"{part.name}: {p['designation']} is {L:g} mm, needs {need:.1f} mm "
                                         f"(grip {clamp:g} + 2 washers + nut + 2 threads + chamfer)"))
        shank = L - thread_length(b, L)
        if shank > clamp + 2 * b["washer_t"] + 1e-6:
            bad += 1; out.append(Finding("ERROR", f"{part.name}: plain shank {shank:g} mm runs past the grip and washers "
                                         f"({clamp + 2 * b['washer_t']:g} mm); the nut cannot tighten on thread"))
        g = gaskets.get(part.name)
        if g is not None and float(g.params["d2"]) > float(p["pcd"]) - float(b["d"]) + 1e-6:
            bad += 1; out.append(Finding("ERROR", f"{g.name}: gasket OD {g.params['d2']} mm reaches the {b['thread']} bolts on PCD {p['pcd']}"))
    out.append(Finding("INFO", f"bolted joints audited: {sets} sets, {bolts} bolts; bolt length >= grip + 2 washers + nut + "
                       f"2 threads + chamfer, nut on thread, gasket OD inside the bolts; {bad} problems"))
    return out


def _bb(shape):
    b = shape.BoundingBox(); return np.array([b.xmin, b.ymin, b.zmin]), np.array([b.xmax, b.ymax, b.zmax])


def _common(a, b):
    """(volume, centre) of a & b. A multi-solid shape (a pump STEP) is cut down to the solids whose boxes overlap the other shape first."""
    if len(b.Solids()) > len(a.Solids()): a, b = b, a
    subs = a.Solids()
    if len(subs) > 1:
        lo, hi = _bb(b)
        subs = [x for x in subs if np.all(_bb(x)[1] >= lo) and np.all(hi >= _bb(x)[0])]
    best, total = None, 0.0
    for x in subs:
        c = x.intersect(b); v = c.Volume(); total += v
        if v > 0 and (best is None or v > best[0]): best = (v, c)
    centre = tuple(float(t) for t in best[1].Center().toTuple()) if best else (0.0, 0.0, 0.0)
    return total, centre


def check_geometry(built, max_pairs_boolean=4000):
    """Exact BRep clash and contact tests, including subparts and pumps.

    Bounding boxes are ONLY a broad-phase filter. Small intentional fits are
    reported for review; they are never silently ignored. Connectivity is
    assessed at planned-part level, since internal moving parts need not touch.
    """
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    out, boxes = [], []
    connected = {id(part): False for part, _, _ in built}
    part_by_id = {id(part):part for part, _, _ in built}
    for part, lbl, sh in built:
        try:
            if not sh.isValid() or not sh.Solids():
                out.append(Finding("ERROR", f"invalid or non-solid geometry: {part.name} {lbl}"))
            boxes.append(_bb(sh))
        except Exception as e:
            out.append(Finding("WARNING", f"could not inspect {part.name} {lbl}: {e}")); boxes.append(None)
    n, booleans, distances, overlaps, errors = len(built), 0, 0, 0, 0
    exhausted = False
    # Sweep along the widest axis; only candidates within fit-up tolerance.
    valid=[i for i in range(n) if boxes[i] is not None]
    ax=int(np.argmax(np.max([boxes[i][1] for i in valid],axis=0)-np.min([boxes[i][0] for i in valid],axis=0))) if valid else 0
    ordered=sorted(valid,key=lambda i: boxes[i][0][ax])
    for pos,i in enumerate(ordered):
        for j in ordered[pos+1:]:
            if boxes[j][0][ax]>boxes[i][1][ax]+WELD_FITUP_REVIEW_MM: break
            pi, pj = built[i][0], built[j][0]
            extent = np.minimum(boxes[i][1],boxes[j][1])-np.maximum(boxes[i][0],boxes[j][0])
            if np.any(extent < -WELD_FITUP_REVIEW_MM): continue
            kinds={pi.kind,pj.kind}
            # Only named intended pipe/flange fit-up may have a radial weld gap.
            slip_fit = False
            if kinds in ({"pipe","flange"},{"header","flange"}):
                f, tube = (pi,pj) if pi.kind=="flange" else (pj,pi)
                delta=np.asarray(f.origin)-np.asarray(tube.origin)
                axis=np.asarray(tube.axis)
                slip_fit=(f.params.get("kind")=="slip_on" and abs(np.dot(f.axis,axis))>.99999 and np.linalg.norm(delta-axis*np.dot(delta,axis))<.01 and np.all(extent>1e-5))
            if pi is pj and pi.kind == "bolts":
                continue   # bolt/washer/nut of one set: thread clearances are built in (components/fasteners.py)
            if np.all(extent>1e-5):
                if max_pairs_boolean is not None and booleans>=max_pairs_boolean:
                    exhausted=True; break
                booleans+=1
                try:
                    v, centre = _common(built[i][2], built[j][2])
                    if v>INTERFERENCE_MIN_MM3:
                        overlaps+=1
                        # Preserve known welded tap penetrations as explicit review,
                        # never exempt the main saddle pipe or ball valve bodies.
                        tap=(pi if pi.kind=="hexnipple" else pj)
                        welded_tap=kinds=={"header","hexnipple"} and ("DrainNipple" in tap.name or "RiserNipple" in tap.name)
                        if pi is pj and pi.kind in VENDOR_MODEL_KINDS:
                            out.append(Finding("INFO", f"overlap {v:.3f} mm3 inside the supplier's STEP model {pi.name} ({built[i][1]} x {built[j][1]}); "
                                               "one purchased part, not a fit between BoosterCAD parts"))
                            continue
                        out.append(Finding("WARNING" if welded_tap else "ERROR", ("welded tap penetration requires fit-up review: " if welded_tap else "interference ")+f"{v:.3f} mm3: {pi.name} {built[i][1]} x {pj.name} {built[j][1]}", (pi.name,pj.name),float(v),centre))
                except Exception as e:
                    errors+=1; out.append(Finding("WARNING",f"boolean failed (unverified): {pi.name} x {pj.name}: {e}"))
            if pi is pj: continue
            if not slip_fit and np.any(extent < -CONTACT_GAP_MM): continue
            # Once both parts have a real connection, additional distance tests
            # are not needed for orphan screening. Specific interfaces have
            # dedicated checks below.
            if connected[id(pi)] and connected[id(pj)]: continue
            try:
                d=BRepExtrema_DistShapeShape(built[i][2].wrapped,built[j][2].wrapped);d.Perform();distances+=1
                if not d.IsDone(): raise RuntimeError("distance solver incomplete")
                if d.Value()<=CONTACT_GAP_MM:
                    connected[id(pi)]=connected[id(pj)]=True
                elif slip_fit and d.Value()<=WELD_FITUP_REVIEW_MM:
                    connected[id(pi)]=connected[id(pj)]=True
                    out.append(Finding("WARNING",f"slip-on weld fit-up gap {d.Value():.3f} mm: {pi.name} x {pj.name}; confirm weld detail"))
            except Exception as e:
                errors+=1;out.append(Finding("WARNING",f"distance failed (unverified): {pi.name} x {pj.name}: {e}"))
        if exhausted: break
    if exhausted:
        out.append(Finding("WARNING","interference pair limit reached; validation INCOMPLETE"))
    else:
        for k,part in part_by_id.items():
            if not connected[k]: out.append(Finding("ERROR",f"no measured external contact: {part.name}"))
    out.extend(check_saddle_connections(built))
    out.append(Finding("INFO",f"geometry checks: {n} named shapes; {booleans} exact Boolean tests, {overlaps} positive-volume overlaps; {distances} distance tests; {errors} kernel failures"))
    return out


def check_saddle_connections(built):
    """Verify actual curved contact surface, not just minimum distance."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    by_name={p.name:(p,sh) for p,_,sh in built if p.kind in ("pipe","header") or "tap_header" in p.params}
    out=[]
    for p,sh in by_name.values():
        prm=p.params
        if "tap_header" in prm:
            prm=dict(prm,saddle_header=prm["tap_header"],saddle_od=prm["tap_header_od"],saddle_axis=prm["tap_axis"],saddle_center=prm["tap_center"],saddle_bore=prm["bore"])
        if "saddle_header" not in prm: continue
        try:
            _,header=by_name[prm["saddle_header"]]; radius=prm["saddle_od"]/2
            axis=np.asarray(prm["saddle_axis"]); c=np.asarray(prm["saddle_center"])
            faces=[]
            for f in sh.Faces():
                if f.geomType()!="CYLINDER": continue
                cy=BRepAdaptor_Surface(f.wrapped).Cylinder(); d=cy.Axis().Direction(); loc=cy.Location()
                v=np.array([d.X(),d.Y(),d.Z()]); delta=np.array([loc.X(),loc.Y(),loc.Z()])-c
                if abs(cy.Radius()-radius)<1e-4 and abs(v@axis)>.99999 and np.linalg.norm(delta-axis*(delta@axis))<1e-4: faces.append(f)
            area=sum(f.Area() for f in faces)
            # Nominal annular projected area is a lower bound of the saddle area.
            minimum=np.pi*((prm["od"]/2)**2-(prm["saddle_bore"]/2)**2)
            q=BRepExtrema_DistShapeShape(sh.wrapped,header.wrapped);q.Perform()
            # Common surface is computed face-to-face using the actual header
            # wall; unlike distance alone it proves circumferential fit-up.
            contact=sum(f.intersect(header).Area() for f in faces)
            volume=sh.intersect(header).Volume()
            ok=q.IsDone() and q.Value()<=CONTACT_GAP_MM and volume<=INTERFERENCE_MIN_MM3 and area>=minimum*.99 and contact>=area*.99
            out.append(Finding("INFO" if ok else "ERROR",f"saddle {p.name}: curved area {area:.3f}, common surface {contact:.3f} mm2, penetration {volume:.6f} mm3; {'PASS' if ok else 'FAIL'}"))
        except Exception as e:
            out.append(Finding("WARNING",f"saddle {p.name}: unverified ({e})"))
    return out

def summary(findings):
    errs = sum(f.severity == "ERROR" for f in findings)
    return f"{errs} error(s), {sum(f.severity=='WARNING' for f in findings)} warning(s)"
