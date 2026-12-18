import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT))
import numpy as np
import cadquery as cq
from tests.test_planner import plan,k_pump
from boostercad.assembly.builder import build_part_shapes
from boostercad.components import gws_vessel as g
from boostercad.components import pressure_gauge as pg
P=plan(*k_pump(),q=40,duty=2,standby=1,vessel_litres=24,flex_suction=True,flex_delivery=True,suction_strainer=True)
hp=next(p for p in P.parts if p.name=='Delivery_Manifold');bp=next(p for p in P.parts if p.kind=='vessel_boss');vp=next(p for p in P.parts if p.kind=='vessel');header=build_part_shapes(hp)[0][1];boss=build_part_shapes(bp)[0][1];ss=build_part_shapes(vp);stem=next(s for l,s in ss if 'WaterConnection' in l)
c=np.array(bp.origin);up=np.array([0,0,1]);r=hp.params['od']/2;wall=hp.params['wall'];assert not header.isInside(cq.Vector(*(c+up*(r-wall/2))),1e-6);assert header.isInside(cq.Vector(*(c-up*(r-wall/2))),1e-6)
contact=sum(f.intersect(header).Area() for f in boss.Faces());print('Boss/header contact area',contact,'stem/boss distance',boss.distance(stem),flush=True);assert contact>0 and boss.distance(stem)<.001
end=np.array(vp.origin)+up*25;probe=cq.Solid.makeCylinder(10.,float((end-c)@up),cq.Vector(*c),cq.Vector(*up));blocked=header.intersect(probe).Volume()+boss.intersect(probe).Volume()+sum(sh.intersect(probe).Volume() for l,sh in ss);print('20 mm bore probe blocked volume',blocked,flush=True);assert blocked<.01
clashes=[header.intersect(boss).Volume()]+[s.intersect(boss).Volume() for l,s in ss]+[s.intersect(header).Volume() for l,s in ss];print('17 vessel/header/boss Boolean checks max overlap',max(clashes),flush=True);assert max(clashes)<.01
A=cq.Assembly(name='GWS delivery vessel mounting DRAFT');a=np.array(hp.axis);half=175.;seg=header.intersect(cq.Solid.makeCylinder(r+1,half*2,cq.Vector(*(c-a*half)),cq.Vector(*a)));A.add(seg,name='Delivery_manifold_section',color=cq.Color(.55,.58,.62));A.add(boss,name='GWS_FemaleSaddleBoss_DRAFT',color=cq.Color(.67,.70,.73))
for l,s in ss:A.add(s,name=l,color=cq.Color(*g.color(l)))
out=ROOT/'GWS_Examples/DRAFT_GWS_mounting.step';A.save(str(out),exportType='STEP');print('Mounting STEP reimport',sum(len(o.Solids()) for o in cq.importers.importStep(str(out)).vals()),flush=True)
