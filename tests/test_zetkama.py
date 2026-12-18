import pytest
from boostercad.components import zetkama_strainer as Z
from boostercad.components.catalog import _flanged_params, by_key
from boostercad.core.fitting_data import strainer
from boostercad.core.models import EngineeringError
from boostercad.validation.checks import check_plan
from tests.test_planner import plan,k_pump

def test_published_table_and_draft_status():
    r=strainer(80)
    assert (r['L'],r['H'],r['H1'],r['screen_d'],r['screen_len'],r['od'],r['pcd'],r['n'],r['hole_dia'])==(310,215,330,89.5,149,200,160,8,19)
    assert len(by_key('y_strainer').sizes)==16
    assert by_key('y_strainer').status=='DRAFT'
    with pytest.raises(EngineeringError):strainer(450)

def test_mismatch_visible_in_engineering_validator():
    pl=plan(*k_pump(),duty=1,standby=0,suction_strainer=True)
    assert pl.draft
    assert any('additional service clearance' in w for w in pl.warnings)
    p=next(p for p in pl.parts if p.params.get('role')=='strainer')
    assert p.params['model']=='ZETKAMA Fig.821 A PN16'
    assert p.params['n']==8 and p.params['mating_hole_count']==4
    assert any(f.severity=='ERROR' and 'compatible fastener geometry is NOT established' in f.text for f in check_plan(pl))
    mismatch=Z.parameters(dict(p.params,pcd=150))
    assert mismatch['pcd']==160 and mismatch['mating_pcd']==150
    assert mismatch['mating_pcd_match'] is False
    assert mismatch['mating_pattern_ok'] is False

def test_matching_pattern_keeps_full_drilling():
    p=_flanged_params(80,310,'strainer');p['angles']=[22.5+45*i for i in range(8)]
    p=Z.parameters(p)
    assert p['mating_hole_count']==p['n']==8
    assert p['angles']==[22.5+45*i for i in range(8)]


def test_pcd_mismatch_preserves_manufacturer_geometry_without_abort():
    p=_flanged_params(80,310,'strainer')
    p['pcd']=150.0
    p['angles']=[45.0+90*i for i in range(4)]
    out=Z.parameters(p)
    assert out['pcd']==160.0
    assert out['n']==8
    assert out['hole_dia']==19.0
    assert out['mating_pcd']==150.0
    assert out['mating_pcd_match'] is False
    assert out['mating_pattern_ok'] is False
    assert out['aligned_mating_hole_count']==4


def test_larger_mating_hole_does_not_abort_or_resize_strainer_holes():
    p=_flanged_params(80,310,'strainer')
    p['hole_dia']=25.0
    out=Z.parameters(p)
    assert out['hole_dia']==19.0
    assert out['mating_hole_dia']==25.0
    assert out['mating_hole_dia_match'] is False


def test_unusual_hole_clocking_returns_draft_catalogue_pattern():
    p=_flanged_params(80,310,'strainer')
    p['angles']=[3.0, 88.0, 178.0, 268.0]
    out=Z.parameters(p)
    assert out['pcd']==160.0 and out['n']==8
    assert out['mating_clocking_match'] is False
    assert len(out['angles'])==8


def test_planner_continues_with_pcd_mismatch_and_omits_adjacent_false_fasteners():
    pump, suction, delivery=k_pump()
    suction.pcd_mm=150.0
    pl=plan(pump,suction,delivery,q=40,duty=1,standby=0,suction_strainer=True)
    st=next(p for p in pl.parts if p.params.get('role')=='strainer')
    assert st.params['pcd']==160.0
    assert st.params['mating_pcd']==150.0
    assert not st.params['mating_direct_joint_ok']
    assert any('direct mating joint is NOT verified' in w for w in pl.warnings)
    # No stud set is allowed on either adjacent joint when the manufacturer PCD differs.
    assert not any(p.kind=='bolts' and p.name in ('Suction_Studs_P1_1','Suction_Studs_P1_2S') for p in pl.parts)
    # The butterfly valve now sits after a disc-clearance spool, between two standard pipe flanges: that joint is bolted.
    assert any(p.kind=='bolts' and p.name=='Suction_Studs_P1_2' for p in pl.parts)
    findings=check_plan(pl)
    assert any(f.severity=='ERROR' and 'compatible fastener geometry is NOT established' in f.text for f in findings)
