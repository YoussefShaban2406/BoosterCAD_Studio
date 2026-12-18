import json
from pathlib import Path
import pytest
import numpy as np
import cadquery as cq
from boostercad.assembly.planner import Part,BoosterPlan
from boostercad.validation.checks import check_geometry,check_saddle_connections
from boostercad.validation.review import review,status,save_report,repair_panel
from boostercad.assembly.builder import build_part_shapes,build_assembly
from boostercad.export.drawings import export_drawings,project
from tests.test_planner import plan,k_pump


def test_structured_clash_report(tmp_path):
    a=Part('A','pipe','', (0,0,0),(0,0,1),(1,0,0));b=Part('B','pipe','',(0,0,0),(0,0,1),(1,0,0))
    built=[(a,'',cq.Solid.makeBox(2,2,2)),(b,'',cq.Solid.makeBox(2,2,2,cq.Vector(1,1,1)))]
    f=check_geometry(built,None); clash=next(x for x in f if x.volume_mm3)
    assert set(clash.parts)=={'A','B'} and clash.volume_mm3==pytest.approx(1) and clash.location_mm==pytest.approx((1.5,1.5,1.5))
    save_report(tmp_path/'report.json',f);r=json.loads((tmp_path/'report.json').read_text());assert r['status']=='FAILED' and r['findings'][0]['recommended_action']
    assert status(check_geometry(built,0))=='INCOMPLETE'


def test_drain_saddles_match_header_and_keep_outlet():
    p=plan(*k_pump(),q=40,duty=1,standby=0,vessel_litres=0)
    built=[(a,l,s) for a in p.parts if a.kind=='header' or 'tap_header' in a.params for l,s in build_part_shapes(a)]
    f=check_saddle_connections(built);assert len(f)==2 and all(x.severity=='INFO' and 'PASS' in x.text for x in f),f
    for a,l,s in built:
        if 'tap_header' not in a.params:continue
        b=s.BoundingBox();assert b.zmin==pytest.approx(a.origin[2]-a.params['L'],abs=.0001)


def test_drawing_exports_and_projection(tmp_path):
    import ezdxf
    fitz=pytest.importorskip("fitz")
    a=Part('A','pump','Pump Assembly',(0,0,0),(0,0,1),(1,0,0));p=BoosterPlan(parts=[a],pump_offsets=[(0,0,0)],row_dir=(1,0,0))
    s=cq.Solid.makeBox(10,20,30,cq.Vector(100,200,300));v=project([s],(1,0,0),(0,0,1))
    assert v['bounds']==pytest.approx((100,200,110,220));assert len(v['lines'])==4
    pdf=export_drawings(p,[(a,'',s)],tmp_path,'FAILED');doc=fitz.open(pdf);assert len(doc)==1 and 'DRAFT' in doc[0].get_text() and 'FAILED' in doc[0].get_text()
    d=ezdxf.readfile(tmp_path/'GA_2.dxf');assert d.units==4 and len(d.modelspace().query('LINE[layer=="VISIBLE"]'))==4
    assert not d.audit().errors


def test_panel_repair_noop_if_disabled():
    p=BoosterPlan();assert repair_panel(p,[],None)==(p,None,[],0.)


def test_panel_repair_transaction_and_idempotence():
    from dataclasses import replace
    from boostercad.assembly.folded_chassis import PANEL_KINDS
    from boostercad.validation.review import panel_gap
    pump,s,d=k_pump();p=plan(pump,s,d,40,1,1,vessel_litres=0)
    p.parts=[x for x in p.parts if x.kind=='pump' or x.group.startswith('Steel Chassis')]
    shape=cq.Solid.makeBox(100,100,150,cq.Vector(0,-50,-160))
    _,built=build_assembly(p,shape)
    # Force a genuine under-clearance by translating the complete stand.
    row=np.array(p.row_dir); shift=panel_gap(p,built)+30
    p.parts=[replace(x,origin=tuple(np.array(x.origin)-row*shift)) if x.kind in PANEL_KINDS else x for x in p.parts]
    built=[(x,l,sh) for x in p.parts for l,sh in build_part_shapes(x,shape)]
    assert panel_gap(p,built)<0
    q,asm,newbuilt,delta=repair_panel(p,built,shape)
    assert asm is not None and delta>0 and panel_gap(q,newbuilt)>=149.999
    assert panel_gap(p,built)<0 # original untouched
    assert repair_panel(q,newbuilt,shape)[1] is None
