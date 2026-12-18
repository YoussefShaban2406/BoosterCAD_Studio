"""Actual CAD and STEP verification; not fabrication or pressure certification."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'));sys.path.insert(0,str(ROOT))
import cadquery as cq
from boostercad.components.catalog import by_key,build_socla
from boostercad.components.socla_check import color
from boostercad.export.component_export import export_component
from boostercad.assembly.builder import build_assembly
from boostercad.export.step_export import export_booster
from tests.test_planner import k_pump,plan
OUT=ROOT/'SOCLA_Examples';OUT.mkdir(exist_ok=True)
for dn in (65,80):
    f,msg=export_component(by_key('socla_double_check'),dn,{'variant':'PN10'},OUT,allow_draft=True);print(msg,flush=True)
parts=build_socla(80,{})
a=cq.Assembly(name='SOCLA_DN80_INTERNALS_DRAFT')
for n,s in parts:
    if 'Body' not in n and 'Central' not in n: a.add(s,name=n,color=cq.Color(*color(n)))
a.save(str(OUT/'DRAFT_SOCLA_DN80_Internal_Mechanisms.step'),exportType='STEP')
assert len(cq.importers.importStep(str(OUT/'DRAFT_SOCLA_DN80_Internal_Mechanisms.step')).val().Solids())==12
print('Internal mechanisms STEP: 12 solids re-imported',flush=True)
# Synthetic test pump with actual planner selection. This does not constitute real-pump clash validation.
p,s,d=k_pump();pl=plan(p,s,d,q=15,duty=1,standby=0)
assert any(x.params.get('role')=='socla' for x in pl.parts)
lo,hi=p.bbox_min,p.bbox_max;sh=cq.Solid.makeBox(*(b-a for a,b in zip(lo,hi)),cq.Vector(*lo))
asm,built=build_assembly(pl,sh)
f=OUT/'DRAFT_synthetic_booster_SOCLA.step';mode,findings=export_booster(asm,built,f)
print('Synthetic booster',mode,len(built),findings,flush=True)
assert not any(sev=='ERROR' for sev,msg in findings)
