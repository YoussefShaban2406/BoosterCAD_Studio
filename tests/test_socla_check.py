import pytest
from boostercad.components import socla_check as so
from boostercad.components.catalog import by_key, build_socla
from boostercad.core.models import EngineeringError
from tests.test_planner import k_pump, nkv3, thread_pump, plan, parts

EXPECTED={40:(172,80,150),50:(202,97,165),65:(242,125,185),80:(282,150,200),100:(342,187,220),125:(402,220,250),150:(462,260,285),200:(578,340,340),250:(704,420,405),300:(792,490,485),350:(946,586,555),400:(1122,680,620)}
@pytest.mark.parametrize('dn',EXPECTED)
def test_socla_datasheet_envelope_is_modelled(dn):
    B,C,D=EXPECTED[dn]; vals=so.dimensions(dn)
    assert (vals['B'],vals['C'],vals['D'])==(B,C,D)
    assert vals['pfa_bar']==(16 if dn<=150 else 10)
    shapes=build_socla(dn,{})
    labels=[l for l,_ in shapes]
    assert all(sh.isValid() for _,sh in shapes)
    assert sum('Body' in l for l in labels)==2 and any('Spring' in l for l in labels) and any('Brass_Cap' in l for l in labels)
    bodies=[sh.BoundingBox() for l,sh in shapes if 'Body' in l]
    assert abs(min(b.zmin for b in bodies))<0.01 and abs(max(b.zmax for b in bodies)-B)<0.01     # B: face-to-face
    end=[sh for l,sh in shapes if 'Stage1_Body' in l][0].BoundingBox()
    assert end.ylen==pytest.approx(D,abs=0.5) or end.ylen>=D                                       # D: flange OD


def test_automatic_planner_inserts_socla_only_when_requested():
    p,s,d=k_pump(); assert not any(x.params.get('role')=='socla' for x in plan(p,s,d,duty=2,standby=1).parts)
    pl=plan(*k_pump(),duty=1,standby=0,delivery_nrv=True)
    assert any(x.params.get('role')=='socla' for x in pl.parts)


def test_socla_size_limits_and_honeywell_switch_are_independent():
    with pytest.raises(EngineeringError, match="DN40-DN400"):
        plan(*nkv3(),duty=1,standby=0,delivery_nrv=True,nrv_type="socla")       # DN25 flanged: no SOCLA product
    auto=plan(*nkv3(),duty=1,standby=0,delivery_nrv=True)                       # 'auto' falls back to KSB BOA-RVK (DN15-DN200)
    assert any(p.params.get("mode")=="ksb" for p in auto.parts) and not any(p.params.get("role")=="socla" for p in auto.parts)
    assert not any(p.kind=="honeywell_check" for p in plan(*thread_pump(),duty=1,standby=0,delivery_nrv=True).parts)
    assert any(p.kind=="honeywell_check" for p in plan(*thread_pump(),duty=1,standby=0,delivery_nrv_small=True).parts)


def test_socla_catalogue_item_exports(tmp_path):
    from boostercad.export.component_export import export_component
    item=by_key('socla_double_check')
    assert item.status=='DRAFT' and item.builder is not None
    export_component(item,80,{},tmp_path,allow_draft=True)
    assert list(tmp_path.iterdir())
