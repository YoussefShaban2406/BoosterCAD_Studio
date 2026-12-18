import sys,json,csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import cadquery as cq
import numpy as np
from boostercad.assembly.pipeline import PumpImport
from boostercad.assembly.options import BoosterOptions
from boostercad.assembly.connections import mounting_faces
from boostercad.assembly.folded_chassis import mounting_holes
from boostercad.assembly.planner import PumpInfo,plan_booster,load_components
from boostercad.engineering.pipe_catalogue import PipeCatalogue
from boostercad.interfaces.port_detection import load_flange_table
from boostercad.assembly.builder import build_assembly,build_part_shapes
from boostercad.export.step_export import export_booster
from boostercad.validation.checks import _bb
out=ROOT/'Chassis_Examples';out.mkdir(exist_ok=True)
imp=PumpImport(ROOT/'pumps/Pump_1_extracted.step');b=imp.shape.BoundingBox();lo=(b.xmin,b.ymin,b.zmin);hi=(b.xmax,b.ymax,b.zmax)
holes=mounting_holes(imp.shape,lo[2]);print('Measured holes',holes,flush=True)
pump=PumpInfo(imp.path.stem,lo,hi,mounting_faces(imp.shape,lo[2]),holes)
s=next(p for p in imp.ports if abs(p.pcd_mm-160)<.5);d=next(p for p in imp.ports if abs(p.pcd_mm-145)<.5);s.confirmed_dn=80;d.confirmed_dn=65
opt=BoosterOptions(suction_strainer=True,flex_suction=True,flex_delivery=True,vessel_litres=24)
pl=plan_booster(pump,s,d,40,2,1,PipeCatalogue.load(),load_flange_table(),load_components(),opt)
(out/'plan.json').write_text(json.dumps({'parts':[vars(p) for p in pl.parts],'warnings':pl.warnings,'notes':pl.notes},indent=2));chassis=[p for p in pl.parts if p.group.startswith('Steel Chassis')];print('Base',chassis[0].params,flush=True)
from copy import copy
sub=copy(pl);sub.parts=[p for p in pl.parts if p.kind=='pump' or p in chassis];asm,built=build_assembly(sub,imp.shape)
base=next(sh for p,l,sh in built if p.kind=='folded_base');results=[]
for p,l,sh in built:
 if p.kind=='pump':
  for i,f in enumerate([f for f in sh.Faces() if f.geomType()=='PLANE' and f.normalAt().z<-.999 and abs(f.Center().z-lo[2])<.05 and f.Area()>1]):
   a=f.intersect(base).Area();results.append((p.name+f' bearing face {i+1}',a,f.Area(),a>=.999*f.Area()))
for p,l,sh in built:results.append((p.name+' '+l+' validity',0,0,sh.isValid()))
checks=0;clashes=[]
for i,(p,l,sh) in enumerate(built):
 for q,m,ss in built[i+1:]:
  a,b=_bb(sh);c,d=_bb(ss)
  if np.any(np.minimum(b,d)-np.maximum(a,c)<1e-5):continue
  checks+=1;v=sh.intersect(ss).Volume()
  if v>.01:clashes.append((p.name,l,q.name,m,v))
print('Chassis + pumps clash checks',checks,'clashes',clashes,flush=True)
with (out/'targeted.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['check','measured','expected','pass']);w.writerows(results)
print('Targeted checks',sum(r[-1] for r in results),'/',len(results),flush=True)
(out/'chassis_clashes.json').write_text(json.dumps(clashes,indent=2))
print('chassis+pumps STEP',export_booster(asm,built,out/'DRAFT_folded_chassis_pumps.step'),flush=True)
