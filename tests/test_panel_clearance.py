"""Panel and stand must be beyond all built components, including overhangs."""
import numpy as np
import pytest
from tests.test_planner import k_pump, nkv, nkv3, plan
from boostercad.assembly.folded_chassis import PANEL_KINDS, PANEL_CLEARANCE_MM, _row_bounds

@pytest.mark.parametrize('fixture,flow', [(k_pump,40),(nkv,26),(nkv3,3)])
@pytest.mark.parametrize('counts', [(1,1),(4,2),(6,4)])
def test_planner_end_mount(fixture,flow,counts):
    pump,s,d=fixture();p=plan(pump,s,d,flow,*counts)
    row=np.asarray(p.row_dir)
    end=np.maximum(np.asarray(pump.bbox_min)*row,np.asarray(pump.bbox_max)*row).sum()+max(np.dot(off,row) for off in p.pump_offsets)
    panel=next(x for x in p.parts if x.kind=='mock_panel')
    assert np.dot(panel.origin,row)>=end+PANEL_CLEARANCE_MM+40-.001
    assert np.allclose(np.cross(panel.axis,panel.xdir),row)
    assert len([x for x in p.parts if x.kind in PANEL_KINDS])==5

@pytest.mark.parametrize('fixture,flow', [(k_pump,40),(nkv,26),(nkv3,3)])
def test_actual_builder_adjusts_for_overhang_and_preserves_drilling(fixture,flow):
    cq=pytest.importorskip('cadquery')
    from boostercad.assembly.builder import build_assembly
    from boostercad.assembly.planner import Part
    pump,s,d=fixture();pump.mounting_holes=((0.,0.,14.,14.),)
    # Use a central bearing patch and an artificial solid projecting beyond the
    # pump. This isolates the collision regression from unrelated valve CAD.
    lo=np.array(pump.bbox_min);hi=np.array(pump.bbox_max)
    pump.mounting_faces=(((lo[0],lo[1],lo[2]),(hi[0],hi[1],lo[2])),)
    p=plan(pump,s,d,flow,1,1,vessel_litres=0)
    row=np.asarray(p.row_dir);base=next(x for x in p.parts if x.kind=='folded_base')
    old_length=base.params['length']; old_holes=list(base.params['holes']); old_origin=base.origin
    panels=[x for x in p.parts if x.kind in PANEL_KINDS]; old_positions={x.name:np.array(x.origin) for x in panels}
    pump_shape=cq.Solid.makeBox(*(hi-lo),cq.Vector(*lo))
    # Mock an end protrusion beyond the initial panel, using a real pipe solid.
    end=float(np.dot(base.origin,row))+old_length+50
    overhang=Part('Hydraulic_overhang','pipe','Delivery Assembly',tuple(row*(end-150)+np.array([0,0,hi[2]+100])),tuple(row),(0.,0.,1.),dict(od=100.,wall=4.,length=150.))
    p.parts=[x for x in p.parts if x.kind=='pump']+[overhang]+[x for x in p.parts if x.group.startswith('Steel Chassis')]
    _,built=build_assembly(p,pump_shape)
    newbase=next(x for x in p.parts if x.kind=='folded_base')
    assert newbase.origin==old_origin and newbase.params['holes']==old_holes and newbase.params['length']>old_length
    delta=newbase.params['length']-old_length
    assert all(np.allclose(np.array(x.origin)-old_positions[x.name],row*delta) for x in p.parts if x.kind in PANEL_KINDS)
    nearest=min(_row_bounds(sh,row)[0] for x,l,sh in built if x.kind in PANEL_KINDS)
    furthest=max(_row_bounds(sh,row)[1] for x,l,sh in built if not x.group.startswith('Steel Chassis'))
    assert nearest-furthest>=PANEL_CLEARANCE_MM-.001
    deck=next(sh for x,l,sh in built if x.kind=='folded_base')
    for x,l,sh in built:
        if x.kind=='panel_post': assert sh.intersect(deck).Volume()<.01
    # Rebuild is idempotent (no repeated extension).
    _,_=build_assembly(p,pump_shape)
    assert next(x for x in p.parts if x.kind=='folded_base').params['length']==pytest.approx(newbase.params['length'],abs=.001)

def test_disabled_panel_does_not_extend_base():
    p=plan(*k_pump(),40,1,1,mock_panel=False)
    assert not any(x.kind in PANEL_KINDS for x in p.parts)
