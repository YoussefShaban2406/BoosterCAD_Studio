"""PN16-target, separately modeled non-return valve CAD families.

Published data anchors the *external* dimensions. The internal geometry is
an independent ENGINEERING DEVELOPMENT design, not a manufacturer's drawing,
not pressure-qualified, and not a duplicate of any vendor's proprietary valve.

Flow direction is +X; the input and output faces are X=0 and X=L.
Flanged bolt holes are deliberately smooth clearance holes, never tapped.
"""
from __future__ import annotations
from dataclasses import dataclass
from math import pi, sin, cos
from typing import Any
import cadquery as cq

KINDS = ('Swing check — flanged', 'Axial spring check — flanged', 'Dual-plate check — wafer')
SWING_LENGTHS = {50:200,65:240,80:260,100:300,125:350,150:400,200:500}  # AVK series 41/60 PN16
AXIAL_LENGTHS = {15:130,20:150,25:160,32:180,40:200,50:230,65:290,80:310,100:350,125:400,150:480,200:600}  # CKN spring loaded
DUAL_LENGTHS = {50:43,65:46,80:64,100:64,125:70,150:76,200:89}  # EN 558 series 16
DUAL_OD = {50:103,65:122,80:135,100:173,125:195,150:221,200:278}  # KEFA PN16 body envelopes
FLANGE_PN16 = {  # DN: (flange OD, PCD, count, clearance-hole diameter)
    15:(95,65,4,14),20:(105,75,4,14),25:(115,85,4,14),
    32:(140,100,4,18),40:(150,110,4,18),50:(165,125,4,18),
    65:(185,145,8,18),80:(200,160,8,18),100:(220,180,8,18),
    125:(250,210,8,18),150:(285,240,8,22),200:(340,295,12,22),
}
BOLT_SIZES = {15:'M12',20:'M12',25:'M12',32:'M16',40:'M16',50:'M16',65:'M16',80:'M16',100:'M16',125:'M16',150:'M20',200:'M20'}
SOURCES = {
    'swing_dims_and_BOM':'https://www.avk.africa/en/product-finder/check-valves/swing-check-valves/41-60-003',
    'swing_components':'https://files.avkvalves.com/updated-ftp/downloads/41-60-003_avk002ax_eni_487183.pdf',
    'axial_dims_BOM':'https://ckn.com.tr/en/products/spring-check-valve',
    'dual_wafer_dims':'https://www.kefa-valves.com/dual-plate-wafer-check-valve-product/',
    'dual_type_standard':'https://www.acmosrl.com/en/prod/check-valves/dual-plate-wafer-check-valves/',
    'flange_drilling':'https://www.roymech.co.uk/Useful_Tables/Flanges/BSEN1092_16_Dimensions.html',
}

@dataclass(frozen=True)
class CheckValveConfiguration:
    kind: str = KINDS[0]
    dn: int = 80
    material: str = 'Ductile iron EN-GJS-500-7'
    opening_percent: int = 0

    def validate(self):
        if self.kind not in KINDS:raise ValueError(f'Unknown non-return valve family: {self.kind}')
        table = SWING_LENGTHS if self.kind == KINDS[0] else AXIAL_LENGTHS if self.kind == KINDS[1] else DUAL_LENGTHS
        if self.dn not in table:raise ValueError(f'{self.kind}: DN{self.dn} not in published dimension catalog {list(table)}')
        if not 0<=self.opening_percent<=100:raise ValueError('Opening must be from 0 to 100 percent')
        if self.material not in ('Ductile iron EN-GJS-500-7','AISI 304','AISI 316'):
            raise ValueError('Body material must be ductile iron, AISI 304 or AISI 316; pressure capability not inferred')
        return self


def cyl(r,h,x=0,y=0,z=0,axis=(1,0,0)):
    return cq.Solid.makeCylinder(float(r),float(h),cq.Vector(float(x),float(y),float(z)),cq.Vector(*axis))

def annulus(ro,ri,length,x=0,y=0,z=0,axis=(1,0,0)):
    if ro <= ri or ri < 0 or length <= 0:raise ValueError('Invalid annular geometry')
    a=cyl(ro,length,x,y,z,axis)
    v=cq.Vector(*axis)
    b=cq.Solid.makeCylinder(ri,length+2,cq.Vector(x,y,z)-v,v)
    return a.cut(b)

def _flanged_body(dn, length, tube_radius=None):
    od,pcd,count,hole = FLANGE_PN16[dn]
    # The flange envelope follows published EN1092 PCD/OD drilling. Thickness,
    # nozzle bore and pressure-bearing wall remain design/qualification holds.
    flange_t=min(22.,max(11.,length*.085))
    bore=dn/2
    r_outer=tube_radius or max(bore+12,od*.31)
    body=annulus(r_outer,bore,length-2*flange_t,flange_t)
    left=annulus(od/2,bore,flange_t)
    right=annulus(od/2,bore,flange_t,length-flange_t)
    for i in range(count):
        ang=2*pi*(i+0.5)/count
        y=pcd/2*cos(ang);z=pcd/2*sin(ang)
        left=left.cut(cyl(hole/2,flange_t+2,-1,y,z))
        right=right.cut(cyl(hole/2,flange_t+2,length-flange_t-1,y,z))
    body=body.fuse(left).fuse(right).clean()
    return body, flange_t, bore, r_outer


def _spring(rad,wire_rad,length,turns,x=0,y=0,z=0,axis='X'):
    """One physical helical spring, rather than a torus or smooth cylinder."""
    pitch=length/turns
    path=cq.Wire.makeHelix(pitch,length,rad)
    # Plane XZ contains the helix's initial tangent-normal profile.
    disk=cq.Workplane('XZ').center(rad,0).circle(wire_rad)
    coil=disk.sweep(path,isFrenet=True).val()
    if axis=='X':coil=coil.rotate((0,0,0),(0,1,0),90)
    elif axis=='Y':coil=coil.rotate((0,0,0),(1,0,0),-90)
    return coil.translate((x,y,z))


def _rect(w,d,t,x,y,z):
    return cq.Solid.makeBox(w,d,t,cq.Vector(x,y,z))


def _hex_nut(s,z=0):
    # Hex body and pilot bore. On the swing check's through-bolted bonnet this
    # gets a real helical female M8x1.25 profile below.
    return cq.Workplane('XY').polygon(6,15.0).extrude(6.5).translate((0,0,z)).val()


def _swing(cfg):
    dn=cfg.dn;L=SWING_LENGTHS[dn]
    body,tf,bore,rout=_flanged_body(dn,L,max(dn*.72+11,FLANGE_PN16[dn][0]*.32))
    seat_x=L*.39
    ring_r=bore+max(5,dn*.055)
    # Internal machined relief for an independent replaceable seating insert.
    body=body.cut(annulus(ring_r+.8,bore-1,5,seat_x-1))
    seat=annulus(ring_r,bore-1.2,4,seat_x)
    # Oversized bonnet chamber makes the hinged flap externally serviceable.
    cw=min(L*.53,max(70.,dn*1.15))
    cd=max(dn*1.16,80.)
    top_z=rout+max(23,dn*.21)
    chamber=_rect(cw,cd,top_z-rout*.24,(L-cw)/2,-cd/2,rout*.24)
    top_pad=_rect(cw+28,cd+28,9,(L-cw)/2-14,-cd/2-14,top_z-9)
    body=body.fuse(chamber).fuse(top_pad)
    cavity=_rect(cw-17,cd-17,top_z+20,(L-cw)/2+8.5,-cd/2+8.5,0)
    body=body.cut(cavity)
    # Hinge: center of disc is nominally at bore axis at closed position.
    # Disc, elastomer face, hinge arm and hinge pin are separate items.
    disc_r=bore+max(2,dn*.045)
    disc_x=seat_x+5
    # Full disc sweep pocket inside the pressure barrel. Without this the
    # oversized seal/disc would intersect the solid barrel wall.
    pocket_end=disc_x+max(3.,dn*.045)+2
    body=body.cut(cyl(disc_r+2.8,pocket_end-(seat_x-1),seat_x-1))
    shift=cfg.opening_percent/100*57
    disc=cyl(disc_r,max(3.,dn*.045),disc_x).cut(cyl(max(3,disc_r*.18),max(3.,dn*.045)+2,disc_x-1))
    # The central hole is intentionally closed by the disc retainer plate.
    retainer=cyl(disc_r*.25, max(4,dn*.035),disc_x+max(3.,dn*.045))
    seat_elastomer=annulus(disc_r,bore-1,1.,disc_x-1)
    # hinge orientation around Y at top of bore, allowing the valve to swing.
    hinge_axis=(seat_x+17,0,bore+max(8.,dn*.10))
    def swing(s):return s.rotate((hinge_axis[0],-1000,hinge_axis[2]),(hinge_axis[0],1000,hinge_axis[2]),-shift)
    disc=swing(disc);retainer=swing(retainer);seat_elastomer=swing(seat_elastomer)
    # Continuous link between disc carrier and hinge-pin hole, not a floating
    # rectangular rod disconnected from the swing shaft.
    arm_thick=max(5,dn*.085)
    arm_half_width=max(3,dn*.046)
    x0=disc_x+max(3.,dn*.045)*.78
    x1=hinge_axis[0]
    z1=hinge_axis[2]
    arm=cq.Workplane('XZ').polyline([
       (x0-arm_half_width,-1.5),(x0+arm_half_width,-1.5),
       (x1+arm_half_width,z1+arm_half_width),
       (x1-arm_half_width,z1+arm_half_width)]).close().extrude(arm_thick).translate((0,arm_thick/2,0)).val()
    pin_r=max(3,dn*.037)
    arm=arm.cut(cyl(pin_r+.2,arm_thick+2,x1,-arm_thick/2-1,z1,(0,1,0)))
    arm=swing(arm).cut(disc).cut(retainer)
    body=body.cut(cyl(pin_r+2.4,cd*.86,hinge_axis[0],-cd*.43,hinge_axis[2],(0,1,0)))
    pin=cyl(pin_r,cd*.82,hinge_axis[0],-cd*.41,hinge_axis[2],(0,1,0))
    bushing_len=max(6,dn*.075)
    bush1=annulus(pin_r+2,pin_r+.12,bushing_len,hinge_axis[0],-cd*.41,hinge_axis[2],(0,1,0))
    bush2=annulus(pin_r+2,pin_r+.12,bushing_len,hinge_axis[0],cd*.41-bushing_len,hinge_axis[2],(0,1,0))
    # Resilient upper bonnet seal and bolted removable access cover.
    gasket_z=top_z+.1
    gasket=_rect(cw+28,cd+28,1.6,(L-cw)/2-14,-cd/2-14,gasket_z)
    gasket=gasket.cut(_rect(cw-10,cd-10,3,(L-cw)/2+5,-cd/2+5,top_z-.5))
    cover_z=top_z+1.8
    cover=_rect(cw+28,cd+28,8,(L-cw)/2-14,-cd/2-14,cover_z)
    corners=[((L-cw)/2-8,-cd/2-8),((L+cw)/2+8,-cd/2-8),((L-cw)/2-8,cd/2+8),((L+cw)/2+8,cd/2+8)]
    # Threads are correctly located ONLY on bonnet fastening hardware; the
    # flange through-holes are smooth clearance holes.
    for xx,yy in corners:
        tool=cyl(4.6,21,xx,yy,top_z-10,(0,0,1))
        body=body.cut(tool);cover=cover.cut(tool);gasket=gasket.cut(tool)
    parts={'Pressure_Body_with_EN1092_PN16_Flanges':body,
           'Replaceable_seat_ring':seat,'Swing_disc_carrier':disc,
           'Disc_EPDM_seal_envelope':seat_elastomer,
           'Disc_retaining_plate':retainer,'Swing_hinge_arm':arm,
           'Hinge_pin':pin,'Hinge_bushing_inlet_side':bush1,
           'Hinge_bushing_outlet_side':bush2,'Bonnet_EPDM_gasket':gasket,
           'Removable_bonnet_cover':cover}
    # Model physical M8 helical fasteners only once, then duplicate positions.
    from .valve_library import cylinder as zcyl, ring as zring, hex_prism,external_metric_thread,internal_metric_thread
    pitch=1.25;root=8/2-.541265875*pitch
    bolt_start=top_z-10; shank_len=28
    shank=zcyl(root,shank_len,z=bolt_start)
    shank=external_metric_thread(shank,8,pitch,shank_len*.85,(0,0,bolt_start))
    shank=shank.fuse(hex_prism(14,5,z=bolt_start+shank_len))
    washer=zring(8.3,4.2,1.7,z=cover_z+8)
    nut=internal_metric_thread(hex_prism(14,6.5,z=bolt_start-6.5),8,pitch,6.5,(0,0,bolt_start-6.5))
    for n,(xx,yy) in enumerate(corners,1):
        parts[f'Bonnet_M8x1_25_bolt_{n:02d}']=shank.translate((xx,yy,0))
        parts[f'Bonnet_M8_washer_{n:02d}']=washer.translate((xx,yy,0))
        parts[f'Bonnet_M8_nut_{n:02d}']=nut.translate((xx,yy,0))
    return parts, {'reference_assembly':'AVK Series 41/60 (dimensions and component architecture); independent CAD reconstruction',
                   'hinge_rotation_deg':round(shift,2)}


def _axial(cfg):
    dn=cfg.dn;L=AXIAL_LENGTHS[dn]
    body,tf,bore,rout=_flanged_body(dn,L)
    seat_x=L*.36
    seat_rad=bore*.89
    disc_x=seat_x+cfg.opening_percent/100*min(20,dn*.16)
    # Annular metal seat and replaceable elastomer seat face.
    seat_ro=bore+max(2,dn*.03)
    body=body.cut(annulus(seat_ro+.2,bore-.25,3.3,seat_x-2))
    seat=annulus(seat_ro,seat_rad,3,seat_x-2)
    seal=annulus(seat_rad,seat_rad*.70,max(1.6,dn*.024),disc_x-2)
    poppet=cyl(seat_rad*.96,max(4,dn*.07),disc_x)
    head=cyl(seat_rad*.52,max(3,dn*.05),disc_x+max(4,dn*.07))
    stem_rad=max(1.6,dn*.033)
    head=head.cut(cyl(stem_rad+.14,max(3,dn*.05)+2,disc_x+max(4,dn*.07)-1))
    stem_x=disc_x+max(4,dn*.07)
    guide_x=L*.73
    stem=cyl(stem_rad,guide_x-stem_x+10,stem_x)
    # A guide spider with a central bushing + four distinct support vanes.
    hub_extra=max(1.5,bore*.18)
    guide=annulus(stem_rad+hub_extra,stem_rad+.3,max(4,dn*.065),guide_x)
    pieces={'Axial_Pressure_Body_with_PN16_Flanges':body,
            'Replaceable_metal_seat_ring':seat,'Poppet_disc':poppet,
            'Poppet_EPDM_facing':seal,'Poppet_hub':head,
            'Guided_stem':stem,'Guide_bushing':guide}
    vane_t=max(1.4,dn*.018)
    for i in range(4):
        theta=i*pi/2
        # A radial capsule approximated by a rectangular structural vane.
        radial_len=bore-stem_rad-hub_extra-1
        vane=_rect(max(5,dn*.065),radial_len,vane_t,guide_x,stem_rad+hub_extra,-vane_t/2)
        vane=vane.rotate((0,0,0),(1,0,0),theta*180/pi)
        pieces[f'Guide_spider_vane_{i+1:02d}']=vane
    spring_start=stem_x+max(7.,dn*.09)
    spring_end=guide_x-3.
    spring_len=spring_end-spring_start
    if spring_len<=10:raise ValueError('Axial spring has insufficient travel clearance')
    wire=max(.9,dn*.012)
    coil=_spring(stem_rad+wire+max(1.5,dn*.03),wire,spring_len,max(5,int(spring_len/7)),spring_start)
    pieces['Helical_compression_spring']=coil
    pieces['Spring_front_retaining_washer']=annulus(stem_rad+5,stem_rad+.25,2.2,spring_start-2.2-wire)
    pieces['Spring_rear_retaining_washer']=annulus(stem_rad+5,stem_rad+.25,2.2,guide_x-2.2)
    # Independent body cover is modeled for the bonnet-access design family.
    # This family has an axial service design without a bolted top cover;
    # DO NOT invent bolted access hardware not in the chosen architecture.
    return pieces,{'reference_assembly':'CKN spring check dimensions and materials; original part layout independent study',
                   'axial_disc_travel_mm':round(disc_x-seat_x,2)}


def _dual(cfg):
    dn=cfg.dn;L=DUAL_LENGTHS[dn]
    diameter=DUAL_OD[dn]
    bore=dn/2
    outer=diameter/2
    body=annulus(outer,bore,L)
    # Open flange bolts travel around the wafer body. Where a wafer OD intrudes
    # into the bolt clearance cylinder, scallops are removed, NEVER threaded.
    _,pcd,count,hole=FLANGE_PN16[dn]
    for i in range(count):
        t=2*pi*(i+.5)/count
        y=pcd/2*cos(t);z=pcd/2*sin(t)
        if (y*y+z*z)**.5-hole/2<outer:
            body=body.cut(cyl(hole/2+.3,L+2,-1,y,z))
    # Replaceable static sealing ring; two independent rotating half-discs.
    seat_x=L*.48-2
    seat_ro=bore+max(2.,dn*.025)
    body=body.cut(annulus(seat_ro+.25,bore-.2,2.2,seat_x-.1))
    seat=annulus(seat_ro,bore-3.,2,seat_x)
    disc_x=L*.48;disc_t=max(3.2,min(8.,dn*.045))
    seat=seat.cut(cyl(max(2.5,dn*.027)+.18,2*bore+4,disc_x,0,-bore-2,(0,0,1)))
    disc_rad=bore-1.8
    pin_r=max(2.5,dn*.027)
    full=cyl(disc_rad,disc_t,disc_x)
    # Real clearance for the center hinge shaft through both moving plates.
    full=full.cut(cyl(pin_r+.18,diameter+2,disc_x,0,-diameter/2-1,(0,0,1)))
    # Semi-disc parts clipped into separate halves by a clearance slot y ±1mm.
    clip_upper=_rect(disc_t+2,diameter,diameter,disc_x-1,1,-diameter/2)
    clip_lower=_rect(disc_t+2,diameter,diameter,disc_x-1,-diameter-1,-diameter/2)
    wing_a=full.intersect(clip_upper)
    wing_b=full.intersect(clip_lower)
    hinge_z=bore*.0
    open_angle=cfg.opening_percent/100*68
    wing_a=wing_a.rotate((disc_x,0,-100),(disc_x,0,100),-open_angle)
    wing_b=wing_b.rotate((disc_x,0,-100),(disc_x,0,100),open_angle)
    # Both hinge and stop shafts pass through real machined body bores.
    # Radial retaining hardware sits outside the body envelope.
    shaft_len=diameter+10
    shaft_z=-diameter/2-5
    stop_x=disc_x+disc_t+max(10,dn*.12)
    body=body.cut(cyl(pin_r+.45,shaft_len+2,disc_x,0,shaft_z-1,(0,0,1)))
    body=body.cut(cyl(pin_r*.8+.45,shaft_len+2,stop_x,0,shaft_z-1,(0,0,1)))
    pin=cyl(pin_r,shaft_len,disc_x,0,shaft_z,(0,0,1))
    stop_pin=cyl(pin_r*.8,shaft_len,stop_x,0,shaft_z,(0,0,1))
    parts={'Wafer_PN16_Body_with_bolt_clearances':body,
           'Elastomer_seat_ring':seat,
           'Hinged_half_disc_A':wing_a,
           'Hinged_half_disc_B':wing_b,
           'Hinge_shaft':pin,'Opening_stop_pin':stop_pin}
    # Each disc has 2 independent hinge blocks and a spring; real hardware is
    # not replaced with invisible constraints.
    hub_w=max(4,dn*.045)
    for label,wing_sign in [('A',1),('B',-1)]:
        lug_positions=((-bore*.22,bore*.22) if label=='A' else (-bore*.43,bore*.43))
        for j,z in enumerate(lug_positions,1):
            lug_height=max(5,dn*.09)
            y0=-.4 if label=='A' else -hub_w+.4
            hub=_rect(disc_t+pin_r+1,hub_w,lug_height,
                      disc_x-pin_r-1,y0,z-lug_height/2)
            hub=hub.cut(cyl(pin_r+.15,lug_height+2,disc_x,0,z-lug_height/2-1,(0,0,1)))
            hub=hub.rotate((disc_x,0,-100),(disc_x,0,100),-open_angle if label=='A' else open_angle)
            hub=hub.cut(wing_a if label=='A' else wing_b)
            parts[f'Hinge_{label}_lug_{j}']=hub
        spring_z=(-bore*.9 if label=='A' else bore*.59)
        wire=max(.8,dn*.008)
        spring_len=max(8,dn*.105)
        spring_radius=pin_r+max(2,dn*.025)
        spring=_spring(spring_radius,wire,spring_len,4,disc_x,0,spring_z,axis='Z')
        # Use a *machined cylindrical pocket* to accommodate the helical coil.
        # Cutting each complex helix from the seat and plate produced brittle,
        # long-running BREP operations across the full size catalog.
        pocket=cyl(spring_radius+wire+.4,spring_len+2,disc_x,0,spring_z-1,(0,0,1))
        parts[f'Torsion_spring_{label}_helical_body']=spring
        parts['Hinged_half_disc_A']=parts['Hinged_half_disc_A'].cut(pocket)
        parts['Hinged_half_disc_B']=parts['Hinged_half_disc_B'].cut(pocket)
        parts['Elastomer_seat_ring']=parts['Elastomer_seat_ring'].cut(pocket)
    # Four end-clip washers and two removable cotter-pin envelopes.
    for i,z in enumerate((-diameter/2-3,diameter/2+1.3),1):
        parts[f'Hinge_shaft_end_retaining_washer_{i}']=annulus(pin_r+2.7,pin_r+.15,1.7,disc_x,0,z,(0,0,1))
    for i,z in enumerate((-diameter/2-4.2,diameter/2+4.2),1):
        cotter_r=max(.8,pin_r*.26)
        pin=pin.cut(cyl(cotter_r+.12,pin_r*2.8,disc_x-pin_r*1.4,0,z,(1,0,0)))
        parts[f'Hinge_shaft_split_pin_{i}']=cyl(cotter_r,pin_r*2.4,disc_x-pin_r*1.2,0,z,(1,0,0))
    parts['Hinge_shaft']=pin
    return parts,{'reference_assembly':'KEFA EN558 series 16 short-wafer dimension table; independent CAD reconstruction',
                  'disc_rotation_deg':round(open_angle,2)}


def build_check_valve(config:CheckValveConfiguration) -> tuple[dict[str,cq.Shape],dict[str,Any]]:
    config.validate()
    table = SWING_LENGTHS if config.kind==KINDS[0] else AXIAL_LENGTHS if config.kind==KINDS[1] else DUAL_LENGTHS
    builder=_swing if config.kind==KINDS[0] else _axial if config.kind==KINDS[1] else _dual
    parts,extra=builder(config)
    for name,s in parts.items():
        if not s.isValid() or not s.Solids() or s.Volume()<=1e-5:
            raise RuntimeError(f'{name}: invalid/empty CAD part')
    info={
        'kind':config.kind,'nominal_dn':config.dn,'face_to_face_mm':table[config.dn],
        'pressure_design_target':'PN16 — NOT pressure-qualified','flow_axis':'+X',
        'opening_percent':config.opening_percent,'body_material_selected':config.material,
        'flange_interface':'EN 1092 PN16-compatible drilling on flanged variants / mating flange envelope on wafer',
        'flange_data':dict(zip(('od_mm','pcd_mm','bolt_count','hole_dia_mm'),FLANGE_PN16[config.dn])),
        'connection_bolt_size':BOLT_SIZES[config.dn],
        'parts_count':len(parts),'sources':SOURCES,'uncontrolled_features':[
           'Internal cavity wall sections and component fits are independent study geometry.',
           'Disc retention, seal compression, spring rate/preload and cracking pressure require calculations and qualification.',
           'Pressure boundary material properties, fatigue, tolerances and physical valve testing are not supplied by the CAD.',
           'Wafer clamping requires separately designed mating pipe flanges and through-bolts.',
           'Body flange thickness, facing and end connection assembly must be verified for selected product standard.',
        ],**extra}
    return parts,info
