from pathlib import Path
import sys,csv,json
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import cadquery as cq
import numpy as np
from boostercad.components import gws_vessel as g
from boostercad.components.catalog import by_key
from boostercad.export.component_export import export_component
from boostercad.assembly.pipeline import PumpImport,generate
from boostercad.assembly.options import BoosterOptions
from boostercad.export.step_export import export_booster
OUT=ROOT/'GWS_Examples';OUT.mkdir(exist_ok=True)
rows=[]
for n in by_key('vessel').sizes:
 p=g.dimensions(n); ss=g.build(p); bb=cq.Compound.makeCompound([s for _,s in ss]).BoundingBox()
 assert all(s.isValid() and len(s.Solids())==1 for _,s in ss)
 assert abs(bb.xlen-p['D'])<.01 and abs(bb.ylen-p['D'])<.01 and abs(bb.zlen-p['H'])<.01 and abs(bb.zmin)<.01
 pairs=0;vol=0
 for i,(a,s) in enumerate(ss):
  for b,t in ss[i+1:]:
   pairs+=1;v=s.intersect(t).Volume();vol=max(vol,v);assert v<.01,(n,a,b,v)
 rows.append([n,p['model'],p['D'],bb.xlen,p['H'],bb.zlen,len(ss),pairs,vol,'PASS']);print('size',n,'valid',len(ss),'solids',pairs,'pairs max overlap',vol,flush=True)
with (OUT/'geometry_tests.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['litres','model','D_catalogue','D_CAD','H_catalogue','H_CAD','solids','pairs','max_overlap_mm3','result']);w.writerows(rows)
for n in (8,24): print(export_component(by_key('vessel'),n,{},OUT,allow_draft=True),flush=True)
imp=PumpImport(ROOT/'pumps/Pump_1_extracted.step')
s=next(p for p in imp.ports if abs(p.pcd_mm-160)<.5);d=next(p for p in imp.ports if abs(p.pcd_mm-145)<.5);s.confirmed_dn=80;d.confirmed_dn=65
opt=BoosterOptions(suction_strainer=True,flex_suction=True,flex_delivery=True,vessel_litres=24)
plan,asm,built=generate(imp,s,d,40,2,1,opt)
print('Booster',len(built),'shapes',sum(len(sh.Solids()) for p,l,sh in built),'solids',flush=True)
items=[(p,l,sh) for p,l,sh in built if p.kind in ('vessel','vessel_boss')];assert len(items)==9
assert len([p for p in plan.parts if p.kind=='gauge'])==1
assert len([p for p in plan.parts if p.kind=='vessel'])==1
header=next(sh for p,l,sh in built if p.name=='Delivery_Manifold');hp=next(p for p,l,sh in built if p.name=='Delivery_Manifold')
bp=next(p for p,l,sh in items if p.kind=='vessel_boss');boss=next(sh for p,l,sh in items if p.kind=='vessel_boss');stem=next(sh for p,l,sh in items if 'WaterConnection' in l)
c=np.array(bp.origin);up=np.array([0,0,1]);r=hp.params['od']/2;wall=hp.params['wall'];assert not header.isInside(cq.Vector(*(c+up*(r-wall/2))),1e-6);assert header.isInside(cq.Vector(*(c-up*(r-wall/2))),1e-6)
contact=sum(f.intersect(header).Area() for f in boss.Faces());print('Boss/header contact area',contact,'stem/boss distance',boss.distance(stem),flush=True);assert contact>0 and boss.distance(stem)<.001
vp=next(p for p,l,sh in items if p.kind=='vessel');end=np.array(vp.origin)+up*25
probe=cq.Solid.makeCylinder(10.,float((end-c)@up),cq.Vector(*c),cq.Vector(*up))
blocked=header.intersect(probe).Volume()+sum(sh.intersect(probe).Volume() for p,l,sh in items)
print('20mm bore test blocked volume',blocked,flush=True);assert blocked<.01

def box(sh):
 b=sh.BoundingBox();return np.array([b.xmin,b.ymin,b.zmin]),np.array([b.xmax,b.ymax,b.zmax])
boxes=[box(sh) for p,l,sh in built];clashes=[];pairs=0
for i,(p,l,sh) in enumerate(built):
 for j in range(i+1,len(built)):
  q,m,other=built[j]
  if p.kind not in ('vessel','vessel_boss') and q.kind not in ('vessel','vessel_boss'):continue
  if np.any(np.minimum(boxes[i][1],boxes[j][1])-np.maximum(boxes[i][0],boxes[j][0])<1e-6):continue
  pairs+=1;v=sh.intersect(other).Volume()
  if v>.01:clashes.append((p.name,l,q.name,m,v))
print('Vessel-related exact overlap tests',pairs,'clashes',clashes,flush=True)
(OUT/'vessel_clashes.json').write_text(json.dumps(clashes,indent=2));assert not clashes
mini=cq.Assembly(name='GWS delivery vessel mounting DRAFT');axis=np.array(hp.axis);half=60.;cut=cq.Solid.makeCylinder(r+1,half*2,cq.Vector(*(c-axis*half)),cq.Vector(*axis))
for p,l,sh in items:mini.add(sh,name=p.name+'_'+l,color=cq.Color(*g.color(l)))
mini.add(header.intersect(cut),name='Delivery_manifold_section',color=cq.Color(.55,.58,.62));mini.save(str(OUT/'DRAFT_GWS_mounting.step'),exportType='STEP')
print('Mounting STEP re-import',sum(len(o.Solids()) for o in cq.importers.importStep(str(OUT/'DRAFT_GWS_mounting.step')).vals()),flush=True)
mode,findings=export_booster(asm,built,OUT/'DRAFT_booster_GWS.step');print(mode,findings,flush=True)
