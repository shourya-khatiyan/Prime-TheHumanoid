"""Feature extraction from B-rep solids: cylinders (hole or boss), hole stacks, bolt patterns,
planar levels, part summaries, and hole-pattern mating checks. Needs OCP.

Axis convention: features are reported against an axis (origin O, direction A; default the
global z axis). `pcd` is twice the distance of a feature axis from that axis, `ang` its polar
angle (deg, from +x when A = z), `z` the position along A.
"""

import math
from collections import defaultdict

import numpy as np
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepGProp import BRepGProp
from OCP.BRepLProp import BRepLProp_SLProps
from OCP.GeomAbs import GeomAbs_Cone, GeomAbs_Cylinder, GeomAbs_Plane
from OCP.GProp import GProp_GProps
from OCP.TopAbs import TopAbs_REVERSED

from . import fasteners


def _faces(shape):
    s = shape.s if hasattr(shape, "s") else shape
    return s.Faces()


def _basis(A):
    A = np.asarray(A, float)
    A = A / np.linalg.norm(A)
    u = np.cross(A, [0, 0, 1.0]) if abs(A[2]) < 0.9 else np.array([1.0, 0, 0])
    u = u - A * np.dot(u, A)
    u /= np.linalg.norm(u)
    return A, u, np.cross(A, u)


def _area(face):
    p = GProp_GProps()
    BRepGProp.SurfaceProperties_s(face.wrapped, p)
    return p.Mass()


def cylinders(shape, O=(0, 0, 0), A=(0, 0, 1), min_span_deg=20.0):
    """Every cylindrical face as a dict: kind hole/boss, d, axis centre, direction, span, z range."""
    O = np.asarray(O, float)
    A, u, v = _basis(A)
    out = []
    for f in _faces(shape):
        ad = BRepAdaptor_Surface(f.wrapped)
        if ad.GetType() != GeomAbs_Cylinder:
            continue
        cy = ad.Cylinder()
        ax = cy.Axis()
        loc = np.array([ax.Location().X(), ax.Location().Y(), ax.Location().Z()])
        dr = np.array([ax.Direction().X(), ax.Direction().Y(), ax.Direction().Z()])
        u0, u1, v0, v1 = ad.FirstUParameter(), ad.LastUParameter(), ad.FirstVParameter(), ad.LastVParameter()
        span = math.degrees(u1 - u0)
        if span < min_span_deg:
            continue
        pr = BRepLProp_SLProps(ad, (u0 + u1) / 2, (v0 + v1) / 2, 1, 1e-6)
        P = np.array([pr.Value().X(), pr.Value().Y(), pr.Value().Z()])
        N = np.array([pr.Normal().X(), pr.Normal().Y(), pr.Normal().Z()])
        if f.wrapped.Orientation() == TopAbs_REVERSED:
            N = -N
        w = P - (loc + dr * np.dot(P - loc, dr))       # axis -> surface, radial
        kind = "hole" if np.dot(N, w) < 0 else "boss"
        e0, e1 = loc + dr * v0, loc + dr * v1            # axis end points of this face
        c = (e0 + e1) / 2
        parallel = abs(abs(np.dot(dr, A)) - 1) < 1e-4
        rel = c - O
        zc = float(np.dot(rel, A))
        radial = rel - A * zc
        pcd = 2 * float(np.linalg.norm(radial)) if parallel else None
        ang = math.degrees(math.atan2(np.dot(radial, v), np.dot(radial, u))) % 360 if parallel else None
        za, zb = sorted((float(np.dot(e0 - O, A)), float(np.dot(e1 - O, A))))
        xy = (float(np.dot(radial, u)), float(np.dot(radial, v))) if parallel else None
        out.append(dict(kind=kind, d=2 * cy.Radius(), span=span, parallel=parallel, pcd=pcd, ang=ang, xy=xy,
                        z0=za, z1=zb, centre=tuple(c), dir=tuple(dr), ends=(tuple(e0), tuple(e1)), area=_area(f)))
    return out


def _merge(cyls, tol=0.02):
    """Join faces of one cylinder that the modeller split (two half-faces, seams)."""
    groups = defaultdict(list)
    for c in cyls:
        if c["parallel"]:
            key = (c["kind"], round(c["d"] / tol), round(c["xy"][0] / 0.05), round(c["xy"][1] / 0.05),
                   round(c["z0"], 1), round(c["z1"], 1))
        else:
            key = (c["kind"], round(c["d"] / tol), tuple(round(x, 1) for x in c["centre"]), tuple(round(x, 3) for x in c["dir"]))
        groups[key].append(c)
    out = []
    for g in groups.values():
        m = dict(g[0])
        m["span"] = min(360.0, sum(x["span"] for x in g))
        m["area"] = sum(x["area"] for x in g)
        out.append(m)
    return out


def coaxial(shape, O=(0, 0, 0), A=(0, 0, 1), tol=0.05):
    """Cylinders on the main axis: [(kind, d, z0, z1, span)], sorted by z."""
    cy = _merge([c for c in cylinders(shape, O, A) if c["parallel"] and c["pcd"] < tol])
    return sorted([(c["kind"], c["d"], c["z0"], c["z1"], c["span"]) for c in cy], key=lambda t: (t[2], t[1]))


def hole_stacks(shape, O=(0, 0, 0), A=(0, 0, 1), axis_tol=0.05, pos_tol=0.05):
    """Off-axis holes parallel to A, grouped per hole centre line: counterbores, tapped + clearance.

    Returns [dict(pcd, ang, steps=[(d, z0, z1)], desc)].
    """
    hs = [c for c in _merge(cylinders(shape, O, A)) if c["parallel"] and c["kind"] == "hole" and c["pcd"] > axis_tol]
    by = defaultdict(list)
    for h in hs:
        by[(round(h["xy"][0] / pos_tol), round(h["xy"][1] / pos_tol))].append(h)
    out = []
    for g in by.values():
        steps = sorted({(round(h["d"], 3), round(h["z0"], 3), round(h["z1"], 3)) for h in g}, key=lambda s: s[1])
        desc = " + ".join(f"Ø{d:g} z{z0:g}..{z1:g}" for d, z0, z1 in steps)
        out.append(dict(pcd=g[0]["pcd"], ang=g[0]["ang"], steps=steps, desc=desc))
    return out


def patterns(shape, O=(0, 0, 0), A=(0, 0, 1), pcd_tol=0.1):
    """Bolt/pin patterns: hole stacks with the same steps on one pcd.

    Returns [dict(kind, steps, pcd, n, angles, spacing, uniform, screw)]: `screw` guesses the
    metric size and role for each diameter (fasteners.size_for_hole).
    """
    stacks = hole_stacks(shape, O, A)
    groups = defaultdict(list)
    for s in stacks:
        sig = tuple((d, round(z0, 1), round(z1, 1)) for d, z0, z1 in s["steps"])
        groups[(sig, round(s["pcd"] / pcd_tol))].append(s)
    out = []
    for (sig, _), g in groups.items():
        angs = sorted(x["ang"] for x in g)
        n = len(angs)
        sp = [((angs[(i + 1) % n] - angs[i]) % 360) or 360 for i in range(n)]
        out.append(dict(kind="hole", steps=list(sig), pcd=float(np.mean([x["pcd"] for x in g])), n=n,
                        angles=[round(a, 2) for a in angs], spacing=sp, uniform=(max(sp) - min(sp) < 0.2),
                        screw={d: fasteners.size_for_hole(d)[:2] for d, _, _ in sig}))
    # off-axis bosses / pins on a pcd
    bos = defaultdict(list)
    for c in _merge(cylinders(shape, O, A)):
        if c["parallel"] and c["kind"] == "boss" and c["pcd"] > 0.05:
            bos[(round(c["d"], 2), round(c["pcd"] / pcd_tol))].append(c)
    for (d, _), g in bos.items():
        angs = sorted(round(x["ang"], 2) for x in g)
        out.append(dict(kind="boss", steps=[(d, min(x["z0"] for x in g), max(x["z1"] for x in g))],
                        pcd=float(np.mean([x["pcd"] for x in g])), n=len(angs), angles=angs, spacing=[], uniform=None, screw={}))
    return sorted(out, key=lambda p: (p["kind"], p["pcd"]))


def other_holes(shape, O=(0, 0, 0), A=(0, 0, 1)):
    """Holes not parallel to the axis (radial screws, cross pins)."""
    return [c for c in _merge(cylinders(shape, O, A)) if not c["parallel"] and c["kind"] == "hole"]


def levels(shape, A=(0, 0, 1), O=(0, 0, 0), min_area=1.0):
    """Planar faces normal to A: [(z, area, facing +1/-1)], sorted by z."""
    A = np.asarray(A, float) / np.linalg.norm(A)
    O = np.asarray(O, float)
    out = []
    for f in _faces(shape):
        ad = BRepAdaptor_Surface(f.wrapped)
        if ad.GetType() != GeomAbs_Plane:
            continue
        pl = ad.Plane()
        n = np.array([pl.Axis().Direction().X(), pl.Axis().Direction().Y(), pl.Axis().Direction().Z()])
        if f.wrapped.Orientation() == TopAbs_REVERSED:
            n = -n
        if abs(abs(np.dot(n, A)) - 1) > 1e-4:
            continue
        p = np.array([pl.Location().X(), pl.Location().Y(), pl.Location().Z()])
        a = _area(f)
        if a >= min_area:
            out.append((round(float(np.dot(p - O, A)), 4), a, 1 if np.dot(n, A) > 0 else -1))
    return sorted(out)


def surface_types(shape):
    """Count of faces by surface type (spline faces hint at cycloid/gear profiles)."""
    names = {GeomAbs_Plane: "plane", GeomAbs_Cylinder: "cylinder", GeomAbs_Cone: "cone"}
    cnt = defaultdict(int)
    for f in _faces(shape):
        cnt[names.get(BRepAdaptor_Surface(f.wrapped).GetType(), "other")] += 1
    return dict(cnt)


def summary(shape, O=(0, 0, 0), A=(0, 0, 1)):
    """One-line facts of a part: main OD/ID on the axis, z span, pattern count, surface types."""
    co = coaxial(shape, O, A)
    od = max((d for k, d, *_ in co if k == "boss"), default=None)
    id_ = min((d for k, d, *_ in co if k == "hole"), default=None)
    id_max = max((d for k, d, *_ in co if k == "hole"), default=None)
    return dict(od=od, id_min=id_, id_max=id_max, coaxial=co, n_patterns=len(patterns(shape, O, A)),
                surfaces=surface_types(shape))


def mate(pa, pb, pcd_tol=0.3, ang_tol=0.5):
    """Match the hole patterns of two parts that bolt together.

    Returns rows (pcd_a, n, d_a, d_b, angle offset, worst angle error, verdict). A pair matches
    when count and pcd agree and every hole lines up after one common rotation (offset 0 = as drawn).
    """
    rows = []
    for a in (p for p in pa if p["kind"] == "hole"):
        for b in (p for p in pb if p["kind"] == "hole"):
            if a["n"] != b["n"] or abs(a["pcd"] - b["pcd"]) > pcd_tol:
                continue
            aa, bb = np.array(a["angles"]), np.array(b["angles"])
            best = None
            for k in range(len(bb)):
                off = (bb[k] - aa[0]) % 360
                err = max(min(abs(((bb - (x + off)) + 180) % 360 - 180)) for x in aa)
                if best is None or err < best[1]:
                    best = (off, err)
            off = best[0] if best[0] <= 180 else best[0] - 360
            da = [s[0] for s in a["steps"]]
            db = [s[0] for s in b["steps"]]
            verdict = "lined up" if best[1] <= ang_tol and abs(off) <= ang_tol else (
                f"lines up after {off:+.2f} deg" if best[1] <= ang_tol else "angles differ")
            rows.append((round(a["pcd"], 3), a["n"], da, db, round(off, 3), round(best[1], 3), verdict, id(a)))
    # a pattern that lines up as drawn with one partner is not also reported against rotated look-alikes
    straight = {r[7] for r in rows if r[6] == "lined up"}
    return [r[:7] for r in rows if r[6] == "lined up" or r[7] not in straight]


CONTACT = 0.02  # mm: fits are modelled line to line, so a mating face touches its partner


def mating_cylinders(shape, others, contact=CONTACT):
    """Cylindrical faces of shape that mate another solid: [(diameter, [partner names])].

    A fit, a pin seat, a bearing seat or a tapped hole is always two cylinders of the same diameter on the same
    axis whose lengths overlap. Matching them analytically (features.cylinders) is exact for these models,
    which draw every fit line to line. Each such face must carry a tolerance on the sheet.
    Flush outer faces of neighbouring parts share a diameter and an axis too, so the two lengths must overlap.
    """
    def cyls(sh):
        out = []
        for c in cylinders(sh, min_span_deg=20):
            p, u = np.array(c["centre"]), np.array(c["dir"])
            out.append((round(c["d"], 2), p, u / np.linalg.norm(u), [np.array(e) for e in c["ends"]]))
        return out

    mine = cyls(shape)
    out = {}
    for name, o in others:
        for d2, p2, u2, e2 in cyls(o):
            for d, p, u, e1 in mine:
                if abs(d - d2) > contact or abs(abs(float(u @ u2)) - 1) > 1e-4:
                    continue
                w = p2 - p
                if np.linalg.norm(w - u * float(w @ u)) > contact:  # axes must coincide
                    continue
                a0, a1 = sorted(float((e - p) @ u) for e in e1)
                b0, b1 = sorted(float((e - p) @ u) for e in e2)
                if min(a1, b1) - max(a0, b0) <= contact:  # lengths must overlap, not just touch end to end
                    continue
                out.setdefault(d, set()).add(name)
    return sorted((d, sorted(n)) for d, n in out.items())
