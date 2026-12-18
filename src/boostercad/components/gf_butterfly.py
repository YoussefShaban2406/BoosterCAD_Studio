"""GF 039 coordination model reconstructed from the GF datasheets.

NOT manufacturer CAD. Published and used: L, H1, H2, H3, H4, d1/d2/d3/d4/S and Q (GF 039 datasheet 09/2026-A p23/25);
hand lever L1/L2/H3 (GF DK product range p387, type 039M); reduction gear with handwheel (type 039G) from GF DK
p388/p385 and 2026-A p31, built by gf_gear.py. The disc radius follows from the published face chord Q:
R = hypot(Q/2, L/2) (the open disc edge crosses both faces on the chord Q), the same rule as the planner's
disc-clearance spool; the liner bore equals R (line contact on the spherical sealing edge). Body outline, liner
section, disc plate and spherical-edge section, double-D drive flats (width S), lever section, index plate and latch are DRAFT
reconstructions. Flow axis +Z, stem +X. No pressure rating, fabrication or clearance qualification is implied.
"""
from boostercad.core.manufacturer_redesign import exact_record, manufacturer_record
from boostercad.core.models import EngineeringError

MODEL = 'GF 039 wafer butterfly valve'
NOTICE = ('GF 039 coordination DRAFT: mounting length, shaft/actuator dimensions and disc face chord Q from GF 09/2026-A '
          'pages 23/25, hand lever reach/height from GF DK p387; casting, liner, disc plate section, drive flats, lever '
          'section and index plate are reconstructions, not manufacturer CAD or fabrication geometry.')


def supported_sizes():
    return sorted(r['dn'] for r in manufacturer_record('GF_038_039')['records']
                  if r['model']=='039' and r['actuation']=='bare_shaft')


def parameters(dn, cfg, angle, body_od, pcd, hole_dia, bolt_angles=()):
    if cfg not in ('lever','normal','disc','gear') or not 0 <= float(angle) <= 90:
        raise EngineeringError('GF 039 requires a valid operator option and angle 0..90 degrees')
    row=exact_record('GF_038_039',model='039',dn=dn,actuation='bare_shaft')
    dims={k:float(v['value_mm']) for k,v in row['dimensions'].items()}
    notes=[]; lever=None; gear=None
    if cfg=='lever' and dn>300:
        cfg='normal'; notes.append(f'GF 039 DN{dn}: no hand lever kit listed above DN300 (p48); bare shaft shown, operator clearance not checked.')
    elif cfg=='lever':
        lv=manufacturer_record('GF_038_039')['hand_lever_dk']['rows'][str(int(dn))]
        lever={k:float(lv[k]) for k in ('L1','L2','H3')}
    elif cfg=='gear':
        from boostercad.components import gf_gear
        gear=gf_gear.record(dn)
        notes.append(f'GF 039G DN{dn}: reduction gear with handwheel, {gf_gear.NOTICE}')
    if dn>300:
        notes.append(f'GF 039 DN{dn}: manual rating PN10 (p2); check duty pressure and exact flange variant before selection.')
    return dict(mode='gf039',manufacturer='GF Piping Systems',model=MODEL, dn=dn,
                T=dims['L'],dims=dims,config=cfg,angle=float(angle),body_od=float(body_od),
                pcd=float(pcd),hole_dia=float(hole_dia),bolt_angles=list(bolt_angles),
                lever=lever,gear=gear,geometry_status='DRAFT',source_page=row['source_page']),notes


def build(p):
    import math
    import cadquery as cq
    from boostercad.geometry.cadutil import cylinder, ring, box
    from boostercad.components.valves import _xcyl, rotate_about_x_at
    d=p['dims']; dn=float(p['dn']); L=d['L']; z=L/2; a=p['angle']; cfg=p['config']
    H1,H2,H3,H4=(d[k] for k in ('H1','H2','H3','H4'))
    r4=d['d4']/2; S=d.get('S')
    R=math.hypot(d['Q']/2,L/2)            # disc radius from the published face chord Q
    liner_ro=R+max(3.0,.04*dn)
    # Drawing-inspired outer ring and four curved guide ears. Undimensioned
    # visual features intentionally kept distinct from published dimensions.
    ro=min(p['body_od']/2, H1-2, max(liner_ro+5, .72*dn))
    if ro<=liner_ro+2: raise EngineeringError(f'GF 039 DN{dn}: draft ring does not fit the available stud clearance')
    body=ring(ro,liner_ro,L)
    pcd=p['pcd']/2; hole=p['hole_dia']/2
    # Thin curved alignment ears, like the front elevation on page 27.
    # Sector dimensions are visual approximations, NOT manufacturer drilling.
    for angle in (45,135,225,315):
        start=angle-20; end=angle+20
        r_outer=pcd+hole+max(2.0,.025*dn)
        r_inner=max(ro-2,pcd-hole-max(1.0,.015*dn))
        def pt(r,t): return (r*math.cos(math.radians(t)),r*math.sin(math.radians(t)))
        # closed annular sector connected to ring by radial ends
        w=(cq.Workplane('XY').moveTo(*pt(ro-1,start)).lineTo(*pt(r_outer,start))
           .threePointArc(pt(r_outer,angle),pt(r_outer,end)).lineTo(*pt(ro-1,end))
           .threePointArc(pt(ro-1,angle),pt(ro-1,start)).close().extrude(L).val())
        if r_inner<r_outer-2:
            s0=start+5; s1=end-5; slot_r0=max(ro+.4,r_inner); slot_r1=r_outer-max(2.0,.025*dn)
            if slot_r1>slot_r0:
                slot=(cq.Workplane('XY').workplane(offset=-1).moveTo(*pt(slot_r0,s0)).lineTo(*pt(slot_r1,s0))
                      .threePointArc(pt(slot_r1,angle),pt(slot_r1,s1)).lineTo(*pt(slot_r0,s1))
                      .threePointArc(pt(slot_r0,angle),pt(slot_r0,s0)).close().extrude(L+2).val())
                w=w.cut(slot)
        body=body.fuse(w)
    neck_r=min(L*.44,max(r4*1.65, d['d3']*.20))
    body=body.fuse(_xcyl(neck_r,ro-3,H2-H3,0,z))
    body=body.fuse(_xcyl(neck_r*.8,-H1,-ro+3,0,z))
    # keep actual bottom coordinate; do not infer a pressure wall from it
    body=body.intersect(box(H2+H1+10,4*(pcd+hole+10),L+2,cx=(H2-H1+10)/2,cz=z))
    # Re-open passage and shaft bore. Subtract the actual planned stud axes
    # (assembly-fit clearance proxy; not a manufacturer hole pattern).
    body=body.cut(cylinder(liner_ro,L+2,-1)).cut(_xcyl(r4,-H1-1,H2+1,0,z))
    for t in p['bolt_angles']:
        x,y=pcd*math.cos(math.radians(t)),pcd*math.sin(math.radians(t))
        body=body.cut(cylinder(hole,L+2,-1,x,y))
    # Published ISO 5211 interface: top plate OD, PCD, hole diameter, thickness.
    plate=_xcyl(d['d3']/2,H2-H3,H2,0,z).cut(_xcyl(r4,H2-H3-1,H2+1,0,z))
    for t in (45,135,225,315):
        y=d['d2']/2*math.cos(math.radians(t)); zz=z+d['d2']/2*math.sin(math.radians(t))
        plate=plate.cut(_xcyl(d['d1']/2,H2-H3-1,H2+1,y,zz))
    body=body.fuse(plate).clean()
    liner=ring(liner_ro,R,L).cut(_xcyl(r4,-H1-1,H2+1,0,z))
    # Disc (closed frame: faces normal to Z): flat plate of thickness t_p with a diametral through-shaft hub bar
    # along X, the whole trimmed by the sphere R about the valve centre (turned spherical sealing edge; the disc
    # stays inside the liner bore R at any angle). Bored d4 with double-D drive flats of width S along the full hub
    # (keyway sizes: round bore, key not dimensioned). Only planes, cylinders and the sphere: every edge is an exact
    # line or circle, machinable from plate or a casting. Sections DRAFT. 0.05 mm modelling clearance in place of
    # the seat interference.
    Rd=R-.05; r_b=r4+max(3.0,.45*r4)
    t_p=min(.42*L,max(4.0,.12*R+.3*d['d4']),2*r_b-2)
    disc=(cylinder(R+2,t_p,z-t_p/2).fuse(_xcyl(r_b,-R-3,R+3,0,z))
          .intersect(cq.Solid.makeSphere(Rd,cq.Vector(0,0,z),angleDegrees1=-90,angleDegrees2=90)))
    def shaft_section(x0,x1,flats):
        c=_xcyl(r4,x0,x1,0,z)
        return c.intersect(box(x1-x0+2,2*r4+2,flats,cx=(x0+x1)/2,cz=z)) if flats else c
    w_f=S if S and S<2*r4 else None
    disc=disc.cut(shaft_section(-R-2,R+2,w_f)).clean()
    shaft=_xcyl(r4,-H1,-R-.5,0,z).fuse(shaft_section(-R-.5,R+.5,w_f)).fuse(_xcyl(r4,R+.5,H2,0,z))
    if cfg in ('normal','lever','gear'):
        end=box(H4,S,S,cx=H2+H4/2,cz=z).intersect(_xcyl(r4,H2-1,H2+H4+1,0,z)) if S else _xcyl(r4,H2,H2+H4,0,z)  # keyway not dimensioned
        shaft=shaft.fuse(end)
    disc=rotate_about_x_at(disc,z,a).clean(); shaft=rotate_about_x_at(shaft.clean(),z,a).clean()
    parts=[('GF039_Body_DRAFT',body),('GF039_Liner_DRAFT',liner),('GF039_Disc_DRAFT',disc),('GF039_Shaft_DRAFT',shaft)]
    if cfg=='lever':
        parts+=_lever_kit(p,d,z,a)
    elif cfg=='gear':
        from boostercad.components import gf_gear
        parts+=gf_gear.build_kit(p,d,z,a)
    for name,s in parts:
        if not s.isValid() or len(s.Solids()) != 1 or s.Volume()<=0:
            raise EngineeringError(f'{name}: invalid GF coordination geometry DN{dn}')
    return parts


def _lever_kit(p,d,z,a):
    """Hand lever kit on the ISO 5211 flange: index plate (detents every 10 deg, 0-90), cranked lever with square
    socket on the shaft end, latch pin and grip. Published: L1 (back of head), L2 (tip), H3 (lever top above H2).
    Built with the lever along +Y (closed), turned by the disc angle; lever_flip mounts the kit on the other side."""
    import math
    import cadquery as cq
    from boostercad.geometry.cadutil import box
    from boostercad.components.valves import _xcyl, rotate_about_x_at
    lv=p['lever']; L1,L2=lv['L1'],lv['L2']; H2,H4=d['H2'],d['H4']; S=d['S']; r4=d['d4']/2
    big=L2>500
    t_ip=6.0 if big else 5.0; t_a=8.0 if big else 6.0; w=44.0 if big else 34.0 if L2>220 else 28.0
    r_pin=4.0 if big else 3.0; x_top=H2+lv['H3']; x_mt=x_top-1.5            # metal top; the grip gives the published top
    r_hub=.707*S+max(6.0,.45*S); x_h0=H2+t_ip+.5
    R_n=max(d['d3']/2+r_pin+3.0,r_hub+12.0); R_p=R_n+r_pin+4.0
    xa0=H2+H4-t_a
    crank=x_mt-t_a-xa0>=2*t_a
    if not crank: xa0=x_mt-t_a
    def yz(r,phi): return r*math.cos(math.radians(phi)),z+r*math.sin(math.radians(phi))
    # index plate: ISO flange disc + detent sector, 4 x d1 holes on d2 (bolted with the ISO flange), shaft clearance
    plate=_xcyl(d['d3']/2,H2,H2+t_ip,0,z)
    sector=(cq.Workplane('YZ').moveTo(0,z).lineTo(*yz(R_p,-8)).threePointArc(yz(R_p,45),yz(R_p,98)).close()
            .extrude(t_ip).val().translate((H2,0,0)))
    plate=plate.fuse(sector).cut(_xcyl(.707*S+.5,H2-1,H2+t_ip+1,0,z))
    for t in (45,135,225,315):
        plate=plate.cut(_xcyl(d['d1']/2,H2-1,H2+t_ip+1,*yz(d['d2']/2,t)))
    for k in range(10):
        slot=box(t_ip+2,R_p+2-(R_n-r_pin-1),2*r_pin+.6,cx=H2+t_ip/2,cy=(R_n-r_pin-1+R_p+2)/2,cz=z)
        plate=plate.cut(rotate_about_x_at(slot,z,10*k))
    # lever: hub on the square, flat plate with a rounded back end at L1, 45 deg crank up to the grip level
    u1=R_n+r_pin+6.0; rise=x_mt-t_a-xa0 if crank else 0.0; u2=u1+rise; k=t_a*(math.sqrt(2)-1)
    pts=([(xa0,-L1+w/2),(xa0,u1),(xa0+rise,u2),(xa0+rise,L2-1.5),(x_mt,L2-1.5),(x_mt,u2-k),(xa0+t_a,u1-k),(xa0+t_a,-L1+w/2)] if crank else
         [(xa0,-L1+w/2),(xa0,L2-1.5),(x_mt,L2-1.5),(x_mt,-L1+w/2)])
    arm=cq.Workplane('XY').polyline(pts).close().extrude(w/2,both=True).val().translate((0,0,z))
    lever=(arm.fuse(cq.Solid.makeCylinder(w/2,t_a,cq.Vector(xa0,-L1+w/2,z),cq.Vector(1,0,0)))
           .fuse(_xcyl(r_hub,x_h0,xa0+.01,0,z))
           .cut(box(x_mt-x_h0+4,S+.2,S+.2,cx=(x_h0+x_mt)/2,cz=z))
           .cut(cq.Solid.makeCylinder(r_pin+.1,t_a+2,cq.Vector(xa0-1,R_n,z),cq.Vector(1,0,0)))).clean()
    engaged=abs(a/10-round(a/10))<1e-6
    pin_x0=H2+1.0 if engaged else H2+t_ip+.3
    pin=cq.Solid.makeCylinder(r_pin,xa0+t_a-pin_x0,cq.Vector(pin_x0,R_n,z),cq.Vector(1,0,0))
    g_len=min(.4*L2,L2-u2-5.0) if crank else .3*L2
    grip=box(t_a+3.0,g_len,w+3.0,cx=x_top-(t_a+3.0)/2,cy=L2-g_len/2,cz=z).cut(lever).clean()
    turn=a+(180 if p.get('lever_flip') else 0)
    kit=[('GF039_IndexPlate_DRAFT',rotate_about_x_at(plate.clean(),z,180) if p.get('lever_flip') else plate.clean()),
         ('GF039_Lever_DRAFT',rotate_about_x_at(lever,z,turn)),('GF039_Lever_Grip_DRAFT',rotate_about_x_at(grip,z,turn)),
         ('GF039_Latch_DRAFT',rotate_about_x_at(pin,z,turn))]
    return kit


def color(label):
    if 'GF039G_' in label:
        from boostercad.components.gf_gear import color as gear_color
        return gear_color(label)
    if 'Liner' in label or 'Grip' in label: return (.10,.10,.10)
    if 'Lever' in label: return (.85,.12,.08)
    if 'Disc' in label or 'Shaft' in label or 'IndexPlate' in label or 'Latch' in label: return (.68,.72,.76)
    return (.08,.24,.65)
