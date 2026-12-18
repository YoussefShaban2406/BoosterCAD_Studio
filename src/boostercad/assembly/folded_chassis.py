"""Lowara-inspired local sheet-metal skid. Design dimensions, not OEM drawings."""
import numpy as np
from boostercad.components.fasteners import required_length, designation
from boostercad.core.datastatus import resolve_port_bolt
from boostercad.core.models import EngineeringError
from boostercad.core import fitting_data as FD
from dataclasses import replace

# Project layout allowance, not an electrical-code or service-clearance certification.
PANEL_CLEARANCE_MM = 150.0
PANEL_KINDS = {"panel_post", "panel_crossbar", "mock_panel"}


def mounting_holes(shape, zmin, tol=.05):
    """Match circular inner wires at bottom and top planar bearing faces to a
    continuous cylindrical through bore. Refuse blind, slotted or ambiguous holes."""
    from boostercad.geometry.step_reader import _cyl
    def circles(face):
        for w in face.innerWires():
            es=w.Edges()
            if not es or any(e.geomType()!='CIRCLE' for e in es): continue
            c=es[0].arcCenter(); r=es[0].radius()
            if all((e.arcCenter()-c).Length<tol and abs(e.radius()-r)<tol for e in es) and abs(sum(e.Length() for e in es)-2*np.pi*r)<tol:
                yield np.array(c.toTuple()),r
    bottom=[]; top=[]; cyls=[]
    for f in shape.Faces():
        if f.geomType()=='PLANE':
            n=f.normalAt().z
            if n<-.999 and abs(f.Center().z-zmin)<tol: bottom.extend(circles(f))
            if n>.999: top.extend(circles(f))
        elif f.geomType()=='CYLINDER':
            c=_cyl(f)
            if c.is_hole and abs(c.axis[2])>.999: cyls.append(c)
    out=[]
    for c,r in bottom:
        ts=[t for t,rt in top if np.linalg.norm(t[:2]-c[:2])<tol and abs(rt-r)<tol and t[2]>c[2]+tol and any(np.linalg.norm(np.array(b.origin)[:2]-c[:2])<tol and abs(b.radius-r)<tol and abs(b.origin[2]-b.length/2-c[2])<tol and abs(b.origin[2]+b.length/2-t[2])<tol for b in cyls)]
        if len(ts)==1 and not any(np.linalg.norm(np.array(h[:2])-c[:2])<tol for h in out): out.append((float(c[0]),float(c[1]),float(2*r),float(ts[0][2]-c[2])))
    return tuple(sorted(out))


def append_chassis(plan,pump,opt,comp,row,suction,delivery):
    from boostercad.assembly.planner import Part
    up=np.array([0.,0.,1.]); row=np.asarray(row); cross=np.cross(up,row)
    if abs(row[2])>.02 or max(abs(row[0]),abs(row[1]))<.99:
        plan.warnings.append('Folded chassis: non-horizontal/non-axis-aligned pump row unsupported; no base generated.'); return
    lo,hi=np.array(pump.bbox_min),np.array(pump.bbox_max)
    # Measured bearing rectangles, or explicit draft bounding footprint.
    feet=pump.mounting_faces or ((tuple(lo),tuple(hi)),)
    corners=[np.array([x,y,lo[2]]) for a,b in feet for x in (a[0],b[0]) for y in (a[1],b[1])]
    H,_,t=map(float,opt.chassis_rhs); R=2*t
    if H<=R or t<=0: raise EngineeringError('Invalid folded chassis dimensions')
    margin=max(35.,R+15.)
    x0=min(c@row for c in corners)-margin; x1=max(c@row for c in corners)+margin+(len(plan.pump_offsets)-1)*plan.pitch_mm
    y0=min(c@cross for c in corners)-margin; y1=max(c@cross for c in corners)+margin
    # End-mounted panel: door faces +row, away from pumps and manifolds.
    # First use measured pump extent; the CAD builder refines this against
    # every already-built hydraulic shape before creating the base or stand.
    pw,pd,ph=400.,200.,600.; post=40.; base=450.
    pump_end=float(np.maximum(lo*row,hi*row).sum())+max(np.dot(off,row) for off in plan.pump_offsets)
    back=pump_end+PANEL_CLEARANCE_MM+post
    mid=(y0+y1)/2
    if opt.mock_panel:
        y0=min(y0,mid-pw/2-margin); y1=max(y1,mid+pw/2+margin)
        x1=max(x1,back+pd+margin)
    o=row*x0+cross*y0+up*lo[2]; holes=[]; fast=[]
    def add(name,kind,origin,params,xdir=row): plan.parts.append(Part(name,kind,'Steel Chassis/Control Panel' if kind in PANEL_KINDS else 'Steel Chassis',tuple(float(x) for x in origin), (0.,0.,1.),tuple(float(x) for x in xdir),params))
    for i,off in enumerate(plan.pump_offsets,1):
        for j,(x,y,d,grip) in enumerate(pump.mounting_holes,1):
            c=np.array([x,y,lo[2]])+np.array(off); holes.append((float((c-o)@row),float((c-o)@cross),d))
            b, status, explanation = resolve_port_bolt(
                comp['bolts'], d, f'Pump {i} mounting hole {j} bolt data')
            if b is None:
                plan.draft = True
                plan.warnings.append(explanation + ' The chassis hole is retained; this mounting fastener is omitted.')
                continue
            if status != 'ISO273_EXACT':
                plan.draft = True
                plan.warnings.append(explanation)
            clamp=grip+t; L=FD.commercial_bolt_length(required_length(b,clamp))
            fast.append((f'PumpMount_P{i}_{j}',c-up*t,dict(bolt=b,L=L,clamp=clamp,designation=designation(b,L),hole_d=d,foot_thickness=grip,selection_status=status)))
    add('Chassis_FoldedBase','folded_base',o,dict(length=float(x1-x0),width=float(y1-y0),depth=H,thickness=t,bend_radius=R-t,holes=holes,material='S235JR candidate',finish='unselected'))
    for name,c,p in fast:add(name,'mount_bolt',c,p)
    if not pump.mounting_faces: plan.warnings.append('Folded chassis: no measured bearing faces; bounding footprint only.')
    if not pump.mounting_holes: plan.warnings.append('Folded chassis: no confirmed circular through-holes in measured feet; no invented bolt holes or fasteners. Confirm pump drawing.')
    if opt.mock_panel:
        z=lo[2]; post_station=back-post/2
        # Local x is across the row, local y points toward its free end.
        for j,cy in enumerate((mid-pw/2+post/2,mid+pw/2-post/2),1):
            add(f'Panel_Post_{j}','panel_post',row*post_station+cross*cy+up*z,dict(width=post,depth=post,wall=3.,height=base+ph),-cross)
        for j,zz in enumerate((base,base+ph-post),1):
            add(f'Panel_Crossbar_{j}','panel_crossbar',row*post_station+cross*mid+up*(z+zz),dict(width=pw-2*post,depth=post,height=post,wall=3.),-cross)
        add('Panel_MockEnclosure','mock_panel',row*back+cross*mid+up*(z+base),dict(width=pw,depth=pd,height=ph,rear=1,wall=1.5),-cross)
    plan.draft=True
    plan.notes.append(f'Lowara-inspired folded steel base: {x1-x0:.1f} x {y1-y0:.1f} x {H:g} mm; sheet {t:g} mm, inside bend radius {R-t:g} mm; {len(holes)} measured mounting holes, {len(fast)} bolt sets. Mock panel 600x400x200 mm at the free end of the pump row if enabled; final clearance checked during CAD build.')
    plan.warnings.append('Folded base, bend radii, sheet thickness, stand and panel mock dimensions are design candidates, not Lowara drawings. Confirm structural capacity, welds, bolt class/torque, anchorage and underside tool access before fabrication. Panel is geometric only; no IP rating or electrical selection.')
    for st in (p for p in plan.parts if p.params.get('role')=='strainer'):
        if abs(st.axis[2])<.01 and st.xdir[2]>.99:
            available=st.origin[2]-(lo[2]-H)
            if available<st.params['H1']:plan.warnings.append(f"{st.name}: screen removal depth H1={st.params['H1']:g} mm; {available:.1f} mm to assumed base underside/floor; provide {st.params['H1']-available:.1f} mm additional service clearance. No elevated platform introduced.")


def _row_bounds(shape, row):
    """Conservative projection of the world bounding box onto the row axis."""
    b=shape.BoundingBox()
    lo=np.array([b.xmin,b.ymin,b.zmin]); hi=np.array([b.xmax,b.ymax,b.zmax])
    if not np.all(np.isfinite([lo,hi])): raise EngineeringError('Cannot determine panel clearance: invalid geometry bounds.')
    return float(np.minimum(lo*row,hi*row).sum()),float(np.maximum(lo*row,hi*row).sum())


def finalize_panel_clearance(plan, built):
    """Move the entire stand and extend only the deck length, using the actual
    non-chassis CAD geometry. Never move pumps, holes, bolts or piping.
    The builder calls this before building ANY chassis part.
    """
    panels=[p for p in plan.parts if p.kind in PANEL_KINDS]
    if not panels: return
    bases=[p for p in plan.parts if p.kind=='folded_base']
    if len(bases)!=1: raise EngineeringError('Panel stand requires one folded base.')
    if not built: raise EngineeringError('Cannot verify panel clearance without generated pump and hydraulic geometry.')
    row=np.asarray(plan.row_dir,dtype=float)
    from boostercad.assembly.builder import build_part_shapes
    envelope_end=max(_row_bounds(sh,row)[1] for _,_,sh in built)
    panel_start=min(_row_bounds(sh,row)[0] for p in panels for _,sh in build_part_shapes(p))
    shift=max(0.,envelope_end+PANEL_CLEARANCE_MM-panel_start+0.01)
    base=bases[0]
    # Actual stand and panel are displaced together; the original deck origin
    # and every drilling coordinate remain fixed. No detached panel pedestal.
    if shift>0:
        plan.parts=[replace(p,origin=tuple(np.asarray(p.origin)+row*shift)) if p.kind in PANEL_KINDS else replace(p,params=dict(p.params,length=p.params['length']+shift)) if p is base else p for p in plan.parts]
    newbase=next(p for p in plan.parts if p.kind=='folded_base')
    plan.notes=[n for n in plan.notes if not n.startswith('Lowara-inspired folded steel base:') and not n.startswith('Panel end clearance:')]
    bp=newbase.params
    plan.notes.append(f"Lowara-inspired folded steel base: {bp['length']:.1f} x {bp['width']:.1f} x {bp['depth']:g} mm; sheet {bp['thickness']:g} mm, inside bend radius {bp['bend_radius']:g} mm; {len(bp['holes'])} measured mounting holes, {sum(p.kind=='mount_bolt' for p in plan.parts)} bolt sets.")
    plan.notes.append(f'Panel end clearance: {panel_start+shift-envelope_end:.2f} mm along pump row from all generated non-chassis geometry; door faces free end. {PANEL_CLEARANCE_MM:g} mm is a layout allowance, not a certified electrical or maintenance working space.')
    return envelope_end


def verify_panel_clearance(plan,built,envelope_end):
    if envelope_end is None: return
    row=np.asarray(plan.row_dir,dtype=float)
    panel_start=min(_row_bounds(sh,row)[0] for p,_,sh in built if p.kind in PANEL_KINDS)
    if panel_start-envelope_end < PANEL_CLEARANCE_MM-0.001:
        raise EngineeringError('Panel clearance verification failed; refusing overlapping panel assembly.')
