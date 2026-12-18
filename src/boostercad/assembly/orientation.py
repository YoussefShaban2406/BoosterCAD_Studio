"""Pump up-direction handling. The planner works Z-up; the imported pump is rotated (a placement, not a re-draw)."""
from __future__ import annotations
import math
import numpy as np

Z = np.array([0.0, 0.0, 1.0])


def _u(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)


def guess_up(suction, delivery, bbox):
    """Top-discharge pumps: delivery normal is up. In-line (opposed/parallel ports): up is the longest axis perpendicular to the
    port axis, pointing from the port plane toward the bulk of the pump (motor side)."""
    ns, nd = _u(suction.outward_normal), _u(delivery.outward_normal)
    if abs(np.dot(ns, nd)) < 0.2:
        return tuple(nd)
    lo, hi = np.array(bbox[0], float), np.array(bbox[1], float)
    ext = hi - lo
    best = max((i for i in range(3) if abs(ns[i]) < 0.1), key=lambda i: ext[i])
    e = np.zeros(3); e[best] = 1.0
    ports_mid = 0.5 * (np.array(suction.center) + np.array(delivery.center))
    sign = 1.0 if np.dot(0.5 * (lo + hi) - ports_mid, e) >= 0 else -1.0
    return tuple(sign * e)


def rotation_to_z(up):
    """(axis, degrees) rotating `up` onto +Z, or None if already Z-up."""
    u = _u(up)
    if np.allclose(u, Z, atol=1e-6): return None
    if np.allclose(u, -Z, atol=1e-6): return (1.0, 0.0, 0.0), 180.0
    axis = _u(np.cross(u, Z)); ang = math.degrees(math.acos(float(np.clip(np.dot(u, Z), -1, 1))))
    return tuple(axis), ang


def rotate_vec(v, axis, deg):
    k = _u(axis); t = math.radians(deg); v = np.asarray(v, float)
    return tuple(v * math.cos(t) + np.cross(k, v) * math.sin(t) + k * np.dot(k, v) * (1 - math.cos(t)))


def orient_ports(ports, axis, deg):
    for p in ports:
        p.center = rotate_vec(p.center, axis, deg)
        p.outward_normal = rotate_vec(p.outward_normal, axis, deg)
        p.mating_plane_point = rotate_vec(p.mating_plane_point, axis, deg)
        p.ref_dir = rotate_vec(p.ref_dir, axis, deg)


def rotate_bbox(bbox, axis, deg):
    lo, hi = bbox
    pts = [rotate_vec((x, y, z), axis, deg) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    a = np.array(pts)
    return tuple(a.min(0)), tuple(a.max(0))
