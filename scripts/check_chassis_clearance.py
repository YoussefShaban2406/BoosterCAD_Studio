import sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
import numpy as np
from boostercad.assembly.planner import Part
from boostercad.assembly.builder import build_part_shapes
from boostercad.validation.checks import _bb
out=ROOT/'Chassis_Examples';parts=[Part(**p) for p in json.loads((out/'plan.json').read_text())['parts']]
chassis=[(p,l,s) for p in parts if p.group.startswith('Steel Chassis') for l,s in build_part_shapes(p)]
boxes=[_bb(s) for p,l,s in chassis];checks=0;clashes=[];built=0
for p in parts:
 if p.kind=='pump' or p.group.startswith('Steel Chassis'):continue
 for l,s in build_part_shapes(p):
  built+=1;a,b=_bb(s)
  for (q,m,ss),(c,d) in zip(chassis,boxes):
   if np.any(np.minimum(b,d)-np.maximum(a,c)<1e-5):continue
   checks+=1;v=s.intersect(ss).Volume()
   if v>.01:clashes.append((p.name,l,q.name,m,v))
 print(p.name,'checked',flush=True)
print('Hydraulic shapes',built,'exact tests',checks,'clashes',clashes,flush=True)
(out/'hydraulic_clashes.json').write_text(json.dumps({'hydraulic_shapes':built,'exact_tests':checks,'clashes':clashes},indent=2))
