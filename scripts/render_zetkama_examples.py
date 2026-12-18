"""Actual CadQuery mesh renders, closed position, DRAFT."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from boostercad.components.catalog import build_strainer
from boostercad.components.zetkama_strainer import color
import cadquery as cq
parts=build_strainer(80,{})
OUT=ROOT/'ZETKAMA_Examples';OUT.mkdir(exist_ok=True)
# Half section through the central plane; show actual generated CAD.
clip=cq.Solid.makeBox(500,250,500,cq.Vector(-300,0,-50))
section=[(n,s.intersect(clip) if 'Body' in n or 'Cover' in n else s) for n,s in parts if 'Stud' not in n and 'Nut' not in n]
fig=plt.figure(figsize=(13,6.4),facecolor='#f7f8fa')
views=[('DN80 · assembled exterior',[(n,s) for n,s in parts if 'Screen' not in n and 'Basket' not in n],(22,-56)),('Section · hollow casting and screen',section,(5,-90)),('Independent screen and cover',[(n,s) for n,s in parts if 'Body' not in n and 'Stud' not in n and 'Nut' not in n],(20,-55))]
for i,(title,pp,view) in enumerate(views,1):
 ax=fig.add_subplot(1,3,i,projection='3d',computed_zorder=True);ax.set_facecolor('#f7f8fa');allv=[];meshes=[];palettes=[]
 for name,shape in pp:
  v,t=shape.tessellate(.65,.25);v=np.array([a.toTuple() for a in v])[:,[2,1,0]];mesh=v[np.array(t)];allv.append(v)
  normals=np.cross(mesh[:,1]-mesh[:,0],mesh[:,2]-mesh[:,0]);normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-12);light=np.array([.6,-.5,.7]);light/=np.linalg.norm(light);illumination=.55+.45*np.abs(normals@light);colors=np.clip(np.array(color(name))[None,:]*illumination[:,None]+.04,0,1)
  meshes.append(mesh);palettes.append(colors)
 ax.add_collection3d(Poly3DCollection(np.concatenate(meshes),facecolors=np.concatenate(palettes),edgecolors='none',linewidths=0))
 a=np.vstack(allv);lo=a.min(0);hi=a.max(0);c=(lo+hi)/2;span=max(hi-lo)*.58
 ax.set_xlim(c[0]-span,c[0]+span);ax.set_ylim(c[1]-span,c[1]+span);ax.set_zlim(c[2]-span,c[2]+span);ax.set_box_aspect((1,1,1));ax.view_init(*view);ax.set_axis_off();ax.set_title(title,fontsize=13,fontweight='bold',pad=4)
fig.suptitle('BoosterCAD Studio | ZETKAMA Fig. 821 DN80',fontsize=21,fontweight='bold',y=.98);fig.text(.5,.03,'Actual generated CAD • slotted screen proxy • coordination model • not for fabrication',ha='center',fontsize=11,color='#475569');fig.subplots_adjust(top=.90,bottom=.06,left=.01,right=.99,wspace=.01,hspace=.01)
fig.savefig(OUT/'ZETKAMA_DN80_Preview.png',dpi=145,bbox_inches='tight',facecolor=fig.get_facecolor())
