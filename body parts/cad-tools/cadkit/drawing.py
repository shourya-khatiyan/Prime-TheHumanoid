"""Engineering drawing sheets from B-rep solids, in the style machine shops ask for.

ISO 128 lines (thick 0.5 visible, thin 0.25 for dimensions, hatching and centre lines),
ISO 129 dimensions with tolerances, third-angle projection, ISO 5457 frame with zones,
a title block, a revision table and numbered notes. Needs OCP and matplotlib.

    sh = drawing.Sheet(info)                              # A3 landscape
    end = sh.view(shape, "front")                         # looking at the part from +Z
    sec = sh.view(shape, "section", cut="full")           # section A-A on the YZ plane, seen from +X
    iso = sh.view(shape, "iso")
    sh.layout()                                           # picks a standard scale, places views
    sec.dim_h(sec.zr(0, 50), sec.zr(86.4, 50), "86.4", side="above")
    end.leader(end.xy(46.5, 0), (25, 20), ["8× M3-6H ↧6", "EQ SP ON PCD Ø93"])
    sh.notes([...]); sh.save("x.pdf", "x.png")

Coordinates: a part lies on the Z axis, rear face at z = 0. In the front view u = x, v = y.
In the section view u = -z (front of the part on the left, beside the front view, as
third-angle projection puts it) and v = y. Paper units are millimetres.
"""

import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import LineCollection  # noqa: E402
from matplotlib.font_manager import FontProperties  # noqa: E402
from matplotlib.patches import Circle, PathPatch, Polygon  # noqa: E402
from matplotlib.path import Path  # noqa: E402
from matplotlib.textpath import TextPath  # noqa: E402

import cadquery as cq  # noqa: E402
from OCP.BRepAdaptor import BRepAdaptor_Curve, BRepAdaptor_Surface  # noqa: E402
from OCP.BRepTools import BRepTools_WireExplorer  # noqa: E402
from OCP.GCPnts import GCPnts_QuasiUniformDeflection  # noqa: E402
from OCP.GeomAbs import GeomAbs_Plane  # noqa: E402
from OCP.HLRAlgo import HLRAlgo_Projector  # noqa: E402
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape  # noqa: E402
from OCP.TopAbs import TopAbs_EDGE, TopAbs_REVERSED  # noqa: E402
from OCP.TopExp import TopExp_Explorer  # noqa: E402
from OCP.TopoDS import TopoDS  # noqa: E402
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt  # noqa: E402

plt.rcParams["lines.scale_dashes"] = False
plt.rcParams["pdf.fonttype"] = 42  # embed TrueType, so text stays text in the pdf

PT = 72 / 25.4  # points per millimetre
FONT = FontProperties(family=["Arial", "DejaVu Sans"])
THICK, THIN = 0.5 * PT, 0.25 * PT
CENTRE_DASH = (0, (9 * PT, 1.5 * PT, 1.2 * PT, 1.5 * PT))
HIDDEN_DASH = (0, (3 * PT, 1.2 * PT))
TXT = 2.5            # mm, cap height of dimension text and notes
ARROW = (2.6, 0.45)  # mm, arrow length and half width
EXT_GAP, EXT_OVER = 1.0, 1.8  # mm, extension line gap from the outline and overrun past the dimension line
TIER0, TIER = 9.0, 7.0        # mm, first dimension line from the view, then each next one

W, H = 420.0, 297.0  # A3 landscape
FRAME = (20.0, 10.0, 410.0, 287.0)  # x0, y0, x1, y1: ISO 5457, 20 mm filing margin on the left
SCALES = (10, 5, 2, 1, 0.5)

# view kind -> (direction toward the viewer, view-right axis)
KINDS = {
    "front": ((0, 0, 1), (1, 0, 0)),    # from +Z, x right, y up
    "rear": ((0, 0, -1), (-1, 0, 0)),   # from -Z, -x right, y up
    "section": ((1, 0, 0), (0, 0, -1)),  # from +X, -z right, y up
    "side": ((1, 0, 0), (0, 0, -1)),     # same direction, not cut
    "iso": ((1, 1, 1), (1, 0, -1)),
}


def fontsize(cap_mm):
    """Font size in points for a cap height in mm (Arial cap height is 0.716 em)."""
    return cap_mm / 0.716 * PT


def text_width(s, cap_mm=TXT):
    """Width in mm of a string at a cap height."""
    if not s:
        return 0.0
    size = cap_mm / 0.716
    return TextPath((0, 0), s, size=size, prop=FONT).get_extents().width


# ---------------------------------------------------------------- projection
def _norm(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _edge_points(edge, tol):
    curve = BRepAdaptor_Curve(edge)
    disc = GCPnts_QuasiUniformDeflection(curve, tol)
    if not disc.IsDone() or disc.NbPoints() < 2:
        return None
    return np.array([(disc.Value(i).X(), disc.Value(i).Y()) for i in range(1, disc.NbPoints() + 1)])


def project(shape, direction, xdir, tol=0.01, hidden=False):
    """Visible (and hidden) edges of a shape in the view plane: lists of (n, 2) arrays.

    direction points toward the viewer; the view plane has u along xdir and v along
    direction × xdir. Tangent (smooth) edges are left out, as drawings do.
    """
    d, x = _norm(direction), _norm(xdir)
    x = _norm(x - d * np.dot(x, d))
    ax = gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*d), gp_Dir(*x))
    algo = HLRBRep_Algo()
    algo.Add(shape.wrapped if hasattr(shape, "wrapped") else shape)
    algo.Projector(HLRAlgo_Projector(ax))
    algo.Update()
    algo.Hide()
    out = HLRBRep_HLRToShape(algo)

    def collect(getters):
        lines = []
        for get in getters:
            comp = get()
            if comp is None or comp.IsNull():
                continue
            exp = TopExp_Explorer(comp, TopAbs_EDGE)
            while exp.More():
                pts = _edge_points(TopoDS.Edge_s(exp.Current()), tol)
                if pts is not None:
                    lines.append(pts)
                exp.Next()
        return lines

    vis = collect((out.VCompound, out.OutLineVCompound))
    hid = collect((out.HCompound, out.OutLineHCompound)) if hidden else []
    return vis, hid


def _wire_loop(wire, tol):
    """Ordered points of a wire, edges joined in order and orientation."""
    pts = []
    exp = BRepTools_WireExplorer(wire.wrapped)
    while exp.More():
        edge = exp.Current()
        curve = BRepAdaptor_Curve(edge)
        disc = GCPnts_QuasiUniformDeflection(curve, tol)
        seg = [(disc.Value(i).X(), disc.Value(i).Y(), disc.Value(i).Z()) for i in range(1, disc.NbPoints() + 1)]
        if edge.Orientation() == TopAbs_REVERSED:
            seg = seg[::-1]
        pts += seg if not pts else seg[1:]
        exp.Next()
    return np.array(pts)


def cut_faces(half, direction, tol=0.01):
    """Planar faces of a cut solid that lie on the plane through the origin normal to direction."""
    d = _norm(direction)
    faces = []
    for f in half.Faces():
        ad = BRepAdaptor_Surface(f.wrapped)
        if ad.GetType() != GeomAbs_Plane:
            continue
        pl = ad.Plane()
        n = np.array([pl.Axis().Direction().X(), pl.Axis().Direction().Y(), pl.Axis().Direction().Z()])
        p = np.array([pl.Location().X(), pl.Location().Y(), pl.Location().Z()])
        if abs(abs(np.dot(n, d)) - 1) > 1e-6 or abs(np.dot(p, d)) > 1e-4:
            continue
        loops = [_wire_loop(f.outerWire(), tol)] + [_wire_loop(w, tol) for w in f.innerWires()]
        faces.append(loops)
    return faces


def _signed_area(p):
    return 0.5 * float(np.sum(p[:-1, 0] * p[1:, 1] - p[1:, 0] * p[:-1, 1]) + p[-1, 0] * p[0, 1] - p[0, 0] * p[-1, 1])


# ---------------------------------------------------------------- views
class View:
    """One projected view of a solid on a sheet. Model view coords (u, v), paper in mm."""

    def __init__(self, sheet, shape, kind, cut=None, hidden=False, label=None, tol=0.01, background=True):
        self.sheet, self.kind, self.label, self.cut = sheet, kind, label, cut
        direction, xdir = KINDS[kind]
        self.d, self.x = _norm(direction), _norm(xdir)
        self.y = np.cross(self.d, self.x)
        self.scale, self.origin = None, None
        self.tiers = {"below": 0, "above": 0, "left": 0, "right": 0}
        self.section_loops = []
        self.low = None  # lowest paper y used by dimensions and leaders below the view
        src = shape
        if cut:
            # remove the material between the viewer and the plane through the axis
            big = 1000.0
            if cut == "full":
                box = cq.Solid.makeBox(big, 2 * big, 2 * big, cq.Vector(0, -big, -big))
            elif cut == "half":  # lower half cut, upper half outside
                box = cq.Solid.makeBox(big, big, 2 * big, cq.Vector(0, -big, -big))
            else:
                raise ValueError(cut)
            src = shape.cut(box)
            for loops in cut_faces(src, direction, tol):
                self.section_loops.append([np.c_[lp @ self.x, lp @ self.y] for lp in loops])
        if cut and not background:
            # gears: the section outline only, no tooth flanks behind the plane
            self.lines = [np.vstack([lp, lp[:1]]) for loops in self.section_loops for lp in loops]
            self.hidden = []
        else:
            self.lines, self.hidden = project(src, direction, xdir, tol, hidden)
        allp = np.vstack(self.lines) if self.lines else np.zeros((1, 2))
        self.bbox = (allp[:, 0].min(), allp[:, 1].min(), allp[:, 0].max(), allp[:, 1].max())

    # model -> view coordinates
    def xy(self, r, deg):
        """Front view point at radius r and angle deg (from +X, counter-clockwise from the front)."""
        a = math.radians(deg)
        p = np.array([r * math.cos(a), r * math.sin(a), 0.0])
        return (float(p @ self.x), float(p @ self.y))

    def zr(self, z, r):
        """Section or side view point at axial z and height r (the y coordinate)."""
        p = np.array([0.0, r, z])
        return (float(p @ self.x), float(p @ self.y))

    @property
    def size(self):
        return self.bbox[2] - self.bbox[0], self.bbox[3] - self.bbox[1]

    def place(self, centre, scale):
        """Put the centre of the view's box at a paper point."""
        self.scale = scale
        cu = (self.bbox[0] + self.bbox[2]) / 2
        cv = (self.bbox[1] + self.bbox[3]) / 2
        self.origin = (centre[0] - scale * cu, centre[1] - scale * cv)

    def P(self, p):
        """View point -> paper point."""
        return (self.origin[0] + self.scale * p[0], self.origin[1] + self.scale * p[1])

    def paper_box(self):
        x0, y0 = self.P(self.bbox[:2])
        x1, y1 = self.P(self.bbox[2:])
        return x0, y0, x1, y1

    # drawing the geometry
    def draw(self, hatch_angle=None):
        """Draw edges and hatching. hatch_angle(loops) -> degrees lets touching parts hatch in opposite directions."""
        ax = self.sheet.ax
        for loops in self.section_loops:
            self._hatch(loops, angle=hatch_angle(loops) if hatch_angle else 45.0)
        segs = [np.c_[self.origin[0] + self.scale * ln[:, 0], self.origin[1] + self.scale * ln[:, 1]] for ln in self.lines]
        thick = THICK if self.kind != "iso" else 0.35 * PT
        edges = LineCollection(segs, colors="black", linewidths=thick, capstyle="round", joinstyle="round", zorder=3)
        ax.add_collection(edges)
        self.sheet.geom.append(edges)  # part edges: dimension text must stay off them
        if self.hidden:
            hs = [np.c_[self.origin[0] + self.scale * ln[:, 0], self.origin[1] + self.scale * ln[:, 1]] for ln in self.hidden]
            ax.add_collection(LineCollection(hs, colors="black", linewidths=THIN, linestyles=[HIDDEN_DASH], zorder=2))

    def _lower(self, y):
        self.low = y if self.low is None else min(self.low, y)

    def draw_label(self):
        """View name under the view and under everything drawn below it."""
        if self.label:
            x0, y0, x1, y1 = self.paper_box()
            lines = self.label if isinstance(self.label, (list, tuple)) else [self.label]
            y = min(y0, self.low if self.low is not None else y0) - (self.label_drop if hasattr(self, "label_drop") else 6.0)
            xc = (x0 + x1) / 2
            half = max(text_width(s, 3.5) for s in lines) / 2 + 1
            xc = min(max(xc, FRAME[0] + half), FRAME[2] - half)
            for i, s in enumerate(lines):
                self.sheet.text(xc, y - i * 4.5, s, cap=3.5 if i == 0 else TXT, ha="center", va="top",
                                weight="bold" if i == 0 else "normal")

    def _hatch(self, loops, spacing=2.0, angle=45.0):
        ax = self.sheet.ax
        verts, codes = [], []
        for k, lp in enumerate(loops):
            p = np.c_[self.origin[0] + self.scale * lp[:, 0], self.origin[1] + self.scale * lp[:, 1]]
            area = _signed_area(p)
            if (k == 0 and area < 0) or (k > 0 and area > 0):
                p = p[::-1]
            verts += list(map(tuple, p)) + [tuple(p[0])]
            codes += [Path.MOVETO] + [Path.LINETO] * (len(p) - 1) + [Path.CLOSEPOLY]
        path = Path(verts, codes)
        patch = PathPatch(path, facecolor="none", edgecolor="none", lw=0)
        ax.add_patch(patch)
        self.sheet.hatched.append(patch)  # section area: dimension text must stay off it
        ext = path.get_extents()
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        diag = math.hypot(ext.width, ext.height)
        cx, cy = ext.x0 + ext.width / 2, ext.y0 + ext.height / 2
        n = int(diag / spacing) + 2
        segs = []
        for i in range(-n, n + 1):
            off = i * spacing
            px, py = cx - s * off, cy + c * off
            segs.append([(px - c * diag, py - s * diag), (px + c * diag, py + s * diag)])
        lc = LineCollection(segs, colors="black", linewidths=THIN * 0.9, zorder=1)
        lc.set_clip_path(patch)
        ax.add_collection(lc)

    # centre lines
    def axis_line(self, v=0.0, over=3.0, u0=None, u1=None):
        """Chain line along u at height v (the part axis in a section view)."""
        u0 = self.bbox[0] if u0 is None else u0
        u1 = self.bbox[2] if u1 is None else u1
        a, b = self.P((u0, v)), self.P((u1, v))
        self.sheet.line([(a[0] - over, a[1]), (b[0] + over, b[1])], lw=THIN, ls=CENTRE_DASH)

    def axis_line_v(self, u, over=3.0, v0=None, v1=None):
        v0 = self.bbox[1] if v0 is None else v0
        v1 = self.bbox[3] if v1 is None else v1
        a, b = self.P((u, v0)), self.P((u, v1))
        self.sheet.line([(a[0], a[1] - over), (b[0], b[1] + over)], lw=THIN, ls=CENTRE_DASH)

    def centre_cross(self, p=(0.0, 0.0), half=None, over=3.0):
        """Two chain lines through a centre; half is the half length in model units."""
        if half is None:
            half = max(self.size) / 2
        c = self.P(p)
        h = half * self.scale + over
        self.sheet.line([(c[0] - h, c[1]), (c[0] + h, c[1])], lw=THIN, ls=CENTRE_DASH)
        self.sheet.line([(c[0], c[1] - h), (c[0], c[1] + h)], lw=THIN, ls=CENTRE_DASH)

    def pcd(self, r, a0=0.0, a1=360.0):
        """Pitch circle as a chain arc (front view)."""
        c = self.P((0, 0))
        t = np.radians(np.linspace(a0, a1, 361))
        sgn = 1 if self.kind != "rear" else -1
        pts = np.c_[c[0] + sgn * r * self.scale * np.cos(t), c[1] + r * self.scale * np.sin(t)]
        self.sheet.line(pts, lw=THIN, ls=CENTRE_DASH)

    def hole_mark(self, r, deg, size=2.0):
        """Short radial and tangential centre lines on a hole of a pattern (front view)."""
        p = self.P(self.xy(r, deg))
        o = self.P((0, 0))
        a = math.atan2(p[1] - o[1], p[0] - o[0])
        ca, sa = math.cos(a), math.sin(a)
        L = size * 1.0
        self.sheet.line([(p[0] - ca * L, p[1] - sa * L), (p[0] + ca * L, p[1] + sa * L)], lw=THIN)
        self.sheet.line([(p[0] + sa * L, p[1] - ca * L), (p[0] - sa * L, p[1] + ca * L)], lw=THIN)

    def cutting_plane(self, letter="A", over=8.0):
        """Section line A-A on a front view: the YZ plane, arrows looking toward -X."""
        x0, y0, x1, y1 = self.paper_box()
        cx = self.P((0, 0))[0]
        top, bot = y1 + over, y0 - over
        self._lower(bot - 3)
        self.sheet.line([(cx, bot), (cx, top)], lw=THIN, ls=CENTRE_DASH)
        for y, sgn in ((top, 1), (bot, -1)):
            self.sheet.line([(cx, y), (cx, y - sgn * 5)], lw=THICK * 1.4)
            self.sheet.line([(cx, y), (cx - 7, y)], lw=THIN)
            self.sheet.arrow((cx - 7, y), (-1, 0), big=True)
            self.sheet.text(cx - 10.5, y + 0.2, letter, cap=4.0, ha="right", va="center", weight="bold")

    # dimensions
    def _tier(self, side, tier):
        if tier is None:
            self.tiers[side] += 1
            tier = self.tiers[side]
        else:
            self.tiers[side] = max(self.tiers[side], tier)
        x0, y0, x1, y1 = self.paper_box()
        off = TIER0 + (tier - 1) * TIER
        if side == "below":
            self._lower(y0 - off - 1)
        return {"below": y0 - off, "above": y1 + off, "left": x0 - off, "right": x1 + off}[side]

    def dim_h(self, p1, p2, text, side="below", tier=None, tol=None, at=None, text_pos=None):
        """Horizontal dimension between two view points; the line sits outside the view."""
        a, b = self.P(p1), self.P(p2)
        y = at if at is not None else self._tier(side, tier)
        self.sheet.dim_line((a[0], y), (b[0], y), text, tol=tol, text_pos=text_pos)
        for q in (a, b):
            sgn = 1 if y > q[1] else -1
            self.sheet.line([(q[0], q[1] + sgn * EXT_GAP), (q[0], y + sgn * EXT_OVER)], lw=THIN)

    def dim_v(self, p1, p2, text, side="left", tier=None, tol=None, at=None, text_pos=None):
        """Vertical dimension between two view points; the line sits outside the view."""
        a, b = self.P(p1), self.P(p2)
        x = at if at is not None else self._tier(side, tier)
        self.sheet.dim_line((x, a[1]), (x, b[1]), text, tol=tol, text_pos=text_pos)
        for q in (a, b):
            sgn = 1 if x > q[0] else -1
            self.sheet.line([(q[0] + sgn * EXT_GAP, q[1]), (x + sgn * EXT_OVER, q[1])], lw=THIN)

    def dim_across(self, p1, p2, text, tol=None, text_pos=0.5, offset=0.0):
        """Dimension drawn between two points with no extension lines (a bore, a face width)."""
        a, b = self.P(p1), self.P(p2)
        if offset:
            d = np.subtract(b, a)
            n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
            a, b = tuple(np.add(a, n * offset)), tuple(np.add(b, n * offset))
        self.sheet.dim_line(a, b, text, tol=tol, text_pos=text_pos)

    def dim_half(self, z, r, text, tol=None, past=6.0, text_pos=0.45):
        """Half-section diameter: arrow on the edge at (z, r), line runs past the axis by `past` mm."""
        a = self.P(self.zr(z, r))
        o = self.P(self.zr(z, 0))
        sgn = 1 if o[1] > a[1] else -1
        self.sheet.dim_line(a, (o[0], o[1] + sgn * past), text, tol=tol, text_pos=text_pos, half=True)

    def place_axis(self, cx, cy, scale):
        """Centre the view's u range on paper x = cx and put the axis (v = 0) on paper y = cy."""
        self.scale = scale
        cu = (self.bbox[0] + self.bbox[2]) / 2
        self.origin = (cx - scale * cu, cy)

    def dim_dia_front(self, r, deg, text, tol=None, inside=True):
        """Diameter across a front-view circle along angle deg, with arrows on the circle."""
        a, b = self.xy(r, deg + 180), self.xy(r, deg)
        self.dim_across(a, b, text, tol=tol, text_pos=0.5 if inside else 0.8)

    def dim_radial_leader(self, r, deg, text, out=12.0, tol=None, lines=None):
        """Diameter of a circle by a leader from the circle at deg, arrow on the circle pointing in."""
        p = self.P(self.xy(r, deg))
        o = self.P((0, 0))
        a = math.atan2(p[1] - o[1], p[0] - o[0])
        q = (p[0] + out * math.cos(a), p[1] + out * math.sin(a))
        self.sheet.line([p, q], lw=THIN)
        self.sheet.arrow(p, (-math.cos(a), -math.sin(a)))
        self.sheet.shoulder_text(q, lines or [text], right=math.cos(a) >= 0, tol=tol)

    def leader(self, p, d, lines, arrow=True, dot=False):
        """Leader from a view point to text placed d=(dx, dy) mm away on paper."""
        a = self.P(p)
        q = (a[0] + d[0], a[1] + d[1])
        self.sheet.line([a, q], lw=THIN)
        if arrow:
            v = np.subtract(a, q)
            self.sheet.arrow(a, v / np.linalg.norm(v))
        if dot:
            self.sheet.ax.add_patch(Circle(a, 0.5, color="black", zorder=5))
        lines = lines if isinstance(lines, (list, tuple)) else [lines]
        if d[1] < 0:
            self._lower(q[1] - (len(lines) - 1) * (TXT + 1.8) - 1)
        right = d[0] >= 0
        L = max(text_width(s) for s in lines) + 2.5
        if right and q[0] + L > FRAME[2] - 1:
            right = False
        elif not right and q[0] - L < FRAME[0] + 1:
            right = True
        # a rising leader meets the bottom line, so the lines stack upward and the leader never crosses them
        self.sheet.shoulder_text(q, lines, right=right, up=d[1] > 0)

    def dim_angle(self, r, a0, a1, text, centre=(0.0, 0.0)):
        """Angle between two radial lines from the centre, arc at radius r (model units)."""
        c = self.P(centre)
        R = r * self.scale
        t = np.radians(np.linspace(a0, a1, 60))
        sgn = -1 if self.kind == "rear" else 1
        pts = np.c_[c[0] + sgn * R * np.cos(t), c[1] + R * np.sin(t)]
        self.sheet.line(pts, lw=THIN)
        self._lower(pts[:, 1].min() - 1)
        for ang, dirn in ((a0, 1), (a1, -1)):
            ar = math.radians(ang)
            tip = (c[0] + sgn * R * math.cos(ar), c[1] + R * math.sin(ar))
            tang = (-sgn * math.sin(ar) * dirn * -1, math.cos(ar) * dirn * -1)
            self.sheet.arrow(tip, tang)
        am = math.radians((a0 + a1) / 2)
        ux, uy = sgn * math.cos(am), math.sin(am)
        # push the centred text out along the bisector by its own half-extent in that direction, so it clears the arc
        half = (abs(ux) * text_width(text) + abs(uy) * (TXT + 1.2)) / 2
        tp = (c[0] + ux * (R + 1.2 + half), c[1] + uy * (R + 1.2 + half))
        self.sheet.text(tp[0], tp[1], text, ha="center", va="center", bg=True)
        self._lower(tp[1] - (TXT + 1.2) / 2 - 1)

    def ray(self, deg, r0, r1):
        """Thin radial line in a front view (an angle's reference leg)."""
        a, b = self.P(self.xy(r0, deg)), self.P(self.xy(r1, deg))
        self.sheet.line([a, b], lw=THIN, ls=CENTRE_DASH)
        self._lower(min(a[1], b[1]) - 1)  # the view label goes below a ray that points down


# ---------------------------------------------------------------- the sheet
class Sheet:
    """A3 landscape sheet: frame, zones, title block, revision table, notes and views."""

    def __init__(self, info):
        self.info = info
        self.fig = plt.figure(figsize=(W / 25.4, H / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, W)
        self.ax.set_ylim(0, H)
        self.ax.set_aspect("equal")
        self.ax.axis("off")
        self.views = []
        self.geom, self.hatched = [], []  # part edge collections and section patches, filled by View.draw

    # primitives in paper mm
    def line(self, pts, lw=THIN, ls="solid", color="black", z=4):
        pts = np.asarray(pts, float)
        self.ax.plot(pts[:, 0], pts[:, 1], color=color, lw=lw, ls=ls, solid_capstyle="butt", zorder=z)

    def rect(self, x0, y0, x1, y1, lw=THIN):
        self.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], lw=lw)

    def text(self, x, y, s, cap=TXT, ha="left", va="baseline", rot=0, weight="normal", bg=False, color="black"):
        kw = {}
        if bg:
            kw["bbox"] = dict(facecolor="white", edgecolor="none", pad=0.6)
        return self.ax.text(x, y, s, fontsize=fontsize(cap), ha=ha, va=va, rotation=rot, rotation_mode="anchor",
                            fontproperties=FONT, weight=weight, color=color, zorder=6, **kw)

    def arrow(self, tip, direction, big=False):
        """Filled arrow head at tip, pointing along direction."""
        L, w = ARROW if not big else (3.5, 0.9)
        d = _norm(direction)
        n = np.array([-d[1], d[0]])
        base = np.asarray(tip) - d * L
        self.ax.add_patch(Polygon([tip, base + n * w, base - n * w], closed=True, color="black", lw=0, zorder=5))

    def _value_text(self, x, y, text, tol, rot):
        """Dimension value with an optional tolerance: '±0.1', or (upper, lower) stacked."""
        if tol is None or isinstance(tol, str):
            s = text + (tol or "")
            self.text(x, y, s, ha="center", va="bottom", rot=rot, bg=True)
            return
        up, lo = tol
        w_main = text_width(text)
        small = TXT * 0.72
        w_tol = max(text_width(up, small), text_width(lo, small))
        total = w_main + 0.8 + w_tol
        r = math.radians(rot)
        ux, uy = math.cos(r), math.sin(r)
        nx, ny = -uy, ux
        sx, sy = x - ux * total / 2, y - uy * total / 2
        self.text(sx, sy, text, ha="left", va="bottom", rot=rot, bg=True)
        tx, ty = sx + ux * (w_main + 0.8), sy + uy * (w_main + 0.8)
        self.text(tx + nx * (small + 0.9), ty + ny * (small + 0.9), up, cap=small, ha="left", va="bottom", rot=rot, bg=True)
        self.text(tx, ty, lo, cap=small, ha="left", va="bottom", rot=rot, bg=True)

    def dim_line(self, a, b, text, tol=None, text_pos=None, half=False):
        """Dimension line a-b with arrows, value written above the line (ISO aligned).

        half=True draws one arrow at a only: a half-section diameter whose line runs past the axis to b.
        """
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        L = float(np.linalg.norm(d))
        u = d / L
        ang = math.degrees(math.atan2(u[1], u[0]))
        # keep text readable from the bottom or the right
        if ang > 90.01 or ang <= -90.01:
            ang += 180
        if abs(ang + 90) < 0.01:
            ang = 90
        need = text_width(text) + (6 if tol and not isinstance(tol, str) else 0)
        inside = L > 2 * ARROW[0] + 1.5
        if half:
            self.line([a, b], lw=THIN)
            self.arrow(a, -u)
            m = a + d * (0.5 if text_pos is None else text_pos)
            r = math.radians(ang)
            p = m + np.array([-math.sin(r), math.cos(r)]) * 0.9
            self._value_text(p[0], p[1], text, tol, ang)
            return
        if inside:
            self.line([a, b], lw=THIN)
            self.arrow(a, -u)
            self.arrow(b, u)
        else:  # arrows outside, pointing in
            self.line([a - u * 6, b + u * 6], lw=THIN)
            self.arrow(a, u)
            self.arrow(b, -u)
        t = 0.5 if text_pos is None else text_pos
        if isinstance(t, (int, float)) and not inside and text_pos is None:
            t = 1.0 + (need / 2 + 7) / L  # past the second arrow
        m = a + d * t
        r = math.radians(ang)
        n = np.array([-math.sin(r), math.cos(r)])
        p = m + n * 0.9
        if isinstance(t, (int, float)) and (t > 1.0 or t < 0.0):
            # extend the dimension line under text that sits outside the arrows
            end = b if t > 1 else a
            self.line([end, m + (u if t > 1 else -u) * (need / 2 + 1)], lw=THIN)
        self._value_text(p[0], p[1], text, tol, ang)

    def shoulder_text(self, q, lines, right=True, tol=None, up=False):
        """Text lines at the end of a leader, on a short horizontal shoulder.

        up=True stacks the lines upward from the shoulder (the first line on top), for a leader that rises to it.
        """
        widths = [text_width(s) for s in lines]
        L = max(widths) + 1.5
        sx = q[0] + (L if right else -L)
        self.line([q, (sx, q[1])], lw=THIN)
        x = q[0] + (0.8 if right else -0.8)
        n = len(lines)
        for i, s in enumerate(lines):
            k = (n - 1 - i) if up else -i
            self.text(x, q[1] + 0.9 + k * (TXT + 1.8), s, ha="left" if right else "right", va="bottom", bg=True)

    # views and layout
    def view(self, shape, kind, **kw):
        v = View(self, shape, kind, **kw)
        self.views.append(v)
        return v

    def frame(self):
        x0, y0, x1, y1 = FRAME
        self.rect(5, 5, W - 5, H - 5, lw=THIN)  # trim line
        self.rect(x0, y0, x1, y1, lw=THICK * 1.4)
        # zones: 8 columns, 6 rows, labels between the frame and the trim
        cols, rows = 8, 6
        for i in range(cols + 1):
            x = x0 + (x1 - x0) * i / cols
            for yy in ((5, y0), (y1, H - 5)):
                if 0 < i < cols:
                    self.line([(x, yy[0]), (x, yy[1])], lw=THIN)
            if i < cols:
                xm = x + (x1 - x0) / cols / 2
                self.text(xm, (5 + y0) / 2, str(i + 1), cap=2.5, ha="center", va="center")
                self.text(xm, (y1 + H - 5) / 2, str(i + 1), cap=2.5, ha="center", va="center")
        for j in range(rows + 1):
            y = y0 + (y1 - y0) * j / rows
            for xx in ((5, x0), (x1, W - 5)):
                if 0 < j < rows:
                    self.line([(xx[0], y), (xx[1], y)], lw=THIN)
            if j < rows:
                ym = y + (y1 - y0) / rows / 2
                letter = "ABCDEF"[rows - 1 - j]
                self.text((5 + x0) / 2 + 1, ym, letter, cap=2.5, ha="center", va="center")
                self.text((x1 + W - 5) / 2, ym, letter, cap=2.5, ha="center", va="center")
        # centring marks
        for x, y, dx, dy in ((W / 2, y0, 0, -5), (W / 2, y1, 0, 5), (x0, H / 2, -5, 0), (x1, H / 2, 5, 0)):
            self.line([(x, y), (x + dx, y + dy)], lw=THICK * 1.4)

    def projection_symbol(self, x, y, s=1.0):
        """Third-angle projection symbol, its left edge at x, centred on y."""
        # cone side view (truncated triangle) on the left, two circles on the right
        h1, h2, L = 3.0 * s, 5.0 * s, 7.0 * s
        self.line([(x, y - h1), (x + L, y - h2), (x + L, y + h2), (x, y + h1), (x, y - h1)], lw=THIN * 1.6)
        self.line([(x - 1.5, y), (x + L + 1.5, y)], lw=THIN * 0.8, ls=CENTRE_DASH)
        cx = x + L + 6.5 * s
        for r in (h1, h2):
            self.ax.add_patch(Circle((cx, y), r, fill=False, lw=THIN * 1.6, zorder=4))
        self.line([(cx - h2 - 1.5, y), (cx + h2 + 1.5, y)], lw=THIN * 0.8, ls=CENTRE_DASH)
        self.line([(cx, y - h2 - 1.5), (cx, y + h2 + 1.5)], lw=THIN * 0.8, ls=CENTRE_DASH)

    def table(self, x, y_top, widths, rows, cap=2.2, row_h=5.0, head=True, bold_first_col=False):
        """Grid table: rows of cell strings, top-left at (x, y_top). Returns the bottom y."""
        y = y_top
        total = sum(widths)
        self.line([(x, y), (x + total, y)], lw=THICK)
        for i, row in enumerate(rows):
            h = row_h * max(1, max(len(c.split("\n")) for c in row))
            xx = x
            for j, cell in enumerate(row):
                for k, s in enumerate(cell.split("\n")):
                    bold = (head and i == 0) or (bold_first_col and j == 0)
                    self.text(xx + 1.2, y - 1.3 - cap - k * (cap + 1.6), s, cap=cap, weight="bold" if bold else "normal")
                xx += widths[j]
            y -= h
            self.line([(x, y), (x + total, y)], lw=THICK if (head and i == 0) else THIN)
        xx = x
        for w in [0] + list(widths):
            xx += w
            self.line([(xx, y_top), (xx, y)], lw=THIN)
        self.line([(x, y_top), (x, y)], lw=THICK)
        self.line([(x + total, y_top), (x + total, y)], lw=THICK)
        self.line([(x, y), (x + total, y)], lw=THICK)
        return y

    def title_block(self):
        """Bottom-right title block, 180 mm wide (ISO 7200 fields)."""
        i = self.info
        x1, y0 = FRAME[2], FRAME[1]
        x0 = x1 - 180
        hgt = 56
        y1 = y0 + hgt
        self.rect(x0, y0, x1, y1, lw=THICK * 1.4)

        def cell(xa, ya, xb, yb, label, value, vcap=3.0, bold=False):
            self.rect(xa, ya, xb, yb, lw=THIN)
            self.text(xa + 1, yb - 1.0, label, cap=1.6, va="top", color="#333333")
            self.text(xa + 1.5, ya + 1.6, value, cap=vcap, weight="bold" if bold else "normal")

        # row 1 (top): company / project
        r = [y1, y1 - 12, y1 - 22, y1 - 32, y1 - 42, y0]
        cell(x0, r[1], x0 + 110, r[0], "COMPANY / PROJECT", i["company"], vcap=3.6, bold=True)
        cell(x0 + 110, r[1], x1, r[0], "ASSEMBLY", i["assembly"], vcap=2.6)
        cell(x0, r[2], x0 + 110, r[1], "PART NAME", i["name"], vcap=4.0, bold=True)
        cell(x0 + 110, r[2], x1, r[1], "PART NO. / DRAWING NO.", i["number"], vcap=3.4, bold=True)
        cell(x0, r[3], x0 + 110, r[2], "MATERIAL", i["material"], vcap=2.6)
        cell(x0 + 110, r[3], x0 + 145, r[2], "QTY / ASSY", str(i["qty"]), vcap=3.2, bold=True)
        cell(x0 + 145, r[3], x1, r[2], "MASS (g, each)", i["mass"], vcap=3.0)
        cell(x0, r[4], x0 + 110, r[3], "HEAT TREATMENT / FINISH", i["treatment"], vcap=2.2)
        cell(x0 + 110, r[4], x0 + 145, r[3], "SCALE", i["scale"], vcap=3.2, bold=True)
        cell(x0 + 145, r[4], x1, r[3], "UNITS", "mm", vcap=3.2)
        # bottom row: people, date, projection, sheet, rev
        cw = [25, 25, 25, 25, 35, 25, 20]
        labels = ["DRAWN", "CHECKED", "APPROVED", "DATE", "PROJECTION", "SHEET", "REV"]
        values = [i.get("drawn", ""), i.get("checked", ""), i.get("approved", ""), i["date"], "", i["sheet"], i["rev"]]
        xx = x0
        for w, lab, val in zip(cw, labels, values):
            cell(xx, r[5], xx + w, r[4], lab, val, vcap=2.6, bold=lab == "REV")
            if lab == "PROJECTION":
                self.projection_symbol(xx + 6, (r[5] + r[4]) / 2 - 0.8, s=0.62)
                self.text(xx + 21, r[5] + 1.6, "3rd ANGLE", cap=1.6)
            xx += w
        if i.get("tolerance"):
            self.text(x0, y1 + 1.5, i["tolerance"], cap=2.2, weight="bold")
        return x0, y1

    def revision_table(self, rows):
        """Revision table, top right under the frame line."""
        x1, y1 = FRAME[2], FRAME[3]
        widths = [12, 24, 108, 20]
        x0 = x1 - sum(widths)
        return self.table(x0, y1, widths, [["REV", "DATE", "DESCRIPTION", "BY"]] + rows, cap=2.0, row_h=4.6)

    def notes(self, x, y_top, lines, width, title="NOTES:"):
        """Numbered notes, wrapped to width mm. Returns the bottom y."""
        self.text(x, y_top - TXT, title, weight="bold")
        y = y_top - TXT - 3.6
        for k, s in enumerate(lines, 1):
            head = f"{k}."
            wrapped = wrap(s, width - 6)
            for j, part in enumerate(wrapped):
                if j == 0:
                    self.text(x, y - TXT, head)
                self.text(x + 5.5, y - TXT, part)
                y -= TXT + 1.6
            y -= 0.8
        return y

    def labels(self):
        """Write each view's label once (save and the checks call it)."""
        if not getattr(self, "_labelled", False):
            for v in self.views:
                if v.scale:
                    v.draw_label()
            self._labelled = True

    def overlaps(self, shrink=0.2):
        """Texts that collide with something: [(text, what it hits)]. Run on the finished sheet.

        Each text's rendered box (shrunk by shrink mm, so touching is allowed) is tested, in this order, against
        section areas, part edge polylines, every other text box, and every drawn line (dimension, extension,
        leader, centre line, cutting plane, frame). A text's own dimension or shoulder line runs along its box
        edge, which the shrink keeps clear.
        """
        from matplotlib.transforms import Bbox
        self.labels()
        self.fig.canvas.draw()
        rend = self.fig.canvas.get_renderer()
        inv = self.ax.transData.inverted()
        polylines = [Path(np.asarray(sg)) for lc in self.geom for sg in lc.get_segments() if len(sg) > 1]
        areas = [pt.get_path() for pt in self.hatched]
        lines = [Path(ln.get_xydata()) for ln in self.ax.lines if len(ln.get_xydata()) > 1]
        boxes = []
        for t in self.ax.texts:
            txt = t.get_text().strip()
            if not txt:
                continue
            bb = t.get_window_extent(rend).transformed(inv)
            x0, y0, x1, y1 = bb.x0 + shrink, bb.y0 + shrink, bb.x1 - shrink, bb.y1 - shrink
            if x1 > x0 and y1 > y0:
                boxes.append((txt, Bbox([[x0, y0], [x1, y1]])))
        out = []
        for i, (txt, box) in enumerate(boxes):
            (x0, y0), (x1, y1) = box.get_points()
            boxpath = Path([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)])
            other = next((o for j, (o, b) in enumerate(boxes) if j != i and box.overlaps(b)), None)
            if any(a.intersects_path(boxpath, filled=True) for a in areas):
                out.append((txt, "section hatching"))
            elif any(pl.intersects_bbox(box, filled=False) for pl in polylines):
                out.append((txt, "part edge"))
            elif other is not None:
                out.append((txt, f"text '{other[:30]}'"))
            elif any(ln.intersects_bbox(box, filled=False) for ln in lines):
                out.append((txt, "drawn line"))
        return out

    def save_dxf(self, path):
        """Write the finished sheet as DXF (R2010, mm, 1:1 paper size) on layers PART, THIN, HIDDEN, HATCH, TEXT.

        Lines and polylines keep their dash style, section areas become ANSI31 hatches, arrow heads solid
        hatches, text single-line TEXT (MTEXT if it has line breaks) at the same cap height and font.
        """
        import ezdxf
        from ezdxf.enums import TextEntityAlignment as TA
        from matplotlib.collections import LineCollection as LC
        from matplotlib.lines import Line2D
        self.labels()
        doc = ezdxf.new("R2010", setup=True)
        doc.units = ezdxf.units.MM
        doc.styles.add("ARIAL", font="arial.ttf")
        for name, col, lt in (("PART", 7, "CONTINUOUS"), ("THIN", 7, "CONTINUOUS"), ("HIDDEN", 8, "DASHED"),
                              ("CENTRE", 1, "CENTER"), ("HATCH", 8, "CONTINUOUS"), ("TEXT", 7, "CONTINUOUS")):
            doc.layers.add(name, color=col, linetype=lt)
        msp = doc.modelspace()

        def dash_layer(ls, default):
            # matplotlib dash tuple: (offset, (on, off, ...)); 4 numbers = centre line, 2 = hidden
            if isinstance(ls, tuple) and ls[1]:
                return "CENTRE" if len(ls[1]) >= 4 else "HIDDEN"
            return {"--": "HIDDEN", "-.": "CENTRE"}.get(ls, default) if isinstance(ls, str) else default

        align = {("left", "baseline"): TA.LEFT, ("center", "baseline"): TA.CENTER, ("right", "baseline"): TA.RIGHT,
                 ("left", "bottom"): TA.BOTTOM_LEFT, ("center", "bottom"): TA.BOTTOM_CENTER, ("right", "bottom"): TA.BOTTOM_RIGHT,
                 ("left", "center"): TA.MIDDLE_LEFT, ("center", "center"): TA.MIDDLE_CENTER, ("right", "center"): TA.MIDDLE_RIGHT,
                 ("left", "top"): TA.TOP_LEFT, ("center", "top"): TA.TOP_CENTER, ("right", "top"): TA.TOP_RIGHT}
        for art in self.ax.get_children():
            if isinstance(art, LC):
                if art.get_clip_path() is not None:
                    continue  # hatch lines clipped to a section: written as a HATCH below
                layer = "PART" if art in self.geom else dash_layer(art.get_linestyle()[0], "THIN")
                for sg in art.get_segments():
                    if len(sg) > 1:
                        msp.add_lwpolyline([tuple(p) for p in sg], dxfattribs={"layer": layer})
            elif isinstance(art, Line2D):
                xy = art.get_xydata()
                if len(xy) > 1:
                    msp.add_lwpolyline([tuple(p) for p in xy], dxfattribs={"layer": dash_layer(art.get_linestyle(), "THIN")})
            elif isinstance(art, PathPatch) and art in self.hatched:
                h = msp.add_hatch(color=8, dxfattribs={"layer": "HATCH"})
                h.set_pattern_fill("ANSI31", scale=0.25)
                for poly in art.get_path().to_polygons():
                    h.paths.add_polyline_path([tuple(p) for p in poly], is_closed=True)
            elif isinstance(art, Polygon):
                xy = [tuple(p) for p in art.get_xy()]
                if art.get_fill():
                    h = msp.add_hatch(color=7, dxfattribs={"layer": "THIN"})
                    h.paths.add_polyline_path(xy, is_closed=True)
                else:
                    msp.add_lwpolyline(xy, close=True, dxfattribs={"layer": "THIN"})
            elif isinstance(art, Circle):
                msp.add_circle(art.center, art.get_radius(), dxfattribs={"layer": "THIN"})
        for t in self.ax.texts:
            txt = t.get_text()
            if not txt.strip():
                continue
            cap = t.get_fontsize() / PT * 0.716
            x, y = t.get_position()
            if "\n" in txt:
                m = msp.add_mtext(txt.replace("\n", "\\P"), dxfattribs={"layer": "TEXT", "style": "ARIAL", "char_height": cap,
                                                                     "rotation": t.get_rotation()})
                m.set_location((x, y))
                continue
            e = msp.add_text(txt, height=cap, rotation=t.get_rotation(), dxfattribs={"layer": "TEXT", "style": "ARIAL"})
            e.set_placement((x, y), align=align.get((t.get_ha(), t.get_va()), TA.LEFT))
        doc.saveas(path)

    def save(self, pdf, png=None, dpi=170, dxf=None):
        self.labels()
        self.fig.savefig(pdf)
        if png:
            self.fig.savefig(png, dpi=dpi)
        if dxf:
            self.save_dxf(dxf)
        plt.close(self.fig)


def wrap(s, width_mm, cap=TXT):
    """Break s into lines that fit width_mm at a cap height."""
    words, lines, cur = s.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if text_width(trial, cap) <= width_mm or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def pick_scale(need_w, need_h, room_w, room_h, scales=SCALES):
    """Largest standard scale at which a model size need_w × need_h (plus fixed paper margins) fits."""
    for s in scales:
        if need_w(s) <= room_w and need_h(s) <= room_h:
            return s
    return scales[-1]


def scale_text(s):
    return f"{int(s)}:1" if s >= 1 else f"1:{int(round(1 / s))}"
