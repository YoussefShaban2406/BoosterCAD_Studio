"""GWS PressureWave PWB inline coordination reconstruction, NOT a fabrication design.
Only catalogue overall A/B, capacity, R1 interface designation and materials are sourced.
All profiles, thicknesses, stem/seat dimensions and air-valve internals are study geometry.
Local Z=0 at bottom of male connection. No pressure-vessel strength certification.
"""
from boostercad.core import fitting_data as FD
NOTICE = ('GWS PressureWave PWB inline: 10 bar catalogue product, 1 inch BSPT male; '
          'shell, diaphragm, liner, valve, reinforcement and mounting boss geometry reconstructed DRAFT. '
          'Smooth thread proxy; confirm controlled drawing, mating female R/Rp/Rc fitting, '
          'maximum pressure including transients, precharge, support load and weld design before manufacture.')
STEM_R = 33.249/2 # R1 basic gauge-plane major diameter; smooth proxy, NOT gauged
STEM_LENGTH = 18.0 # study layout only
BORE_R = 11.0 # study passage, not manufacturer-specified
BOSS_OD = 48.0
BOSS_HEIGHT = 32.0
ENGAGEMENT = 14.0
TAP_BORE = 2*BORE_R


def dimensions(litres):
    d=FD.vessel(litres)
    if d.get('family')!='GWS PressureWave': raise ValueError('Not a PressureWave inline size')
    return d


def build(p):
    import cadquery as cq
    from boostercad.geometry.cadutil import cylinder,ring
    import math
    R=p['D']/2; H=p['H']; lo=22.; hi=H-14.; mid=(lo+hi)/2
    # Independent reconstruction of formed heads from reference appearance, not a die drawing.
    t=1.8; liner_t=1.5; dome=min(.31*p['D'],(hi-lo)*.42); seam=1.2; r=R-seam
    def half(rad,zend,zmid,depth):
        # Smooth elliptical head from equator to pole, then revolve around Z.
        sign=1 if zmid>zend else -1
        zjoin=zend+sign*depth
        pts=[(rad*math.sin(a*math.pi/2/12),zend+sign*depth*(1-math.cos(a*math.pi/2/12))) for a in range(1,13)]
        return (cq.Workplane('XZ').moveTo(0,zend).spline(pts,includeCurrent=True)
                .lineTo(rad,zmid).lineTo(0,zmid).close().revolve(360,(0,0),(0,1)).val())
    lower_outer=half(r,lo,mid,dome); upper_outer=half(r,hi,mid,dome)
    lower_inner=half(r-t,lo+t,mid,dome-t); upper_inner=half(r-t,hi-t,mid,dome-t)
    # Upper/lower shell seam is integral to lower shell. The ring sets actual OD.
    lower=lower_outer.cut(lower_inner).fuse(ring(R,r-t,3.,mid-3.)).cut(cylinder(19.,mid,0)).clean()
    upper=upper_outer.cut(upper_inner).cut(cylinder(5.,20.,hi-10)).clean()
    liner_inner=half(r-t-liner_t,lo+t+liner_t,mid-3.,dome-t-liner_t)
    liner_outer=half(r-t,lo+t,mid-3.,dome-t)
    liner=liner_outer.cut(liner_inner).cut(cylinder(19.,mid,0)).clean()
    # Clench ring and diaphragm (fixed, illustrative neutral state; not a replaceable bladder).
    ri=r-t-3.5
    clench=ring(r-t,ri,3.,mid)
    # Diaphragm gently domed into gas space. Smooth revolved cross-section.
    h=min(12.,(hi-mid)*.16)
    # Splines leave the axis horizontally: a revolved off-axis arc gave a degenerate torus that
    # re-imported from STEP inside-out (negative volume) and failed export verification.
    k=2*h/ri
    diaphragm=(cq.Workplane('XZ').moveTo(0,mid+h).spline([(ri*.7,mid+h*.55),(ri,mid)],tangents=[(1,0),(1,-k)],includeCurrent=True)
               .lineTo(ri,mid+2.).spline([(ri*.7,mid+h*.55+2.),(0,mid+h+2.)],tangents=[(-1,k),(-1,0)],includeCurrent=True)
               .close().revolve(360,(0,0),(0,1)).val())
    # Water connection extends to the lined chamber and clears the formed head.
    # End shoulder at STEM_LENGTH bears on the female boss top face.
    stem=ring(STEM_R,BORE_R,STEM_LENGTH).fuse(ring(19.,BORE_R,lo+dome*.14+7-STEM_LENGTH,STEM_LENGTH)).clean()
    # Reinforced connection plate only for the catalogue-specified 8–35 L range.
    # Keep plate integrated into lower shell; external shape/thickness not controlled.
    if p.get('reinforced_connection'):
        plate=ring(27.,19.,3.,lo-1.)
        lower=lower.fuse(plate.cut(stem)).clean()
    # Air charging valve and blue cap. Cap covers, rather than penetrates, valve.
    valve=ring(5.,2.,7.,hi-2).fuse(ring(4.,2.,4.,hi+5)).clean()
    cap=cylinder(13.,14.,hi).cut(cylinder(7.,9.001,hi-0.001)).clean()
    return [('GWS_LowerShell_DRAFT',lower),('GWS_UpperShell_DRAFT',upper),('GWS_PP_Liner_DRAFT',liner),('GWS_SteelClenchRing_DRAFT',clench),('GWS_ButylDiaphragm_DRAFT',diaphragm),('GWS_StainlessWaterConnection_DRAFT',stem),('GWS_BrassAirValve_DRAFT',valve),('GWS_BlueAirCap_DRAFT',cap)]


def boss(part):
    import cadquery as cq
    import numpy as np
    from boostercad.geometry.cadutil import ring,cylinder,place
    p=part.params; R=p['saddle_od']/2; c=np.array(part.origin); a=np.array(p['saddle_axis'])
    height=R+BOSS_HEIGHT
    shape=ring(BOSS_OD/2,BORE_R,height).cut(cylinder(STEM_R,STEM_LENGTH+.01,height-STEM_LENGTH)).clean()
    shape=place(shape,part.origin,part.xdir,part.axis)
    cutter=cq.Solid.makeCylinder(R,BOSS_OD*2,cq.Vector(*(c-a*BOSS_OD)),cq.Vector(*a))
    return [('GWS_FemaleSaddleBoss_DRAFT',shape.cut(cutter).clean())]


def color(label):
    if 'BlueAirCap' in label: return (.055,.23,.62)
    if 'Shell' in label: return (.88,.86,.74)
    if 'Diaphragm' in label: return (.19,.19,.20)
    if 'Liner' in label: return (.96,.96,.92)
    if 'Brass' in label: return (.76,.58,.25)
    return (.67,.70,.73)
