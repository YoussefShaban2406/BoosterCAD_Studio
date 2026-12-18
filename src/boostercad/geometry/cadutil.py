"""Small CadQuery helpers. Local frame: z axis. NOT executed in authoring session."""
import math
import cadquery as cq


def cylinder(r, h, z0=0.0, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(r).extrude(h).val()


def ring(ro, ri, h, z0=0.0):
    return cq.Workplane("XY").workplane(offset=z0).circle(ro).circle(ri).extrude(h).val()


def hex_prism(af, h, z0=0.0, hole_d=0.0):
    wp = cq.Workplane("XY").workplane(offset=z0).polygon(6, af / math.cos(math.radians(30)))
    if hole_d:
        wp = wp.circle(hole_d / 2.0)
    return wp.extrude(h).val()


def box(lx, ly, lz, cx=0.0, cy=0.0, cz=0.0):
    return cq.Solid.makeBox(lx, ly, lz, cq.Vector(cx - lx / 2, cy - ly / 2, cz - lz / 2))


def place(shape, origin, xdir, axis):
    plane = cq.Plane(origin=tuple(origin), xDir=tuple(xdir), normal=tuple(axis))
    return shape.moved(cq.Location(plane))

