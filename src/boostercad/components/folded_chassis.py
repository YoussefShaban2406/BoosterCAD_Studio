"""Formed sheet-metal coordination solids with constant-thickness round bends."""
import math
import cadquery as cq
from boostercad.geometry.cadutil import box
from boostercad.components.hardware import bolt_set

def build_base(p):
    L,W,H,t=p['length'],p['width'],p['depth'],p['thickness']; r=p['bend_radius']; R=r+t; q=math.sqrt(2)
    wp=(cq.Workplane('YZ').moveTo(0,-H).lineTo(0,-R).threePointArc((R-R/q,-R+R/q),(R,0)).lineTo(W-R,0).threePointArc((W-R+R/q,-R+R/q),(W,-R)).lineTo(W,-H).lineTo(W-t,-H).lineTo(W-t,-R).threePointArc((W-R+r/q,-R+r/q),(W-R,-t)).lineTo(R,-t).threePointArc((R-r/q,-R+r/q),(t,-R)).lineTo(t,-H).close())
    sh=wp.extrude(L).val()
    for x,y,d in p['holes']:
        if min(x,L-x,y-R,W-R-y)<d/2: raise ValueError('Pump mounting hole outside flat deck')
        sh=sh.cut(cq.Solid.makeCylinder(d/2,t+2,cq.Vector(x,y,-t-1)))
    return [('',sh.clean())]

def post(p):
    w,d,t,h=p['width'],p['depth'],p['wall'],p['height']
    return [('',cq.Workplane('XY').rect(w,d).rect(w-2*t,d-2*t).extrude(h).val())]

def crossbar(p):
    w,d,h,t=p['width'],p['depth'],p['height'],p['wall']
    outer=box(w,d,h,cz=h/2); inner=box(w+2,d-2*t,h-2*t,cz=h/2)
    return [('',outer.cut(inner))]

def panel(p):
    w,d,h,t,s=p['width'],p['depth'],p['height'],p['wall'],p['rear']; body=box(w,d-t,h,cy=s*(d-t)/2,cz=h/2)
    inner=box(w-2*t,d-t,h-2*t,cy=s*(d+t)/2,cz=h/2)
    door=box(w,t,h,cy=s*(d-t/2),cz=h/2)
    return [('Enclosure',body.cut(inner)),('Door',door)]

def build(kind,p):
    if kind=='mount_bolt':return bolt_set(p['bolt'],p['L'],p['clamp'])
    return {'folded_base':build_base,'panel_post':post,'panel_crossbar':crossbar,'mock_panel':panel}[kind](p)
