import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from boostercad.assembly.planner import Part
from boostercad.assembly.builder import build_part_shapes,COLORS
from boostercad.geometry.step_reader import import_step
out=ROOT/'Chassis_Examples';parts=[Part(**p) for p in json.loads((out/'plan.json').read_text())['parts']];pump=import_step(ROOT/'pumps/Pump_1_extracted.step').val()
fig=plt.figure(figsize=(10,8),facecolor='#f7f8fa');ax=fig.add_subplot(111,projection='3d');ax.set_facecolor('#f7f8fa');ax.set_axis_off();meshes=[];colors=[]
for p in parts:
 if p.kind!='pump' and not p.group.startswith('Steel Chassis'):continue
 for label,s in build_part_shapes(p,pump):
  vs,ts=s.tessellate(1.2,.25);v=np.array([x.toTuple() for x in vs]);m=v[np.array(ts)];n=np.cross(m[:,1]-m[:,0],m[:,2]-m[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-12);light=np.array([.4,-.6,.8]);light/=np.linalg.norm(light);sh=.55+.45*np.abs(n@light);c=(.16,.43,.69) if p.kind=='pump' else COLORS.get(p.kind,(.6,.6,.6));meshes.append(m);colors.append(np.array(c)[None,:]*sh[:,None])
m=np.concatenate(meshes);v=m.reshape(-1,3);lo=v.min(0);hi=v.max(0);ax.add_collection3d(Poly3DCollection(m,facecolors=np.concatenate(colors),edgecolors='none'));ax.set_xlim(lo[0],hi[0]);ax.set_ylim(lo[1],hi[1]);ax.set_zlim(lo[2],hi[2]);ax.set_box_aspect(hi-lo);ax.view_init(27,135);fig.suptitle('Folded steel skid • actual pump mounting geometry',fontweight='bold',fontsize=17);fig.text(.5,.055,'Three pumps | six M12 fastener sets | mock control panel | DRAFT',ha='center');fig.subplots_adjust(left=0,right=1,top=.92,bottom=.08);fig.savefig(out/'Folded_Chassis_Preview.png',dpi=140,bbox_inches='tight')
