"""Assembly scene for the VTK viewport.

Placed parts share one OpenCascade B-rep (builder._memo / Shape.moved), so each unique shape is meshed and
converted to VTK once; every placed part gets its own actor (own colour, visibility, picking) that shares the
mapper and carries the placement as a user matrix. Meshing (BRepMesh) and triangle extraction run on the CPU;
rendering, shading and lighting run on the GPU through VTK's OpenGL pipeline.
"""
from __future__ import annotations
import numpy as np
import vtk
from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepBuilderAPI import BRepBuilderAPI_Copy
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopAbs import TopAbs_REVERSED, TopAbs_FACE
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS


def display_copy(shape):
    """Geometry copy without mesh. The viewer meshes this copy: a triangulation stored on the engineering shape would
    change its BoundingBox() (CadQuery uses an existing mesh when present) and with it the fit-up decisions."""
    return BRepBuilderAPI_Copy(shape, True, False).Shape()


def polydata(shape, tol, ang=0.2):
    """Triangles of an (unlocated) TopoDS shape as vtkPolyData with split-edge normals. The shape itself is not meshed."""
    shape = display_copy(shape)
    BRepMesh_IncrementalMesh(shape, tol, True, ang)
    pts, tris, off = [], [], 0
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face_s(ex.Current()); loc = TopLoc_Location(); poly = BRep_Tool.Triangulation_s(f, loc)
        if poly is not None and poly.NbTriangles():
            tr = loc.Transformation(); n = poly.NbNodes()
            pts += [poly.Node(i).Transformed(tr).Coord() for i in range(1, n + 1)]
            t = np.array([poly.Triangle(i).Get() for i in range(1, poly.NbTriangles() + 1)], dtype=np.int64) - 1 + off
            tris.append(t[:, [0, 2, 1]] if f.Orientation() == TopAbs_REVERSED else t); off += n
        ex.Next()
    pd = vtk.vtkPolyData()
    if not tris:
        return pd
    T = np.vstack(tris)
    vp = vtk.vtkPoints(); vp.SetData(numpy_to_vtk(np.asarray(pts, dtype=float), deep=True)); pd.SetPoints(vp)
    ca = vtk.vtkCellArray()
    ca.SetData(numpy_to_vtkIdTypeArray(np.arange(0, 3 * len(T) + 1, 3, dtype=np.int64), deep=True),
               numpy_to_vtkIdTypeArray(T.ravel(), deep=True))
    pd.SetPolys(ca)
    nf = vtk.vtkPolyDataNormals(); nf.SetInputData(pd); nf.SetFeatureAngle(40); nf.SplittingOn(); nf.ConsistencyOff(); nf.Update()
    return nf.GetOutput()


def _matrix(shape):
    t = shape.Location().Transformation(); m = vtk.vtkMatrix4x4()
    for i in range(3):
        for j in range(4):
            m.SetElement(i, j, t.Value(i + 1, j + 1))
    return m


class MeshCache:
    """One vtkPolyData per unique B-rep (and tolerance). CPU work only, so it may run in a worker thread."""

    def __init__(self):
        self._d = {}; self.unique = 0

    def get(self, cq_shape, tol):
        base = cq_shape.wrapped.Located(TopLoc_Location())
        for other, t, pd in self._d.get(hash(base), ()):
            if other.IsEqual(base) and t <= tol:
                return pd
        pd = polydata(base, tol); self._d.setdefault(hash(base), []).append((base, tol, pd)); self.unique += 1
        return pd


def premesh(built, tolerance):
    """Mesh every unique shape of `built` (run in the generate job, off the GUI thread). tolerance(part) -> mm."""
    cache = MeshCache()
    for part, lbl, sh in built:
        cache.get(sh, tolerance(part))
    return cache


class SceneBuilder:
    """Adds one actor per (part, label, shape) of `built`, sharing meshes between placements of one B-rep."""

    def __init__(self, renderer, cache=None):
        self.ren = renderer; self.cache = cache or MeshCache(); self._mappers = {}
        self.actor_count = 0; self.triangle_count = 0

    @property
    def unique_meshes(self): return self.cache.unique

    def actor(self, cq_shape, color, tol):
        pd = self.cache.get(cq_shape, tol); m = self._mappers.get(id(pd))
        if m is None:
            m = self._mappers[id(pd)] = vtk.vtkPolyDataMapper(); m.SetInputData(pd); m.ScalarVisibilityOff()
        a = vtk.vtkActor(); a.SetMapper(m); a.SetUserMatrix(_matrix(cq_shape.wrapped))
        pr = a.GetProperty(); pr.SetColor(*color); pr.SetSpecular(0.25); pr.SetSpecularPower(30)
        self.actor_count += 1; self.triangle_count += pd.GetNumberOfPolys()
        self.ren.AddActor(a); return a

    def build(self, built):
        from boostercad.assembly.builder import COLORS
        from boostercad.ui.app import part_color, mesh_tolerance
        return [self.actor(sh, part_color(part, COLORS, lbl), mesh_tolerance(part)) for part, lbl, sh in built]


def setup_renderer(render_window, renderer, anti_aliasing=True):
    """CAD-style viewport: gradient background, light kit, FXAA (GPU post-process), orientation axes."""
    renderer.GradientBackgroundOn(); renderer.SetBackground(0.10, 0.11, 0.14); renderer.SetBackground2(0.27, 0.30, 0.36)
    renderer.SetUseFXAA(bool(anti_aliasing)); renderer.TwoSidedLightingOn()
    renderer.RemoveAllLights(); kit = vtk.vtkLightKit(); kit.AddLightsToRenderer(renderer)


def orientation_axes(interactor):
    axes = vtk.vtkAxesActor(); w = vtk.vtkOrientationMarkerWidget(); w.SetOrientationMarker(axes)
    w.SetInteractor(interactor); w.SetViewport(0.0, 0.0, 0.14, 0.2); w.SetEnabled(1); w.InteractiveOff(); return w


def opengl_info(render_window):
    """Renderer/vendor/version lines VTK reports for the OpenGL context actually in use (call after a render)."""
    txt = render_window.ReportCapabilities() or ""
    return [ln.strip() for ln in txt.splitlines() if ln.lower().startswith(("opengl vendor", "opengl renderer", "opengl version"))]
