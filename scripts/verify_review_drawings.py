"""Real two-pump baseline regeneration, review and drawing export."""
from pathlib import Path
import sys,time,json
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from boostercad.assembly.pipeline import PumpImport,generate
from boostercad.assembly.options import BoosterOptions
from boostercad.validation.review import review,save_report,status
from boostercad.export.drawings import export_drawings
out=ROOT/'Review_Drawing_Examples';out.mkdir(exist_ok=True)
imp=PumpImport(ROOT/'pumps/Pump_1_extracted.step')
s=next(p for p in imp.ports if abs(p.pcd_mm-160)<.5);d=next(p for p in imp.ports if abs(p.pcd_mm-145)<.5);s.confirmed_dn=80;d.confirmed_dn=65
opt=BoosterOptions(suction_strainer=True,flex_suction=True,flex_delivery=True,vessel_litres=24)
print('Generating actual 1D+1S pump assembly, flow assumption 20 m3/h',flush=True)
p,asm,built=generate(imp,s,d,20,1,1,opt)
print('Built',len(built),'named shapes; full review',flush=True)
f=review(p,built);save_report(out/'validation.json',f);print('Review',status(f),flush=True)
print(*[str(a) for a in f if 'geometry checks:' in a.text],sep='\n',flush=True)

export_drawings(p,built,out,status(f));print('Drawings exported',flush=True)
