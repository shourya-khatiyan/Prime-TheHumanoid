"""Shape helpers for the party blaster: solids along the gun's own axes.

Frame (mm): x muzzle to butt, y up from the flame barrel axis, z to the gun's left.
"""
import math
import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "cad-tools"))
from cadkit import occ  # noqa: E402

V = cq.Vector
box = occ.box
extrude_z = occ.extrude            # outline in (x, y), from z0 to z1


def cx(r, x0, x1, y=0.0, z=0.0):
    """Cylinder along x."""
    return cq.Solid.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


def cy(r, y0, y1, x, z=0.0):
    """Cylinder along y."""
    return cq.Solid.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))


def cz(r, z0, z1, x, y):
    """Cylinder along z."""
    return cq.Solid.makeCylinder(r, z1 - z0, V(x, y, z0), V(0, 0, 1))


def tx(ro, ri, x0, x1, y=0.0, z=0.0):
    """Tube along x."""
    return cx(ro, x0, x1, y, z).cut(cx(ri, x0 - 1, x1 + 1, y, z))


def wire_x(pts, x):
    """Closed (z, y) outline standing at x."""
    return cq.Wire.makePolygon([V(x, float(b), float(a)) for a, b in pts], close=True)


def ex(pts, x0, x1):
    """Closed (z, y) outline pushed along x."""
    return cq.Solid.extrudeLinear(wire_x(pts, x0), [], V(x1 - x0, 0, 0))


def wedge(a0, a1, x0, x1, y=0.0, r=90.0):
    """Pie slice about the x-parallel axis at height y; angles in deg from +z (left) toward +y (up)."""
    n = max(2, int((a1 - a0) / 30) + 1)
    k = 1 / math.cos(math.radians((a1 - a0) / n / 2))
    arc = [(r * k * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + r * k * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    return ex([(0, y)] + arc, x0, x1)


def arc_x(ro, ri, a0, a1, x0, x1, y=0.0):
    """Part of a tube along x between two angles."""
    return tx(ro, ri, x0, x1, y).intersect(wedge(a0, a1, x0 - 1, x1 + 1, y))


def rrect(z0, y0, z1, y1, r, n=8):
    """Rounded rectangle outline in (z, y)."""
    out = []
    for px, py, a in ((z1 - r, y1 - r, 0), (z0 + r, y1 - r, 90), (z0 + r, y0 + r, 180), (z1 - r, y0 + r, 270)):
        out += [(px + r * math.cos(math.radians(a + 90 * i / n)), py + r * math.sin(math.radians(a + 90 * i / n))) for i in range(n + 1)]
    return out


def soft_box(x0, x1, y0, y1, z0, z1, corner=8.0, edge=3.5):
    """Box with rounded side-view corners and rounded side faces."""
    w = cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0).edges("|Z").fillet(corner)
    return w.faces("<Z or >Z").edges().fillet(edge).val().translate(V((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def pipe(pts, r):
    """Round pipe through points, with ball corners."""
    out = []
    for p, q in zip(pts, pts[1:]):
        a, b = V(*p), V(*q)
        out.append(cq.Solid.makeCylinder(r, (b - a).Length, a, b - a))
    out += [cq.Solid.makeSphere(r, V(0, 0, 0), V(0, 0, 1), -90, 90, 360).translate(V(*p)) for p in pts[1:-1]]
    return fuse(out)


def fuse(shapes):
    shapes = list(shapes)
    return shapes[0].fuse(*shapes[1:]) if len(shapes) > 1 else shapes[0]


def cut(body, *tools):
    """Cut all tools out of body at once."""
    return body.cut(*tools)


def one(shape):
    """The single solid inside a boolean result; the shape itself when there are several."""
    s = shape.Solids()
    return s[0] if len(s) == 1 else shape


def rot_x(s, deg, y, z):
    return s.rotate(V(0, y, z), V(1, y, z), deg)


def rot_z(s, deg, x, y):
    return s.rotate(V(x, y, 0), V(x, y, 1), deg)
