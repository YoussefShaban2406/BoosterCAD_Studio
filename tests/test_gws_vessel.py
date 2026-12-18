import numpy as np
from tests.test_planner import k_pump,nkv3,plan
from boostercad.components import gws_vessel as g
from boostercad.core import fitting_data as FD

def test_catalogue_sizes_and_connections():
    for l in [2,3,4,6,8,12,18,24,35]:
        d=g.dimensions(l); assert d['model']==f'PWB-{l}LX' and d['conn']=='R1 BSPT male' and d['pressure_bar']==10
    assert FD.vessel(200)['family']=='Legacy Zilmet envelope'

def test_single_delivery_vessel_and_original_gauge():
    for factory,q in [(k_pump,40),(nkv3,3)]:
        p=plan(*factory(),q=q,duty=1,standby=1,vessel_litres=8)
        assert sum(x.kind=='gauge' for x in p.parts)==1
        v=next(x for x in p.parts if x.kind=='vessel'); b=next(x for x in p.parts if x.kind=='vessel_boss'); hdr=next(x for x in p.parts if x.name=='Delivery_Manifold')
        assert sum(x.kind=='vessel' for x in p.parts)==1
        assert v.axis==(0.,0.,1.) and b.axis==v.axis
        assert abs(v.origin[2]-b.origin[2]-hdr.params['od']/2-g.BOSS_HEIGHT+g.STEM_LENGTH)<1e-8
        assert any(c[0]==b.origin and c[1]==(0.,0.,-1.) and c[2]==g.TAP_BORE for c in hdr.params['cuts'])
        assert not any(x.name=='Vessel_RiserNipple' for x in p.parts)
        assert p.draft
