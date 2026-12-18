"""TVN V651 single-sphere flexible rubber joint, galvanised steel rotary flanges (catalogue pp.179-182).
Datasheet dimensions D, k, n x d, b, L, PN are used exactly. The rubber section is scaled from the datasheet's
true-scale DN100 section drawing (see engineering_data/tvn_v651.json 'section_derivation').
Local +Z is the pipe axis; the rubber sealing faces are at z=0 and z=L.
"""
import math
from boostercad.core.fitting_data import _load
from boostercad.core.models import EngineeringError

NOTICE = ('TVN V651 rubber joint: D, k, n x d, b, L and PN exactly per TVN datasheet (EN 1092-1 / ISO 7005-1 drilling). '
          'Rubber contour scaled from the datasheet DN100 section; integral rubber faces, no gaskets. '
          'Unrestrained joint: pressure thrust must be taken by pipe anchors. Vacuum to -0.7 bar, -10..+90 C.')
STEEL, RUBBER = 7.85e-6, 1.3e-6        # kg/mm3: steel; steel/nylon-reinforced EPDM


def records(): return _load('tvn_v651.json')['records']


def dimensions(dn, length=None):
    r = next((r for r in records() if r['dn'] == dn), None)
    if r is None: raise EngineeringError(f'TVN V651: no catalogue DN{dn}. Available DN{supported_sizes()}.')
    L = min(r['lengths']) if length is None else length
    if L not in r['lengths']: raise EngineeringError(f'TVN V651 DN{dn}: L {L} mm is not offered; catalogue lengths {r["lengths"]}.')
    return dict(r, BL=L, weight_kg=r['weights_kg'][r['lengths'].index(L)])


def supported_sizes(): return [r['dn'] for r in records()]


def section(d):
    """Rubber section radii/heights from the datasheet DN100 section, as fractions of the annulus between bore and bolt holes.
    Always from the datasheet drilling, so a PN10-drilled variant keeps the catalogue rubber body."""
    R0 = d['dn'] / 2; A = d.get('body_k', d['k']) / 2 - d.get('body_d', d['d']) / 2 - R0
    return dict(R0=R0, A=A, Rl=R0 + .62 * A, t=.14 * A, Rn=R0 + .28 * A, g=.28 * A, Rco=R0 + .59 * A, Rci=R0 + .34 * A)


PN10_VARIANT_DNS = (200, 250, 300, 350)   # datasheet drills these PN16 only; technical data states PN10-16 and EN 1092-1 flanges
PN10_NOTE = 'EN 1092-1 PN10 drilling - not in the TVN dimension table; confirm availability with TVN before ordering'


def _fit(d, angles, pcd, hole_dia):
    n = d['n']; step = 360 / n
    mating = list([180 / n + i * step for i in range(n)] if angles is None else angles)   # EN 1092 / ISO 7005: holes straddle the centre lines
    if not mating: raise EngineeringError('TVN V651: missing mating flange holes')
    full = [mating[0] + i * step for i in range(n)]          # rotary flange: clocked to the mating holes
    near = lambda a, pool: min(abs((a - b + 180) % 360 - 180) for b in pool) < .1
    subset = len(mating) > n and len(mating) % n == 0 and all(near(a, mating) for a in full)   # e.g. DN65 4-hole joint on an 8-hole flange
    aligned = subset or all(near(a, full) for a in mating)
    if not aligned or (pcd is not None and abs(pcd - d['k']) > .5) or (hole_dia is not None and hole_dia > d['d'] + 1.):
        return None
    return mating, full, subset


def parameters(dn, angles=None, pcd=None, hole_dia=None, length=None):
    hole_dia = None if hole_dia is None else round(hole_dia, 3)   # STEP measurements carry float noise (23.000000000000018)
    d = dict(dimensions(dn, length), drilling=f"datasheet PN{dimensions(dn, length)['pn']}")
    fit = _fit(d, angles, pcd, hole_dia)
    if fit is None and dn in PN10_VARIANT_DNS and d['pn'] == 16:
        row = next(r for r in _load('flanges_en1092_1.json')['flanges'] if r['dn'] == dn and r['pn'] == 'PN10')
        d10 = dict(d, D=row['od'], k=row['pcd'], d=row['hole_dia'], n=row['holes'], pn=10, drilling=PN10_NOTE, body_k=d['k'], body_d=d['d'])
        fit = _fit(d10, angles, pcd, hole_dia)
        if fit is not None: d = d10
    if fit is None:
        n_m = len(angles) if angles else '?'
        mate = f"{n_m} x {'?' if hole_dia is None else f'{hole_dia:.4g}'} mm on k{'?' if pcd is None else f'{pcd:.4g}'}"
        raise EngineeringError(f"TVN V651 DN{dn}: pump/line flange ({mate}) does not bolt to the V651 datasheet drilling PN{d['pn']} "
                               f"{d['n']} x {d['d']} mm on k{d['k']}; approved transition required.")
    mating, full, subset = fit; s = section(d)
    pattern_ok = (subset or len(mating) == d['n']) and (hole_dia is None or abs(hole_dia - d['d']) <= 1.0)
    return dict(d, model='TVN V651', role='flex', length=d['BL'], od=d['D'], thick=s['t'] + d['b'], land_t=s['t'], bore=float(dn),
                rf_d=2 * s['Rl'], rf_f=0., pcd=d['k'], hole_dia=d['d'], angles=full, bolt_angles=full if subset else None,
                mating_hole_count=len(mating), mating_pcd=pcd, mating_hole_dia=hole_dia, mating_pattern_ok=pattern_ok,
                pressure_bar=d['pn'], geometry_status='DATASHEET+DERIVED_SECTION')


def color(label):
    if 'Body' in label: return (.07, .07, .08)
    if 'Wire' in label: return (.50, .50, .53)
    return (.74, .76, .78)                      # galvanised steel


def build(p):
    import cadquery as cq
    from boostercad.geometry.cadutil import cylinder
    if 'model' not in p: p = parameters(p['dn'], angles=p.get('angles'), pcd=p.get('pcd'), hole_dia=p.get('hole_dia'), length=p.get('length'))
    L, b, D = p['BL'], p['b'], p['D']; s = section(p)
    R0, Rl, t, Rn, g, Rco, Rci = (s[k] for k in ('R0', 'Rl', 't', 'Rn', 'g', 'Rco', 'Rci'))
    w2 = (Rl - Rn) / 2; zc = t + g - w2; z1, z2 = t + b, L - t - b   # groove: straight wall + full-round bottom at depth g
    rubber = (cq.Workplane('XZ').moveTo(R0, 0).lineTo(Rl, 0).lineTo(Rl, zc).threePointArc((Rn + w2, t + g), (Rn, zc))
              .lineTo(Rn, z1).threePointArc((Rco, L / 2), (Rn, z2)).lineTo(Rn, L - zc)
              .threePointArc((Rn + w2, L - t - g), (Rl, L - zc)).lineTo(Rl, L).lineTo(R0, L)
              .lineTo(R0, z2).threePointArc((Rci, L / 2), (R0, z1)).close().revolve(360, (0, 0), (0, 1)).val())
    wires = [cq.Solid.makeTorus(Rn + w2, .4 * w2).translate((0, 0, z)) for z in (zc, L - zc)]   # steel bead rings
    c = min(2., .1 * b)

    def flange(z0):
        f = (cq.Workplane('XZ').moveTo(Rn, z0).lineTo(D / 2 - c, z0).lineTo(D / 2, z0 + c).lineTo(D / 2, z0 + b - c)
             .lineTo(D / 2 - c, z0 + b).lineTo(Rn, z0 + b).close().revolve(360, (0, 0), (0, 1)).val())
        for a in p['angles']:
            f = f.cut(cylinder(p['d'] / 2, b + 2, z0 - 1, p['k'] / 2 * math.cos(math.radians(a)), p['k'] / 2 * math.sin(math.radians(a))))
        return f.cut(rubber).clean()
    out = [('V651_Flange_A_GalvSteel', flange(t)), ('V651_Body_EPDM', rubber.cut(wires[0]).cut(wires[1]).clean()),
           ('V651_Flange_B_GalvSteel', flange(L - t - b)), ('V651_BeadWire_A', wires[0]), ('V651_BeadWire_B', wires[1])]
    for label, sh in out:
        if not sh.isValid() or len(sh.Solids()) != 1: raise EngineeringError(f'TVN V651 DN{p["dn"]}: invalid {label}')
    return out


def mass_kg(parts):
    return sum(sh.Volume() * (RUBBER if 'Body' in lbl else STEEL) for lbl, sh in parts)
