"""Render actual CadQuery tessellations, not an artist's illustration."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
from boostercad.components.catalog import build_gf039,build_ball_bsp,build_ball_flanged
from boostercad.components.gf_butterfly import color as gfcolor
from boostercad.components.ball_detail import color as bcolor
fig=plt.figure(figsize=(13,10),facecolor='#f7f8fa')
gf=build_gf039(80,{'config':'lever','angle':35}); ball=build_ball_bsp(50,{})
examples=[('GF 039 DN80 · 35° open',gf,gfcolor, (18,-26)),('GF 039 disc · isolated',[(n,s) for n,s in gf if 'Disc' in n],gfcolor,(24,-38)),('DJV-2B DN50 · threaded',ball,bcolor,(22,-52)),('DN50 ball and seat mechanism · body hidden',[(n,s) for n,s in ball if not any(k in n for k in ('Body','Cap','Handle','Grip'))],bcolor,(22,-52))]
for i,(title,parts,color,view) in enumerate(examples,1):
 ax=fig.add_subplot(2,2,i,projection='3d',computed_zorder=True); ax.set_facecolor('#f7f8fa'); allv=[]; meshes=[]; palettes=[]
 for name,shape in parts:
  v,t=shape.tessellate(.35,.18); v=np.array([a.toTuple() for a in v])[:,[2,1,0]]; mesh=v[np.array(t)]; allv.append(v)
  normals=np.cross(mesh[:,1]-mesh[:,0],mesh[:,2]-mesh[:,0]); normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-12); light=np.array([.6,-.5,.7]); light/=np.linalg.norm(light); illumination=.52+.48*np.abs(normals@light); colors=np.clip(np.array(color(name))[None,:]*illumination[:,None]+.04,0,1)
  meshes.append(mesh);palettes.append(colors)
 ax.add_collection3d(Poly3DCollection(np.concatenate(meshes),facecolors=np.concatenate(palettes),edgecolors='none',linewidths=0))
 a=np.vstack(allv); lo=a.min(0);hi=a.max(0);c=(lo+hi)/2;span=max(hi-lo)*.55
 ax.set_xlim(c[0]-span,c[0]+span);ax.set_ylim(c[1]-span,c[1]+span);ax.set_zlim(c[2]-span,c[2]+span);ax.set_box_aspect((1,1,1)); ax.view_init(*view);ax.set_axis_off();ax.set_title(title,fontsize=14,fontweight='bold',pad=3)
fig.suptitle('BoosterCAD Studio | Detailed valve redesign',fontsize=22,fontweight='bold',y=.99);fig.text(.5,.028,'Actual generated CAD meshes • DRAFT coordination geometry • Not for fabrication',ha='center',fontsize=11,color='#475569');fig.subplots_adjust(top=.87,bottom=.065,left=.015,right=.985,wspace=.015,hspace=.04)
fig.savefig(ROOT/'Valve_Examples'/'Valve_CAD_Preview.png',dpi=170,bbox_inches='tight',facecolor=fig.get_facecolor())
