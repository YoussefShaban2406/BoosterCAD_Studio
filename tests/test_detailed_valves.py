import math
import pytest
from boostercad.components.catalog import by_key, build_gf039, build_ball_bsp, build_ball_flanged
from boostercad.components.ball_detail import DJV_2B
from boostercad.assembly.options import BoosterOptions
from tests.test_planner import plan, parts, k_pump, nkv3

@pytest.mark.parametrize('dn', by_key('gf039_coordination').sizes)
def test_gf_disc_all_sizes(dn):
    pytest.importorskip('cadquery')
    a=dict(build_gf039(dn,{'config':'disc','angle':0}))
    disc=a['GF039_Disc_DRAFT']; bb=disc.BoundingBox()
    assert disc.isValid() and len(disc.Solids())==1 and disc.Volume()>0
    # Disc radius from the published face chord: R = hypot(Q/2, L/2); everything (hub included) lies in the sphere R,
    # so it stays in the liner bore R at any opening angle.
    import math
    from boostercad.core.manufacturer_redesign import exact_record
    d=exact_record('GF_038_039',model='039',dn=dn,actuation='bare_shaft')['dimensions']
    R=math.hypot(d['Q']['value_mm']/2,d['L']['value_mm']/2)
    assert bb.xlen <= 2*R + .01 and abs(bb.ylen-2*(R-.05)) < .01
    assert bb.zlen<bb.xlen
    assert disc.intersect(a['GF039_Liner_DRAFT']).Volume()<1e-5
    assert disc.intersect(a['GF039_Shaft_DRAFT']).Volume()<1e-5

@pytest.mark.parametrize('dn', list(DJV_2B))
def test_threaded_ball_detail_all_sizes(dn):
    pytest.importorskip('cadquery')
    a=dict(build_ball_bsp(dn,{})); d,L,C,H,F,G=DJV_2B[dn]
    assert len(a)==16
    assert all(sh.isValid() and len(sh.Solids())==1 and sh.Volume()>0 for sh in a.values())
    assert abs(a['BV_Body_DRAFT'].BoundingBox().zmin)<1e-5
    assert abs(a['BV_Cap_DRAFT'].BoundingBox().zmax-L)<1e-5
    assert abs(a['BV_HandleSleeve_Plastic_DRAFT'].BoundingBox().xmax-C)<1e-5
    assert abs(a['BV_HandleSleeve_Plastic_DRAFT'].BoundingBox().zmin-(L/2-H))<1e-5
    # The open ball must have a genuine flow passage, not a solid sphere.
    import cadquery as cq
    probe=cq.Solid.makeCylinder(d/2-.1,L,cq.Vector(0,0,0),cq.Vector(0,0,1))
    assert a['BV_Ball_DRAFT'].intersect(probe).Volume()<1e-5

@pytest.mark.parametrize('dn', by_key('ball_flanged').sizes)
def test_flanged_ball_matches_datasheet(dn):
    pytest.importorskip('cadquery')
    from boostercad.components import flanged_ball as FB
    a=dict(build_ball_flanged(dn,{})); f=FB.data()['families']; fam=FB.family(dn); row=f[fam]['rows'][str(dn)]
    assert all(s.isValid() and len(s.Solids())==1 and s.Volume()>0 for s in a.values())
    assert 'BV_Ball_DRAFT' in a and ('BV_Insert_DRAFT' in a if fam=='LT_1PC_RB' else 'BV_Cap_DRAFT' in a)
    import cadquery as cq
    bb=cq.Compound.makeCompound(list(a.values())).BoundingBox()
    L=row['A'] if fam=='LT_1PC_RB' else row['L']; top=row['A'] if fam=='GENEBRE_2528' else (row['G'] or row['E'])
    assert abs(bb.zmax-max(L,L/2+(row['F']/2 if fam=='LT_1PC_RB' and row['G'] is None else 0)))<1e-3 and abs(bb.xmax-top)<1e-3
    reach=row['M'] if fam=='GENEBRE_2528' else (row['F'] if row['G'] else row['F']/2)
    assert abs(bb.zmin-(L/2-reach))<1e-3
    # regular/full bore: the open ball passes the published (L&T D) or line bore
    d=row['D'] if fam=='LT_1PC_RB' else FB.parameters(dn,__import__('boostercad.components.catalog',fromlist=['x'])._flanged_params(dn,L,'ball'))['ball_bore']
    probe=cq.Solid.makeCylinder(d/2-.1,L,cq.Vector(0,0,0),cq.Vector(0,0,1))
    assert a['BV_Ball_DRAFT'].intersect(probe).Volume()<1e-5
    names=list(a)
    for i in range(len(names)):
        for j in range(i+1,len(names)):
            assert a[names[i]].intersect(a[names[j]]).Volume()<=0.01, (names[i],names[j])


def test_flanged_ball_rejects_sizes_without_a_product():
    from boostercad.components import flanged_ball as FB
    from boostercad.core.models import EngineeringError
    for dn in (10, 250, 300):
        with pytest.raises(EngineeringError, match='no product'):
            FB.face_to_face(dn)


@pytest.mark.parametrize('case', [k_pump,nkv3])
def test_automatic_plan_builds_new_valve_solids(case):
    pytest.importorskip('cadquery')
    from boostercad.assembly.builder import build_part_shapes
    pl=plan(*case(),q=15,duty=1,standby=0)
    assert pl.draft
    count=0
    for p in pl.parts:
        if p.kind=='bfv':
            assert any('Disc_DRAFT' in l for l,s in build_part_shapes(p));count+=1
        if p.kind=='bsp_ball' or (p.kind=='flanged_valve' and p.params.get('role')=='ball'):
            assert any(l=='BV_Ball_DRAFT' for l,s in build_part_shapes(p));count+=1
    assert count>=4
