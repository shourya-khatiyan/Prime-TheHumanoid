"""Pairwise gaps and clashes between the 138 solids of the STEP.

Run with a CadQuery/OCP python:  python contacts.py <step> <out.json>
For every pair closer than 0.3 mm it writes [i, j, gap_mm, depth_mm, n_inside]:
gap is the minimum distance. When the pair touches, the tessellation vertices of
each solid are tested inside the other; depth is the deepest penetration found
(0 = touching only). Pairs with a cycloid disc are left to mesh_check.py.
"""
import sys, json, time
import cadquery as cq
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
from OCP.TopAbs import TopAbs_IN
from OCP.gp import gp_Pnt

DISCS = {35, 36, 51, 52}
S = cq.importers.importStep(sys.argv[1]).solids().vals()
bbs = [s.BoundingBox() for s in S]
pts = []
for s in S:
    v, _ = s.tessellate(0.05, 0.3)
    pts.append([(p.x, p.y, p.z) for p in v])


def near(a, b, t=0.3):
    return not (a.xmax < b.xmin - t or b.xmax < a.xmin - t or a.ymax < b.ymin - t
                or b.ymax < a.ymin - t or a.zmax < b.zmin - t or b.zmax < a.zmin - t)


def depth(a, b):
    """Deepest tessellation vertex of a inside b (mm), and how many are inside."""
    bb = bbs[b]
    cl = BRepClass3d_SolidClassifier(S[b].wrapped)
    shell = S[b].Shells()[0].wrapped   # distance to the solid itself is 0 for an inside point
    worst, n = 0.0, 0
    for x, y, z in pts[a]:
        if not (bb.xmin <= x <= bb.xmax and bb.ymin <= y <= bb.ymax and bb.zmin <= z <= bb.zmax):
            continue
        p = gp_Pnt(x, y, z)
        cl.Perform(p, 1e-4)
        if cl.State() == TopAbs_IN:
            d = BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(p).Vertex(), shell).Value()
            if d > 0.01:
                n += 1
                worst = max(worst, d)
    return worst, n


res = []
t0 = time.time()
for i in range(len(S)):
    for j in range(i + 1, len(S)):
        if not near(bbs[i], bbs[j]):
            continue
        dist = BRepExtrema_DistShapeShape(S[i].wrapped, S[j].wrapped).Value()
        if dist > 0.3:
            continue
        dep, n = 0.0, 0
        if dist < 1e-6 and not ({i, j} & DISCS):
            d1, n1 = depth(i, j)
            d2, n2 = depth(j, i)
            dep, n = max(d1, d2), n1 + n2
        res.append([i, j, round(dist, 4), round(dep, 3), n])
    print(i, len(res), round(time.time() - t0), flush=True)
json.dump(res, open(sys.argv[2], "w"))
