import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import cadquery as cq
import numpy as np
from boostercad.assembly.pipeline import PumpImport, generate
from boostercad.assembly.options import BoosterOptions
from boostercad.components import pressure_gauge as pg
from boostercad.export.step_export import export_booster
OUT=ROOT/'Pressure_Gauge_Examples';OUT.mkdir(exist_ok=True)
imp=PumpImport(ROOT/'pumps/Pump_1_extracted.step')
s=next(p for p in imp.ports if abs(p.pcd_mm-160)<.5);d=next(p for p in imp.ports if abs(p.pcd_mm-145)<.5);s.confirmed_dn=80;d.confirmed_dn=65
opt=BoosterOptions(suction_strainer=True,flex_suction=True,flex_delivery=True,vessel_litres=24)
plan,asm,built=generate(imp,s,d,40,2,1,opt)
print('Generated',len(built),'named shapes',sum(len(sh.Solids()) for p,l,sh in built),'solids',flush=True)
parts={p.name:p for p in plan.parts}; gparts=[p for p in plan.parts if p.name.startswith('Delivery_Gauge') or p.kind=='gauge'];assert len(gparts)==5
items=[(p,l,sh) for p,l,sh in built if p in gparts]; print('Gauge stack',len(items),'solids',flush=True)
assert len([p for p in plan.parts if p.kind=='gauge'])==1
assert not any('Suction' in p.name for p in gparts)
for p,l,sh in items:
 assert sh.isValid() and len(sh.Solids())==1,(p.name,l)
local=cq.Compound.makeCompound([sh for _,sh in pg.build()]);bb=local.BoundingBox();assert abs(bb.zmin)<.001 and abs(bb.zmax-73.787)<.001;print('Upright gauge local Z',bb.zmin,bb.zmax,flush=True)
def bounds(sh):
 b=sh.BoundingBox();return np.array([b.xmin,b.ymin,b.zmin]),np.array([b.xmax,b.ymax,b.zmax])
boxes=[bounds(sh) for p,l,sh in built];n=0;clashes=[]
for i,(p,l,sh) in enumerate(built):
 for j in range(i+1,len(built)):
  q,m,other=built[j]
  if p not in gparts and q not in gparts:continue
  if p is q and p.kind=='gauge':continue
  if np.any(np.minimum(boxes[i][1],boxes[j][1])-np.maximum(boxes[i][0],boxes[j][0])<1e-6):continue
  n+=1;v=sh.intersect(other).Volume()
  if v>.01:clashes.append((p.name,l,q.name,m,v))
print('Gauge-related exact intersection tests',n,'clashes',clashes,flush=True)
header=next(sh for p,l,sh in built if p.name=='Delivery_Manifold'); boss=next(sh for p,l,sh in items if p.kind=='gauge_boss');bp=parts['Delivery_GaugeBoss'];hp=parts['Delivery_Manifold']; c=np.array(bp.origin);r=hp.params['od']/2;wall=hp.params['wall'];up=np.array([0,0,1]);
for label,z,expected in [('top',r-wall/2,False),('bottom',-r+wall/2,True)]:
 inside=header.isInside(cq.Vector(*(c+z*up)),1e-6);assert inside==expected,(label,inside);print(label,'wall material at tap axis:',inside,flush=True)
area=sum(f.intersect(header).Area() for f in boss.Faces()); print('Boss contact area',area,flush=True);assert area>0
# Direct axial passage through the open valve and mounting stack, excluding gauge internals.
end=np.array(parts['Delivery_PressureGauge'].origin)
probe=cq.Solid.makeCylinder(2.8,float((end-c)@up),cq.Vector(*c),cq.Vector(*up))
blocked=header.intersect(probe).Volume()+sum(sh.intersect(probe).Volume() for p,l,sh in items if p.kind!='gauge')
print('Axial passage probe diameter 5.6 mm; blocked volume',blocked,flush=True);assert blocked<.01
for a,b in zip(gparts,gparts[1:]):
 sa=cq.Compound.makeCompound([sh for p,l,sh in items if p is a]); sb=cq.Compound.makeCompound([sh for p,l,sh in items if p is b]);dist=sa.distance(sb);print(a.name,b.name,'minimum gap',dist,flush=True);assert dist<.001
mini=cq.Assembly(name='Delivery pressure gauge DRAFT')
from boostercad.components import ball_detail
for p,l,sh in items:mini.add(sh,name=p.name+'_'+l,color=cq.Color(*(ball_detail.color(l) if p.kind=='gauge_isolation' else pg.color(l)),pg.opacity(l)))
axis=np.array(hp.axis);half=55.;cut=cq.Solid.makeCylinder(r+1,half*2,cq.Vector(*(c-axis*half)),cq.Vector(*axis));mini.add(header.intersect(cut),name='Delivery_manifold_section',color=cq.Color(.55,.58,.62))
mini.save(str(OUT/'DRAFT_discharge_gauge_stack.step'),exportType='STEP')
print('Stack STEP reimport',sum(len(o.Solids()) for o in cq.importers.importStep(str(OUT/'DRAFT_discharge_gauge_stack.step')).vals()),flush=True)
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
fig=plt.figure(figsize=(11,7),facecolor='#f8fafc')
# Basis x along manifold, y along dial normal (front), z vertical.
gx=np.array(parts['Delivery_PressureGauge'].xdir); front=-np.cross(up,gx)
meshes=[];cols=[];vs=[]
render_items=[(sh,ball_detail.color(l) if p.kind=='gauge_isolation' else pg.color(l)) for p,l,sh in items if pg.opacity(l)==1.0]+[(header.intersect(cut),(.55,.58,.62))]
for sh,col in render_items:
    v,t=sh.tessellate(.25,.2)
    vv=np.array([a.toTuple() for a in v])-c
    vv=np.column_stack([vv@gx,vv@front,vv@up]);vs.append(vv)
    mesh=vv[np.array(t)];norm=np.cross(mesh[:,1]-mesh[:,0],mesh[:,2]-mesh[:,0]);norm/=np.maximum(np.linalg.norm(norm,axis=1)[:,None],1e-12)
    light=np.array([.4,.6,.8]);light/=np.linalg.norm(light)
    shade=.6+.4*np.abs(norm@light)
    meshes.append(mesh);cols.append(np.clip(np.array(col)[None,:]*shade[:,None]+.025,0,1))
a=np.vstack(vs);mid=(a.max(0)+a.min(0))/2;span=max(a.max(0)-a.min(0))*.55
for i,(elev,azim,title) in enumerate([(3,90,'Front | upright dial'),(19,62,'Isometric | full mounting stack')],1):
    ax=fig.add_subplot(1,2,i,projection='3d');ax.set_facecolor('#f8fafc');ax.add_collection3d(Poly3DCollection(np.concatenate(meshes),facecolors=np.concatenate(cols),edgecolors='none',linewidths=0));ax.set_xlim(mid[0]-span,mid[0]+span);ax.set_ylim(mid[1]-span,mid[1]+span);ax.set_zlim(mid[2]-span,mid[2]+span);ax.set_box_aspect((1,1,1));ax.set_axis_off();ax.view_init(elev,azim);ax.set_title(title,fontsize=13,fontweight='bold')
fig.suptitle('Discharge pressure gauge | corrected CAD assembly',fontsize=18,fontweight='bold');fig.text(.5,.045,'Original gauge STEP • lens hidden in preview for dial visibility • DRAFT interfaces',ha='center',fontsize=10,color='#475569');fig.subplots_adjust(left=.01,right=.99,top=.88,bottom=.08,wspace=.02);fig.savefig(OUT/'Gauge_CAD_Preview.png',dpi=150,bbox_inches='tight');plt.close(fig)
(OUT/'gauge_clashes.json').write_text(json.dumps(clashes,indent=2));print('Full booster export',flush=True)
mode,findings=export_booster(asm,built,OUT/'DRAFT_booster_Gauge_Corrected.step');print(mode,findings,flush=True)
