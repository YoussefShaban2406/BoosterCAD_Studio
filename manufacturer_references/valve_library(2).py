"""Size-configurable, separately modelled PN16-target two-piece ball valves.

Geometry is a MECHANICAL DEVELOPMENT MODEL; it is NOT a certified reproduction or
manufacturing drawing. Never describe source-based dimensions and independently
engineered study dimensions as having equal pedigree.

BOM construction follows the published 2BN component breakdown (DACOM).
Published end-to-end lengths and port diameters follow the DJV-2N dimensions
where applicable (DN15-100). Internal envelope and fit seeds are explicitly
identified as UNCONTROLLED in `engineering_review`.

Native CAD solids include swept helical female Rp pipe threads on BOTH ends,
modelled body/closure threading, metric stem stud and retaining-nut threading,
individually named fasteners and seals.
"""
from __future__ import annotations
from dataclasses import dataclass
from math import pi
from typing import Mapping
import cadquery as cq

# Independent published reference geometry, NOT scaled from the user's 1/4 in model.
#              G size   FTF mm (2N)  flow bore mm (2N)  BSP major mm, TPI
BALL_SIZES: Mapping[int, tuple[str,float,float,float,int]] = {
    15:('1/2',66.4,15.,20.955,14),
    20:('3/4',73.4,20.,26.441,14),
    25:('1',84.8,25.,33.249,11),
    32:('1 1/4',99.5,32.,41.910,11),
    40:('1 1/2',112.7,38.,47.803,11),
    50:('2',129.,49.,59.614,11),
    65:('2 1/2',162.8,65.,75.184,11),
    80:('3',177.,80.,87.884,11),
    100:('4',235.,100.,113.030,11),
}

# The flange interfaces below are PN16, but THESE are pipe-threaded valves and
# do not have standard flange drilling.
SOURCES={
 'BOM':'https://dacomsrl.com/wp-content/uploads/2024/08/2BN.pdf',
 'length_and_bore':'https://dacomsrl.com/wp-content/uploads/2024/08/2BN.pdf',
 'thread_major_diameter_and_pitch':'https://www.gewindebohrer.de/en/service/technische-daten/thread-type-whitworth-pipe-thread',
 'thread_standard':'ISO 7-1; Rp female parallel BSP 55-degree pressure-tight mating R male; ISO 7-2 gauging',
 'reference_step':'47865K21 1/4-NPT original (appearance and visible parts ONLY; NOT dimensional family data)',
}

@dataclass(frozen=True)
class BallValveConfiguration:
    dn: int = 25
    body_material: str = 'AISI 316'
    thread_system: str = 'ISO 7-1 Rp'
    position_deg: float = 0.0  # 0=open, 90=closed (ball hole orientation)

    def validate(self):
        if self.dn not in BALL_SIZES: raise ValueError('Ball valve size must be DN15,20,25,32,40,50,65,80,100')
        if self.body_material not in ('AISI 304','AISI 316'):
            raise ValueError('Pressure-boundary ball valve selectable materials are AISI 304/316 only until other grades are substantiated.')
        if self.thread_system != 'ISO 7-1 Rp':
            raise ValueError('Only the ISO 7-1 Rp female interface has been dimensionally developed; NPT cannot be substituted with BSP.')
        if not 0 <= self.position_deg <= 90: raise ValueError('Ball valve position must be 0–90°')
        return self


def cylinder(r,h,x=0,y=0,z=0,axis=(0,0,1)):
    return cq.Solid.makeCylinder(float(r),float(h),cq.Vector(float(x),float(y),float(z)),cq.Vector(*axis))


def ring(ro,ri,h,z=0,axis=(0,0,1),origin=None):
    if origin is None: origin=(0,0,z)
    v=cq.Vector(*axis)
    return cq.Solid.makeCylinder(ro,h,cq.Vector(*origin),v).cut(
        cq.Solid.makeCylinder(ri,h+2,cq.Vector(*origin)-v,v))


def hex_prism(across_corners,length,z=0,axis='Z',center=(0,0)):
    s=cq.Workplane('XY').polygon(6,across_corners).extrude(length).translate((center[0],center[1],z)).val()
    if axis=='Y':s=s.rotate((0,0,0),(1,0,0),-90)
    return s


def helix_profile_cut(pitch:float,depth:float,root_r:float,crest_r:float,flank_angle:int=55)->cq.Shape:
    """Swept helical *machining model*; root/crest truncation not gage approved.

    Local profile at Z=0, +Z inward. Its runout overlaps faces on purpose.
    55-degree or 60-degree profile; pitch and major diameter from references.
    """
    # A rounded profile requires controlled runout/tolerance measurements, hence a
    # polygonal trapezoid is used and marked NOT gauged.
    if flank_angle not in (55,60): raise ValueError('Unsupported flank angle')
    wire=cq.Wire.makeHelix(pitch,depth,root_r)
    profile=cq.Workplane('XZ').polyline([
        (root_r-.23,-.40*pitch),
        (crest_r+.035,-.075*pitch),
        (crest_r+.035, .075*pitch),
        (root_r-.23, .40*pitch),
    ]).close()
    return profile.sweep(wire,isFrenet=True).val()


def female_port_thread(part:cq.Shape,major:float,pitch:float,length:float,face_z:float,sign:int)->cq.Shape:
    """ISO 7-1 Rp study: parallel 55-degree helix, outward facing port. 

    If sign=+1 port extends +Z into valve from z=face_z, else -Z.
    """
    # Basic 55-degree Whitworth thread radial height = 0.640327*P.
    crest_r=major/2
    root_r=crest_r-0.640327*pitch
    cutter=helix_profile_cut(pitch,length,root_r,crest_r,55)
    pilot=cylinder(root_r,length+1,z=-.5)
    if sign<0:
        cutter=cutter.rotate((0,0,0),(1,0,0),180)
        pilot=pilot.rotate((0,0,0),(1,0,0),180)
    cutter=cutter.translate((0,0,face_z))
    pilot=pilot.translate((0,0,face_z))
    return part.cut(pilot).cut(cutter)


def internal_metric_thread(part,major_d,pitch,length,origin=(0,0,0),axis='Z'):
    # Small nominal CAD-side machining clearance prevents face intersections.
    # This is not a declared ISO fit class and must be verified by gauging.
    minor_r=major_d/2-.541265875*pitch + .16
    cutter=helix_profile_cut(pitch,length,minor_r,major_d/2+.20,60)
    pilot=cylinder(minor_r,length+1,z=-.5)
    if axis=='Y':
        cutter=cutter.rotate((0,0,0),(1,0,0),-90)
        pilot=pilot.rotate((0,0,0),(1,0,0),-90)
    return part.cut(cutter.translate(origin)).cut(pilot.translate(origin))


def external_metric_thread(stem: cq.Shape,major_d,pitch,length,origin=(0,0,0),axis='Z'):
    core_r=major_d/2-.541265875*pitch
    # Helix positive raised trapezoid with no unsupported claims about ISO6g.
    ridge=helix_profile_cut(pitch,length,core_r,major_d/2-.025,60)
    if axis=='Y':ridge=ridge.rotate((0,0,0),(1,0,0),-90)
    return stem.fuse(ridge.translate(origin)).clean()


def simple_ring(r_outer,r_inner,h,cy,cz=0):
    return cylinder(r_outer,h,0,cy,cz,(0,1,0)).cut(cylinder(r_inner,h+2,0,cy-1,cz,(0,1,0)))


def build_ball_valve(config:BallValveConfiguration):
    """Generate all visible and internal construction items as separate solids."""
    config.validate()
    nominal,length,bore,major,tpi=BALL_SIZES[config.dn]
    pitch=25.4/tpi
    rflow=bore/2
    ball_d=bore*1.26+3.5 # DEVELOPMENT DIMENSION - controlled drawing not available
    rball=ball_d/2
    rbody=max(major/2+5.5,rball+8)
    # These dimensions are independent engineering development seeds, not replicas.
    jz=min(length*.29,rball+13)
    e=min(major*.24,max(7,length*.16))
    rjoin=rball+2.2
    zleft=-length/2
    zright=length/2
    zcap=jz
    neck_r=max(7.2, rbody*.23)
    # Metric gland neck sized from one of the explicit, discrete nominal thread
    # families. Its selection is *development geometry*, not a verified OEM dimension.
    gland_choices=((18,2.5),(20,2.5),(24,3.),(28,3.),(32,3.5),(36,4.),(40,4.),(48,5.))
    gland_nom,gland_pitch=next((m,p) for m,p in gland_choices
                               if m/2-.541265875*p>=neck_r-.1)
    neck_r=gland_nom/2-.541265875*gland_pitch
    neck_height=max(14.,rbody*.37)
    neck_y=rbody-2
    neck_top=neck_y+neck_height
    stem_d= {15:6,20:6,25:8,32:8,40:10,50:10,65:12,80:12,100:16}[config.dn]
    m_pitch={6:1,8:1.25,10:1.5,12:1.75,16:2}[stem_d]
    stem_r=stem_d/2
    seat_thick=max(3.0,min(7.,bore*.105))
    seat_od=ball_d*.85
    # Rotating ball bore along Z in open position, clockwise about stem axis Y.
    ball=cq.Solid.makeSphere(rball)
    ball=ball.cut(cylinder(rflow,2*rball+2,z=-rball-1))
    drive_w=stem_r*1.35
    drive_slot=cq.Solid.makeBox(drive_w,stem_r*.85,drive_w,
                               cq.Vector(-drive_w/2,rball-2.0,-drive_w/2))
    ball=ball.cut(drive_slot)
    if config.position_deg: ball=ball.rotate((0,0,0),(0,1,0),config.position_deg)
    # LEFT PRESSURE BODY: integrated bonnet and threaded closure socket.
    body=cylinder(rbody,zcap-zleft,z=zleft)
    neck=cylinder(neck_r,neck_height,y=neck_y,axis=(0,1,0))
    body=body.fuse(neck)
    body=body.cut(cq.Solid.makeSphere(rball+.32))
    body=body.cut(cylinder(rball+1.1,zcap+1,z=0))
    body=body.cut(cylinder(rflow,length,z=zleft-1))
    body=body.cut(cylinder(rjoin+.25,e+.5,z=zcap-e))
    body=body.cut(cylinder(stem_r+.4,neck_top+2,y=0,axis=(0,1,0)))
    # Real two-depth gland bore in the external neck, to receive a separate
    # seal stack and the separate compression gland rather than intersect it.
    body=body.cut(cylinder(stem_r+2.0,stem_d*.85,y=neck_top-stem_d*.85,axis=(0,1,0)))
    body=body.cut(cylinder(stem_r+3.0,stem_d*.38,y=neck_top-stem_d*.34,axis=(0,1,0)))
    # The cap-nut screws onto a helical external M18..M48 neck; the mating
    # female internal helix is cut below. Thread gauging is still a hold.
    gland_thread_len=stem_d*.53
    body=external_metric_thread(body,gland_nom,gland_pitch,gland_thread_len,
                                (0,neck_top-gland_thread_len,0),'Y')
    # Inlet female port thread is constructed even when nominal bore is 100mm.
    thread_length=min(length*.19,major*.44)
    body=female_port_thread(body,major,pitch,thread_length,zleft,+1)
    # LEFT SEAT insert: contact surface reamed to spherical ball, not a hollow cylinder pretending to seal.
    seat_z=-(rball-seat_thick*.62)
    seat_left=ring(seat_od/2,rflow,seat_thick,z=seat_z-seat_thick)
    seat_left=seat_left.cut(cq.Solid.makeSphere(rball-.035))
    # TWO-PIECE REMOVABLE RIGHT CAP with male spigot and internal female threaded outlet.
    cap=cylinder(rbody,zright-zcap,z=zcap)
    spigot=ring(rjoin-.28,rflow,e,z=zcap-e)
    # Separate helical mating BODY/CAP THREADS. The joint uses a 60-degree
    # custom diameter/pitch DEVELOPMENT profile; controlled manufacturer fit
    # requirements remain missing. Do not interpret as a standardized ISO fit.
    joining_pitch=2.0 if config.dn<=40 else 3.0
    join_run=min(e-joining_pitch*.6,joining_pitch*3.3)
    female_closure=helix_profile_cut(joining_pitch,join_run,rjoin+.25,rjoin+.85,60)
    body=body.cut(female_closure.translate((0,0,zcap-e)))
    male_closure=helix_profile_cut(joining_pitch,join_run,rjoin-.28,rjoin+.54,60)
    male_cutter=male_closure.translate((0,0,zcap-e))
    body=body.cut(male_cutter) # eliminate unintended crest interference
    spigot=spigot.fuse(male_cutter)
    cap=cap.fuse(spigot)
    cap=cap.cut(cq.Solid.makeSphere(rball+.32))
    cap=cap.cut(cylinder(rflow,zright-zcap+e+1,z=zcap-e-.5))
    cap=female_port_thread(cap,major,pitch,thread_length,zright,-1)
    # Cap seals and second seat.
    rightseat_z=rball-seat_thick*.62
    seat_right=ring(seat_od/2,rflow,seat_thick,z=rightseat_z)
    seat_right=seat_right.cut(cq.Solid.makeSphere(rball-.035))
    # Cut genuine annular seat counterbores into the TWO pressure boundary parts
    # so that the separate polymer seats do not overlap the surrounding metal.
    body=body.cut(cylinder(seat_od/2+.13,seat_thick+.25,z=seat_z-seat_thick-.12))
    cap=cap.cut(cylinder(seat_od/2+.13,seat_thick+.25,z=rightseat_z-.12))
    body_seal_z=zcap-e/2
    seal_ro=rjoin-.16
    seal_ri=seal_ro-max(1.,seat_thick*.55)
    cap_seal=ring(seal_ro,seal_ri,max(.8,seat_thick*.3),z=body_seal_z)
    # The closing spigot is separately modelled, but missing complete pipe/body
    # mating threads are a manufacturing HOLD; never call body joint qualified.
    # STEM: retaining shoulder, drive tang and threaded upper extension.
    stem_y=rball-2
    # Stack the operator parts vertically rather than letting the stop plate,
    # lever and packing-nut occupy the same space.
    lip_h=max(1.2,stem_d*.17)
    stop_h=stem_d*.18
    stop_y=neck_top+lip_h+.4
    handle_y=stop_y+stop_h+.4
    handle_th=stem_d*.36
    washer_h=max(1.,stem_d*.12)
    washer_y=handle_y+handle_th+.25
    nut_h=max(4.,stem_d*.58)
    nut_y=washer_y+washer_h
    stem_end=nut_y+nut_h+1.1*m_pitch
    stem_h=stem_end-stem_y
    threaded_h=nut_h
    stem=cylinder(stem_r-.541265875*m_pitch,stem_h,y=stem_y,axis=(0,1,0))
    shoulder_y=rball+.25
    shoulder=cylinder(stem_r*1.8,stem_r*.35,y=shoulder_y,axis=(0,1,0))
    body=body.cut(cylinder(stem_r*1.84,stem_r*.35+.35,y=shoulder_y-.10,axis=(0,1,0)))
    drive=cq.Solid.makeBox(drive_w-.3,stem_r*.73,drive_w-.3,
                           cq.Vector(-(drive_w-.3)/2,rball-2.,-(drive_w-.3)/2))
    stem=stem.fuse(shoulder).fuse(drive)
    stem=external_metric_thread(stem,stem_d,m_pitch,threaded_h,(0,nut_y,0),'Y')
    # Stem thrust and gland packing (separate polymer parts).
    thrust=simple_ring(stem_r*1.75,stem_r+.12,max(.9,stem_r*.32),shoulder_y+stem_r*.36)
    gland_pack=simple_ring(stem_r+1.8,stem_r+.10,max(3.,stem_d*.6),neck_top-max(4.,stem_d*.7))
    gland_ring=simple_ring(stem_r+2.8,stem_r+.12,stem_d*.30,neck_top-stem_d*.3)
    # Two-section hexagonal gland nut: helical female lower bore and
    # a smaller, unthreaded top annulus which compresses the gland.
    gland_nut_start=neck_top-gland_thread_len
    gland_nut_thread=hex_prism(gland_nom+9, gland_thread_len, axis='Y').translate((0,gland_nut_start,0))
    gland_nut_thread=internal_metric_thread(gland_nut_thread,gland_nom,gland_pitch,
                                            gland_thread_len,(0,gland_nut_start,0),'Y')
    gland_nut_lip=simple_ring((gland_nom+9)*.45, stem_r+.2,
                              lip_h,neck_top)
    packing_nut=gland_nut_thread.fuse(gland_nut_lip).clean()
    # Subtract the actual mating male envelope; this avoids uncontrolled
    # CAD solid overlap from independently swept nominal helical profiles.
    packing_nut=packing_nut.cut(body).clean()
    # Handle, anti-rotation stop, spring washer, and top hex retaining nut.
    arm_len= min(320., max(110.,length*1.22))
    handle=cq.Solid.makeBox(arm_len,stem_d*.36,max(10.,stem_d*1.65),
                            cq.Vector(-arm_len+stem_r*1.3,handle_y,-max(10.,stem_d*1.65)/2))
    handle=handle.fuse(cylinder(stem_r*2.4,stem_d*.40,y=handle_y,axis=(0,1,0)))
    handle=handle.cut(cylinder(stem_r+.16,stem_d*.7,y=handle_y-1,axis=(0,1,0)))
    sleeve=cq.Solid.makeBox(arm_len*.30,stem_d*.6,max(12.,stem_d*1.8),
                            cq.Vector(-arm_len+stem_r*1.3,handle_y-.6,-max(12.,stem_d*1.8)/2))
    sleeve=sleeve.cut(cq.Solid.makeBox(arm_len*.30+2,stem_d*.36+0.1,max(10.,stem_d*1.65)+.1,
                            cq.Vector(-arm_len+stem_r*1.3-1,handle_y,-max(10.,stem_d*1.65)/2-.05)))
    stop_plate=simple_ring(stem_r*3.5,stem_r+.25,stop_h,stop_y)
    stop_lug=cq.Solid.makeBox(stem_d*.8,stem_d*.3,stem_d*.8,
                             cq.Vector(stem_r*2.8,stop_y,-stem_d*.4))
    stop_plate=stop_plate.fuse(stop_lug)
    washer=simple_ring(stem_r*1.85,stem_r+.1,washer_h,washer_y)
    stem_nut=hex_prism(stem_d*2.08,nut_h,axis='Y').translate((0,nut_y,0))
    # Real metric helical CUT inside top retaining nut, no smooth approximation.
    stem_nut=internal_metric_thread(stem_nut,stem_d,m_pitch,nut_h,(0,nut_y,0),'Y')
    # Mating CAD nominal clearances are cut into the female thread, instead
    # of subtracting the entire threaded stem (which can create loose chips).
    # Real through-pin and two matching bored parts transmit lever torque.
    # A round bore alone must never be represented as a drive coupling.
    cross_y=handle_y+handle_th*.48
    cross_r=max(1.0,stem_r*.28)
    cross_axis=(0,0,1)
    cross_start=-stem_r*2.7
    pin=cylinder(cross_r,stem_r*5.4,0,cross_y,cross_start,cross_axis)
    handle=handle.cut(pin)
    stem=stem.cut(pin)
    pin=pin.intersect(cylinder(stem_r*2.4,handle_th+2,y=handle_y-1,axis=(0,1,0)))
    parts={
        '01_Body_with_Rp_inlet_thread':body,
        '02_End_cap_with_Rp_outlet_thread':cap,
        '03_Ball_with_flow_passage_and_drive_slot':ball,
        '04_Left_PTFE_seat':seat_left,
        '05_Right_PTFE_seat':seat_right,
        '06_Cap_joint_seal':cap_seal,
        '07_Anti_blowout_stem_with_male_metric_thread':stem,
        '08_Stem_thrust_washer':thrust,
        '09_Stem_packing':gland_pack,
        '10_Gland_ring':gland_ring,
        '11_Helically_threaded_gland_packing_nut':packing_nut,
        '12_Lever_handle':handle,
        '13_Handle_sleeve':sleeve,
        '14_Quarter_turn_stop_plate':stop_plate,
        '15_Stem_spring_washer':washer,
        '16_Hex_retaining_nut_with_female_metric_thread':stem_nut,
        '17_Lever_to_stem_drive_pin':pin,
    }
    # Disc, drive tang and lever move together through the 90-degree travel.
    # Do not rotate the stationary gland, washer or gland retaining nut.
    if config.position_deg:
        for moving in ('07_Anti_blowout_stem_with_male_metric_thread',
                       '12_Lever_handle','13_Handle_sleeve','14_Quarter_turn_stop_plate',
                       '17_Lever_to_stem_drive_pin'):
            parts[moving]=parts[moving].rotate((0,0,0),(0,1,0),config.position_deg)
    for label,part in parts.items():
        if not part.isValid() or not part.Solids() or part.Volume()<=0:
            raise RuntimeError(f'Generated invalid ball-valve solid: {label}')
    info={
      'nominal_dn':config.dn,'nominal_pipe_thread':'Rp '+nominal,
      'thread_system':'ISO 7-1, 55 degree, female parallel Rp (not NPT)',
      'published_pipe_major_diameter_mm':major,'published_tpi':tpi,
      'published_end_to_end_length_mm':length,'published_flow_bore_mm':bore,
      'designed_pressure_target':'PN16; not pressure-certified',
      'material_selection':config.body_material,
      'seat_material':'PTFE study',
      'modelled_metric_retaining_nut':f'M{stem_d} x {m_pitch}',
      'modelled_metric_gland_connection':f'M{gland_nom} x {gland_pitch}',
      'modelled_body_cap_joining_thread':'60-degree custom-development helical male/female, not standard certified',
      'part_count':len(parts),
      'source':SOURCES,
      'release_status':'NOT MANUFACTURING APPROVED',
      'engineering_holds':[
        'Body/cap pressure-boundary wall thickness and overall OD inferred from bore, NOT a published manufacturer dimension.',
        'Body/endcap helical mating threads are now modeled, but size-dependent joint form/fit, closure torque and leak tightness remain unqualified.',
        'Stem and handle male/female thread geometry is modeled, but truncation/gauging/fit classes and torque not approved.',
        'Seat interference, gland packing compression, cap seal, stem stops, handle and nut sizing are inferred; not original proprietary dimensions.',
        'Gland M18–M48 thread and compression nut are geometrically present but nominal size/fit/torque are unverified development choices.',
        'Manufacturer part numbers/material heat numbers, dimensional tolerances, roughness and EN 13828 conformity unavailable.',
        'Physical PN16 pressure/seat leak testing not performed.',
      ],
    }
    return parts,info
