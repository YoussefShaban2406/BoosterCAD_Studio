import pytest
from boostercad.assembly.options import BoosterOptions
from boostercad.components.catalog import by_key, build_gf039
from boostercad.core.models import EngineeringError
from tests.test_planner import k_pump, plan, parts


def test_default_and_old_saved_projects_use_gf039():
    assert BoosterOptions().butterfly_model == 'gf039'
    assert BoosterOptions.from_design({'butterfly_model':'honeywell'}).butterfly_model=='gf039'
    assert BoosterOptions.from_design({'butterfly_model':'honeywell_legacy'}).butterfly_model=='gf039'
    pl=plan(*k_pump(), duty=1, standby=0)
    vs=parts(pl,'bfv')
    assert len(vs)==2 and all(v.params['mode']=='gf039' and v.params['T']==46 for v in vs)
    assert all(v.params['geometry_status']=='DRAFT' for v in vs) and pl.draft
    assert {v.params['dn'] for v in vs}=={65,80}


def test_gf_legacy_retired():
    for mode in ('honeywell','honeywell_legacy','envelope','draft'):
        assert BoosterOptions.from_design({'butterfly_model':mode}).butterfly_model=='gf039'
        with pytest.raises(EngineeringError): plan(*k_pump(), duty=1, standby=0,butterfly_model=mode)
    for key in ('bfv_envelope','bfv_draft'):
        with pytest.raises(KeyError): by_key(key)


def test_actual_planned_valves_build_and_keep_mounting_length():
    pytest.importorskip('cadquery')
    from boostercad.assembly.builder import build_part_shapes
    from boostercad.components.gf_butterfly import build
    pl=plan(*k_pump(), duty=1, standby=0)
    for v in parts(pl,'bfv'):
        local=build(v.params)
        body=local[0][1].BoundingBox()
        # plate projects outside the valve faces; liner is bounded by mounting faces.
        liner=local[1][1].BoundingBox()
        assert abs(liner.zmin)<1e-6 and abs(liner.zmax-v.params['T'])<1e-6
        assert abs(body.xmin+v.params['dims']['H1'])<1e-6
        assert abs(body.xmax-v.params['dims']['H2'])<1e-6
        world=build_part_shapes(v)
        assert len(world)==8 and all(name.startswith('GF039_') and s.isValid() and len(s.Solids())==1 for name,s in world)


def test_gf_step_export_roundtrip(tmp_path):
    pytest.importorskip('cadquery')
    from boostercad.export.component_export import export_component
    item=by_key('gf039_coordination')
    with pytest.raises(EngineeringError): export_component(item,80,{'config':'lever','angle':90},tmp_path)
    f,msg=export_component(item,80,{'config':'lever','angle':90},tmp_path,allow_draft=True)
    assert f.stat().st_size>1000 and '8 solid(s) re-imported' in msg and 'DRAFT' in f.name

@pytest.mark.parametrize('angle',[0,45,90])
def test_disc_positions(angle):
    pytest.importorskip('cadquery')
    assert all(s.isValid() and len(s.Solids())==1 for _,s in build_gf039(80,{'config':'lever','angle':angle}))


@pytest.mark.parametrize('dn',[50,125,250,300])
def test_hand_lever_matches_gf_dk_p387(dn):
    pytest.importorskip('cadquery')
    import cadquery as cq
    from boostercad.core.manufacturer_redesign import manufacturer_record
    lv=manufacturer_record('GF_038_039')['hand_lever_dk']['rows'][str(dn)]
    for flip in (False,True):
        from boostercad.components import gf_butterfly as G
        from boostercad.components.catalog import _row,_angles,load_components
        row=_row(dn,'PN16'); bolt=load_components()['bolts'][str(row['hole_dia'])]
        p,_=G.parameters(dn,'lever',90,row['pcd']-bolt['d']-2,row['pcd'],row['hole_dia'],_angles(row['holes'])); p['lever_flip']=flip
        a=dict(G.build(p)); z=p['T']/2
        kit=cq.Compound.makeCompound([a[k] for k in ('GF039_Lever_DRAFT','GF039_Lever_Grip_DRAFT')]).BoundingBox()
        assert abs(kit.xmax-(p['dims']['H2']+lv['H3']))<1e-3            # lever top H3 above the actuation flange
        lo,hi=(kit.zmin-z,kit.zmax-z)
        assert (abs(hi-lv['L2'])<1e-3 and abs(lo+lv['L1'])<1e-3) if not flip else (abs(lo+lv['L2'])<1e-3 and abs(hi-lv['L1'])<1e-3)
