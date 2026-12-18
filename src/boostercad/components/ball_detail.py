"""Two-piece ball valve coordination geometry, not a pressure-qualified design.
Flow +Z, stem +X. DJV-2B dimensions transcribed from DACOM 2BN.pdf p1.
Internal and casting geometry are visual estimates. Threads are smooth interface proxies.
Flanged ball valves are built by flanged_ball.py (L&T / Genebre datasheets).
"""
from boostercad.core.models import EngineeringError
SOURCE='https://dacomsrl.com/wp-content/uploads/2024/08/2BN.pdf'
NOTICE='Ball valve DRAFT: detailed two-piece coordination geometry; internal sizes, casting profiles and thread engagement unverified; not for fabrication.'
# DN: published bore D, L, C, H, F, G from the DJV-2B drawing.
# F/G are retained as labelled by the manufacturer; do not reinterpret them
# as a certified engagement depth or wrench AF without a separate dimensioned port detail.
DJV_2B={
    8:(11.5,50,54.5,105,12.7,28.5), 10:(12.5,60,54.5,105,12.7,28.5),
    15:(15,75,57,105,12.7,28.5),20:(20,80,67.5,125,22.1,35),
    25:(25,90,72.5,153,22.1,35),32:(32,110,84.3,153,23.6,38),
    40:(38,120,96.5,192,23.6,38),50:(49,140,102.5,192,28.9,38),
    65:(65,185,140,259,35,55),80:(80,205,156,259,37.5,72),
}
def threaded_parameters(dn):
    if dn not in DJV_2B: raise EngineeringError(f'No DJV-2B data for DN{dn}')
    d,l,c,h,f,g=DJV_2B[dn]
    return dict(dn=int(dn),L=float(l),valve_bore=float(d),handle_height=float(c),handle_reach=float(h),
                connection_F=float(f),connection_G=float(g),thread_variant='NPT / BSPT / ISO 228 offered; exact SKU variant not selected; smooth interface only',
                geometry_status='SECTION_DERIVED_DRAFT',model='DACOM DJV-2B',source=SOURCE)


def color(name):
    if 'Seat' in name or 'Packing' in name or 'Seal' in name: return (.92,.91,.84)
    if 'Grip' in name: return (.08,.25,.73)
    if 'Ball' in name and 'Body' not in name and 'Cap' not in name: return (.75,.78,.82)
    return (.58,.61,.65)


def build(p):
    import math
    import cadquery as cq
    from boostercad.geometry.cadutil import cylinder, ring, box
    from boostercad.components.valves import _xcyl, _xring, rotate_about_x_at
    dn=int(p['dn']); L=float(p['L']); z=L/2
    d,_,C,H,F,G=DJV_2B[dn]; r=d/2
    # The DACOM drawing lists NPT, BSPT and ISO 228 end options, but
    # does not identify the supplied SKU's thread variant or provide
    # internal thread limits. Keep a smooth full-bore coordination port;
    # never infer BSP dimensions from nominal DN.
    port_r=r; endlen=F
    endr=max(port_r+max(2.5,r*.16),r+4); tf=0
    # Planner-supplied mating male thread (cosmetic-thread convention: the
    # female socket is cut at the male major diameter, so the parts touch, never overlap).
    sock_r=float(p.get('port_thread_dia') or 0)/2; sock_d=float(p.get('port_thread_depth') or 0)
    if sock_r:
        if sock_d>endlen: raise EngineeringError(f'DJV-2B DN{dn}: thread engagement {sock_d} mm exceeds end boss length F {endlen} mm')
        endr=max(endr,sock_r+2.5)
    # Separate body and closure. Spherical ball with actual axial bore.
    ball_r=min(max(r*1.30,r+3),L*.33)
    if ball_r<=r: raise EngineeringError(f'Ball DN{dn}: insufficient length for study ball')
    gap=max(.15,r*.005); shell=ball_r+max(3.,r*.16)
    seat_r=min(ball_r*.95, max(r+1.6,r*1.16))
    seat_start=math.sqrt(max(0,(ball_r+gap)**2-seat_r**2)); seat_end=min(z-endlen*.6, math.sqrt((ball_r+gap)**2-r*r)+max(1.5,r*.10))
    if seat_end<=seat_start: raise EngineeringError(f'Ball DN{dn}: seat envelope unavailable')
    def sphere(rad): return cq.Workplane('XY').sphere(rad).val().translate((0,0,z))
    def cone(r1,r2,a,b): return cq.Solid.makeCone(r1,r2,b-a,cq.Vector(0,0,a),cq.Vector(0,0,1)) if abs(r1-r2)>1e-8 else cylinder(r1,b-a,a)
    mid=max(endlen+.2,min(z*.68,z-1)); high=L-mid
    outer=cylinder(shell,high-mid,mid).fuse(cone(endr,shell,endlen,mid)).fuse(cone(shell,endr,high,L-endlen))
    # The DACOM drawing labels F/G but does not define G as a certified
    # across-flats value. Do not turn it into a hex. Use section-derived
    # circular end bosses; exact port profile/thread remains DRAFT.
    outer=outer.fuse(cylinder(endr,endlen,0)).fuse(cylinder(endr,endlen,L-endlen))
    # Bore the pressure cavity and stem hole; smooth threaded mouth only.
    sr=max(2.,r*.24)
    neck_top=shell+max(5.,r*.32)
    stem_top=min(C-max(6.,r*.16),neck_top+max(4.,r*.20))
    neck_top=min(neck_top,stem_top-2)
    outer=outer.fuse(_xcyl(sr*2.2,shell*.85,neck_top,0,z))
    outer=outer.cut(sphere(ball_r+gap)).cut(cylinder(r,L+2,-1)).cut(_xcyl(sr+gap,ball_r*.5,neck_top+1,0,z))
    outer=outer.cut(cylinder(port_r,endlen,-.05)).cut(cylinder(port_r,endlen+.05,L-endlen))
    if sock_r: outer=outer.cut(cylinder(sock_r,sock_d+.05,-.05)).cut(cylinder(sock_r,sock_d+.05,L-sock_d))
    # Seat recesses and separate PTFE rings following the spherical ball surface.
    seats=[]
    for s in (-1,1):
        a,b=(z-seat_end,z-seat_start) if s<0 else (z+seat_start,z+seat_end)
        recess=cylinder(seat_r,b-a,a)
        outer=outer.cut(recess)
        seat=ring(seat_r,r,b-a,a).cut(sphere(ball_r+gap))
        seats.append((f'BV_Seat_{"Inlet" if s<0 else "Outlet"}_DRAFT',seat.clean()))
    # Split near outlet, leaving one continuous body and a separately named cap.
    split=z+max(seat_end,ball_r*.68); split=min(split,L-endlen*.45)
    seam=max(.12,r*.005)
    extent=max(L,C,H,p.get('od',0))*3
    body=outer.intersect(box(extent,extent,split-seam/2,cx=0,cz=(split-seam/2)/2)).clean()
    cap=outer.intersect(box(extent,extent,L-split-seam/2,cx=0,cz=(L+split+seam/2)/2)).clean()
    ball=sphere(ball_r).cut(cylinder(r,L+2,-1)).cut(_xcyl(sr,ball_r-1.2,ball_r+1,0,z)).clean()
    thickness=max(3.,r*.075); width=max(8.,r*.30); grip_len=H*.55
    nut_h=max(1.5,r*.05)
    stem=_xcyl(sr,ball_r-1.2,stem_top+thickness+max(0.8, thickness*0.35)+nut_h,0,z)
    # Two distinct PTFE packing rings are placed in the available stem-neck
    # cavity. The former envelope-based interval formula collapsed to zero
    # length at small DN and OCC could not build a valid solid.
    packing_space = stem_top - neck_top
    if packing_space < 2.0:
        raise EngineeringError(f"DACOM DJV-2B DN{dn}: insufficient room for the two packing rings in the section-derived stem cavity")
    # Stack along the stem (X), bottom to top, each item seated on the one below:
    # neck counterbore seal | gland nut on the neck face, housing two packings and
    # pressing them with its crown | PTFE thrust washer | handle hub | stem washer |
    # stem nut | locking device.
    tw = 0.6; crown = min(0.6, packing_space * 0.15); packing_gap = min(0.20, packing_space * 0.05)
    packing_len = (packing_space - 0.15 - packing_gap - crown - tw) / 2.0
    if packing_len < 0.4:
        raise EngineeringError(f"DACOM DJV-2B DN{dn}: insufficient room for the packing stack in the section-derived stem neck")
    p1_x0 = neck_top + 0.15
    p1_x1 = p1_x0 + packing_len
    p2_x0 = p1_x1 + packing_gap
    p2_x1 = p2_x0 + packing_len
    gl_top = stem_top - tw
    packing=_xring(sr*1.75,sr,p1_x0,p1_x1,z)
    packing_2=_xring(sr*1.75,sr,p2_x0,p2_x1,z)
    body=body.cut(_xcyl(sr*1.95+gap,neck_top-0.75-gap,neck_top+1,0,z)).clean()   # seal counterbore in the neck face
    seal=_xring(sr*1.95,sr*1.08,neck_top-0.75,neck_top-0.15,z)
    thrust=_xring(sr*2.15,sr*1.10,gl_top,stem_top,z)
    gland_af=max(sr*6.2,8.0)
    gland=(cq.Workplane('YZ').polygon(6,gland_af/0.866025403784).extrude(gl_top-neck_top).val()
           .translate((neck_top,0,z)).cut(_xcyl(sr*1.1,neck_top-1,gl_top+1,0,z))
           .cut(_xcyl(sr*1.75+gap,neck_top-1,p2_x1,0,z)).clean())
    sw_t = max(0.8, thickness*0.35)
    stem_washer=_xring(sr*1.8,sr*1.05,stem_top+thickness,stem_top+thickness+sw_t,z)
    nut_x = stem_top+thickness+sw_t
    lock_af=max(sr*3.0,4.0); lock_h=max(1.0,r*0.05)
    locking=(cq.Workplane('YZ').polygon(6,lock_af/0.866025403784).extrude(lock_h).val()
             .translate((nut_x+nut_h,0,z)).cut(
                 _xcyl(sr*1.05,nut_x+nut_h-.1,nut_x+nut_h+lock_h+0.3,0,z)).clean())
    # A continuous steel lever, with separately modeled blue sleeve. Avoid
    # subtracting the entire handle tip (which could disconnect the steel).
    hub_r=max(sr*1.65,width*.65)
    hub=_xcyl(hub_r,stem_top,stem_top+thickness,0,z)
    arm_top=C-.7; arm_bottom=arm_top-thickness
    wc=max(width,sr*1.95+.5)   # flat hub land under the stem washer/nut before the crank starts
    arm=(cq.Workplane('XZ').polyline([(stem_top,z),(stem_top,z-wc),
         (arm_bottom,z-H*.40),(arm_bottom,z-H+.7),(arm_top,z-H+.7),
         (arm_top,z-H*.40),(stem_top+thickness,z-wc),(stem_top+thickness,z)]).close().extrude(width/2,both=True).val())
    handle=hub.fuse(arm).cut(_xcyl(sr,stem_top-.2,stem_top+thickness+.2,0,z)).clean()
    grip=box(thickness+1.4,width+2,grip_len,cx=C-(thickness+1.4)/2,cz=z-H+grip_len/2).cut(handle).clean()
    if p.get('lever_flip'):   # handle fitted the other way round on the stem (180 deg about the stem axis)
        handle,grip=rotate_about_x_at(handle,z,180),rotate_about_x_at(grip,z,180)
    nut=_xcyl(sr*1.55,nut_x,nut_x+nut_h,0,z).cut(_xcyl(sr,nut_x-.1,nut_x+nut_h+.1,0,z))
    parts=[('BV_Body_DRAFT',body),('BV_Cap_DRAFT',cap),('BV_Ball_DRAFT',ball),*seats,
           ('BV_AntiStaticStem_SS316_DRAFT',stem),('BV_Seal_PTFE_DRAFT',seal.clean()),
           ('BV_ThrustWasher_PTFE_DRAFT',thrust.clean()),('BV_StemPacking_1_PTFE_DRAFT',packing.clean()),
           ('BV_StemPacking_2_PTFE_DRAFT',packing_2.clean()),('BV_GlandNut_SS304_DRAFT',gland),
           ('BV_StemWasher_SS304_DRAFT',stem_washer.clean()),('BV_Handle_SS304_DRAFT',handle),
           ('BV_HandleSleeve_Plastic_DRAFT',grip),('BV_StemNut_SS304_DRAFT',nut),
           ('BV_LockingDevice_SS304_DRAFT',locking)]
    for name,s in parts:
        if not s.isValid() or len(s.Solids())!=1 or s.Volume()<=0: raise EngineeringError(f'{name} DN{dn}: invalid coordination solid')
    return parts
