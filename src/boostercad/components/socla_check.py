"""SOCLA 402B/402 coordination model, local flow +Z from 0 to B.
A/B/C/D from supplied SOCLA drawing (p4); internal profiles, thickness, spring,
seal, joint hardware and flange facing are illustrative, not fabrication data.
Drilling proxies: existing flange table, plus DN65 four-hole cast iron option
https://tpmcsteel.com/flanged-end-connection-as-en-1092-2-pn-10-pn-16-pn-25/.
Actual SOCLA drilling variant must be confirmed before ordering.
"""
from boostercad.core.manufacturer_redesign import manufacturer_record, exact_record
from boostercad.core.models import EngineeringError

NOTICE = ('SOCLA 402B/402 DRAFT: A (bore), B (length), C (bulb width), D (flange OD), PFA, materials and '
          'section layout from the SOCLA datasheet; casting wall, seat, shutter, spring, guide, central joint '
          'hardware and exact EN 1092-2 drilling variant are reconstructions. Not for fabrication or pressure qualification.')

def supported_sizes():
    return [r['dn'] for r in manufacturer_record('SOCLA_402B_402')['records']]

def dimensions(dn):
    r=exact_record('SOCLA_402B_402',dn=dn)
    return {k:float(v['value_mm']) for k,v in r['dimensions'].items()} | {'pfa_bar':r['pressure_pfa_bar'],'order_code':r['order_code']}

def patterns(dn, flange_table):
    rows=[dict(r) for r in flange_table if r['dn']==dn and r['pn'] in ('PN10','PN16') and r.get('b')]
    if dn==65:
        rows += [dict(r,holes=4) for r in rows]
    return rows

def default_pattern(dn, flange_table):
    """Drilling used when the line drilling does not match: PN16 up to DN150 (PFA 16 bar), PN10 above (PFA 10 bar)."""
    rows = patterns(dn, flange_table)
    want = 'PN16' if dn <= 150 else 'PN10'
    row = next((r for r in rows if r['pn'] == want), rows[0] if rows else None)
    if row is None: raise EngineeringError(f'SOCLA DN{dn}: no EN 1092 drilling row in the flange table')
    return row


def compatible_pattern(dn, flange_table, pcd, count, hole):
    rows=[r for r in patterns(dn,flange_table) if r['holes']==count and abs(r['pcd']-pcd)<.5 and abs(r['hole_dia']-hole)<=1.0]
    return next((r for r in rows if r['pn']=='PN10'),rows[0] if rows else None)

def parameters(dn,row,angles):
    d=dimensions(dn)
    # Thickness from mating flange table is a coordination proxy, not a SOCLA dimension.
    return dict(dn=dn, **d, length=d['B'], bore=d['A'], od=d['D'], pcd=row['pcd'], n=row['holes'], hole_dia=row['hole_dia'],
                thick=float(row['b']), rf_f=0., rf_d=None, angles=list(angles), drilling_proxy=row['pn'], role='socla', model='SOCLA 402B/402',geometry_status='DRAFT')

def color(label):
    if 'Seal' in label or 'Gasket' in label: return (.07,.08,.09)
    if 'Spring' in label or 'Rod' in label or 'Nut' in label: return (.66,.69,.72)
    if 'Bronze' in label or 'Brass' in label: return (.72,.48,.22)
    return (.045,.39,.69)

def _central_bolting(dn, D, r_plane):
    """Central joint: tie rods through the two middle flanges (datasheet items 11/12). Count/size are reconstructions.
    Middle flanges are drawn with the end-flange OD D; rods/nuts must clear the bulb where it meets the flange."""
    n = 4 if dn <= 100 else 8 if dn <= 250 else 12
    d_rod = 12 if dn <= 65 else 16 if dn <= 150 else 20 if dn <= 300 else 24
    od = max(D, 2 * (r_plane + 0.8 * d_rod + 2.0) + 2.2 * d_rod)
    pcd = od - 2.2 * d_rod
    return n, d_rod, od, pcd


def build(p):
    """Two identical 402 modules in series, flow +Z from z=0 to z=B (datasheet p.2 section / p.4 sizing)."""
    import math
    import cadquery as cq
    dn = int(p['dn']); A, B, C, D = (float(p[k]) for k in ('A', 'B', 'C', 'D'))
    tf = float(p['thick']); g = 3.0                       # central EPDM gasket thickness (item 10/13), reconstruction
    Lm = (B - g) / 2.0
    tc = tf                                              # middle flange thickness = end flange thickness
    R = C / 2.0; w = max(6.0, 0.06 * C); Ri = R - w
    d_guess = 12 if dn <= 65 else 16 if dn <= 150 else 20 if dn <= 300 else 24
    z_nut_end = Lm / 2 - tc - 1.6 * d_guess                # bulb radius where the rod end / nut sits behind the flange
    n_c, d_rod, od_c, pcd_c = _central_bolting(dn, D, math.sqrt(max(R * R - max(z_nut_end, 0.0) ** 2, 0.0)))
    V = cq.Vector
    cyl = lambda r, h, z: cq.Solid.makeCylinder(r, h, V(0, 0, z))
    def ring(ro, ri, h, z): return cyl(ro, h, z).cut(cyl(ri, h + 2, z - 1))
    def drilled(sh, z0, h, pcd, n, hd, angles):
        for a in angles:
            x, y = pcd / 2 * math.cos(math.radians(a)), pcd / 2 * math.sin(math.radians(a))
            sh = sh.cut(cq.Solid.makeCylinder(hd / 2, h + 2, V(x, y, z0 - 1)))
        return sh
    def notch(sh, z0, h, ang):
        # submersible-pump cable notch in the end flange (datasheet: "up to DN100")
        width = 0.8 * float(p['hole_dia']); depth = (D - float(p['pcd'])) / 2 + float(p['hole_dia']) / 2
        cut = cq.Solid.makeBox(depth + 2, width, h + 2, V(D / 2 - depth, -width / 2, z0 - 1))
        return sh.cut(cut.rotate(V(0, 0, 0), V(0, 0, 1), ang))
    parts = []
    hole_ang = list(p['angles']); mid_ang = [a + 180.0 / int(p['n']) for a in hole_ang]
    c_ang = [180.0 / n_c + k * 360.0 / n_c for k in range(n_c)]
    for st in (1, 2):
        z0 = (st - 1) * (Lm + g)
        zin, zout = z0, z0 + Lm                          # module flow inlet / outlet planes
        end_at_in = st == 1                              # module 1: end flange at inlet; module 2: at outlet
        zc = z0 + Lm / 2                                 # bulb centre
        # --- body: end flange + spherical bulb + middle flange, bore A ---
        bulb = cq.Solid.makeSphere(R, V(0, 0, zc), angleDegrees1=-90, angleDegrees2=90).intersect(cyl(R + 1, Lm - 2 * tf, zin + tf))
        f_end = cyl(D / 2, tf, zin if end_at_in else zout - tf)
        f_mid = cyl(od_c / 2, tc, zout - tc if end_at_in else zin)
        body = bulb.fuse(f_end).fuse(f_mid)
        # test plug boss (item 8/9) on the module 1 bulb, radial +X
        if st == 1:
            boss_r = max(8.0, 0.09 * A)
            body = body.fuse(cq.Solid.makeCylinder(boss_r, R + 4, V(0, 0, zc - 0.15 * Lm), V(1, 0, 0)))
        cavity = cq.Solid.makeSphere(Ri, V(0, 0, zc), angleDegrees1=-90, angleDegrees2=90).intersect(cyl(Ri + 1, Lm - 2 * tf, zin + tf))
        body = body.cut(cavity).cut(cyl(A / 2, Lm + 2, zin - 1))
        if st == 1:
            body = body.cut(cq.Solid.makeCylinder(0.5 * max(8.0, 0.09 * A), R + 6, V(0, 0, zc - 0.15 * Lm), V(1, 0, 0)))
        fe_z = zin if end_at_in else zout - tf
        body = drilled(body, fe_z, tf, float(p['pcd']), int(p['n']), float(p['hole_dia']), hole_ang)
        body = drilled(body, zout - tc if end_at_in else zin, tc, pcd_c, n_c, d_rod + 2.0, c_ang)
        if dn <= 100:
            for a in (mid_ang[0], mid_ang[0] + 180.0):
                body = notch(body, fe_z, tf, a)
        parts.append((f'SOCLA_Stage{st}_Body_CastIron_Epoxy', body.clean()))
        # --- seat ring (item 2, bronze) on the inlet side of the cavity ---
        s_ro = min(0.62 * A, Ri - 2.0); s_ri = 0.42 * A; s_h = max(4.0, 0.08 * A)
        cav_r = lambda z: math.sqrt(max(Ri * Ri - (z - zc) ** 2, 0.0))
        zs = zc - math.sqrt(max(Ri * Ri - (s_ro + 1.5) ** 2, 0.0))   # lowest plane where the ring clears the wall
        zs = max(zs, zin + tf + 0.5)
        parts.append((f'SOCLA_Stage{st}_Bronze_SeatRing', ring(s_ro, s_ri, s_h, zs)))
        # --- flat EPDM seal (item 5) + shutter / closing system (item 6) ---
        e_t = max(1.5, 0.025 * A); zsl = zs + s_h
        parts.append((f'SOCLA_Stage{st}_Seal_EPDM', ring(0.58 * A, 0.40 * A, e_t, zsl)))
        sh_r = 0.6 * A; sh_t = max(4.0, 0.1 * A); zsh = zsl + e_t
        stem_r = max(3.0, 0.07 * A)
        shutter = cyl(sh_r, sh_t, zsh).fuse(cyl(stem_r * 2.2, 0.15 * A, zsh + sh_t))
        sh_mat = 'Bronze_Shutter' if dn in (40, 65) else 'Shutter_CastIron_Epoxy'
        parts.append((f'SOCLA_Stage{st}_{sh_mat}', shutter))
        # --- guide (item 3) downstream: hub + three vanes to the cavity wall ---
        hub_h = max(10.0, 0.35 * A); zg = zout - tc - hub_h - 1.0
        hub_ro, hub_ri = stem_r * 2.0, stem_r + 0.4
        guide = ring(hub_ro, hub_ri, hub_h, zg)
        vane_r = min(cav_r(zg), cav_r(zg + hub_h)) - 0.8
        vt = max(2.5, 0.05 * A)
        for k in range(3):
            vane = cq.Solid.makeBox(vane_r - hub_ro + 0.5, vt, hub_h, V(hub_ro - 0.5, -vt / 2, zg))
            guide = guide.fuse(vane.rotate(V(0, 0, 0), V(0, 0, 1), 90 + 120 * k))
        parts.append((f'SOCLA_Stage{st}_Guide' + ('_Bronze' if dn == 50 else '_CastIron_Epoxy'), guide.clean()))
        # --- stem (item 7) through the guide hub ---
        z_stem0 = zsh + sh_t + 0.15 * A; z_stem1 = zg + hub_h + 0.5
        stem = cyl(stem_r, z_stem1 - z_stem0, z_stem0)
        parts.append((f'SOCLA_Stage{st}_Stem_' + ('Brass' if dn == 40 else 'Bronze'), stem))
        # --- return spring (item 4) between shutter hub and guide ---
        sp_len = zg - (zsh + sh_t) - 1.0; sp_rm = stem_r * 2.2 + 0.06 * A; wire = max(1.0, 0.018 * A)
        if sp_len > 4 * wire and sp_rm + wire < cav_r(zsh + sh_t):
            pitch = max(3 * wire, sp_len / 6)
            path = cq.Wire.makeHelix(pitch, sp_len - 2 * wire, sp_rm, V(0, 0, zsh + sh_t + wire))
            prof = cq.Wire.makeCircle(wire, V(sp_rm, 0, zsh + sh_t + wire), V(0, 1, 0))
            spring = cq.Solid.sweep(prof, [], path, isFrenet=True)
            parts.append((f'SOCLA_Stage{st}_Spring_StainlessSteel', spring))
        if st == 1:   # brass test plug (item 8) + EPDM ring (item 9)
            boss_r = max(8.0, 0.09 * A); hx = 1.6 * boss_r
            plug = cq.Workplane('YZ').polygon(6, hx / math.cos(math.pi / 6)).extrude(0.6 * boss_r).val().translate(V(R + 4 + 1.5, 0, zc - 0.15 * Lm))
            parts.append(('SOCLA_Stage1_Brass_Cap', plug))
            parts.append(('SOCLA_Stage1_Seal_EPDM_CapRing', cq.Solid.makeCylinder(boss_r, 1.5, V(R + 4, 0, zc - 0.15 * Lm), V(1, 0, 0)).cut(
                cq.Solid.makeCylinder(0.5 * boss_r, 3.5, V(R + 3, 0, zc - 0.15 * Lm), V(1, 0, 0)))))
    # --- central joint: EPDM gasket + tie rods + nuts (items 10-13) ---
    zj = Lm
    parts.append(('SOCLA_Central_Gasket_EPDM', ring((pcd_c - d_rod) / 2 - 2.0, A / 2, g, zj)))
    from boostercad.components import fasteners
    fb = fasteners.by_thread(f"M{d_rod}")                # ISO 4032 nuts on fully threaded ISO studs (tie rods)
    nut_h = fb["nut_h"]; P = fb["pitch"]
    proj = (fasteners.PROTRUSION_PITCHES + 1) * P
    z_rod0 = zj - tc - nut_h - proj; z_rod1 = zj + g + tc + nut_h + proj
    rod = fasteners.stud(fb, z_rod0, z_rod1)
    nuts = [fasteners.nut(fb, zj - tc - nut_h, z_rod0), fasteners.nut(fb, zj + g + tc, z_rod0)]
    for k, a in enumerate(c_ang):
        x, y = pcd_c / 2 * math.cos(math.radians(a)), pcd_c / 2 * math.sin(math.radians(a))
        parts.append((f'SOCLA_Central_Rod_{k+1}_M{d_rod}', rod.translate(V(x, y, 0))))
        for nt in nuts:
            parts.append((f'SOCLA_Central_Nut_{len(parts)}_M{d_rod}_ISO4032', nt.translate(V(x, y, 0))))
    for lbl, sh in parts:
        if not sh.isValid(): raise EngineeringError(f'SOCLA DN{dn}: invalid solid {lbl}')
    return parts
