"""Regression coverage for measured datum, radial saddle and assembly validation."""
import math
import numpy as np
import pytest
from boostercad.geometry.primitives import CylFace, PlaneFace
from boostercad.interfaces.port_detection import detect_flange_ports
from tests.test_planner import plan,k_pump,nkv3

@pytest.mark.parametrize('sign',[1,-1])
def test_raised_face_keeps_drilling_and_includes_face_in_grip(sign):
    d=(0,0,sign)
    holes=[CylFace((80*math.cos(a),80*math.sin(a),sign*149.5),d,9,True,19) for a in (math.pi/4,3*math.pi/4,5*math.pi/4,7*math.pi/4)]
    bore=CylFace((0,0,sign*142),d,40,True,40)
    shoulder=PlaneFace((0,0,sign*159),d,15000,200,200,100,9)
    sealing=PlaneFace((0,0,sign*162),d,9000,138,138,69,40)
    unrelated=PlaneFace((0,0,sign*170),d,9000,138,138,69,39)
    p=detect_flange_ports(holes+[bore],[shoulder,sealing,unrelated],body_center=(0,0,0))[0]
    assert p.center[2]==pytest.approx(sign*162)
    assert p.flange_od_mm==200 and p.bore_dia_mm==80
    assert p.flange_thickness_mm==pytest.approx(22) and p.raised_face_height_mm==pytest.approx(3)
    assert p.pcd_mm==pytest.approx(160)

@pytest.mark.parametrize('source,q',[(k_pump,40),(nkv3,3)])
def test_saddle_fits_full_curved_header(source,q):
    pytest.importorskip('cadquery')
    from boostercad.assembly.builder import build_part_shapes
    from boostercad.validation.checks import check_saddle_connections
    pl=plan(*source(),q=q,duty=1,standby=0,drain_valves=False,vessel_litres=0)
    built=[(p,l,sh) for p in pl.parts if p.kind in ('pipe','header') for l,sh in build_part_shapes(p)]
    findings=check_saddle_connections(built)
    assert len(findings)==2 and all(f.severity=='INFO' and 'PASS' in f.text for f in findings),findings


def test_threaded_pump_selected_manufacturer_components_build_as_valid_solids():
    pytest.importorskip('cadquery')
    from tests.test_planner import thread_pump
    from boostercad.assembly.builder import build_part_shapes
    pl = plan(*thread_pump(), q=15, duty=1, standby=0, delivery_nrv_small=True)
    target = [p for p in pl.parts if p.kind in ('heco_r207', 'heco_en10241', 'honeywell_check', 'dacom_djv2b')]
    assert target
    built = [(p, label, shape) for p in target for label, shape in build_part_shapes(p)]
    assert built and all(shape.isValid() and len(shape.Solids()) == 1 and shape.Volume() > 0 for _, _, shape in built)
    assert sum(p.kind == 'honeywell_check' for p, _, _ in built) == 8
    assert not any(p.kind == 'flange' for p in pl.parts if 'Pump' in p.name)


def test_four_step_thread_candidate_builds_selected_manufacturer_components():
    pytest.importorskip('cadquery')
    from tests.test_planner import CAT, plan
    from boostercad.assembly.planner import PumpInfo
    from boostercad.interfaces.port_openings import opening_to_port
    from boostercad.interfaces.workflow import prepare_selected_interface
    from boostercad.interfaces.port_detection import load_threads
    from boostercad.assembly.builder import build_part_shapes

    threads = load_threads()
    suction = opening_to_port((0, -55, 0), (0, -1, 0), 57.4 / 2, threads)
    delivery = opening_to_port((0, 0, 185), (0, 0, 1), 44.8 / 2, threads)
    suction = prepare_selected_interface(suction, CAT)
    delivery = prepare_selected_interface(delivery, CAT)
    planned = plan(PumpInfo('four-step-threaded-build', (-150, -55, -135), (150, 370, 185)),
                   suction, delivery, q=15, duty=1, standby=0, delivery_nrv_small=True)

    selected = [p for p in planned.parts if p.kind in
                ('heco_r207', 'heco_en10241', 'honeywell_check', 'dacom_djv2b')]
    built = [(p, label, shape) for p in selected for label, shape in build_part_shapes(p)]
    assert built
    assert all(shape.isValid() and len(shape.Solids()) == 1 and shape.Volume() > 0
               for _, _, shape in built)
    assert sum(p.kind == 'honeywell_check' for p, _, _ in built) == 8
    assert any(p.kind == 'heco_r207' for p in selected)
    assert any(p.kind == 'heco_en10241' for p in selected)
    assert any(p.kind == 'dacom_djv2b' for p in selected)
    assert not any(p.kind == 'flange' and 'Pump' in p.name for p in planned.parts)
    assert planned.draft


def test_validator_flags_small_internal_collision_and_false_bbox_contact():
    cq=pytest.importorskip('cadquery')
    from boostercad.assembly.planner import Part
    from boostercad.validation.checks import check_geometry
    p=Part('valve','bfv','',(0,0,0),(0,0,1),(1,0,0));q=Part('orphan','pipe','',(0,0,0),(0,0,1),(1,0,0))
    a=cq.Solid.makeBox(2,2,2); b=cq.Solid.makeBox(2,2,2,cq.Vector(1,1,1)); c=cq.Solid.makeBox(1,1,1,cq.Vector(2.5,2.5,2.5))
    out=check_geometry([(p,'body',a),(p,'disc',b),(q,'',c)])
    assert any(f.severity=='ERROR' and '1.000 mm3' in f.text for f in out)
    assert any(f.severity=='ERROR' and 'orphan' in f.text for f in out)


def test_drain_reverse_moves_handle_away_without_changing_connection_length():
    pytest.importorskip('cadquery')
    from boostercad.assembly.builder import build_part_shapes
    pl=plan(*k_pump(),duty=1,standby=0)
    d=next(p for p in pl.parts if p.name=='Suction_DrainValve')
    assert d.params['reverse_installation'] and d.params['L']==75
    hs=[sh for l,sh in build_part_shapes(d) if 'Handle' in l or 'Grip' in l]
    assert max(s.BoundingBox().zmax for s in hs)<d.origin[2]


def test_header_slip_on_radial_gap_is_reported_as_weld_fit_up():
    pytest.importorskip('cadquery')
    from boostercad.assembly.builder import build_part_shapes
    from boostercad.validation.checks import check_geometry
    pl=plan(*k_pump(),duty=1,standby=0,drain_valves=False,vessel_litres=0)
    pair=[p for p in pl.parts if p.name in ('Suction_Manifold','Suction_Header_Flange_Connection')]
    out=check_geometry([(p,l,s) for p in pair for l,s in build_part_shapes(p)])
    assert not any(f.severity=='ERROR' for f in out)
    assert any('weld fit-up gap' in f.text for f in out)


def test_strainer_clocking_matches_subset_but_does_not_fabricate_partial_bolting():
    p,s,d=k_pump();s.hole_angles_deg=[13,103,193,283]
    pl=plan(p,s,d,duty=1,standby=0,suction_strainer=True)
    st=next(p for p in pl.parts if p.name=='Suction_YStrainer_P1')
    assert st.params["n"] == 8 and st.params["mating_hole_count"] == 4
    assert st.params["aligned_mating_hole_count"] == 4
    assert not st.params["mating_direct_joint_ok"]
    # Do not create an apparently installed fastener set on either unapproved interface.
    assert not any(p.kind=='bolts' and p.name in ('Suction_Studs_P1_1','Suction_Studs_P1_2S') for p in pl.parts)
    # The butterfly valve now sits after a disc-clearance spool, between two standard pipe flanges: that joint is bolted.
    assert any(p.kind=='bolts' and p.name=='Suction_Studs_P1_2' for p in pl.parts)
    assert any("Fasteners are omitted at both adjacent interfaces" in w for w in pl.warnings)


def test_unmatched_zetkama_pcd_still_builds_its_own_manufacturer_flange_geometry():
    cq=pytest.importorskip('cadquery')
    from boostercad.assembly.builder import build_part_shapes
    p,s,d=k_pump(); s.pcd_mm=150.0
    pl=plan(p,s,d,duty=1,standby=0,suction_strainer=True)
    st=next(p for p in pl.parts if p.name=='Suction_YStrainer_P1')
    assert st.params['pcd']==160.0 and st.params['mating_pcd']==150.0
    shapes=build_part_shapes(st)
    assert len(shapes)>=10
    assert all(sh.isValid() and len(sh.Solids())==1 for _,sh in shapes)
