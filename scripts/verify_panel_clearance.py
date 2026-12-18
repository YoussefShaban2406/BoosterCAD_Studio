"""Real imported reference pump, two-pump full assembly; verify panel separation."""
import sys,json,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import numpy as np
from boostercad.assembly.pipeline import PumpImport,generate
from boostercad.assembly.options import BoosterOptions
from boostercad.assembly.folded_chassis import PANEL_KINDS,_row_bounds,PANEL_CLEARANCE_MM
from boostercad.validation.checks import _bb
from boostercad.export.step_export import export_booster
out=ROOT/'Panel_Clearance_Examples';out.mkdir(exist_ok=True)
imp=PumpImport(ROOT/'pumps/Pump_1_extracted.step')
s=next(p for p in imp.ports if abs(p.pcd_mm-160)<.5);d=next(p for p in imp.ports if abs(p.pcd_mm-145)<.5);s.confirmed_dn=80;d.confirmed_dn=65
print('Reference pump imported; generate 1D+1S, 20 m3/h (test assumption), strainers and flex enabled',flush=True)
opt=BoosterOptions(suction_strainer=True,flex_suction=True,flex_delivery=True,vessel_litres=24)
p,asm,built=generate(imp,s,d,20,1,1,opt)
row=np.asarray(p.row_dir);panels=[(a,l,sh) for a,l,sh in built if a.kind in PANEL_KINDS];other=[(a,l,sh) for a,l,sh in built if not a.group.startswith('Steel Chassis')];pump=[v for v in other if v[0].kind=='pump'];base=next(v for v in built if v[0].kind=='folded_base')
nearest=min(_row_bounds(sh,row)[0] for a,l,sh in panels);furthest=max(_row_bounds(sh,row)[1] for a,l,sh in other);pump_end=max(_row_bounds(sh,row)[1] for a,l,sh in pump)
assert nearest-furthest>=PANEL_CLEARANCE_MM-.001
results={'panel_gap_to_all_hydraulics_mm':nearest-furthest,'panel_gap_to_pumps_mm':nearest-pump_end,'nonchassis_shapes':len(other),'panel_shapes':len(panels),'panel_pairs_separated':len(other)*len(panels),'base':base[0].params,'notes':p.notes,'warnings':p.warnings}
print(json.dumps(results,indent=2),flush=True)
# Detect any positive base intersections with hydraulic solids (not pump feet).
checks=0;clashes=[];a,b=_bb(base[2]);
for pp,l,sh in other:
 if pp.kind=='pump': continue
 c,d=_bb(sh)
 if np.any(np.minimum(b,d)-np.maximum(a,c)<1e-5):continue
 checks+=1;v=sh.intersect(base[2]).Volume()
 if v>.01:clashes.append((pp.name,l,v))
results.update(base_exact_intersections_tested=checks,base_hydraulic_clashes=clashes)
(out/'verification.json').write_text(json.dumps(results,indent=2));print('Base vs hydraulics',checks,clashes,flush=True)
print('Export',export_booster(asm,built,out/'DRAFT_1D1S_panel_clearance.step'),flush=True)
