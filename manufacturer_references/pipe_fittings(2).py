"""Manufacturer-dimensioned pipe fittings with genuine ISO 7-1 tapered screw surfaces.

Every size and nominal feature below is taken from a cited manufacturer's table
or ISO 7-1, not interpolated.  CAD thread geometry includes the 55 degree
Whitworth form, 1:16 diametral taper and rounded flanks.  This does *not*
substitute for ISO 7-2 ring-gauge inspection or qualify the finished component.

All solids in this module are self-contained, single-piece fittings.  In
particular, a nipple is NOT a union and does not require invented nuts/seals.
"""
from __future__ import annotations
from dataclasses import dataclass
from math import atan, cos, degrees, pi, radians, sin
import cadquery as cq

# Traceable manufacturer pages: URLs are included verbatim in exported reports.
NHP_URL = 'https://dhstainless.co.uk/products/bsp-threaded-fittings/bsp-nords-high-pressure/nhp-hex-nipple/'
HECO_URL = 'https://www.heco.de/cms/fileadmin/user_upload/Catalogue_threaded_fittings_EN_03.25_web.pdf'
HECO_PN_URL = 'https://www.heco.de/en/stainless-steel/threaded-fittings/fittings/pn-16-20-iso-4144/nipples/welding-nipples/en-10241.html'
ISO7_URL = 'https://www.iso.org/standard/20819.html'
THREAD_TABLE_URL = 'https://www.ring-plug-thread-gages.com/PDChart/BSPT-JIS-thread-data.html'

# Key: nominal inch label. Values: major diameter at ISO7 gauge plane, threads/inch,
# nominal gauge length. All values in mm except tpi.
# Standards crosschecked against ISO 7-1 Table 1 and gauge charts.
R_THREADS = {
    '1/8': (9.728,28,4.0), '1/4':(13.157,19,6.0),
    '3/8':(16.662,19,6.4), '1/2':(20.955,14,8.2),
    '3/4':(26.441,14,9.5), '1':(33.249,11,10.4),
    '1 1/4':(41.910,11,12.7), '1 1/2':(47.803,11,12.7),
    '2':(59.614,11,15.9), '2 1/2':(75.184,11,17.5),
    '3':(87.884,11,20.6), '4':(113.030,11,25.4),
}

# DH Stainless NHP hex nipple: DN : nominal, length L, thread engagement L1=L2,
# through-bore D, hex across flats. Design pressure by size also published.
NHP_HEX = {
    6: ('1/8',21,7.5,5,14,10), 8:('1/4',28,11,7.5,14,10),
    10:('3/8',29,11.5,10,19,10), 15:('1/2',36,15,14,22,10),
    20:('3/4',41,16.5,19,30,10), 25:('1',46.5,19,24.5,36,10),
    32:('1 1/4',54,21.5,32,46,6.4),40:('1 1/2',54,21.5,38,50,6.4),
    50:('2',65.5,25.8,50,65,6.4),65:('2 1/2',76.5,30.3,65,80,4),
    80:('3',85,33.5,76,90,4),
}

# Heco AN (one-side threaded welding nipple / male weld adapter):
# R, outside tube diameter D, tube wall s, total length L, external thread L1.
HECO_MALE_WELD = {
    6:('1/8',10.2,2.00,30,8),8:('1/4',13.5,2.35,30,11),
    10:('3/8',17.2,2.35,30,12),15:('1/2',21.3,2.65,35,15),
    20:('3/4',26.9,2.65,40,17),25:('1',33.7,3.25,40,20),
    32:('1 1/4',42.4,3.25,50,22),40:('1 1/2',48.3,3.25,50,22),
    50:('2',60.3,3.65,50,26),65:('2 1/2',76.1,3.65,60,28),
    80:('3',88.9,4.05,65,35),100:('4',114.3,4.0,80,42),
}
# Heco DN (both ends threaded, without hex): R, total L, thread length L1 each,
# outside tube OD D and wall s. This is a distinct nipple from NHP hex type.
HECO_BARREL = {
    6:('1/8',40,8,10.2,2.00),8:('1/4',40,11,13.5,2.35),
    10:('3/8',40,12,17.2,2.35),15:('1/2',60,15,21.3,2.65),
    20:('3/4',60,17,26.9,2.65),25:('1',60,20,33.7,3.25),
    32:('1 1/4',80,22,42.4,3.25),40:('1 1/2',80,22,48.3,3.25),
    50:('2',100,26,60.3,3.65),65:('2 1/2',100,28,76.1,3.65),
    80:('3',120,35,88.9,4.05),100:('4',120,42,114.3,4.0),
}
# ISO 7-1 Table 1 minimum useful male thread lengths (rounded up) including fitting allowance.
ISO_MIN_THREADS = {
    '1/8':6.5,'1/4':9.7,'3/8':10.1,'1/2':13.2,'3/4':14.5,
    '1':16.8,'1 1/4':19.1,'1 1/2':19.1,'2':23.4,
    '2 1/2':26.7,'3':29.8,'4':35.8,
}
NIPPLE_KINDS = ('Hex nipple — SS316L (NHP)', 'Barrel nipple — stainless (heco)')
ADAPTER_KINDS = ('Male weld adapter — stainless (heco)',)

@dataclass(frozen=True)
class FittingConfig:
    family: str
    kind: str
    dn: int
    material: str = 'EN 1.4404 (316L)'

    def validate(self):
        table = catalog_for(self.family, self.kind)
        if self.dn not in table:
            raise ValueError(f'DN{self.dn} not in the manufacturer catalog for {self.kind}; interpolation is prohibited')
        allowed = ('EN 1.4307 (304L)','EN 1.4404 (316L)','EN 1.4571 (316Ti)') if self.kind.startswith(('Barrel nipple','Male weld')) else (
            'EN 1.4404 (316L)',)
        if self.material not in allowed:
            raise ValueError(f'{self.kind} does not have source-backed material {self.material}. Allowed: {allowed}')
        return self


def catalog_for(family:str, kind:str):
    if family=='Pipe nipple' and kind==NIPPLE_KINDS[0]:return NHP_HEX
    if family=='Pipe nipple' and kind==NIPPLE_KINDS[1]:return HECO_BARREL
    if family=='Male adapter' and kind==ADAPTER_KINDS[0]:return HECO_MALE_WELD
    raise ValueError(f'Unknown fitting type {family} / {kind}')


def thread_data(nominal:str):
    major,tpi,gauge=R_THREADS[nominal]
    pitch=25.4/tpi
    profile_height=0.640327*pitch
    crest_radius=0.137278*pitch
    return {'designation':f'ISO 7-1 R {nominal}', 'gauge_major_mm':major,
            'gauge_minor_mm':major-2*profile_height, 'tpi':tpi,'pitch_mm':pitch,
            'gauge_length_mm':gauge, 'flank_angle_deg':55,
            'diametral_taper':'1:16', 'profile_height_mm':profile_height,
            'crest_root_radius_mm':crest_radius}


def external_taper_thread(nominal:str, length:float):
    """Create a real solid of ISO 7-1 R geometry with rounded Whitworth ridges.

    Orientation: small (exposed) end is Z=0, mating body junction Z=length.
    Crest/root *basic form* is built with explicit 55° tangential flanks and
    0.137278P rounded arcs. Pitch and gauge-plane diameter follow ISO7.
    Tolerances, gauging and incomplete-thread runout must still be inspected.
    """
    info=thread_data(nominal);pitch=info['pitch_mm'];h=info['profile_height_mm']
    r=info['crest_root_radius_mm'];g=info['gauge_length_mm'];major=info['gauge_major_mm']
    if length < ISO_MIN_THREADS[nominal] - .01:
        raise ValueError(f'Catalog external thread {nominal} shorter than ISO 7-1 useful minimum')
    # 1:16 is DIAMETRAL taper; along radius that is dz/32.
    root0=(major-2*h-g/16)/2
    if root0<=0:raise ValueError('Invalid referenced thread dimensions')
    root1=root0+length/32
    core=cq.Solid.makeCone(root0,root1,length,cq.Vector(0,0,0),cq.Vector(0,0,1))
    helix=cq.Wire.makeHelix(pitch,length,root0,
                            angle=degrees(atan(1/32)))
    # Rounded tip/root using exact ISO profile constants, with straight
    # tangential 55-degree flanks. The ridge is slightly embedded in the core.
    A=radians(62.5)
    points=[(root0-.10,-.497*pitch),
            (root0+r*(1-cos(A)),-pitch/2+r*sin(A)),
            (root0+h-r*(1-cos(A)),-r*sin(A))]
    for i in range(1,8):
        theta=-A+(2*A*i/8)
        points.append((root0+h-r+r*cos(theta),r*sin(theta)))
    points.extend([(root0+h-r*(1-cos(A)),r*sin(A)),
                   (root0+r*(1-cos(A)),pitch/2-r*sin(A)),
                   (root0-.10,.497*pitch)])
    ridge=cq.Workplane('XZ').polyline(points).close().sweep(helix,isFrenet=True).val()
    # Ends are faced to the stated manufacturer's length, with the first and
    # final turns truncated by facing as happens on physical threaded fittings.
    limit=cq.Solid.makeCylinder(major,length,cq.Vector(0,0,0))
    ridged=core.fuse(ridge.intersect(limit))
    if len(ridged.Solids())!=1 or not ridged.isValid():
        raise RuntimeError('ISO 7-1 external thread modeling failed')
    # A clean thread must demonstrably add helical material, not smooth shading.
    if ridged.Volume() <= core.Volume()+1:
        raise RuntimeError('No helical ridge was formed')
    return ridged.clean(),info


def _ring(ro,ri,height,z=0):
    if not ro>ri>0 or height<=0:raise ValueError('Invalid sourced ring geometry')
    return cq.Solid.makeCylinder(ro,height,cq.Vector(0,0,z)).cut(
        cq.Solid.makeCylinder(ri,height+2,cq.Vector(0,0,z-1)))


def _hex_across_flats(af,length,z):
    return cq.Workplane('XY').polygon(6,af/cos(pi/6)).extrude(length).val().translate((0,0,z))


def _thread_at_far_end(nominal,length,total):
    thread,info=external_taper_thread(nominal,length)
    return thread.rotate((0,0,0),(1,0,0),180).translate((0,0,total)),info


def _checked_result(parts,nominal,overall,through_bore,details):
    for name,shape in parts.items():
        if not shape.isValid() or len(shape.Solids())!=1 or shape.Volume()<=0:
            raise RuntimeError(f'Non-solid or invalid component: {name}')
        bbox=shape.BoundingBox()
        if abs(bbox.zmin)>0.02 or abs(bbox.zmax-overall)>0.02:
            raise RuntimeError(f'Manufacturer length mismatch: {name} {bbox.zmin:.3f} .. {bbox.zmax:.3f}')
    details.update({'overall_length_mm':overall,'bore_mm':through_bore,
                    'real_helical_external_threads':True,
                    'thread_nominal':f'R {nominal}',
                    'engineering_qualification':'CAD GEOMETRY ONLY — pressure / thread gauge / weld qualification outstanding'})
    return parts,details


def build_fitting(config:FittingConfig):
    config.validate()
    if config.kind==NIPPLE_KINDS[0]:
        nominal,L,thread_len,bore,af,p_mpa=NHP_HEX[config.dn]
        hex_len=L-2*thread_len
        if hex_len<=0:raise ValueError('Published nipple length inconsistent')
        left,thread=external_taper_thread(nominal,thread_len)
        right,_=_thread_at_far_end(nominal,thread_len,L)
        mid=_hex_across_flats(af,hex_len,thread_len)
        shape=left.fuse(mid).fuse(right)
        shape=shape.cut(cq.Solid.makeCylinder(bore/2,L+2,cq.Vector(0,0,-1))).clean()
        details={'source':NHP_URL,'supplier':'DH Stainless / NHP',
                 'body_material':config.material,'sourced_dimensions':{
                    'nominal':nominal,'L_mm':L,'L1_L2_mm':thread_len,
                    'AF_mm':af,'bore_mm':bore,'design_pressure_MPa_reference':p_mpa},
                 'mechanical_joint':'one-piece male x male hex nipple; no union nut',
                 'thread_specification':thread,
                 'verification_holds':['ISO7-2 ring-gauge thread validation',
                 'Manufacturer size-specific surface finish and thread tolerances',
                 'Verify material certificate and service temperature pressure limits']}
        return _checked_result({'Hex_Nipple_R'+nominal.replace(' ','_'):shape},nominal,L,bore,details)
    if config.kind==NIPPLE_KINDS[1]:
        nominal,L,t,od,wall=HECO_BARREL[config.dn]
        core_d=od-2*wall
        if core_d<=0 or L<=2*t:raise ValueError('Source dimensions invalid')
        left,thread=external_taper_thread(nominal,t)
        right,_=_thread_at_far_end(nominal,t,L)
        middle=cq.Solid.makeCylinder(od/2,L-2*t,cq.Vector(0,0,t))
        shape=left.fuse(middle).fuse(right).cut(
            cq.Solid.makeCylinder(core_d/2,L+2,cq.Vector(0,0,-1))).clean()
        details={'source':HECO_URL,'supplier':'heco DN barrel nipple EN 10241',
                 'body_material':config.material,'sourced_dimensions':{
                     'nominal':nominal,'L_mm':L,'L1_L2_mm':t,'OD_mm':od,'wall_mm':wall,
                     'bore_from_OD_minus_2wall_mm':core_d},
                 'mechanical_joint':'one-piece male x male barrel nipple; no union nut',
                 'thread_specification':thread,
                 'verification_holds':['Thread gauge and runout inspection',
                  'Welded-pipe nipple pressure-temperature certification']}
        return _checked_result({'Barrel_Nipple_R'+nominal.replace(' ','_'):shape},nominal,L,core_d,details)
    if config.kind==ADAPTER_KINDS[0]:
        nominal,od,wall,L,tl=HECO_MALE_WELD[config.dn]
        bore=od-2*wall
        straight=cq.Solid.makeCylinder(od/2,L-tl)
        far,thread=_thread_at_far_end(nominal,tl,L)
        shape=straight.fuse(far).cut(
            cq.Solid.makeCylinder(bore/2,L+2,cq.Vector(0,0,-1))).clean()
        details={'source':HECO_URL,'manufacturer_page':HECO_PN_URL,'supplier':'heco AN welding nipple EN10241',
                 'body_material':config.material,'sourced_dimensions':{
                   'nominal':nominal,'L_mm':L,'thread_L1_mm':tl,'OD_mm':od,
                   'wall_mm':wall,'through_bore_OD_minus_2wall_mm':bore},
                 'mechanical_joint':'one-piece external tapered male R x plain tubular weld end',
                 'thread_specification':thread,
                 'verification_holds':['Thread gauging ISO 7-2',
                 'Weld end preparation, weld procedure and joint examination',
                 'Pressure-temperature qualification of installed weld and fitting']}
        return _checked_result({'Male_Weld_Adapter_R'+nominal.replace(' ','_'):shape},nominal,L,bore,details)
    raise AssertionError('Unreachable variant')
