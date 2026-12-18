import numpy as np
import pytest
from tests.test_planner import k_pump,nkv3,plan
from boostercad.components import pressure_gauge as pg

@pytest.mark.parametrize('pump_factory,flow',[(k_pump,40),(nkv3,3)])
def test_gauge_mounting_stack(pump_factory,flow):
    p=plan(*pump_factory(),q=flow,duty=1,standby=0,drain_valves=False,vessel_litres=0)
    names=['Delivery_GaugeBoss','Delivery_GaugeNipple','Delivery_GaugeIsolationValve','Delivery_GaugeAdapter','Delivery_PressureGauge']
    a=[next(x for x in p.parts if x.name==name) for name in names]
    assert sum(x.kind=='gauge' for x in p.parts)==1
    assert all(x.axis==(0,0,1) for x in a)
    h=next(x for x in p.parts if x.name=='Delivery_Manifold'); s=next(x for x in p.parts if x.name=='Suction_Manifold')
    assert h.params['cuts'][-1]==(a[0].origin,(0.,0.,-1.),pg.TAP_BORE)
    assert len(s.params['cuts'])==1
    assert a[-1].origin[2]>a[-2].origin[2]>a[-3].origin[2]>a[1].origin[2]
    assert abs(np.dot(a[-1].xdir,a[-1].axis))<1e-8
    assert abs(np.dot(a[2].xdir,a[-1].xdir))>0.999
    assert p.draft

def test_original_gauge_upright():
    cq=pytest.importorskip('cadquery')
    solids=pg.build();assert len(solids)==10
    bb=cq.Compound.makeCompound([sh for _,sh in solids]).BoundingBox()
    assert abs(bb.zmin)<1e-3 and abs(bb.zmax-73.787)<1e-3
