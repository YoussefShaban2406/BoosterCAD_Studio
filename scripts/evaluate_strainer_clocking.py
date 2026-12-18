import sys,json,itertools,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'src'))
import cadquery as cq
from boostercad.assembly.planner import Part
from boostercad.assembly.builder import build_part_shapes
p=[Part(**r) for r in json.load(open('ZETKAMA_Examples/plan.json'))['parts']]; ss=[x for x in p if x.params.get('role')=='strainer']; obs=[x for x in p if x.kind in ('rhs','gasket','bolts','bfv','flange','pipe','header') and ('Suction' in x.name or x.kind=='rhs')];
# exact checks against chassis and nearby suction branch hardware; pairwise test rotated strainers.
obs=[(a.name,l,s) for a in obs for l,s in build_part_shapes(a)]
base=[(a,l,s) for a in ss for l,s in build_part_shapes(a)]
def maybe(a,b):
 A=a.BoundingBox();B=b.BoundingBox();return min(A.xmax,B.xmax)-max(A.xmin,B.xmin)>1e-6 and min(A.ymax,B.ymax)-max(A.ymin,B.ymin)>1e-6 and min(A.zmax,B.zmax)-max(A.zmin,B.zmin)>1e-6
for ang in (45,-45):
 rotated=[(a.name,l,s.rotate(cq.Vector(*a.origin),cq.Vector(*a.origin)+cq.Vector(*a.axis),ang)) for a,l,s in base]
 hits=[];n=0
 for name,label,s in rotated:
  for on,ol,o in obs:
   if maybe(s,o):
    n+=1;v=s.intersect(o).Volume()
    if v>.01:hits.append((name,label,on,ol,v))
 for (a,l,s),(b,m,t) in itertools.combinations(rotated,2):
  if a!=b and maybe(s,t):
   n+=1;v=s.intersect(t).Volume()
   if v>.01:hits.append((a,l,b,m,v))
 print(ang,n,'clashes',hits,flush=True)
