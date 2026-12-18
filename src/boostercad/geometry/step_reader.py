"""CadQuery/OpenCascade adapter -> kernel-independent geometric descriptors.
The circular and non-circular inner-wire extractors are exercised by geometry
unit tests and sample STEP imports. Manufacturer-specific port interpretation
remains a separate, source-controlled engineering review step."""
from __future__ import annotations
import cadquery as cq
from OCP.BRepAdaptor import BRepAdaptor_Surface
from boostercad.geometry.primitives import CylFace, PlaneFace, OpeningProfile


LAST_IMPORT_NOTE = ""


def _xcaf_free_shapes(path):
    """Read the STEP product structure with OpenCascade's XCAF reader and return ONLY the top-level (free) shapes, with every
    assembly component placed by its location. Names/colours/layers are switched off because cadquery's own importer chokes on
    duplicate names ('Unique name is required') and missing attributes (KeyError) in manufacturer files."""
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TDocStd import TDocStd_Document
    from OCP.XCAFApp import XCAFApp_Application
    from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDF import TDF_LabelSequence
    from OCP.IFSelect import IFSelect_RetDone
    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
    app.NewDocument(TCollection_ExtendedString("MDTV-XCAF"), doc)
    reader = STEPCAFControl_Reader()
    for setter in ("SetColorMode", "SetNameMode", "SetLayerMode", "SetPropsMode", "SetMatMode"):
        try: getattr(reader, setter)(False)
        except Exception: pass
    if reader.ReadFile(str(path)) != IFSelect_RetDone: raise ValueError("STEP file could not be read")
    if not reader.Transfer(doc): raise ValueError("STEP transfer into the document failed")
    tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    labels = TDF_LabelSequence(); tool.GetFreeShapes(labels)
    shapes = [cq.Shape.cast(XCAFDoc_ShapeTool.GetShape_s(labels.Value(i))) for i in range(1, labels.Length() + 1)]
    if not shapes: raise ValueError("no top-level shapes found")
    return shapes


def import_step(path):
    """Import ONLY the placed assembly instances (cq.importers.importStep transfers every STEP root and returns each part
    twice: once untransformed, once placed -> ghost ports and 2x solids)."""
    global LAST_IMPORT_NOTE
    try:
        shapes = _xcaf_free_shapes(path)
        comp = shapes[0] if len(shapes) == 1 else cq.Compound.makeCompound(shapes)
        if not comp.Faces(): raise ValueError("assembly reader returned no faces")
        LAST_IMPORT_NOTE = f"assembly import (XCAF): {len(shapes)} top-level shape(s), {len(comp.Solids())} placed solid(s), {len(comp.Faces())} faces"
        return cq.Workplane("XY").newObject([comp])
    except Exception as e:
        plain = cq.importers.importStep(str(path))
        n = sum(len(o.Solids()) for o in plain.vals())
        LAST_IMPORT_NOTE = (f"WARNING: assembly import failed ({e!r}); using the plain reader with {n} solid(s). Parts may be duplicated in their local frames - "
                            "check the solid count against the number of parts in the file.")
        return plain


def solids_of(workplane):
    return [s for o in workplane.vals() for s in o.Solids()]


def extract_descriptors(shapes):
    """shapes: solids OR any shapes with .Faces() (surface-only models are accepted)."""
    cyls, planes = [], []
    for s in shapes:
        for f in s.Faces():
            gt = f.geomType()
            if gt == "CYLINDER":
                cyls.append(_cyl(f))
            elif gt == "PLANE":
                planes.append(_plane(f))
    return cyls, planes


def _cyl(f):
    sa = BRepAdaptor_Surface(f.wrapped)
    cy = sa.Cylinder()
    loc, d, r = cy.Axis().Location(), cy.Axis().Direction(), cy.Radius()
    ax = (d.X(), d.Y(), d.Z())
    v0, v1 = sa.FirstVParameter(), sa.LastVParameter()     # v = distance along axis from loc
    vmid = 0.5 * (v0 + v1)
    o = (loc.X() + ax[0] * vmid, loc.Y() + ax[1] * vmid, loc.Z() + ax[2] * vmid)
    um = 0.5 * (sa.FirstUParameter() + sa.LastUParameter())
    vm = 0.5 * (sa.FirstVParameter() + sa.LastVParameter())
    p = sa.Value(um, vm)
    n = f.normalAt(cq.Vector(p.X(), p.Y(), p.Z()))     # outward from material
    # radial vector from axis to surface point
    w = cq.Vector(p.X() - o[0], p.Y() - o[1], p.Z() - o[2])
    axv = cq.Vector(*ax); radial = w - axv * w.dot(axv)
    is_hole = n.dot(radial) < 0        # material outward normal points toward axis => hole
    return CylFace(o, ax, r, is_hole, abs(v1 - v0))


def _plane(f):
    n = f.normalAt(); c = f.Center()
    nv = cq.Vector(n.x, n.y, n.z).normalized()
    a = cq.Vector(1, 0, 0) if abs(nv.x) < 0.9 else cq.Vector(0, 1, 0)
    u = nv.cross(a).normalized(); v = nv.cross(u)
    lo_u = lo_v = 1e18; hi_u = hi_v = -1e18
    for e in f.Edges():
        if e.geomType() == "CIRCLE":
            ce, rr = e.arcCenter(), e.radius()
            cu, cv = ce.dot(u), ce.dot(v)
            cand = [(cu - rr, cv - rr), (cu + rr, cv + rr)]
        else:
            cand = [(q.dot(u), q.dot(v)) for q in e.positions([i / 32 for i in range(33)])]
        for a_, b_ in cand:
            lo_u, hi_u = min(lo_u, a_), max(hi_u, a_); lo_v, hi_v = min(lo_v, b_), max(hi_v, b_)
    outer_r, inner_r = _circle_radii(f)
    return PlaneFace((c.x, c.y, c.z), (nv.x, nv.y, nv.z), f.Area(), hi_u - lo_u, hi_v - lo_v,
                     outer_r, inner_r, _openings(f), _profile_openings(f, nv))


def _wire_radius(w):
    es = w.Edges()
    if not es or any(e.geomType() != "CIRCLE" for e in es): return None
    rs = [e.radius() for e in es]
    return rs[0] if max(rs) - min(rs) < 0.05 else None


def _wire_circle(w):
    """(cx, cy, cz, r) when the wire is one circle (possibly split into arcs), else None."""
    es = w.Edges()
    if not es or any(e.geomType() != "CIRCLE" for e in es): return None
    rs = [e.radius() for e in es]
    if max(rs) - min(rs) >= 0.05: return None
    c = es[0].arcCenter()
    return (c.x, c.y, c.z, rs[0])


def _openings(f, limit=64):
    """Every circular inner boundary of a planar face. A port tapped into a big casting face is only such an opening."""
    out = []
    try:
        for w in f.innerWires()[:limit]:
            o = _wire_circle(w)
            if o: out.append(o)
    except Exception:
        pass
    return tuple(out)




def _profile_openings(f, normal, limit=64):
    """Preserve non-circular inner wires as measured profiles for universal port review.

    The extractor records the actual wire envelope, area, perimeter and edge classes.
    It does not label the wire as a pump port: key slots, casting windows and other
    non-hydraulic features are also possible and must be reviewed in context.
    """
    out = []
    axis = cq.Vector(*normal)
    ref = cq.Vector(1, 0, 0) if abs(axis.x) < 0.9 else cq.Vector(0, 1, 0)
    u = axis.cross(ref).normalized()
    v = axis.cross(u).normalized()
    try:
        wires = f.innerWires()[:limit]
    except Exception:
        return tuple()
    for w in wires:
        edges = w.Edges()
        if not edges:
            continue
        # Circular boundaries are represented in PlaneFace.openings with their exact centre/radius.
        if _wire_circle(w) is not None:
            continue
        uv = []
        edge_types = []
        for e in edges:
            gt = str(e.geomType()).upper()
            edge_types.append(gt)
            try:
                pts = e.positions([i / 64 for i in range(65)])
            except Exception:
                pts = e.Vertices()
                pts = [vtx.Center() for vtx in pts]
            for pt in pts:
                uv.append((pt.dot(u), pt.dot(v)))
        if len(uv) < 3:
            continue
        us = [q[0] for q in uv]; vs = [q[1] for q in uv]
        try:
            face_wire = cq.Face.makeFromWires(w)
            c = face_wire.Center()
            area = float(face_wire.Area())
        except Exception:
            c = w.Center()
            area = 0.0
        span_a = float(max(us) - min(us)); span_b = float(max(vs) - min(vs))
        try: perimeter = float(w.Length())
        except Exception: perimeter = 0.0
        if min(span_a, span_b) <= 1e-6:
            continue
        unique_types = tuple(sorted(set(edge_types)))
        if any(t == "ELLIPSE" for t in unique_types):
            shape = "elliptical"
        elif set(unique_types) <= {"LINE"}:
            shape = "polygonal"
        elif "CIRCLE" in unique_types and "LINE" in unique_types:
            shape = "obround_or_mixed"
        else:
            shape = "non_circular_or_mixed"
        out.append(OpeningProfile((float(c.x), float(c.y), float(c.z)), span_a, span_b,
                                  area, perimeter, shape, unique_types))
    return tuple(out)


def _circle_radii(f):
    try:
        outer = _wire_radius(f.outerWire())
        inner = [r for r in (_wire_radius(w) for w in f.innerWires()) if r]
        return outer, (min(inner) if inner else None)
    except Exception:
        return None, None
