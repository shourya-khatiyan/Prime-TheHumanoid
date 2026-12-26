"""Build the bush housing from drawing SECTION F-F as exact solids and check it.

Three bodies, axis along +X, origin at the centre of the left (spigot) face:
  housing  15C8 steel. Ø56 x 127 long, Ø40 x 8 spigot on the left (datum A)
           with R1 at the shoulder corner. Ø35 H7 counterbore 30 deep at each
           end, Ø32 bore between them.
  bush_L   part 93356292 (BE 629 4). Ø35 s6 / Ø30 H8 x 30, pressed in flush
  bush_R   with the end faces. 1x45° lead-in chamfer on the OD at the inner
           (pressing) end.

All sizes are nominal; the tolerances live on the drawing. Choices agreed
with the user where the drawing is silent: the welded top block (weld
symbol 5, located by 102±0.5) is left out; the left bush is 30 long like
the right; detail N gets the same chamfer as the right bush.

Writes, beside this script:
  bush_housing.step   named, coloured 3-body assembly
  bush_preview.png    half-section view, to compare with the drawing

Run with:  D:/VAYN-CAD-env/venv/Scripts/python.exe gen_bush.py
"""

import math
import os

import cadquery as cq
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

# drawing values, mm
L = 127.0          # overall length
D_OUT = 56.0       # body OD
D_SPIGOT = 40.0    # left spigot OD (datum A)
L_SPIGOT = 8.0     # spigot length
R_SPIGOT = 1.0     # fillet at spigot/shoulder corner
D_MID = 32.0       # middle bore
D_BUSH_OD = 35.0   # counterbore H7 / bush OD s6
D_BUSH_ID = 30.0   # bush bore H8
L_BUSH = 30.0      # bush length = counterbore depth
CHAMFER = 1.0      # 1x45° lead-in on bush OD

STEEL = 7.85e-3    # g/mm³


def tube(d_out, d_in, length, x0):
    """Return a tube along +X: outer Ø d_out, inner Ø d_in, starting at x0."""
    wp = cq.Workplane("YZ", origin=(x0, 0, 0))
    return wp.circle(d_out / 2).circle(d_in / 2).extrude(length)


def make_housing():
    """Return the 15C8 housing solid with its two bush counterbores."""
    body = (cq.Workplane("YZ").circle(D_SPIGOT / 2).extrude(L_SPIGOT)
            .union(cq.Workplane("YZ", origin=(L_SPIGOT, 0, 0))
                   .circle(D_OUT / 2).extrude(L - L_SPIGOT)))
    # r1 sits on the inside corner where the spigot meets the shoulder face
    corner = [e for e in body.edges("%CIRCLE").vals()
              if abs(e.Center().x - L_SPIGOT) < 1e-6 and abs(e.radius() - D_SPIGOT / 2) < 1e-6]
    body = body.newObject(corner).fillet(R_SPIGOT)
    bore = cq.Workplane("YZ").circle(D_MID / 2).extrude(L)
    cbore_l = cq.Workplane("YZ").circle(D_BUSH_OD / 2).extrude(L_BUSH)
    cbore_r = cq.Workplane("YZ", origin=(L - L_BUSH, 0, 0)).circle(D_BUSH_OD / 2).extrude(L_BUSH)
    return body.cut(bore).cut(cbore_l).cut(cbore_r)


def make_bush(x0, inner_end_x):
    """Return one bush from x0, with the OD chamfer on the edge at inner_end_x."""
    b = tube(D_BUSH_OD, D_BUSH_ID, L_BUSH, x0)
    r = D_BUSH_OD / 2
    edge = cq.selectors.BoxSelector((inner_end_x - 0.01, -r - 0.01, -r - 0.01),
                                    (inner_end_x + 0.01, r + 0.01, r + 0.01))
    # the box holds both the OD and ID circles at that face; keep the OD one
    od_edge = [e for e in b.edges(edge).vals() if abs(e.radius() - r) < 1e-6]
    return cq.Workplane().add(b.val()).newObject(od_edge).chamfer(CHAMFER)


def check(housing, bush_l, bush_r):
    """Assert the solids match the drawing by volume and extent; return housing mass in g."""
    pi = math.pi
    area = lambda d: pi * d * d / 4  # noqa: E731
    v_house = (area(D_SPIGOT) * L_SPIGOT + area(D_OUT) * (L - L_SPIGOT)
               - area(D_MID) * (L - 2 * L_BUSH) - area(D_BUSH_OD) * 2 * L_BUSH)
    # r1 fillet fills the inside corner; spandrel area swept round its centroid radius (pappus)
    fillet_area = R_SPIGOT ** 2 * (1 - pi / 4)
    fillet_rc = D_SPIGOT / 2 + R_SPIGOT * (10 - 3 * pi) / (3 * (4 - pi))
    v_house += fillet_area * 2 * pi * fillet_rc
    v_bush = area(D_BUSH_OD) * L_BUSH - area(D_BUSH_ID) * L_BUSH
    v_bush -= 2 * pi * (D_BUSH_OD / 2 - CHAMFER / 3) * CHAMFER ** 2 / 2  # chamfer ring, Pappus

    for name, solid, want in (("housing", housing, v_house), ("bush_L", bush_l, v_bush),
                              ("bush_R", bush_r, v_bush)):
        got = solid.val().Volume()
        assert abs(got - want) / want < 1e-4, f"{name}: volume {got:.2f} vs {want:.2f}"
        assert solid.val().isValid(), f"{name}: invalid solid"

    bb = housing.val().BoundingBox()
    assert abs(bb.xlen - L) < 1e-6 and abs(bb.ylen - D_OUT) < 1e-6
    for b, x0 in ((bush_l, 0.0), (bush_r, L - L_BUSH)):
        bb = b.val().BoundingBox()
        assert abs(bb.xmin - x0) < 1e-6 and abs(bb.xlen - L_BUSH) < 1e-6
        assert abs(bb.center.y) < 1e-6 and abs(bb.center.z) < 1e-6  # coaxial with datum a
    # nominal sizes touch exactly, so there must be no real overlap
    for b in (bush_l, bush_r):
        assert housing.val().intersect(b.val()).Volume() < 1e-6
    return housing.val().Volume() * STEEL


def preview(parts, path):
    """Draw the solids' cut faces on the y=0 plane (like SECTION F-F) to a PNG."""
    keep = cq.Workplane("XY").box(L + 10, D_OUT, D_OUT + 10, centered=(False, False, True)) \
        .translate((-5, 0, 0))
    fig, ax = plt.subplots(figsize=(10, 5))
    for solid, colour in parts:
        half = solid.intersect(keep).val()
        for f in half.Faces():
            if f.geomType() != "PLANE" or abs(f.Center().y) > 1e-6:
                continue  # only the cut faces lie on y = 0
            verts, tris = f.tessellate(0.01)
            ax.add_collection(PolyCollection(
                [[(verts[i].x, verts[i].z) for i in t] for t in tris],
                facecolor=colour, edgecolor=colour, linewidth=0.3))
    ax.axhline(0, color="k", linewidth=0.6, linestyle="-.")
    ax.set_xlim(-5, L + 5); ax.set_ylim(-D_OUT / 2 - 5, D_OUT / 2 + 5)
    ax.set_aspect("equal")
    ax.set_xlabel("x, mm from left face"); ax.set_ylabel("mm")
    ax.set_title("Bush housing, section on axis (grey: 15C8 housing, bronze: bushes)")
    fig.savefig(path, dpi=150, bbox_inches="tight")


def main():
    """Build, check and export the bush housing assembly."""
    housing = make_housing()
    bush_l = make_bush(0.0, L_BUSH)
    bush_r = make_bush(L - L_BUSH, L - L_BUSH)
    mass = check(housing, bush_l, bush_r)

    asm = (cq.Assembly(name="bush_housing")
           .add(housing, name="housing_15C8", color=cq.Color(0.6, 0.6, 0.62))
           .add(bush_l, name="bush_L_93356292", color=cq.Color(0.8, 0.55, 0.25))
           .add(bush_r, name="bush_R_93356292", color=cq.Color(0.8, 0.55, 0.25)))
    asm.export(os.path.join(HERE, "bush_housing.step"))
    preview([(housing, "#9a9aa0"), (bush_l, "#cc8c40"), (bush_r, "#cc8c40")],
            os.path.join(HERE, "bush_preview.png"))
    print(f"ok: 3 solids checked, housing mass {mass:.0f} g (15C8), "
          f"bush volume {bush_l.val().Volume():.0f} mm3 each")


if __name__ == "__main__":
    main()
