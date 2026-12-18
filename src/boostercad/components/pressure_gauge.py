"""Original gauge geometry plus explicitly DRAFT mounting interfaces.
The STEP does not prove thread designation, engagement, seal or pressure rating.
All spigots/sockets below are smooth coordination surrogates, not thread designs.
"""
from functools import lru_cache
from pathlib import Path

ASSET = Path(__file__).resolve().parent / 'assets' / 'pressure_gauge_4089K16.step'
NOTICE = ('Delivery gauge 4089K16: original STEP; gauge thread, fitting/boss dimensions, '
          'materials, engagement and pressure rating require manufacturer approval. '
          'Smooth socket/shoulder contacts are coordination proxies, not qualified threaded seals.')
CONNECTION_FACE = (0.0, -46.99, 0.0)
# Gauge STEP: +Y from bottom connection towards dial, +Z normal to dial.
# +90 degrees about X maps +Y -> +Z and +Z -> -Y.
BORE = 6.0325
ENGAGEMENT = 8.0 # layout proxy, not specified thread engagement
STEM_CLEARANCE_RADIUS = 7.0 # measured stem upper radius 6.858, clearance proxy
BOSS_OD = 30.0
BOSS_HEIGHT = 24.0
ADAPTER_LENGTH = 28.0
ADAPTER_AF = 24.0
PIPE_SOCKET_RADIUS = 20.955/2 # existing DN15 valve's smooth interface proxy
TAP_BORE = 15.0


def metadata():
    # Source STEP measured once; pure planner must not import CAD kernel.
    return dict(source='4089K16_Single Scale Pressure Gauge with Plastic Case.STEP', solids=10,
                connection_face_center=CONNECTION_FACE, connection_axis_local=(0.,0.,1.),
                dial_normal_local=(0.,-1.,0.), connection_tip_od=10.89125627,
                connection_minor_dia=BORE, case_diameter=53.594,
                overall_height=73.787, overall_depth=27.8372892)

@lru_cache(maxsize=1)
def _import_solids():
    from boostercad.geometry import step_reader
    wp = step_reader.import_step(str(ASSET))
    solids=step_reader.solids_of(wp)
    if len(solids)!=10: raise ValueError('Gauge asset differs from verified ten-solid source')
    return tuple(solids)


def build(params=None):
    import cadquery as cq
    out=[]
    for i,s in enumerate(_import_solids(),1):
        sh=s.translate(-cq.Vector(*CONNECTION_FACE)).rotate((0,0,0),(1,0,0),90)
        out.append((f'GaugeSolid_{i}',sh))
    return out


def nipple(p):
    from boostercad.geometry.cadutil import ring, hex_prism
    e=p['engagement']; L=p['L']; r=PIPE_SOCKET_RADIUS; b=TAP_BORE/2
    # Shoulder-to-shoulder middle; end spigots mate the existing smooth port proxies.
    return [('Nipple_DRAFT',ring(r,b,e).fuse(hex_prism(24,L-2*e,e,hole_d=TAP_BORE)).fuse(ring(r,b,e,L-e)).clean())]


def adapter(p):
    from boostercad.geometry.cadutil import ring,hex_prism,cylinder
    e=p['engagement']; L=p['L']; seat=p['gauge_engagement']; r=PIPE_SOCKET_RADIUS
    # Lower male spigot, upper female counterbore with open instrument passage.
    body=ring(r,BORE/2,e).fuse(hex_prism(ADAPTER_AF,L-e,e,hole_d=BORE))
    body=body.cut(cylinder(STEM_CLEARANCE_RADIUS,seat+.1,L-seat)).clean()
    return [('Adapter_DRAFT',body)]


def boss(part):
    import cadquery as cq
    import numpy as np
    from boostercad.geometry.cadutil import ring,cylinder,place
    p=part.params; r=p['saddle_od']/2; c=np.array(p['saddle_center']); a=np.array(p['saddle_axis']); n=np.array(part.axis)
    # origin at header axis, not at tangent; trim cylindrical outside of header.
    h=r+BOSS_HEIGHT
    sh=ring(BOSS_OD/2,TAP_BORE/2,h).cut(cylinder(PIPE_SOCKET_RADIUS,ENGAGEMENT+.1,h-ENGAGEMENT))
    sh=place(sh,part.origin,part.xdir,part.axis)
    cutter=cq.Solid.makeCylinder(r,BOSS_OD*2,cq.Vector(*(c-a*BOSS_OD)),cq.Vector(*a))
    return [('WeldBoss_DRAFT',sh.cut(cutter).clean())]


def color(name):
    # Source components remain separately named; approximate presentation colors only.
    import re
    m=re.search(r'GaugeSolid_(\d+)$',name)
    if not m: return (.65,.65,.67)
    i=int(m.group(1))
    return {1:(.12,.12,.13),2:(.16,.16,.17),3:(.18,.18,.19),4:(.12,.12,.13),5:(.73,.56,.25),6:(.96,.96,.95),7:(.09,.09,.1),8:(.4,.4,.42),9:(.11,.11,.12),10:(.18,.18,.19)}.get(i,(.55,.55,.57))


def opacity(name):
    # Measured front lens solid covers the dial; preserve its geometry, show through it.
    return .12 if name.endswith('GaugeSolid_1') else 1.0
