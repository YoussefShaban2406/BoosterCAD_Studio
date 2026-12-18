"""CAD release checks and examples (not pressure, clash, or fabrication validation)."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src')); sys.path.insert(0,str(ROOT))
import cadquery as cq
from boostercad.components.catalog import by_key,build_gf039,build_ball_bsp,build_ball_flanged
from boostercad.export.component_export import export_component
from boostercad.export.step_export import export_booster
from boostercad.assembly.builder import build_assembly
from tests.test_planner import plan,k_pump,thread_pump,nkv3
OUT=ROOT/'Valve_Examples'; OUT.mkdir(exist_ok=True)
for key,dn,vals in [('gf039_coordination',80,{'config':'lever','angle':0}),('gf039_coordination',80,{'config':'lever','angle':45}),('gf039_coordination',80,{'config':'lever','angle':90}),('ball_bsp',50,{}),('ball_flanged',25,{})]:
    f,msg=export_component(by_key(key),dn,vals,OUT,allow_draft=True); print(msg,flush=True)
disc=dict(build_gf039(80,{'config':'disc','angle':0}))['GF039_Disc_DRAFT']; f=OUT/'DRAFT_GF039_DN80_Disc.step'; cq.exporters.export(disc,str(f)); re=cq.importers.importStep(str(f)); assert len(re.val().Solids())==1 and re.val().isValid(); print('Standalone disc STEP re-import OK',flush=True)
for case,fn in [('large_gf039',k_pump),('small_threaded',thread_pump),('small_flanged',nkv3)]:
    p,s,d=fn(); opts=plan(p,s,d,q=15,duty=1,standby=0)
    lo,hi=p.bbox_min,p.bbox_max; sh=cq.Solid.makeBox(*(b-a for a,b in zip(lo,hi)),cq.Vector(*lo))
    asm,built=build_assembly(opts,sh)
    f=OUT/f'DRAFT_synthetic_{case}.step'; mode,findings=export_booster(asm,built,f)
    assert not any(sev=='ERROR' for sev,msg in findings),(case,findings)
    print(case,mode,len(built),findings,flush=True)
