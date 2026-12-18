"""ZETKAMA Fig.821 multi-variant coordination reconstruction.
Local z=0 outlet, z=L inlet. Published envelope, material variants, pressure
classes, drilling and screen data: official catalogue edition 01/2026. Unpublished
casting, flange thickness/facing and internal geometry remain DRAFT study geometry.
"""
import math
from boostercad.core.fitting_data import strainer
from boostercad.core.models import EngineeringError
NOTICE = ('ZETKAMA Fig.821 multi-variant DRAFT: published envelope, material/pressure options, flange D/K/n×d and screen mesh options. '
          'Casting profile, flange thickness/facing, cover fasteners, internal seat and actual screen slot geometry remain reconstruction proxies. '
          'Not for fabrication; verify pressure-temperature rating, screen removal, pressure loss and NPSH.')

def _angle_gap(a, b):
    return abs((float(a) - float(b) + 180.0) % 360.0 - 180.0)


def _best_catalogue_clocking(mating_angles, hole_count):
    """Rotate the catalogue drilling to align the largest possible subset of mating holes.

    This only chooses the visual clocking of the manufacturer's unchanged flange
    pattern. It never changes the catalogue PCD, hole count or hole diameter.
    """
    step = 360.0 / int(hole_count)
    angles = [float(a) % 360.0 for a in (mating_angles or [])]
    if not angles:
        return [i * step for i in range(int(hole_count))], 0

    candidates = [(a - i * step) % 360.0 for a in angles for i in range(int(hole_count))]
    best = None
    for phase in candidates:
        full = [(phase + i * step) % 360.0 for i in range(int(hole_count))]
        gaps = sorted((_angle_gap(a, b), ai, bi)
                      for ai, a in enumerate(angles)
                      for bi, b in enumerate(full))
        used_a, used_b, matched, total_gap = set(), set(), 0, 0.0
        for gap, ai, bi in gaps:
            if gap > 0.1:
                break
            if ai not in used_a and bi not in used_b:
                used_a.add(ai); used_b.add(bi); matched += 1; total_gap += gap
        score = (matched, -total_gap, -phase)
        if best is None or score > best[0]:
            best = (score, full, matched)
    return best[1], best[2]


def parameters(p):
    """Return the selected manufacturer's Fig.821 option and retain the mating pattern.

    Manufacturer drilling is never altered to fit the pump. The full direct-joint
    screen includes PCD, hole count, hole clocking and hole diameter. Pressure class,
    facing and material compatibility still require manufacturer joint verification.
    """
    dn = int(p['dn'])
    variant = str(p.get('strainer_variant', p.get('variant_id', 'A-PN16')))
    screen_code = str(p.get('strainer_screen_code', p.get('screen_code', 'AUTO')))
    s = strainer(dn, variant, screen_code)
    mating_angles = [float(a) for a in p.get('angles', [])]
    mating_n = int(p.get('n', len(mating_angles)))
    mating_pcd = float(p['pcd']) if p.get('pcd') is not None else None
    mating_hole_dia = float(p['hole_dia']) if p.get('hole_dia') is not None else None
    mating_od = float(p['od']) if p.get('od') is not None else None
    full, aligned = _best_catalogue_clocking(mating_angles, s['hole_count'])
    pcd_match = mating_pcd is not None and abs(mating_pcd - float(s['pcd_mm'])) <= 0.5
    count_match = mating_n == int(s['hole_count'])
    clocking_match = aligned == len(mating_angles) and len(mating_angles) == mating_n
    hole_dia_match = mating_hole_dia is not None and abs(mating_hole_dia - float(s['hole_dia_mm'])) <= 0.5
    od_match = mating_od is not None and abs(mating_od - float(s['od_mm'])) <= 2.0
    # `thick` is inherited from a generic flange envelope by existing planner code.
    # The Fig.821 brochure does not publish the component flange thickness/facing.
    model = f"ZETKAMA Fig.821 {s['material_code']} {s['pressure_class']}"
    return dict(
        p,
        H=float(s['H']), H1=float(s['H1']), screen_d=float(s['screen_d']),
        screen_len=float(s['screen_len']), mesh_mm=float(s['mesh_mm']),
        mesh_per_cm2=float(s['mesh_per_cm2']), drain_G=s['drain_G'],
        length=float(s['L']), od=float(s['od_mm']), pcd=float(s['pcd_mm']),
        n=int(s['hole_count']), hole_dia=float(s['hole_dia_mm']), angles=full,
        mating_hole_count=mating_n, mating_pcd=mating_pcd,
        mating_hole_dia=mating_hole_dia, mating_flange_od=mating_od,
        mating_angles=mating_angles, mating_standard_candidate=p.get('mating_standard_candidate'),
        mating_pcd_match=bool(pcd_match), mating_count_match=bool(count_match),
        mating_clocking_match=bool(clocking_match), mating_hole_dia_match=bool(hole_dia_match),
        mating_od_match=bool(od_match), aligned_mating_hole_count=int(aligned),
        mating_pattern_geometry_ok=bool(pcd_match and count_match and clocking_match),
        # Hole diameter mismatch is evaluated separately with common bolt/washer
        # geometry; it must not be confused with a PCD/count/clocking mismatch.
        mating_pattern_ok=bool(pcd_match and count_match and clocking_match),
        variant_id=s['variant_id'], material_code=s['material_code'], body_material=s['body_material'],
        pressure_code=s['pressure_code'], pressure_class=s['pressure_class'],
        nominal_pressure_bar=s['nominal_pressure_bar'], flange_standard=s['flange_standard'],
        max_temperature_C=s['max_temperature_C'], pressure_temperature=s['pressure_temperature'],
        screen_code=s['screen_code'], screen_designation=s['screen_designation'],
        screen_status=s['screen_status'], materials=s['materials'], source=s['source'],
        source_edition=s['source_edition'], face_thickness_status=s['face_thickness_status'],
        facing_status=s['facing_status'], flange_thickness_geometry_status='DRAFT_PROXY',
        model=model, geometry_status='DRAFT',
    )

def color(label):
    if 'Gasket' in label: return (.18,.18,.18)
    if 'Screen' in label or 'Basket' in label or 'Stud' in label or 'Nut' in label or 'Plug' in label: return (.69,.72,.75)
    return (.12,.34,.64)

def build(p, *, return_test_geometry=False):
    import cadquery as cq
    from boostercad.components.piping import flange
    from boostercad.geometry.cadutil import cylinder, ring, hex_prism
    from boostercad.components.hardware import bolt_positions
    # Caller may be an old saved Part; always revalidate and use actual catalogue drilling.
    if 'model' not in p: p=parameters(p)
    L,H,C,B=(p[k] for k in ('length','H','screen_d','screen_len'))
    r=p['bore']/2; sr=C/2; tf=p['thick']+float(p.get('rf_f') or 0)
    wall=max(2.5,min(12.,C*.065)); sw=max(.5,min(1.5,C*.012)); cavity=sr+wall*.65
    neck=min(r+wall,p['pcd']/2-p['hole_dia']/2-1.0)
    if neck<=r: raise EngineeringError('ZETKAMA flange neck insufficient for requested bore')
    # The branch inclines toward the outlet. Local +x is upward when mounted horizontally.
    angle=math.radians(35); v=cq.Vector(-math.cos(angle),0,-math.sin(angle)); u=cq.Vector(0,1,0)
    seat=cq.Vector(0,0,L*.70)
    def loc(sh):return sh.moved(cq.Location(cq.Plane(origin=seat,xDir=u,normal=v)))
    cover_r=cavity+wall*2.0+max(5.,C*.075)
    cap_t=max(5.,wall*1.25); gt=1.5
    # Cover studs: ISO metric (M8 minimum), ISO 4032 nuts, ISO 273 medium clearance holes; size follows the wall.
    from boostercad.components import fasteners
    fz=fasteners.nearest_iso(max(8.,wall*.76)); studr=fz['d']/2; nut_h=fz['nut_h']; hr=fasteners.clearance_hole(fz)/2
    count=4 if p['dn']<=100 else 6 if p['dn']<=200 else 8
    bolt_r=max((cover_r+cavity)/2,cavity+wall*.5+hr)
    cover_r=max(cover_r,bolt_r+fz['e']/2+1.)
    positions=bolt_positions(bolt_r*2,[360*j/count for j in range(count)])
    pr=5.0 if p['drain_G']=='3/8' else 6.5
    # Set H using actual projected cap and hardware geometry, not only the cover disk.
    def face_for_angle():
        samples=[cylinder(cover_r,cap_t,gt),hex_prism(pr*2.6,3.,gt+cap_t+1)]
        samples.extend(hex_prism(fz['nut_af'],nut_h,gt+cap_t,studr*2).translate((x,y,0)) for x,y in positions)
        extra=max(-loc(sh).BoundingBox().xmin for sh in samples)
        return (H-extra)/math.cos(angle)
    face=face_for_angle()
    if face<=B+wall:
        angle=math.radians(48);v=cq.Vector(-math.cos(angle),0,-math.sin(angle))
        face=face_for_angle()
    if face<=B+wall:
        raise EngineeringError(f'ZETKAMA DN{p["dn"]}: screen length does not fit study housing')
    # Integral casting: main neck, sloping chamber, cover flange and both end flanges.
    fa=flange(dict(p,angles=[-a for a in p['angles']])).rotate((0,0,0),(1,0,0),180)
    fb=flange(p).translate((0,0,L))
    outer=cylinder(neck,L-2*tf+2,tf-1).fuse(fa).fuse(fb)
    # Limit upper branch end to avoid extending through the inlet flange.
    start=-min(sr*.40,L*.08)
    outer=outer.fuse(loc(cylinder(cavity+wall,face-start,start))).fuse(loc(cylinder(cover_r,cap_t,face-cap_t)))
    # Main bore + open angled cavity, with an integral separating web at screen mouth.
    main=cylinder(r,L+2,-1)
    chamber=loc(cylinder(cavity,face-start+.01,start))
    fluid=main.fuse(chamber)
    # A plane perpendicular to the screen axis divides dirty inlet and clean outlet.
    # Clip web to the existing cavity; leave only the screen ID as the inlet aperture.
    span=max(L,H)*3; seat_t=max(2.,wall*.6)
    web=loc(cq.Solid.makeBox(span,span,seat_t,cq.Vector(-span/2,-span/2,0))).intersect(fluid)
    web=web.cut(loc(cylinder(sr-sw,seat_t+2,-1)))
    body=outer.cut(fluid).fuse(web).clean()
    # Model cover hardware as independently seated solids; smooth studs and plug proxies.
    cap= cylinder(cover_r,cap_t,face+gt)
    gasket=ring(cover_r,cavity,gt,face)
    parts=[]
    for i,(x,y) in enumerate(positions,1):
        hole=loc(cylinder(hr,cap_t+1,face-cap_t-.5,x,y));body=body.cut(hole)
        cap=cap.cut(cylinder(hr,cap_t+2,face+gt-1,x,y));gasket=gasket.cut(cylinder(hr,gt+2,face-1,x,y))
        z_lo=face-cap_t; z_hi=face+gt+cap_t+nut_h+(fasteners.PROTRUSION_PITCHES+1)*fz['pitch']
        parts.append((f"Z821_Stud_{i}_{fz['thread']}",loc(fasteners.stud(fz,z_lo,z_hi).translate((x,y,0)))))
        parts.append((f"Z821_Nut_{i}_{fz['thread']}_ISO4032",loc(fasteners.nut(fz,face+gt+cap_t,z_lo).translate((x,y,0)))))
    # Screen from seat to its published B length, independently closed at the bottom.
    # Slotted visualization only; actual mesh size and density are stored in the record.
    z0=seat_t; length=B; end_screen=z0+length
    if end_screen>=face: raise EngineeringError('ZETKAMA screen interferes with cover')
    collar=max(2.,min(6.,B*.06)); screen=ring(sr,sr-sw,length,z0)
    for j in range(16):
        slot=cq.Solid.makeBox(sw+3,max(1.,sr*.12),length-2*collar,cq.Vector(sr-sw-1,-max(1.,sr*.12)/2,z0+collar))
        screen=screen.cut(slot.rotate((0,0,0),(0,0,1),j*22.5))
    bottom=cylinder(sr-sw,sw,end_screen-sw)
    # Keep the closed screen seated on the web; no direct unfiltered axial route.
    screen=screen.fuse(bottom).clean()
    # Reinforcement collar outside mesh at DN50+; support basket at DN150+.
    if p['dn']>=50:
        parts.append(('Z821_Screen_Reinforcement',loc(ring(sr+sw,sr,collar,z0))))
    if p['dn']>=150:
        basket=ring(sr+sw*2,sr+sw,length-2*collar,z0+collar)
        for j in range(12):
            slot=cq.Solid.makeBox(sw+4,sr*.32,length-2*collar-2,cq.Vector(sr+sw-1,-sr*.16,z0+collar+1))
            basket=basket.cut(slot.rotate((0,0,0),(0,0,1),j*30))
        parts.append(('Z821_Supporting_Basket',loc(basket)))
    # Drain plug through the cover, no solid overlap. Thread form is not modelled.
    cap=cap.cut(cylinder(pr,cap_t+2,face+gt-1))
    plug=cylinder(pr,cap_t,face+gt).fuse(hex_prism(pr*2.6,3.,face+gt+cap_t+1))
    # connect stem and head with shoulder through the gasket bore
    plug=plug.fuse(cylinder(pr,1.,face+gt+cap_t))
    parts.extend([('Z821_Integral_Cast_Body',body),('Z821_Screen_Slotted_PROXY',loc(screen)),('Z821_Cover_Gasket',loc(gasket)),('Z821_Removable_Cover',loc(cap)),('Z821_Drain_Plug_Smooth_PROXY',loc(plug)),('Z821_Plug_Gasket',loc(ring(pr*1.3,pr,1.,face+gt+cap_t)))])
    for name,sh in parts:
        if not sh.isValid() or len(sh.Solids())!=1: raise EngineeringError(f'{name}: invalid or disconnected solid')
    if return_test_geometry:
        return parts, fluid, loc(cylinder(sr,length,z0)), loc(cylinder(sr+sw*2 if p["dn"]>=150 else sr+sw if p["dn"]>=50 else sr,length,z0)), v, face, end_screen
    return parts
