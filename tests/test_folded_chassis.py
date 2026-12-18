import numpy as np
import pytest
from tests.test_planner import k_pump,plan


def test_detect_confirmed_through_hole_not_blind_hole():
    cq=pytest.importorskip('cadquery')
    from boostercad.assembly.folded_chassis import mounting_holes
    s=cq.Solid.makeBox(100,100,14).cut(cq.Solid.makeCylinder(7,14,cq.Vector(25,25,0))).cut(cq.Solid.makeCylinder(7,8,cq.Vector(70,70,0)))
    assert mounting_holes(s,0)==((25.,25.,14.,14.),)


def test_measured_fasteners_follow_all_pumps_and_panel_optional():
    p,s,d=k_pump();p.mounting_faces=(((10,-120,-160),(80,120,-160)),);p.mounting_holes=((40,-106,14,14),(40,106,14,14))
    a=plan(p,s,d);b=plan(p,s,d,chassis=False);c=plan(p,s,d,mock_panel=False)
    base=next(x for x in a.parts if x.kind=='folded_base');assert len(base.params['holes'])==6
    bolts=[x for x in a.parts if x.kind=='mount_bolt'];assert len(bolts)==6 and all(x.params['bolt']['thread']=='M12' and x.params['clamp']==18 for x in bolts)
    assert len([x for x in a.parts if x.kind=='mock_panel'])==1
    assert not any(x.kind=='mock_panel' for x in c.parts)
    assert [vars(x) for x in a.parts if not x.group.startswith('Steel Chassis')]==[vars(x) for x in b.parts]


def test_folded_base_holes_and_panel_have_valid_solids():
    cq=pytest.importorskip('cadquery')
    from boostercad.components.folded_chassis import build_base,panel
    p=dict(length=500,width=300,depth=80,thickness=4,bend_radius=4,holes=[(100,100,14)])
    sh=build_base(p)[0][1];assert sh.isValid() and len(sh.Solids())==1
    assert sh.intersect(cq.Solid.makeCylinder(7,4,cq.Vector(100,100,-4))).Volume()<.01
    for s in (-1,1):
        a,b=[x[1] for x in panel(dict(width=400,depth=200,height=600,wall=1.5,rear=s))];assert a.isValid() and b.isValid() and a.intersect(b).Volume()<.01


def test_unusual_pump_foot_hole_uses_generic_draft_fastener_not_exact_table_error():
    p,s,d=k_pump()
    p.mounting_faces=(((10,-120,-160),(80,120,-160)),)
    p.mounting_holes=((40,-106,19,14),(40,106,19,14))
    pl=plan(p,s,d)
    bolts=[x for x in pl.parts if x.kind=='mount_bolt']
    assert len(bolts)==6
    assert all(x.params['bolt']['thread']=='M16' for x in bolts)
    assert all(x.params['selection_status']=='GEOMETRIC_DRAFT' for x in bolts)
    assert any('provisional geometric DRAFT candidate' in w for w in pl.warnings)
