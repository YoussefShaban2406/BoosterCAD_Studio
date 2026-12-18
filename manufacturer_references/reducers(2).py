"""Source-led reducer library: welded concentric/eccentric and NPT hex reducers.

Manufacturer sizes and dimensions are explicitly enumerated, not scaled.
A standard-defined *envelope* is not a pressure-certified or manufacturer-identical part.
Butt-weld reducer transition profiles are geometric interpolations between the
standard-specified ends (not controlled proprietary forming/knuckle drawings).
NPT profile is modeled geometrically but has not been verified using certified gauges.
"""
from __future__ import annotations
from dataclasses import dataclass
from math import atan, cos, degrees, pi, radians, sin, tan
import cadquery as cq

REDUCER_KINDS = (
    'Concentric reducer — butt-weld',
    'Eccentric reducer — butt-weld',
    'Hex reducing bushing — NPT male/female',
)
ASME_B169_URL = 'https://www.zickwolff.de/wissen/en/buttweld-fittings-asme-b16-9/reducers/'
ASME_DIM_URL = 'https://www.leraccordement.com/en/dimensions/reducers.html'
ASME_PIPE_URL = 'https://www.fluidnetworkstudio.com/reference/pipe-schedule-dimensions'
ASME_BEVEL_URL = 'https://www.zickwolff.de/wissen/en/standards/asme-astm/asme-b16-25/'
PHOENIX_BUSH_URL = 'https://phoenixforge.com/catalogs/camco%20catalog.pdf'
NPT_SOURCE_URL = 'https://trisip.com/technical-data/'

# NPS to DN/OD/wall: ASME B36.10M Sch40 and B36.19M Sch10S, values mm.
# Re-checked against B36.10M/B36.19M published size tables.
PIPE = {
    15:('1/2',21.3,2.77,2.11),20:('3/4',26.7,2.87,2.11),
    25:('1',33.4,3.38,2.77),32:('1 1/4',42.2,3.56,2.77),
    40:('1 1/2',48.3,3.68,2.77),50:('2',60.3,3.91,2.77),
    65:('2 1/2',73.0,5.16,3.05),80:('3',88.9,5.49,3.05),
    100:('4',114.3,6.02,3.05),125:('5',141.3,6.55,3.40),
    150:('6',168.3,7.11,3.40),200:('8',219.1,8.18,3.76),
}
# ASME B16.9 Table 6.1-11 end-to-end H by *large* end (mm).
B169_H = {20:38,25:51,32:51,40:64,50:76,65:89,80:89,100:102,125:127,150:140,200:152}
# Only published pairings are offered in the app, not all mathematical combinations.
B169_PAIRS = {
    20:(15,), 25:(20,15), 32:(25,20,15), 40:(32,25,20,15),
    50:(40,32,25,20), 65:(50,40,32,25), 80:(65,50,40,32),
    100:(80,65,50,40), 125:(100,80,65),
    150:(125,100,80,65), 200:(150,125,100,80),
}
BW_MATERIALS = ('ASTM A234 WPB carbon steel','ASTM A403 WP304L','ASTM A403 WP316L')
BW_SCHEDULES = ('Sch40 / Sch40S','Sch10S')
BUSH_MATERIALS = ('ASTM A182 F304L','ASTM A182 F316L')

# Phoenix Forge CAMCO CAT 298 p.13 high pressure stainless threaded hex bushings.
# (male NPS, female NPS): A total axial length, B AF hex, C axial hex height [inch].
# Both thread systems are NPT (NOT BSP); the published pair must exist.
BUSH_INCH = {
    ('1/4','1/8'):(.44,.62,.12),
    ('3/8','1/8'):(.50,.69,.16),('3/8','1/4'):(.50,.69,.16),
    ('1/2','1/8'):(.56,.88,.19),('1/2','1/4'):(.56,.88,.19),('1/2','3/8'):(.56,.88,.19),
    ('3/4','1/4'):(.62,1.06,.22),('3/4','3/8'):(.62,1.06,.22),('3/4','1/2'):(.62,1.06,.22),
    ('1','1/2'):(.75,1.38,.25),('1','3/4'):(.75,1.38,.25),
    ('1 1/4','3/4'):(.81,1.75,.28),('1 1/4','1'):(.81,1.75,.28),
}
NPT_TO_DN = {'1/8':6,'1/4':8,'3/8':10,'1/2':15,'3/4':20,'1':25,'1 1/4':32}
DN_TO_NPT={v:k for k,v in NPT_TO_DN.items()}
BUSH_PAIRS={(NPT_TO_DN[a],NPT_TO_DN[b]):v for (a,b),v in BUSH_INCH.items()}

# ASME B1.20.1 / published thread tables; E0 external pitch dia at small end,
# E1 female pitch dia at gauge (large) end, L1 hand-tight engagement in inches.
NPT_TABLE={
    '1/8':(27,.36351,.37360,.1615), '1/4':(18,.47739,.49163,.2278),
    '3/8':(18,.61201,.62701,.2400), '1/2':(14,.75843,.77843,.3200),
    '3/4':(14,.96768,.98887,.3390), '1':(11.5,1.21363,1.23863,.4000),
    '1 1/4':(11.5,1.55713,1.58338,.4200),
}

@dataclass(frozen=True)
class ReducerConfiguration:
    kind: str = REDUCER_KINDS[0]
    large_dn: int = 80
    small_dn: int = 50
    material: str = 'ASTM A403 WP316L'
    schedule: str = 'Sch40 / Sch40S'
    flat_side: str = 'Flat top'

    def validate(self):
        if self.kind not in REDUCER_KINDS:raise ValueError('Unknown reducer construction type')
        pairs=BUSH_PAIRS if self.kind==REDUCER_KINDS[2] else {(a,b):True for a,bb in B169_PAIRS.items() for b in bb}
        if (self.large_dn,self.small_dn) not in pairs:
            raise ValueError(f'DN{self.large_dn} × DN{self.small_dn} is not an enumerated source-backed reducer size')
        if self.kind==REDUCER_KINDS[2]:
            if self.material not in BUSH_MATERIALS:
                raise ValueError('NPT bushing requires ASTM A182 F304L or F316L (Phoenix Forge source)')
        else:
            if self.material not in BW_MATERIALS:raise ValueError('Unsupported butt-weld reducer material')
            if self.schedule not in BW_SCHEDULES:raise ValueError('Unsupported pipe schedule')
            if self.schedule=='Sch10S' and self.material==BW_MATERIALS[0]:
                raise ValueError('Sch10S is stainless ASME B36.19M; carbon steel option requires Sch40')
            if self.flat_side not in ('Flat top','Flat bottom'):
                raise ValueError('Eccentric orientation must be Flat top or Flat bottom')
        return self


def _loft(sections):
    wp=cq.Workplane('XY');last=0.0;first=True
    for z,cx,ro in sections:
        if first:
            wp=wp.center(cx,0).circle(ro);last=z;first=False
        else:
            wp=wp.workplane(offset=z-last).center(cx-prev_x,0).circle(ro);last=z
        prev_x=cx
    return wp.loft(ruled=True,combine=False).val()


def _bw(cfg):
    big=PIPE[cfg.large_dn];sm=PIPE[cfg.small_dn]
    H=B169_H[cfg.large_dn]
    large_od,small_od=big[1],sm[1]
    index=3 if cfg.schedule=='Sch10S' else 2
    tl,ts=big[index],sm[index]
    if not (0<tl<large_od/2 and 0<ts<small_od/2):raise ValueError('Invalid pipe wall dimensions')
    e=(large_od-small_od)/2 if cfg.kind==REDUCER_KINDS[1] else 0.0
    if cfg.kind==REDUCER_KINDS[1] and cfg.flat_side=='Flat top':e=-e
    # Profile centres: +X flat bottom, -X flat top (the opposite tangent stays straight).
    tip=1.6 # ASME B16.25 standard single-V nominal root land for applicable wall thickness.
    cutoff=3.0 if cfg.material!=BW_MATERIALS[0] else 5.0
    bevel_l=(tl-tip)/tan(radians(37.5)) if tl>=cutoff and tl>tip else 0.0
    bevel_s=(ts-tip)/tan(radians(37.5)) if ts>=cutoff and ts>tip else 0.0
    if bevel_l+bevel_s>=.5*H:raise ValueError('Bevels exceed fitting length; source dimensions inconsistent')
    # Outer end profiles: standard OD is found just behind each weld-end bevel.
    outer_sections=[(0,0,(large_od/2)-(tl-tip if bevel_l else 0))]
    if bevel_l:outer_sections.append((bevel_l, e*bevel_l/H, large_od/2))
    if bevel_s:outer_sections.append((H-bevel_s,e*(H-bevel_s)/H,small_od/2))
    outer_sections.append((H,e,small_od/2-(ts-tip if bevel_s else 0)))
    # Interior through bore transitions between standard pipe IDs; sidewall outside the
    # end profiles is a *derived linear envelope*, not source-controlled factory forming.
    inner_sections=[(0,0,large_od/2-tl),(H,e,small_od/2-ts)]
    # To preserve end plane bore, make an oversized cutter with extrapolated bore.
    inside=_loft(inner_sections)
    outer=_loft(outer_sections)
    result=outer.cut(inside).clean()
    if len(result.Solids())!=1 or not result.isValid():
        # OCC coincident end faces may cause a failed cut; extend the inner bore.
        ext=[(-.1,-e*.1/H,large_od/2-tl+(large_od/2-tl-small_od/2+ts)*.1/H),
             (H+.1,e*(H+.1)/H,small_od/2-ts-(large_od/2-tl-small_od/2+ts)*.1/H)]
        result=outer.cut(_loft(ext)).clean()
    if len(result.Solids())!=1 or not result.isValid() or result.Volume()<=0:
        raise RuntimeError('Reducer failed to generate single closed solid')
    parameters={'reference_dimensions_mm':{'large_OD':large_od,'small_OD':small_od,'H':H,
      'large_wall':tl,'small_wall':ts,'large_ID':large_od-2*tl,'small_ID':small_od-2*ts,
      'centre_offset':e,'large_bevel_axial':bevel_l,'small_bevel_axial':bevel_s},
      'DN_large':cfg.large_dn,'DN_small':cfg.small_dn,'selected_schedule':cfg.schedule,
      'material':cfg.material,'source':ASME_B169_URL,'dimension_source':ASME_DIM_URL,
      'pipe_source':ASME_PIPE_URL,'end_preparation_source':ASME_BEVEL_URL,
      'threads': 'NONE — butt-weld ends must remain unthreaded',
      'verification_holds':['Straight-sided interpolation of formed body: knuckle radii / pressure thickness not verified',
      'ASME B16.9 pressure-equivalence and tolerances require a qualified manufacturer',
      'ASME B16.25 bevel is nominal; weld procedure and matching pipe schedule remain to be verified',
      'PN16 application rating must be verified for the actual material, temperature and manufacturing process'],
      'geometry_kind': 'BODY ENVELOPE ONLY — not manufacturer-accurate formed knuckle profile'}
    prefix='Concentric' if cfg.kind==REDUCER_KINDS[0] else 'Eccentric'
    return {f'{prefix}_BW_Reducer_DN{cfg.large_dn}x{cfg.small_dn}':result},parameters


def _npt_params(nps):
    tpi,e0,e1,l1=NPT_TABLE[nps]
    p=25.4/tpi
    return {'nominal':nps,'tpi':tpi,'pitch_mm':p,'E0_mm':e0*25.4,
            'E1_mm':e1*25.4,'L1_mm':l1*25.4,'taper_diametral':1/16,'included_angle':60,
            'approx_radial_depth_mm':.8*p}


def _male_thread(nps, length):
    t=_npt_params(nps);p=t['pitch_mm'];h=t['approx_radial_depth_mm'];E0=t['E0_mm']
    # A real helical profile; *basic thread form* only (not a gauged fit).
    root=(E0-h)/2
    core=cq.Solid.makeCone(root,root+length/32,length)
    wire=cq.Wire.makeHelix(p,length,root,angle=degrees(atan(1/32)))
    ridge=cq.Workplane('XZ').polyline([
        (root-h-.15,-.48*p),(root+h,-.04*p),(root+h,.04*p),(root-h-.15,.48*p)
    ]).close().sweep(wire,isFrenet=True).val()
    shape=core.fuse(ridge.intersect(cq.Solid.makeCylinder(E0+length,length))).clean()
    if len(shape.Solids())!=1 or not shape.isValid() or shape.Volume()<=core.Volume():
        raise RuntimeError('Male NPT helical ridge was not formed')
    return shape,t


def _female_cutter(nps, depth, start_z):
    t=_npt_params(nps);p=t['pitch_mm'];h=t['approx_radial_depth_mm'];e1=t['E1_mm'];
    # At entry (start_z) female taper has larger pitch diameter; decreases inward.
    # Reverse the local Z axis to make the cutter advance inward from the top face.
    minor=(e1-h)/2
    bore=cq.Solid.makeCone(minor,minor-depth/32,depth)
    helix=cq.Wire.makeHelix(p,depth,minor,angle=-degrees(atan(1/32)))
    embed=.10 if nps in ('1/8','3/8') else h+.15
    groove=cq.Workplane('XZ').polyline([
        (minor-embed,-.49*p),(minor+h,-.04*p),(minor+h,.04*p),(minor-embed,.49*p)
    ]).close().sweep(helix,isFrenet=True).val()
    groove=groove.intersect(cq.Solid.makeCylinder(e1+depth,depth))
    tool=bore.fuse(groove).clean()
    if not tool.isValid():raise RuntimeError('Female helical NPT tool failed')
    return tool.rotate((0,0,0),(1,0,0),180).translate((0,0,start_z)),t


def _bush(cfg):
    a=DN_TO_NPT[cfg.large_dn];b=DN_TO_NPT[cfg.small_dn]
    inch_A,inch_B,inch_C=BUSH_INCH[(a,b)]
    A,B,C=[v*25.4 for v in (inch_A,inch_B,inch_C)]
    stem_len=A-C
    male,t1=_male_thread(a,stem_len)
    hex_head=cq.Workplane('XY').polygon(6,B/cos(pi/6)).extrude(C).val().translate((0,0,stem_len))
    body=male.fuse(hex_head).clean()
    # Full-depth female thread is limited to published standard hand-tight L1.
    female_depth=t2_depth=_npt_params(b)['L1_mm']
    if female_depth >= A:raise ValueError('Female NPT L1 exceeds catalog bushing length')
    tool,t2=_female_cutter(b,female_depth,A)
    # The main through bore is the female nominal minor diameter and transitions to
    # the smaller available internal channel inside the wall. This path is a derived
    # clearance envelope, NOT a catalogled manufacturer dimension.
    minor=(t2['E1_mm']-t2['approx_radial_depth_mm'])/2
    bore=cq.Solid.makeCylinder(minor,A+2,cq.Vector(0,0,-1))
    untapped=body.cut(bore).clean()
    finished=untapped.cut(tool).clean()
    if untapped.Volume()-finished.Volume()<=5.0:
        raise RuntimeError('Required female helical NPT thread was not cut into the reducer')
    if not finished.isValid() or len(finished.Solids())!=1 or finished.Volume()<=0:
        raise RuntimeError('Threaded reducer did not produce a single valid solid')
    parameters={'DN_large':cfg.large_dn,'DN_small':cfg.small_dn,
      'catalog_number':f'Phoenix CAMCO {a} x {b}',
      'A_overall_length_mm':A,'B_hex_AF_mm':B,'C_hex_height_mm':C,
      'male_NPT':t1,'female_NPT':t2,'female_helix_modelled':True,
      'male_helix_modelled':True,'source':PHOENIX_BUSH_URL,
      'thread_source':NPT_SOURCE_URL,'material':cfg.material,
      'geometry_kind':'BASIC THREAD MODEL — not gauged / not manufacturer exact internal clearance',
      'verification_holds':['The inner transition bore is calculated, not published in Phoenix CAMCO table',
      'B1.20.1 L1 pitch / truncation / allowance and NPT ring/plug gauge checks are not performed',
      'The catalog does not establish PN16 service certification for this CAD reconstruction',
      'Do not manufacture without checking wall ligament, full thread engagement, and pressure resistance']}
    return {f'NPT_Hex_Bushing_{a.replace(" ","")}_to_{b.replace(" ","")}':finished},parameters


def build_reducer(cfg:ReducerConfiguration):
    cfg.validate()
    return _bush(cfg) if cfg.kind==REDUCER_KINDS[2] else _bw(cfg)
