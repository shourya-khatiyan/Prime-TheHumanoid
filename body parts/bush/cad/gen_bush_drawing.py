"""Write the bush housing drawings: sheet 1 the machined 15C8 housing, sheet 2 the assembly with both bushes pressed in.

The solids come from gen_bush.py. Each sheet passes the same gates as the shoulder milling pack:
every dimension is found on the solid, every face that touches another part carries a tolerance,
and no text sits on a part edge, hatching, another text or a line. A miss stops the run.

Drawing frame: axis on Z, spigot face at z = 127, plain end at z = 0, so the section shows the
spigot on the left like the source drawing (SECTION F-F).

Writes, under drawing/:
  BH-01_housing.pdf / .dxf / .png    sheet 1
  BH-02_assembly.pdf / .dxf / .png   sheet 2
  drawing_checks.txt                 every check and its result

Run with:  D:/VAYN-CAD-env/venv/Scripts/python.exe gen_bush_drawing.py
"""

import os
import re
import sys

import cadquery as cq
from matplotlib.patches import Circle, Polygon

import gen_bush as b

sys.path.insert(0, r"F:/Projects/Prime-TheHumanoid/body parts/cad-tools")
# shortcut: the sheet gates (Checks, mating_cylinders, text recording) still live in the shoulder pack; move them to cadkit when a third part needs them
sys.path.insert(0, r"F:/Projects/Prime-TheHumanoid/body parts/shoulder/shoulder rev1.7/cad")
from cadkit import drawing as dr  # noqa: E402
import gen_milling_pack as mp  # noqa: E402  (importing it also starts recording every dimension text)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "drawing")
DATE = "20.12.2026"
MAT_HOUSING = "15C8 (ES01)"
NOTES = ["ALL DIMENSIONS ARE IN mm.",
         "UNTOLERANCED DIMENSIONS AS PER ISO 2768-mK.",
         "BREAK SHARP EDGES 0.2–0.4 × 45° UNLESS SHOWN. PART SHOULD BE FREE FROM BURRS AND SHARP EDGES.",
         "SURFACE ROUGHNESS Ra 3.2 µm UNLESS STATED.",
         "APPLY RUST PREVENTIVE OIL AFTER FINISHING."]

# iso 286 deviations, mm
H7_35 = mp.tol(0.025, 0)
S6_35 = mp.tol(0.059, 0.043)
H8_30 = mp.tol(0.033, 0)


def to_frame(shape):
    """Model frame (axis X, spigot face at x = 0) -> drawing frame (axis Z, spigot face at z = L)."""
    return shape.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 90).translate(cq.Vector(0, 0, b.L))


def datum(sh, x, y, letter, down=True):
    """ISO 5459 datum feature: filled triangle with its base on (x, y), a stem and a framed letter."""
    s = -1 if down else 1
    sh.ax.add_patch(Polygon([(x - 1.6, y), (x + 1.6, y), (x, y + s * 2.6)], closed=True, color="black", lw=0, zorder=5))
    sh.line([(x, y + s * 2.6), (x, y + s * 5.0)])
    yb = y + s * 5.0
    y0, y1 = (yb - 6, yb) if down else (yb, yb + 6)
    sh.rect(x - 3, y0, x + 3, y1)
    sh.text(x, (y0 + y1) / 2, letter, cap=3.0, ha="center", va="center")


def coaxiality_frame(sh, x, y, tol_text, ref):
    """Feature control frame '◎ | tol | ref', left edge at x, bottom at y (symbol drawn as two circles)."""
    h, w = 6.0, [7.0, dr.text_width(tol_text) + 3, dr.text_width(ref) + 3]
    xs = [x, x + w[0], x + w[0] + w[1], x + sum(w)]
    sh.rect(xs[0], y, xs[3], y + h)
    for xx in xs[1:3]:
        sh.line([(xx, y), (xx, y + h)])
    for r in (1.0, 2.2):
        sh.ax.add_patch(Circle((x + w[0] / 2, y + h / 2), r, fill=False, lw=dr.THIN, zorder=4))
    sh.text((xs[1] + xs[2]) / 2, y + h / 2, tol_text, ha="center", va="center")
    sh.text((xs[2] + xs[3]) / 2, y + h / 2, ref, ha="center", va="center")
    return xs[3]


def new_sheet(name, number, material, qty, mass, idx):
    """A3 sheet with frame, one full section (spigot left) and an iso view, placed at 2:1."""
    mp.SHEET_TEXT.clear()
    return dr.Sheet(dict(company="VAYN  ·  PRIME HUMANOID", assembly="BUSH HOUSING ASSEMBLY", name=name,
                         number=number, material=material, qty=qty, mass=mass, treatment="—", scale="2:1",
                         date=DATE, sheet=f"{idx} / 2", rev="0", drawn="", checked="", approved=""))


def place(sh, shape, hatch_angle=None):
    """Section view at 2:1 on the left, iso on the right; returns the section view."""
    sh.frame()
    s = sh.view(shape, "section", cut="full", label=["SECTION ON AXIS"])
    iso = sh.view(shape, "iso", label="ISOMETRIC VIEW")
    s.place_axis(178, 190, 2)
    s.label_drop = 4.0
    iso.place((366, 205), 0.4)
    iso.label_drop = 4.0
    s.draw(hatch_angle)
    iso.draw()
    s.axis_line()
    return s


def finish(sh, C, mates, notes, base):
    """Revision table, title block, notes, the gates, and the files. Returns the check lines."""
    sh.revision_table([["0", DATE, "FIRST ISSUE", "—"]])
    sh.title_block()
    allnotes = NOTES + notes
    mp.SHEET_TEXT.extend((n, False) for n in notes)
    C.toleranced(mates, list(mp.SHEET_TEXT))
    for t, _ in mp.SHEET_TEXT:
        for n in re.findall(r"NOTE (\d+)", t):
            C._rec(1 <= int(n) <= len(allnotes), f"'NOTE {n}' points at an existing note")
    y = sh.notes(24, 100, allnotes, 200)
    C._rec(y > 12, f"notes end above the frame (bottom y {y:.0f})")
    hits = sh.overlaps()
    for txt, what in hits:
        C._rec(False, f"text '{txt[:50]}' sits on a {what}")
    if not hits:
        C._rec(True, "no text sits on a part edge, hatching, text or line")
    sh.save(os.path.join(OUT, base + ".pdf"), os.path.join(OUT, base + ".png"), dxf=os.path.join(OUT, base + ".dxf"))
    return C


def dims_housing(s, sh):
    """Housing outline dimensions shared by both sheets: length, spigot, Ø56, Ø40 (datum A), R1."""
    L, zs = b.L, b.L - b.L_SPIGOT
    s.dim_h(s.zr(L, 20), s.zr(zs, 28), "8", side="above", tier=1, tol="±0.1")
    s.dim_h(s.zr(L, 20), s.zr(0, 28), "127", side="above", tier=2, tol=("0", "−0.2"))
    s.dim_v(s.zr(0, -28), s.zr(0, 28), "Ø56", side="right", tier=1)
    s.dim_v(s.zr(L, -20), s.zr(L, 20), "Ø40", side="left", tier=1, tol="±0.2")
    x = s._tier("left", 1)
    datum(sh, x, s.P(s.zr(L, -20))[1], "A")
    s.leader(s.zr(zs + 0.3, 20.3), (-20, 10), ["R1"])


def sheet_housing(housing, mates):
    """Sheet 1: the machined housing, bores Ø35 H7 before the bushes go in."""
    sh = new_sheet("HOUSING", "VAYN-BH-01", MAT_HOUSING, 1, f"{housing.Volume() * b.STEEL:.0f}", 1)
    s = place(sh, housing)
    C = mp.Checks(housing, "BH-01")
    dims_housing(s, sh)
    s.dim_h(s.zr(b.L, -17.5), s.zr(b.L - b.L_BUSH, -17.5), "30", side="below", tier=1)
    s.dim_h(s.zr(b.L_BUSH, -17.5), s.zr(0, -17.5), "30", side="below", tier=1)
    s.dim_across(s.zr(15, -17.5), s.zr(15, 17.5), "2× Ø35 H7", tol=H7_35, text_pos=0.7)
    s.dim_across(s.zr(63.5, -16), s.zr(63.5, 16), "Ø32", text_pos=0.72)
    for d, kind in ((56, "boss"), (40, "boss"), (35, "hole"), (32, "hole")):
        C.d(d, kind)
    C.z(0, b.L_BUSH, b.L - b.L_BUSH, b.L - b.L_SPIGOT, b.L)
    return finish(sh, C, mates, ["Ra 25 µm PERMITTED ON THE Ø32 BORE."], "BH-01_housing")


def sheet_assembly(asm, bush_mates):
    """Sheet 2: housing with both bushes pressed in; the Ø30 H8 bore is finished in the assembly."""
    sh = new_sheet("BUSH HOUSING ASSEMBLY", "VAYN-BH-02", f"ITEM 1: {MAT_HOUSING}", 1, "—", 2)
    # bushes hatch the other way: their cut faces are the loops that stay inside r 17.5
    s = place(sh, asm, hatch_angle=lambda loops: 135.0 if max(abs(lp[:, 1]).max() for lp in loops) < 17.6 else 45.0)
    C = mp.Checks(asm, "BH-02")
    dims_housing(s, sh)
    s.dim_h(s.zr(b.L, -15), s.zr(b.L - b.L_BUSH, -15), "30", side="below", tier=1)
    s.dim_h(s.zr(b.L_BUSH, -15), s.zr(0, -15), "30", side="below", tier=1)
    s.dim_across(s.zr(63.5, -16), s.zr(63.5, 16), "Ø32", text_pos=0.72)
    # bore callout: leader from the right bush bore, frame under the text
    s.leader(s.zr(24, 15), (56, 46), ["2× Ø30 H8 +0.033/0 Ra 1.6"])
    q = s.P(s.zr(24, 15))
    coaxiality_frame(sh, q[0] + 56.8, q[1] + 46 - 7.6, "Ø0.02", "A")
    s.leader(s.zr(6, 17.5), (24, 24), ["Ø35 H7/s6 (+0.025/0 / +0.059/+0.043)"])
    s.leader(s.zr(b.L_BUSH - 0.5, -17.0), (30, -40), ["1 × 45° (BOTH BUSHES)"])
    s.leader(s.zr(110, 26), (-6, 40), ["1"])
    s.leader(s.zr(112, -16.2), (-30, -40), ["2"])
    sh.table(230, 100, [12, 34, 76, 38, 20],
             [["ITEM", "PART NO.", "DESCRIPTION", "MATERIAL", "QTY"],
              ["1", "VAYN-BH-01", "HOUSING", "15C8", "1"],
              ["2", "93356292", "BUSH (BE 629 4)", "BOUGHT OUT", "2"]], cap=2.2, row_h=5.0)
    for d, kind in ((30, "hole"), (35, None), (40, "boss"), (56, "boss")):
        C.d(d, kind)
    C.z(0, b.L_BUSH, b.L - b.L_BUSH, b.L)
    notes = ["PRESS BOTH BUSHES (ITEM 2) INTO ITEM 1, CHAMFERED END FIRST, FLUSH WITH THE END FACES.",
             "FINISH Ø30 H8 IN BOTH BUSHES AFTER PRESSING, IN ONE SET-UP ON DATUM A."]
    return finish(sh, C, bush_mates, notes, "BH-02_assembly")


def main():
    """Build the solids, draw both sheets, and fail if any check misses."""
    sys.stdout.reconfigure(encoding="utf-8")
    housing = to_frame(b.make_housing().val())
    bush_l = to_frame(b.make_bush(0.0, b.L_BUSH).val())
    bush_r = to_frame(b.make_bush(b.L - b.L_BUSH, b.L - b.L_BUSH).val())
    # the spigot must sit at the top of z, as the sheets assume
    assert housing.isInside(cq.Vector(0, 19, b.L - 4)) and not housing.isInside(cq.Vector(0, 25, b.L - 4))
    os.makedirs(OUT, exist_ok=True)
    bushes = [("bush L", bush_l), ("bush R", bush_r)]
    C1 = sheet_housing(housing, mp.mating_cylinders(housing, bushes))
    asm = cq.Compound.makeCompound([housing, bush_l, bush_r])
    C2 = sheet_assembly(asm, mp.mating_cylinders(bush_r, [("housing", housing)]))
    lines, bad = C1.lines + C2.lines, C1.bad + C2.bad
    with open(os.path.join(OUT, "drawing_checks.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines + ["", "MISSED:"] + bad if bad else lines + ["", "all checks passed"]) + "\n")
    print("\n".join(lines))
    if bad:
        print("MISSED:\n" + "\n".join(bad))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
