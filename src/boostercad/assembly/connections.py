"""Geometry-driven connection operations; no changes to manufacturer solid generators."""
import numpy as np
from boostercad.core.models import EngineeringError


def saddle_pipe(part):
    """Extend radial pipe to header axis, then trim against the OUTER cylinder.
    Header opening is cut separately to the branch bore by the existing builder.
    Zero nominal fit-up gap is a coordination datum, not a weld specification.
    """
    import cadquery as cq
    from boostercad.components.piping import pipe
    from boostercad.geometry.cadutil import place
    p=part.params; c=np.array(p['saddle_center']); a=np.array(p['saddle_axis']); n=np.array(part.axis)
    r=p['saddle_od']/2
    if abs(a@n)>1e-6 or p['od']/2>=r:
        raise EngineeringError(f'{part.name}: unsupported radial saddle geometry')
    if np.linalg.norm(np.array(part.origin)+n*(p['length']+r)-c)>1e-5:
        raise EngineeringError(f'{part.name}: saddle centre not aligned with planned pipe')
    s=place(pipe(p['od'],p['wall'],p['length']+r),part.origin,part.xdir,part.axis)
    half=p['od']+1
    cutter=cq.Solid.makeCylinder(r,2*half,cq.Vector(*(c-a*half)),cq.Vector(*a))
    result=s.cut(cutter).clean()
    if not result.isValid() or len(result.Solids())!=1:
        raise EngineeringError(f'{part.name}: saddle trim failed')
    return result


def mounting_faces(shape, zmin, tolerance=.05):
    """Measured coplanar bottom bearing face bounds in the current pump frame."""
    out=[]
    for f in shape.Faces():
        if f.geomType()!='PLANE' or f.normalAt().z>-.999 or abs(f.Center().z-zmin)>tolerance or f.Area()<1:
            continue
        b=f.BoundingBox(); out.append(((b.xmin,b.ymin,b.zmin),(b.xmax,b.ymax,b.zmax)))
    return tuple(out)


def saddle_tap(part):
    """Saddle-fit only the existing drain tube proxy; preserve outlet face/bore.
    No change to standard nipple length field, valve position or header drilling.
    This is a weld coordination shape, not a claim of certified threaded hardware.
    """
    import cadquery as cq
    from boostercad.geometry.cadutil import ring,place
    p=part.params;c=np.asarray(p['tap_center']);a=np.asarray(p['tap_axis']);n=np.asarray(part.axis);r=p['tap_header_od']/2
    delta=np.asarray(part.origin)-c;station=float(delta@n)
    if abs(a@n)>1e-6 or np.linalg.norm(delta-n*station)>1e-5 or not 0<p['od']/2<r or station+p['L']<=r:
        raise EngineeringError(f'{part.name}: unverified radial drain interface')
    # Start at header centre, extend to original external valve face, then trim.
    tube=place(ring(p['od']/2,p['bore']/2,station+p['L']),c,part.xdir,n)
    half=p['od']+1
    cutter=cq.Solid.makeCylinder(r,2*half,cq.Vector(*(c-a*half)),cq.Vector(*a))
    sh=tube.cut(cutter).clean()
    if not sh.isValid() or len(sh.Solids())!=1:raise EngineeringError(f'{part.name}: saddle fit failed')
    return sh
