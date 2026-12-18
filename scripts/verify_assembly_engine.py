"""Reproduce repair against the user's original booster. Source pump STEP is supplied separately."""
import sys, json, csv, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT)]
import cadquery as cq
import numpy as np
from boostercad.assembly.pipeline import PumpImport, generate
from boostercad.assembly.options import BoosterOptions
from boostercad.validation.checks import check_geometry, check_plan, check_saddle_connections
from boostercad.export.step_export import export_booster
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepAdaptor import BRepAdaptor_Surface
OUT=ROOT/'Assembly_Engine_Examples';OUT.mkdir(exist_ok=True)
imp=PumpImport(sys.argv[1]); print('\n'.join(imp.summary()),flush=True)
s=next(p for p in imp.ports if abs(p.pcd_mm-160)<.5); d=next(p for p in imp.ports if abs(p.pcd_mm-145)<.5)
s.confirmed_dn=80;d.confirmed_dn=65
# Original STEP gives geometry/option choices, not the original hydraulic flow.
# 40 m3/h reproduces the observed DN100 suction / DN80 delivery header sizes.
opt=BoosterOptions(suction_strainer=True, vessel_litres=24)
plan,asm,built=generate(imp,s,d,40,2,1,opt)
print('Built',len(built),'named shapes',sum(len(sh.Solids()) for p,l,sh in built),'solids',flush=True)
with (OUT/'plan.json').open('w') as f: json.dump({'parts':[vars(p) for p in plan.parts],'warnings':plan.warnings,'notes':plan.notes},f,indent=2)
# Measure only the previously failing interfaces (and the full clash audit separately).
by_name={}
for p,l,sh in built:by_name.setdefault(p.name,[]).append((l,sh))
def solid(name): return cq.Compound.makeCompound([sh for _,sh in by_name[name]])
rows=[]
for i in range(1,4):
    pump=solid(f'Pump_{i}')
    for side in ('Suction','Delivery'):
        gasket=solid(f'{side}_Gasket_P{i}_1'); v=pump.intersect(gasket).Volume()
        first=f'{side}_YStrainer_P{i}' if side=='Suction' else f'{side}_SOCLA_DoubleCheckValve_P{i}'
        valve=solid(first); v2=pump.intersect(valve).Volume(); dist=BRepExtrema_DistShapeShape(pump.wrapped,gasket.wrapped);dist.Perform()
        rows.append((f'{side} P{i} pump gasket',v,dist.Value(),'PASS' if v<.01 and dist.Value()<.05 else 'FAIL'))
        rows.append((f'{side} P{i} pump valve',v2,None,'PASS' if v2<.01 else 'FAIL'))
for side in ('Suction','Delivery'):
    handle=[sh for l,sh in by_name[side+'_DrainValve'] if 'Handle' in l or 'Grip' in l]
    for target in (side+'_Manifold',side+'_BranchPipe_P1',side+'_DrainNipple'):
        v=sum(sh.intersect(solid(target)).Volume() for sh in handle)
        rows.append((side+' drain handles vs '+target,v,None,'PASS' if v<.01 else 'FAIL'))
# Real mounting footprint contact at all three identified bearing faces per pump.
for i in range(1,4):
    p=solid(f'Pump_{i}')
    z=p.BoundingBox().zmin
    feet=[f for f in p.Faces() if f.geomType()=='PLANE' and f.normalAt().z<-.999 and abs(f.Center().z-z)<.05 and f.Area()>1]
    frame=cq.Compound.makeCompound([sh for part,l,sh in built if part.kind=='rhs'])
    for j,f in enumerate(feet,1):
        a=f.intersect(frame).Area(); rows.append((f'Pump {i} foot {j} bearing area {a:.3f}/{f.Area():.3f} mm2',0,None,'PASS' if a>=.99*f.Area() else 'FAIL'))
with (OUT/'targeted_tests.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['test','interference_mm3','distance_mm','result']);w.writerows(rows)
print('Targeted tests:',sum(r[-1]=='PASS' for r in rows),'/',len(rows),flush=True)
for r in rows: print(r,flush=True)
for finding in check_saddle_connections(built): print(finding,flush=True)
# Export first so a long validation run cannot hide a successful regeneration.
mode,findings=export_booster(asm,built,OUT/'DRAFT_booster_engine_corrected.step');print('STEP',mode,findings,flush=True)
res=check_plan(plan)+check_geometry(built,max_pairs_boolean=10000)
(OUT/'validation.txt').write_text('\n'.join(map(str,res)),encoding='utf-8');print('\n'.join(map(str,res)),flush=True)
