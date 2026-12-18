"""CAD tests of every published size and representative actual booster. Not pressure qualification."""
import sys, itertools, csv, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT)]
import cadquery as cq
from boostercad.components.catalog import _flanged_params,by_key
from boostercad.components.zetkama_strainer import parameters,build,color
from boostercad.core.fitting_data import strainer
from boostercad.export.component_export import export_component
OUT=ROOT/'ZETKAMA_Examples';OUT.mkdir(exist_ok=True)

def input_params(dn):
    d=strainer(dn);p=_flanged_params(dn,d['L'],'strainer')
    p.update(pcd=d['pcd'],hole_dia=d['hole_dia'],angles=[180/d['n']+360/d['n']*j for j in range(d['n'])],bore=dn)
    return parameters(p)

def inspect(dn):
    p=input_params(dn);parts,fluid,blank,sweep,v,face,end=build(p,return_test_geometry=True)
    body=next(s for n,s in parts if 'Body' in n);screen=next(s for n,s in parts if 'Slotted' in n)
    openv=fluid.cut(body).cut(screen);closed=fluid.cut(body).cut(blank)
    cs=closed.Solids(); ports_split=len(cs)==2 and sum(s.BoundingBox().zmin<-.5 for s in cs)==1 and sum(s.BoundingBox().zmax>p['length']+.5 for s in cs)==1 and not any(s.BoundingBox().zmin<-.5 and s.BoundingBox().zmax>p['length']+.5 for s in cs)
    clashes=[];pairs=0
    for (a,x),(b,y) in itertools.combinations(parts,2):
        A=x.BoundingBox();B=y.BoundingBox()
        if min(A.xmax,B.xmax)-max(A.xmin,B.xmin)<1e-6 or min(A.ymax,B.ymax)-max(A.ymin,B.ymin)<1e-6 or min(A.zmax,B.zmax)-max(A.zmin,B.zmin)<1e-6:continue
        pairs+=1;vol=x.intersect(y).Volume()
        if vol>.01:clashes.append((a,b,vol))
    # Conservative screen envelope swept continuously along its removal axis (cylindrical extrusion).
    # Moving an extruded cylinder along its own axis is equivalent to extending its length.
    # Test the actual screen, ring and basket's translated positions, not the cover.
    screen_parts=[s for n,s in parts if 'Screen' in n or 'Basket' in n]
    extraction=max(sum(sh.translate(v*step).intersect(body).Volume() for sh in screen_parts) for step in (0,p['screen_len']*.25,p['screen_len']*.5,p['screen_len'],face))
    bb=cq.Compound.makeCompound([s for _,s in parts]).BoundingBox()
    # Check actual flange cylindrical holes by probing each through bore from the end planes.
    holes=True
    for a in p['angles']:
        x=p['pcd']/2*math.cos(math.radians(a));y=p['pcd']/2*math.sin(math.radians(a));r=p['hole_dia']/2-.05
        for z in (-.1,p['length']-p['thick']-p.get('rf_f',0)):
            probe=cq.Solid.makeCylinder(r,p['thick']+p.get('rf_f',0)+.2,cq.Vector(x,y,z))
            if body.intersect(probe).Volume()>.01:holes=False
    checks=dict(dn=dn,solids=len(parts),boolean_pairs=pairs,clashes=len(clashes),flow_connected=len(openv.Solids())==1,blocked_screen_ports_separated=ports_split,face_to_face_mm=bb.zlen,height_mm=-bb.xmin,published_H=p['H'],drilling_clear=holes,screen_removal_sample_max_overlap_mm3=round(extraction,6))
    checks['pass']=not clashes and checks['flow_connected'] and ports_split and abs(bb.zlen-p['length'])<.01 and abs(-bb.xmin-p['H'])<.01 and holes and extraction<.01
    print(checks, 'clashes',clashes,flush=True)
    return checks

if __name__=='__main__':
    dns=[int(x) for x in sys.argv[1:]] or by_key('y_strainer').sizes
    with (OUT/'geometry_tests.csv').open('w',newline='') as f:
        w=None
        for d in dns:
            try:r=inspect(d)
            except Exception as e: print('FAIL',d,repr(e),flush=True);continue
            if w is None:w=csv.DictWriter(f,fieldnames=list(r));w.writeheader()
            w.writerow(r);f.flush()
    print(export_component(by_key('y_strainer'),80,{},OUT,allow_draft=True),flush=True)
