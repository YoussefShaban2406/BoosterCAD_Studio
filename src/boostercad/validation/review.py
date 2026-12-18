"""Traceable review; no geometry modifications except an explicitly requested panel relocation.
Numerical thresholds are screening criteria, not engineering approval.
"""
from dataclasses import asdict
import json
from pathlib import Path
import numpy as np
from boostercad.validation.checks import check_plan, check_geometry, Finding
from boostercad.assembly.folded_chassis import PANEL_KINDS, PANEL_CLEARANCE_MM, _row_bounds


def panel_gap(plan, built):
    panels=[sh for p,_,sh in built if p.kind in PANEL_KINDS]
    equipment=[sh for p,_,sh in built if not p.group.startswith('Steel Chassis')]
    if not panels: return None
    if not equipment: raise ValueError('No equipment available to measure panel clearance')
    row=np.asarray(plan.row_dir)
    return min(_row_bounds(sh,row)[0] for sh in panels)-max(_row_bounds(sh,row)[1] for sh in equipment)


def review(plan,built,max_pairs_boolean=None):
    if not built: return [Finding("ERROR","No generated geometry to validate.")]
    findings=check_plan(plan)+check_geometry(built,max_pairs_boolean=max_pairs_boolean)
    gap=panel_gap(plan,built)
    if gap is not None:
        findings.append(Finding('INFO' if gap>=PANEL_CLEARANCE_MM-.001 else 'ERROR',f'Panel clearance along pump row: {gap:.3f} mm; required layout allowance {PANEL_CLEARANCE_MM:g} mm.'))
    return findings


def first_pump_scope(built):
    """Pump 1, its branches and the shared parts. The other pumps and their branches are identical copies
    (same STEP, same planned branch), so checking them again repeats the same pairs."""
    import re
    other = re.compile(r"(^Pump_(?!1$)\d+$)|(_P(?!1(?!\d))\d+(_|$))")
    return [b for b in built if not other.search(b[0].name)]


def interference_review(plan, built):
    """Plan checks (incl. the nut-to-flange audit) + exact interference/contact check of the first-pump scope."""
    scope = first_pump_scope(built)
    findings = check_plan(plan) + check_geometry(scope, max_pairs_boolean=None)
    findings.append(Finding("INFO", f"interference check scope: {len(scope)} of {len(built)} solids (pump 1, its branches and the shared parts; "
                                    "the other pumps and branches are identical copies)"))
    return findings


def status(findings):
    if any(f.severity=='ERROR' for f in findings): return 'FAILED'
    if any(any(k in f.text.lower() for k in ('unverified','incomplete','could not inspect')) for f in findings if f.severity=='WARNING'): return 'INCOMPLETE'
    return 'REVIEW REQUIRED' if any(f.severity=='WARNING' for f in findings) else 'NO DETECTED ISSUES (screening only)'


def save_report(path,findings):
    records=[]
    for f in findings:
        record=asdict(f)
        t=f.text.lower()
        if f.severity!='INFO' and ('interference ' in t or 'penetration' in t): action='Inspect exact mating solids; confirm manufacturer interfaces. No automatic trimming.'
        elif 'panel clearance' in t and f.severity=='ERROR': action='Use Repair Panel Clearance; revalidate.'
        elif 'no measured external contact' in t: action='Check mating datums and intended connection; do not move automatically.'
        elif 'drilling' in t or 'bolt' in t: action='Confirm hole pattern and approved bolting or transition.'
        elif 'screen removal' in t: action='Confirm service envelope and installation floor clearance.'
        else: action='Review against engineering documents.' if f.severity!='INFO' else ''
        record['recommended_action']=action;records.append(record)
    Path(path).write_text(json.dumps({'status':status(findings),'error_count':sum(f.severity=='ERROR' for f in findings),'warning_count':sum(f.severity=='WARNING' for f in findings),'screening_only':True,'positive_volume_clashes':sum(f.volume_mm3 is not None for f in findings),'scan_incomplete':any(any(k in f.text.lower() for k in ('incomplete','boolean failed','distance failed','could not inspect')) for f in findings),'findings':records},indent=2),encoding='utf-8')


def repair_panel(plan,built,pump_shape):
    """Transactional, idempotent repair. Only existing panel and deck geometry may change."""
    from copy import deepcopy
    from boostercad.assembly.builder import build_assembly
    gap=panel_gap(plan,built)
    if gap is None or gap>=PANEL_CLEARANCE_MM-.001: return plan,None,built,0.
    candidate=deepcopy(plan)
    asm,newbuilt=build_assembly(candidate,pump_shape)
    newgap=panel_gap(candidate,newbuilt)
    if newgap is None or newgap<PANEL_CLEARANCE_MM-.001: raise ValueError('Repair rejected: inadequate clearance')
    old=[p for p in plan.parts if p.kind not in PANEL_KINDS|{'folded_base'}]
    new=[p for p in candidate.parts if p.kind not in PANEL_KINDS|{'folded_base'}]
    if old!=new: raise ValueError('Repair rejected: unrelated parts changed')
    oldbase=next(p for p in plan.parts if p.kind=='folded_base');newbase=next(p for p in candidate.parts if p.kind=='folded_base')
    if oldbase.origin!=newbase.origin or oldbase.params['holes']!=newbase.params['holes']: raise ValueError('Repair rejected: pump drilling moved')
    # Deck extension must not introduce a new hydraulic intersection. Compare
    # only added solid volume; pre-existing clashes are reported by full review.
    from boostercad.validation.checks import _bb, INTERFERENCE_MIN_MM3
    before=next(sh for p,_,sh in built if p.kind=='folded_base')
    after=next(sh for p,_,sh in newbuilt if p.kind=='folded_base')
    added=after.cut(before)
    if added.Volume()>INTERFERENCE_MIN_MM3:
        lo,hi=_bb(added)
        for p,_,sh in built:
            if p.group.startswith('Steel Chassis'):continue
            a,b=_bb(sh)
            if np.any(np.minimum(b,hi)-np.maximum(a,lo)<=1e-5):continue
            if added.intersect(sh).Volume()>INTERFERENCE_MIN_MM3:
                raise ValueError(f'Repair rejected: deck extension would intersect {p.name}')
    return candidate,asm,newbuilt,newgap-gap
