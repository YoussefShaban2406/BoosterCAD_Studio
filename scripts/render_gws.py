import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from boostercad.components import gws_vessel as g
ss=g.build(g.dimensions(8)); fig=plt.figure(figsize=(10,6),facecolor='#f7f8fa')
for i,title in enumerate(['Complete PWB-8LX','Upper shell removed | fixed diaphragm'],1):
 ax=fig.add_subplot(1,2,i,projection='3d');ax.set_facecolor('#f7f8fa');ax.set_axis_off();ax.set_xlim(-110,110);ax.set_ylim(-110,110);ax.set_zlim(0,325);ax.set_box_aspect((220,220,325));ax.view_init(17 if i==1 else 40,-65); meshes=[]; shades=[]
 for label,shape in ss:
  if i==2 and any(x in label for x in ('UpperShell','AirValve','AirCap')):continue
  vs,ts=shape.tessellate(.35,.15);v=np.array([x.toTuple() for x in vs]);mesh=v[np.array(ts)];n=np.cross(mesh[:,1]-mesh[:,0],mesh[:,2]-mesh[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-12);light=np.array([.4,-.6,.8]);light/=np.linalg.norm(light);shade=.65+.35*np.abs(n@light);colors=np.clip(np.array(g.color(label))[None,:]*shade[:,None],0,1);meshes.append(mesh);shades.append(colors)
 ax.add_collection3d(Poly3DCollection(np.concatenate(meshes),facecolors=np.concatenate(shades),edgecolors='none'));ax.set_title(title,fontsize=12,fontweight='bold')
fig.suptitle('GWS PressureWave | reconstructed CAD',fontsize=17,fontweight='bold');fig.text(.5,.04,'8 L • Ø202 × 314 mm • 1 inch BSPT interface proxy • DRAFT',ha='center',fontsize=10);fig.subplots_adjust(left=.02,right=.98,top=.87,bottom=.08,wspace=.02);fig.savefig(ROOT/'GWS_Examples/GWS_PWB8LX_Preview.png',dpi=150,bbox_inches='tight')
