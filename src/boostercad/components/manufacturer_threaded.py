"""Manufacturer-dimensioned pipe fittings with genuine ISO 7-1 tapered screw surfaces.

Production component-library module. Every size and nominal feature below is taken from a cited manufacturer's table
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
HECO_R207_URL = 'https://www.heco.de/en/stainless-steel/threaded-fittings/fittings/pn-50-100/nipples/r-207.html'
HECO_R207_PDF = 'https://www.heco.de/webservice/downloads/product-sheet/7078/en/heco-product-sheet-7078-Stainless-steel-fittings-PN-50-100-nipples-R-207.pdf'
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
# HECO R.207 solid-machined hexagon nipple. Manufacturer table gives R, L, SW,
# l1 (threaded length at EACH end) and d (through-bore); source sheet p.1.
# Material 1.4404 / AISI 316L; tapered BSP R thread ISO 7-1.
HECO_R207 = {
    6: ('1/8',21.0,12.0,7.5,5.0,100),
    8: ('1/4',28.0,14.0,11.0,7.5,100),
    10:('3/8',29.0,19.0,11.5,10.0,100),
    15:('1/2',36.0,22.0,15.0,14.0,100),
    20:('3/4',41.0,30.0,16.5,19.0,100),
    25:('1',46.5,36.0,19.0,24.5,100),
    32:('1 1/4',54.0,46.0,21.5,32.0,64),
    40:('1 1/2',54.0,50.0,21.5,38.0,64),
    50:('2',65.5,65.0,25.8,50.0,64),
    65:('2 1/2',76.5,80.0,30.3,65.0,40),
    80:('3',85.0,90.0,33.5,76.0,40),
    100:('4',94.0,126.0,34.5,100.0,40),
}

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
NIPPLE_KINDS = ('Hex nipple — SS316L (NHP)', 'Barrel nipple — stainless (heco)', 'Hexagon nipple — HECO R.207')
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
    if family=='Pipe nipple' and kind==NIPPLE_KINDS[2]:return HECO_R207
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


def external_taper_thread(nominal:str, length:float, enforce_minimum:bool=True):
    """Create a real solid of ISO 7-1 R geometry with rounded Whitworth ridges.

    Orientation: small (exposed) end is Z=0, mating body junction Z=length.
    Crest/root *basic form* is built with explicit 55° tangential flanks and
    0.137278P rounded arcs. Pitch and gauge-plane diameter follow ISO7.
    Tolerances, gauging and incomplete-thread runout must still be inspected.
    """
    info=thread_data(nominal);pitch=info['pitch_mm'];h=info['profile_height_mm']
    r=info['crest_root_radius_mm'];g=info['gauge_length_mm'];major=info['gauge_major_mm']
    if enforce_minimum and length < ISO_MIN_THREADS[nominal] - .01:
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


def _thread_at_far_end(nominal,length,total,enforce_minimum=True):
    thread,info=external_taper_thread(nominal,length,enforce_minimum=enforce_minimum)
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
    if config.kind in (NIPPLE_KINDS[2], 'Hexagon nipple — HECO R.207'):
        nominal,L,af,thread_len,bore,pn=HECO_R207[config.dn]
        hex_len=L-2*thread_len
        if hex_len<=0: raise ValueError('HECO R.207 published length is inconsistent with its two thread lengths')
        left,thread=external_taper_thread(nominal,thread_len,enforce_minimum=False)
        right,_= _thread_at_far_end(nominal,thread_len,L,enforce_minimum=False)
        middle=_hex_across_flats(af,hex_len,thread_len)
        shape=left.fuse(middle).fuse(right)
        shape=shape.cut(cq.Solid.makeCylinder(bore/2,L+2,cq.Vector(0,0,-1))).clean()
        details={'source':HECO_R207_PDF,'manufacturer_page':HECO_R207_URL,
                 'supplier':'heco R.207 hexagon nipple','body_material':'EN 1.4404 / AISI 316L',
                 'sourced_dimensions':{'nominal':nominal,'L_mm':L,'SW_mm':af,
                    'thread_length_each_end_mm':thread_len,'bore_mm':bore,'PN_design_reference_bar':pn},
                 'mechanical_joint':'one-piece solid-machined male x male hex nipple',
                 'thread_specification':thread,
                 'geometry_status':'MANUFACTURER_DIMENSIONED_PARAMETRIC_DRAFT',
                 'verification_holds':['ISO 7-2 ring-gauge validation and vendor tolerance confirmation',
                    'Confirm G/R/Rp thread compatibility and sealing method at each mating female port',
                    'Confirm service pressure/temperature and material certificate']}
        return _checked_result({'HECO_R207_Hexagon_Nipple_R'+nominal.replace(' ','_'):shape},nominal,L,bore,details)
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


# ---------------------------------------------------------------------------
# Legacy generic hex nipple, completed as a real product:
# Livarna Titan ART.280 malleable cast-iron hexagon nipple, ISO 49 / EN 10242 N8,
# black (C) or hot-dip galvanised (P). Published a = overall length, s = hexagon
# across flats.  Source: https://livarna-titan.eu/en/project/280-iso-n8/
# Same lengths as Jinan Meide Fig.280 (BS EN 10242, ISO 7-1 R taper/taper).
# Thread length = ISO 7-1 useful thread length; bore derived (thread root at the
# small end minus an EN 10255 medium wall) because neither source publishes it.
EN10242_N8_URL = 'https://livarna-titan.eu/en/project/280-iso-n8/'
EN10242_N8 = {   # DN: (R size, a [mm], s AF [mm], derived wall [mm])
    10: ('3/8', 38, 22, 2.3), 15: ('1/2', 44, 27, 2.6), 20: ('3/4', 47, 32, 2.6),
    25: ('1', 53, 41, 3.2), 32: ('1 1/4', 57, 50, 3.2), 40: ('1 1/2', 59, 55, 3.2),
    50: ('2', 68, 70, 3.6), 65: ('2 1/2', 75, 85, 3.6), 80: ('3', 83, 100, 4.0),
    100: ('4', 95, 130, 4.5),
}
EN10242_FINISHES = ('Black malleable iron EN-GJMB-350-10', 'Hot-dip galvanised malleable iron EN-GJMB-350-10')


def en10242_n8_dimensions(dn):
    if int(dn) not in EN10242_N8:
        raise ValueError(f'ISO N8 / EN 10242 hexagon nipple: DN{dn} not published (DN10-DN100); interpolation is prohibited')
    nominal, a, af, wall = EN10242_N8[int(dn)]
    t = ISO_MIN_THREADS[nominal]
    info = thread_data(nominal)
    root_small = info['gauge_minor_mm'] - info['gauge_length_mm'] / 16
    return dict(nominal=nominal, L=float(a), af=float(af), thread_length=t, hex_length=a - 2 * t,
                bore=round(root_small - 2 * wall, 1))


def build_en10242_hex_nipple(dn, finish=EN10242_FINISHES[1]):
    d = en10242_n8_dimensions(dn)
    if d['hex_length'] <= 0: raise ValueError('ISO N8 length shorter than two ISO 7-1 thread lengths')
    left, thread = external_taper_thread(d['nominal'], d['thread_length'], enforce_minimum=False)
    right, _ = _thread_at_far_end(d['nominal'], d['thread_length'], d['L'], enforce_minimum=False)
    shape = left.fuse(_hex_across_flats(d['af'], d['hex_length'], d['thread_length'])).fuse(right)
    shape = shape.cut(cq.Solid.makeCylinder(d['bore'] / 2, d['L'] + 2, cq.Vector(0, 0, -1))).clean()
    details = {'source': EN10242_N8_URL, 'supplier': 'Livarna Titan ART.280 (ISO 49 N8 / EN 10242)',
               'body_material': finish, 'sourced_dimensions': {'nominal': d['nominal'], 'a_mm': d['L'], 's_AF_mm': d['af']},
               'derived_dimensions': {'thread_length_each_end_mm': d['thread_length'], 'bore_mm': d['bore']},
               'thread_specification': thread, 'pressure_reference': 'PN25 (EN 10242 malleable iron fittings, -20..300 C per supplier)',
               'verification_holds': ['ISO 7-2 thread gauging', 'Bore and thread length are derived, not published']}
    return _checked_result({'EN10242_N8_Hex_Nipple_R' + d['nominal'].replace(' ', '_'): shape}, d['nominal'], d['L'], d['bore'], details)


# ---------------------------------------------------------------------------
# NPT steel pipe nipple (Hongxin chart lengths) completed with ASME B1.20.1 basic
# thread dimensions and ASME B36.19M stainless schedule walls.
# B1.20.1 basic formulas (inch): E0 = D - (0.05 D + 1.1) p ; L2 = (0.80 D + 6.8) p ;
# thread height h = 0.8 p ; 60 deg flanks ; 1:16 diametral taper.
NPT_URL = 'https://www.asme.org/codes-standards/find-codes-standards/b1-20-1-pipe-threads-general-purpose-inch'
NPT_TPI = {'1/8': 27, '1/4': 18, '3/8': 18, '1/2': 14, '3/4': 14, '1': 11.5, '1 1/4': 11.5, '1 1/2': 11.5,
           '2': 11.5, '2 1/2': 8, '3': 8, '4': 8, '5': 8, '6': 8, '8': 8}
# ASME B36.19M / B36.10M wall thickness [mm]: (Sch 40S, Sch 80S)
NPT_WALLS = {'1/8': (1.73, 2.41), '1/4': (2.24, 3.02), '3/8': (2.31, 3.20), '1/2': (2.77, 3.73),
             '3/4': (2.87, 3.91), '1': (3.38, 4.55), '1 1/4': (3.56, 4.85), '1 1/2': (3.68, 5.08),
             '2': (3.91, 5.54), '2 1/2': (5.16, 7.01), '3': (5.49, 7.62), '4': (6.02, 8.56),
             '5': (6.55, 9.53), '6': (7.11, 10.97), '8': (8.18, 12.70)}
NPT_SCHEDULES = ('Sch 40S', 'Sch 80S')


def npt_thread_data(nps):
    if nps not in NPT_TPI: raise ValueError(f'NPT {nps}: not in ASME B1.20.1 table')
    from boostercad.core.manufacturer_redesign import exact_record
    D = exact_record('HONGXIN_NPT_NIPPLES', nps=nps)['pipe_od']['original_value']   # inch
    p = 1.0 / NPT_TPI[nps]
    E0 = D - (0.05 * D + 1.1) * p
    L2 = (0.80 * D + 6.8) * p
    return {'designation': f'{nps} NPT (ASME B1.20.1)', 'tpi': NPT_TPI[nps], 'pitch_mm': 25.4 * p,
            'E0_mm': 25.4 * E0, 'L2_mm': 25.4 * L2, 'thread_height_mm': 25.4 * 0.8 * p,
            'flank_angle_deg': 60, 'diametral_taper': '1:16', 'od_mm': 25.4 * D}


def npt_external_thread(nps, length):
    """Solid NPT external thread, small end at Z=0, truncated 60 degree form, 1:16 taper."""
    info = npt_thread_data(nps); p = info['pitch_mm']; h = info['thread_height_mm']
    root0 = info['E0_mm'] / 2 - h / 2
    e = 2 * p   # core extended past both ends, then trimmed: trim planes coinciding with cone ends made the fuse drop the ridge
    core = cq.Solid.makeCone(root0 - e / 32, root0 + (length + e) / 32, length + 2 * e, cq.Vector(0, 0, -e), cq.Vector(0, 0, 1))
    helix = cq.Wire.makeHelix(p, length, root0, angle=degrees(atan(1 / 32)))
    w = (p - 0.038 * p) / 2; f = 0.019 * p
    # 60 deg flanks continued 0.3 mm into the core so no ridge vertex lies on the tapered core surface
    # (coincident edges make the Boolean fuse drop the ridge); base kept < p/2 wide. Visible form is unchanged.
    sink = min(0.3, 0.1 * p); ws = min(w + sink * 0.57735, 0.495 * p)   # adjacent turns must not touch
    pts = [(root0 - sink, -ws), (root0 + h, -f), (root0 + h, f), (root0 - sink, ws)]
    ridge = cq.Workplane('XZ').polyline(pts).close().sweep(helix, isFrenet=True).val()
    ridged = core.fuse(ridge).intersect(cq.Solid.makeCylinder(info['od_mm'], length, cq.Vector(0, 0, 0)))
    bare = cq.Solid.makeCone(root0, root0 + length / 32, length)
    if len(ridged.Solids()) != 1 or not ridged.isValid() or ridged.Volume() <= bare.Volume() + 1:
        raise RuntimeError('NPT external thread modelling failed')
    return ridged.clean(), info


def build_npt_nipple(nps, length_mm=None, schedule=NPT_SCHEDULES[0], material='ASTM A312 TP316/316L'):
    from boostercad.core.manufacturer_redesign import exact_record
    rec = exact_record('HONGXIN_NPT_NIPPLES', nps=nps)
    allowed = [rec['close_length']['value_mm']] + [c['value_mm'] for c in rec['commercial_lengths']]
    L = float(length_mm or allowed[0])
    if not any(abs(L - a) < 0.01 for a in allowed):
        raise ValueError(f'NPT {nps} nipple: {L} mm is not a Hongxin catalogue length ({allowed})')
    info = npt_thread_data(nps); t = info['L2_mm']
    if L < 2 * t: raise ValueError(f'NPT {nps}: length {L} mm shorter than two effective threads ({2*t:.1f} mm)')
    wall = NPT_WALLS[nps][NPT_SCHEDULES.index(schedule)]
    od = info['od_mm']; bore = od - 2 * wall
    left, _ = npt_external_thread(nps, t)
    right = left.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, L))
    body = left.fuse(right)
    if L - 2 * t > 0.01:
        body = body.fuse(cq.Solid.makeCylinder(od / 2, L - 2 * t, cq.Vector(0, 0, t)))
    shape = body.cut(cq.Solid.makeCylinder(bore / 2, L + 2, cq.Vector(0, 0, -1))).clean()
    details = {'source': 'https://hxpipefittings.com/steel-pipe-nipple-chart01/', 'thread_source': NPT_URL,
               'supplier': 'Cangzhou Hongxin steel pipe nipple, NPT both ends', 'body_material': material,
               'sourced_dimensions': {'nps': nps, 'OD_mm': od, 'L_mm': L, 'tpi': info['tpi']},
               'standard_dimensions': {'E0_mm': round(info['E0_mm'], 3), 'L2_mm': round(t, 2), 'wall_mm': wall, 'schedule': schedule},
               'thread_specification': info,
               'verification_holds': ['NPT L1 ring/plug gauging', 'NPT is NOT interchangeable with BSP R/G threads']}
    return _checked_result({'NPT_Nipple_' + nps.replace(' ', '_'): shape}, nps, L, bore, details)
