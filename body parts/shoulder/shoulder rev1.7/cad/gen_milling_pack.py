"""Write the Rev 1.7 shoulder milling pack for a machine-shop quotation (first metal build: EN8 / C45, no heat treatment).

The vendor rejected the Rev 1.4 sheets (views with no dimensions, facts in a side column)
and sent two reference drawings: a dimensioned section A-A with tolerances on the views,
chamfer callouts, a zone frame, a title block (part no., name, material, scale, 3rd-angle
symbol, drawn / checked / approved), a revision table and numbered notes. These sheets
follow that style, one sheet per machined part.

Source: actuator.step, which gen_actuator_3mf.py writes only when every check passes.
Run with the OCP python:

  D:/VAYN-CAD-env/venv/Scripts/python.exe gen_milling_pack.py [--cache DIR] [--only 15,16]

Outputs, under milling/:
  step/VAYN-SH17_milling_assembly.step   the 13 machined parts (17 solids) in assembled position
  step/parts/VAYN-SH17-<no>_<name>.step  one STEP per part, in the drawing's own frame
  drawing/VAYN-SH17-<no>_<name>.pdf      one A3 sheet per part (+ .png preview in drawing/png/, .dxf in drawing/dxf/)
  drawing_checks.txt                     every dimension on the sheets checked against the solid, and every
                                         face that touches another part checked for a tolerance on the sheet
  VAYN-SH17_milling_quotation.zip        the STEP files and the drawings, to send
Not milled and not in the STEP: 08 rear plate (printed), pins, washers, shims, bought parts.
"""

import argparse
import json
import math
import os
import re
import sys
import time
import zipfile

import cadquery as cq
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "cad-tools"))
from cadkit import drawing as dr  # noqa: E402
from cadkit import features, gearcheck, gears, stepio  # noqa: E402

import gen_actuator_3mf as g  # noqa: E402  (backlash and revision come from the model)

HERE = os.path.dirname(os.path.abspath(__file__))
STEP_IN = os.path.join(HERE, "actuator.step")
OUT = os.path.join(HERE, "milling")
PREFIX = "VAYN-SH17"
DATE = "19.12.2026"
DRAWN, CHECKED, APPROVED = "", "", ""  # signed on paper
BACKLASH_HALF = g.BACKLASH_HALF  # circular thinning per gear (0.08 per mesh in rev 1.7)

AL = "EN AW-6082-T6 (AlSi1MgMn)"
ST = "C45 / EN8 (1.0503), NORMALIZED"
DENSITY = {AL: 2.70, ST: 7.85}

# ISO 286 deviations in µm (upper, lower), from the ISO 286-2 tables. cadkit.fits gets N6 wrong.
ISO = {
    (85, "K6"): (4, -18), (88, "G7"): (47, 12), (94.5, "H7"): (35, 0), (46, "H8"): (39, 0),
    (45, "h8"): (0, -39), (85, "h5"): (0, -15), (88, "h6"): (0, -22), (65, "j5"): (6, -7),
    (12, "N6"): (-9, -20), (8, "R7"): (-13, -28), (8, "H7"): (15, 0), (40, "H7"): (25, 0),
    (3, "H7"): (10, 0), (4, "H7"): (12, 0),
}


SHEET_TEXT = []  # (text, has_tol) for every dimension, leader, table row and note of the sheet being drawn


def _recording(cls, name, text_arg, tol_kw=True):
    """Wrap a drawing call so its text (and whether it carried a tolerance) is recorded."""
    orig = getattr(cls, name)

    def wrapped(self, *a, **k):
        names = orig.__code__.co_varnames[1:orig.__code__.co_argcount]
        args = dict(zip(names, a), **k)
        t = args.get(text_arg)
        t = " ".join(t) if isinstance(t, (list, tuple)) else str(t)
        SHEET_TEXT.append((t, tol_kw and args.get("tol") is not None))
        return orig(self, *a, **k)
    setattr(cls, name, wrapped)


for _n in ("dim_h", "dim_v", "dim_across", "dim_half", "dim_dia_front", "dim_radial_leader"):
    _recording(dr.View, _n, "text")
_recording(dr.View, "leader", "lines", tol_kw=False)


def dev(um):
    return "0" if um == 0 else f"{um / 1000:+.3f}".replace("-", "−")


def fit(d, code):
    """('Ø85 K6', ('+0.004', '−0.018'))."""
    up, lo = ISO[(d, code)]
    return f"Ø{d:g} {code}", (dev(up), dev(lo))


def tol(up, lo):
    return (dev(round(up * 1000)), dev(round(lo * 1000)))


# ---------------------------------------------------------------- checks against the solid
class Checks:
    """Every dimension written on a sheet is looked up on the solid. A miss stops the pack."""

    def __init__(self, shape, part):
        self.part, self.shape = part, shape
        self.co = features.coaxial(shape)
        self.lv = [z for z, a, _ in features.levels(shape, min_area=0.05)]
        self.pt = features.patterns(shape)
        self.lines, self.bad = [], []

    def _rec(self, ok, what):
        self.lines.append(f"{self.part}: {'ok  ' if ok else 'MISS'} {what}")
        if not ok:
            self.bad.append(f"{self.part}: {what}")

    def d(self, d, kind=None):
        hit = [c for c in self.co if abs(c[1] - d) < 0.011 and (kind is None or c[0] == kind)]
        self._rec(bool(hit), f"Ø{d:g} {kind or ''} on the axis")

    def z(self, *zs):
        for z in zs:
            self._rec(any(abs(z - v) < 0.011 for v in self.lv), f"face at z {z:g}")

    def pattern(self, n, pcd, d):
        hit = [p for p in self.pt if p["n"] == n and abs(p["pcd"] - pcd) < 0.05
               and any(abs(s[0] - d) < 0.011 for s in p["steps"])]
        self._rec(bool(hit), f"{n} × Ø{d:g} on PCD Ø{pcd:g}")

    def cyl(self, d, n=1):
        """Any cylinder of diameter d (radial holes, slots): counted over all faces."""
        got = {(round(c["centre"][0], 1), round(c["centre"][1], 1), round(c["centre"][2], 1))
               for c in features.cylinders(self.shape, min_span_deg=90) if abs(c["d"] - d) < 0.011}
        self._rec(len(got) >= n, f"{n} × Ø{d:g} cylinder (found {len(got)})")

    def toleranced(self, mates, texts):
        """Every face that touches another part must carry a tolerance on this sheet.

        mates: [(d, partner names)] from mating_cylinders. A screw partner needs a thread class (M3-6H);
        any other partner needs a dimension of that diameter with a tolerance, an ISO fit code or SELECTIVE.
        """
        for d, partners in mates:
            dtxt = f"Ø{d:g}"
            if any("Screw" in p for p in partners):
                nom = f"M{d:g}-6H"
                ok = any(nom in t for t, _ in texts)
                self._rec(ok, f"tapped Ø{d:g} (mates {partners[0]}): thread class {nom} on the sheet")
                continue
            fit_re = re.compile(re.escape(dtxt) + r"(?![\d.])\s*(SELECTIVE|[A-Za-z]{1,2}\d{1,2}\b)")
            ok = any(re.search(re.escape(dtxt) + r"(?![\d.])", t) and (tol or fit_re.search(t) or re.search(r"[+−-]0\.\d", t))
                     for t, tol in texts)
            self._rec(ok, f"{dtxt} (mates {', '.join(sorted(set(partners)))[:60]}): toleranced on the sheet")

    def width(self, axis, lo, hi, at, what, open_hi=False):
        """A gap in the solid along one axis through point `at`: material ends at lo and at hi.

        open_hi: the gap opens into a bore at hi, so only lo is a material edge.
        """
        def inside(p):
            return self.shape.isInside(cq.Vector(*p), 1e-4)
        p = list(at)
        ok = True
        for v, want in ((lo - 0.02, True), (lo + 0.02, False), (hi - 0.02, False), (hi + 0.02, not open_hi)):
            p[axis] = v
            ok &= inside(p) == want
        self._rec(ok, f"{what}: {lo:g} to {hi:g}")


# ---------------------------------------------------------------- notes
def common_notes(steel):
    """The vendor's reference notes: units, general tolerance, edges, finish, rust oil."""
    n = ["ALL DIMENSIONS ARE IN mm.",
         "UNTOLERANCED DIMENSIONS AS PER ISO 2768-mK.",
         "BREAK SHARP EDGES 0.2–0.4 × 45° UNLESS SHOWN. PART SHOULD BE FREE FROM BURRS AND SHARP EDGES.",
         "SURFACE ROUGHNESS Ra 3.2 µm UNLESS STATED.",
         "ALL TOLERANCES ON THIS SHEET ARE FINAL-PART VALUES. NO HEAT TREATMENT."]
    if steel:
        n.append("APPLY RUST PREVENTIVE OIL AFTER FINISHING.")
    return n


def note_no(steel, k):
    """Number of the k-th part note (1-based) on a sheet, after the common notes."""
    return len(common_notes(steel)) + k


ANGLE_NOTE = "ANGLES ARE COUNTER-CLOCKWISE FROM 0° (+X, RIGHT) IN THE FRONT VIEW."


def gear_rows(z, m, b, internal=False, mate=None, centre=None):
    """Gear data table rows. Spans and pin sizes carry the 0.025 circular thinning per gear."""
    g = gears.dims(z, m, internal=internal)
    rows = [["GEAR DATA", ""],
            ["Type", "Spur, internal" if internal else "Spur, external"],
            ["Number of teeth z", f"{z}"],
            ["Module m", f"{m:g}"],
            ["Pressure angle α", "20°"],
            ["Tooth form", "ISO 53 profile A, x = 0"],
            ["Reference Ø d", f"{g['d']:.3f}"],
            ["Tip Ø da", f"{g['da']:.2f} +0.05/0" if internal else f"{g['da']:.2f} 0/−0.05"],
            ["Root Ø df", f"{g['df']:.2f} (ref.)"],
            ["Face width b", f"{b:g}"]]
    if internal:
        dp = 1.2 if m < 1 else 1.5
        mi = gears.over_pins(z, m, dp, ds=BACKLASH_HALF, internal=True)["M"]
        rows.append([f"Between Ø{dp:g} pins Mi", f"{mi:.3f} +0.015/0"])
    else:
        sp = gears.span_wk(z, m, ds=BACKLASH_HALF)
        rows.append([f"Span W{sp['k']} over {sp['k']} teeth", f"{sp['W_allow']:.3f} 0/−0.015"])
    rows.append(["Quality", "ISO 1328-1 grade 8"])
    rows.append(["Radial runout Fr", f"{gearcheck.iso1328_fr(m, z * m, 8) * 1000:.0f} µm max (grade 8)"])
    if mate:
        rows.append(["Mating gear", mate])
    if centre:
        rows.append(["Centre distance", centre])
    return rows


# ---------------------------------------------------------------- part sheets
# Each sheet function gets the front view f, the section view s, and the checks C.
# Local frame: axis Z, rear face at z = 0, front face toward +z (the arm side).
# f.xy(r, deg) is a front-view point; s.zr(z, y) is a section-view point at height y.


def sheet_01(f, s, C):
    """Encoder lid."""
    f.leader(f.xy(27, 45), (16, 22), ["4× Ø2.2 THRU", "CSK Ø4.4 × 90° ON REAR FACE", "EQ SP ON PCD Ø54, AT 45°"])
    f.pcd(27)
    for a in (45, 135, 225, 315):
        f.hole_mark(27, a)
    # cable slot at 0°: 4 wide from r 24 out
    f.dim_v(f.xy(29.9, 3.83), f.xy(29.9, -3.83), "4", side="right", tier=1)
    f.dim_h((0, 0), (24, 2), "24", side="below", tier=1)
    # notch at 180°: 15 wide from r 25.5 out
    f.dim_v((-29.0, -7.5), (-29.0, 7.5), "15", side="left", tier=1)
    f.dim_h((-25.5, -7.5), (0, 0), "25.5", side="below", tier=2)
    s.dim_h(s.zr(2, 29.9), s.zr(0, 29.9), "2", side="above", tier=1)
    s.dim_v(s.zr(2, -16), s.zr(2, 16), "Ø32 ↓1.5", side="left", tier=1)
    s.dim_v(s.zr(0, -29.9), s.zr(0, 29.9), "Ø59.8", side="right", tier=1, tol=tol(0, -0.1))
    s.dim_h(s.zr(2, -16), s.zr(0.5, -16), "1.5", side="below", tier=1)
    C.d(59.8, "boss")
    C.d(32, "hole")
    C.z(0, 0.5, 2)
    C.pattern(4, 54, 2.2)
    C.width(1, -2, 2, (27, 0, 1), "cable slot")
    C.width(1, -7.5, 7.5, (-27, 0, 1), "notch")
    return ["FLATNESS OF BOTH FACES 0.05.", ANGLE_NOTE]


def sheet_15(f, s, C):
    """Housing. Half section: upper half outside, lower half cut."""
    s.dim_h(s.zr(86.4, 50), s.zr(0, 50), "86.4", side="above", tier=4)
    s.dim_h(s.zr(33, 50), s.zr(0, 50), "33", side="above", tier=3)
    s.dim_h(s.zr(13, 50), s.zr(0, 50), "13", side="above", tier=2)
    s.dim_h(s.zr(4.1, 50), s.zr(0, 50), "4.1", side="above", tier=1)
    s.dim_h(s.zr(42.4, -47.25), s.zr(0, -47.25), "42.4", side="below", tier=1)
    s.dim_h(s.zr(86.4, -44.0), s.zr(62.1, -44.0), "24.3", side="below", tier=1)
    s.dim_h(s.zr(86.4, -44.0), s.zr(44.9, -42.5), "41.5", side="below", tier=2)
    s.dim_v(s.zr(0, -50), s.zr(0, 50), "Ø100", side="right", tier=1)
    t, d = fit(94.5, "H7")
    s.dim_half(35.5, -47.25, t, tol=d)  # z 35.5: between the cooling slots (13-33) and the partition (42.4)
    t, d = fit(46, "H8")
    s.leader(s.zr(43.65, -23), (-6, -55), [f"{t} {d[0]}/{d[1]}"])  # the partition is too thin to carry the text
    t, d = fit(85, "K6")
    s.dim_half(53.5, -42.5, t, tol=d)
    t, d = fit(88, "G7")
    s.dim_half(74, -44.0, t, tol=d)
    s.leader(s.zr(23, -35.4), (40, -6), ["12× SLOT 3 × 20 THRU WALL", "EQ SP 30°, FIRST AT 15°"])
    s.leader(s.zr(4.1, 50), (16, 20), ["8× Ø3.2 THRU WALL, CSK Ø6.4 × 90°", "OUTSIDE, EQ SP 45°, FIRST AT 22.5°"])
    s.leader(s.zr(0, 1.0), (10, -75), ["REAR FACE NOTCHES, THRU WALL:", "4 WIDE × 1 DP AT 0°", "15 WIDE × 3 DP AT 180°"])
    f.pcd(46.5)
    for a in range(0, 360, 45):
        f.hole_mark(46.5, a)
    f.leader(f.xy(46.5, 135), (-30, 45), ["8× M3-6H ↓6, DRILL Ø2.5 ↓8, FRONT FACE", f"EQ SP ON PCD Ø93, FIRST AT 0° (NOTE {note_no(False, 4)})"])
    f.leader(f.xy(49, 45), (-8, 58), [f"2× Ø3 H7 +0.010/0 RADIAL AT 45° AND 225° (NOTE {note_no(False, 5)})"])
    f.leader(f.xy(47, 191.25), (-4, -62), ["2× SLOT 4 +0.04/+0.02 WIDE", "× 4.5 DP FROM FRONT FACE,", "R43.9 TO R49.5,", "AT 11.25° AND 191.25°"])
    f.ray(0, 0, 60)
    f.ray(45, 30, 40)
    f.ray(11.25, 30, 60)
    f.dim_angle(66, 0, 11.25, "11.25°")  # arc and text past the ray ends
    f.dim_angle(28, 0, 45, "45°")  # on the empty partition face, between the d46 and d85 circles
    C.d(100, "boss")
    for dd in (94.5, 46, 85, 88):
        C.d(dd, "hole")
    C.z(0, 42.4, 44.9, 62.1, 86.4)
    C.pattern(8, 93, 3.0)
    C.cyl(3.2, 8)
    C.width(2, 13, 33, (48.6 * math.cos(math.radians(15)), 48.6 * math.sin(math.radians(15)), 0), "cooling slot length z")
    C.cyl(3, 10)
    return ["Ø85 K6, Ø88 G7 AND Ø46 H8 COAXIAL WITHIN Ø0.02. FRONT FACE SQUARE TO THE AXIS WITHIN 0.02.",
            "Ra 1.6 µm ON Ø85, Ø88 AND THE PARTITION FRONT FACE.",
            "INTERNAL CORNERS AT THE Ø85 SEAT (PARTITION FACE) AND THE Ø88 BORE ENTRY: R0.2 MAX OR A RELIEF GROOVE.",
            "M3 THREADS ON PCD Ø93 HAVE 1.0 MM OF WALL TO THE Ø88 BORE: DO NOT BULGE THE BORE; CHECK Ø88 AFTER TAPPING.",
            "RADIAL Ø3 H7 HOLES AT 45° AND 225°, 52.6 FROM THE REAR FACE, THRU WALL: FIT PART 16 (HOUSING AT ABOUT 80 °C), "
            "THEN DRILL AND REAM THROUGH THE WALL AND 3 DEEP INTO PART 16. CLEAN ALL CHIPS. KEEP THE PAIR TOGETHER.",
            ANGLE_NOTE + " 0° IS THE CENTRE OF THE 4 WIDE REAR NOTCH."]


def sheet_16(f, s, C):
    """Ring-1, rotated 45° so the two dowel holes lie in the section plane."""
    t, d = fit(85, "h5")
    s.dim_v(s.zr(0, -42.5), s.zr(0, 42.5), t, side="right", tier=1, tol=d)
    s.dim_h(s.zr(15.35, 42.5), s.zr(0, 42.5), "15.35", side="above", tier=1)
    s.dim_h(s.zr(7.68, -42.5), s.zr(0, -42.5), "7.68", side="below", tier=1)
    s.dim_across(s.zr(7.7, -35.2), s.zr(7.7, 35.2), "Ø70.4 TIP", text_pos=0.3)
    t, d = fit(3, "H7")
    f.leader(f.xy(42.5, 90), (22, 18), [f"2× {t} {d[0]}/{d[1]} RADIAL ↓3 FROM OD, 180° APART,", "7.68 FROM REAR FACE.",
                                        f"DRILL AND REAM WITH PART 15 (NOTE {note_no(True, 3)})"])
    C.d(85, "boss")
    C.z(0, 15.35)
    C.cyl(3, 2)
    return ["WIRE-EDM THE TEETH. NO HEAT TREATMENT. TURN OR GRIND OD Ø85 h5, Ra 0.8 µm.",
            "TOOTH SPACES COAXIAL WITH OD Ø85 WITHIN Ø0.03. BOTH FACES PARALLEL WITHIN 0.02.",
            "RADIAL Ø3 H7 HOLES ARE DRILLED AND REAMED THROUGH PART 15 WITH THIS RING FITTED. KEEP THE PAIR TOGETHER."], \
        gear_rows(90, 0.8, 15.35, internal=True, mate="Planet-1, 36T (part 24)", centre="21.6")


def sheet_18(f, s, C):
    """Sun-1 with the d45 flange. Cut at 90° goes through two M2 holes."""
    t, d = fit(45, "h8")
    s.dim_v(s.zr(0, -22.5), s.zr(0, 22.5), t, side="right", tier=1, tol=d)
    s.dim_v(s.zr(7.8, -6), s.zr(7.8, 6), "Ø12", side="right", tier=2)
    s.dim_h(s.zr(18.2, 8), s.zr(0, 8), "18.2", side="above", tier=3)
    s.dim_h(s.zr(7.8, 22.5), s.zr(0, 22.5), "7.8", side="above", tier=2)
    s.dim_h(s.zr(3, 22.5), s.zr(0, 22.5), "3", side="above", tier=1)
    s.dim_h(s.zr(10.5, -1.75), s.zr(0, -1.75), "10.5", side="below", tier=1)
    s.leader(s.zr(0.5, -9), (14, -32), ["RELIEF Ø18 × 0.5 DP"])
    s.leader(s.zr(5, -1.75), (-14, -26), ["Ø3.5 ↓10.5"])
    f.pcd(15.5)
    for a in (0, 90, 180, 270):
        f.hole_mark(15.5, a)
    f.leader(f.xy(15.5, 90), (25, 45), ["4× Ø3.2 THRU, CSK Ø6.4 × 90° ON FLANGE FRONT FACE",
                                       "EQ SP ON PCD Ø31 (REF.): TRANSFER-DRILL FROM", f"THE MOTOR ROTOR AT FITTING (NOTE {note_no(True, 2)})"])
    C.d(45, "boss")
    C.d(12, "boss")
    C.d(18, "hole")
    C.d(3.5, "hole")
    C.z(0, 0.5, 3, 7.8, 18.2)
    C.pattern(4, 31, 3.2)
    return ["CUT THE TEETH BY GEAR SHAPING OR POWER SKIVING.",
            "THE 4 ROTOR HOLES ARE NOT DRILLED BY THE VENDOR: SUPPLY WITH THE CENTRES MARKED ONLY.",
            "TEETH COAXIAL WITH Ø45 WITHIN Ø0.02. FLANGE FACES FLAT AND PARALLEL WITHIN 0.02."], \
        gear_rows(18, 0.8, 10.4, mate="Planet-1, 36T (part 24)", centre="21.6")


def sheet_21(f, s, C):
    """Carrier-1 rear, rotated 90°: pin holes at 90/210/330, posts at 30/150/270."""
    s.dim_v(s.zr(0, -30), s.zr(0, 30), "Ø60", side="right", tier=1)
    s.dim_h(s.zr(14, -27), s.zr(0, -30), "14", side="below", tier=2)
    s.dim_h(s.zr(3, -30), s.zr(0, -30), "3", side="below", tier=1)
    s.leader(s.zr(1.5, -9), (-24, -30), ["Ø18"])
    s.leader(s.zr(10, -23.5), (-10, -26), ["3× POST Ø10, ON PCD Ø44"])
    f.pcd(21.6)
    f.pcd(22, 0, 360)
    for a in (90, 210, 330):
        f.hole_mark(21.6, a)
    for a in (30, 150, 270):
        f.hole_mark(22, a)
    t, d = fit(8, "R7")
    f.leader(f.xy(25.6, 90), (20, 14), [f"3× {t} {d[0]}/{d[1]} THRU", "EQ SP ON PCD Ø43.2 ±0.01"])
    f.leader(f.xy(22, 150), (-18, 18), ["3× M3-6H ↓7, DRILL Ø2.5 ↓8", "IN POST FACES, EQ SP ON PCD Ø44", "BOTTOMING TAP"])
    f.dim_angle(33, 270, 330, "60°")
    f.ray(270, 0, 37)
    f.ray(330, 0, 37)
    C.d(60, "boss")
    C.d(18, "hole")
    C.z(0, 3, 14)
    C.pattern(3, 43.2, 8)
    C.pattern(3, 44, 3)
    return ["PIN HOLES: TRUE POSITION Ø0.02 TO THE Ø18 BORE, SQUARE TO THE REAR FACE.",
            "POST FACES COPLANAR WITHIN 0.02 AND PARALLEL TO THE REAR FACE."]


def sheet_22(f, s, C):
    """Carrier-1 front plate and sun-2, rotated 90° like part 21."""
    s.dim_v(s.zr(0, -30), s.zr(0, 30), "Ø60", side="right", tier=1)
    s.dim_h(s.zr(24, 10), s.zr(0, 30), "24", side="above", tier=3)
    s.dim_h(s.zr(14, 10), s.zr(0, 30), "14", side="above", tier=2)
    s.dim_h(s.zr(3, 30), s.zr(0, 30), "3", side="above", tier=1)
    s.dim_h(s.zr(1.2, -9.5), s.zr(0, -9.5), "1.2", side="below", tier=1)
    s.leader(s.zr(0.6, -9.5), (-22, -34), ["Ø19 × 1.2 DP"])
    s.leader(s.zr(8, -7), (-12, -24), ["HUB Ø14"])
    f.pcd(21.6)
    f.pcd(22)
    for a in (90, 210, 330):
        f.hole_mark(21.6, a)
    for a in (30, 150, 270):
        f.hole_mark(22, a)
    t, d = fit(8, "H7")
    f.leader(f.xy(25.6, 90), (20, 14), [f"3× {t} {d[0]}/{d[1]} THRU", "EQ SP ON PCD Ø43.2 ±0.01"])
    f.leader(f.xy(22, 150), (-8, 58), ["3× Ø3.2 THRU, CSK Ø6.4 × 90°", "FRONT FACE, EQ SP ON PCD Ø44", "⌖ Ø0.05 TO THE PIN HOLES, SAME SETUP"])
    f.dim_angle(33, 270, 330, "60°")
    f.ray(270, 0, 37)
    f.ray(330, 0, 37)
    C.d(60, "boss")
    C.d(14, "boss")
    C.d(19, "hole")
    C.z(0, 1.2, 3, 14, 24)
    C.pattern(3, 43.2, 8)
    C.pattern(3, 44, 3.2)
    return ["PIN HOLES TO MATCH PART 21: MACHINE BOTH ON ONE FIXTURE OR TO TRUE POSITION Ø0.02.",
            "SUN-2 TEETH COAXIAL WITH THE PIN-HOLE PCD WITHIN Ø0.02.",
            "CUT SUN-2 BY SHAPING, OR WITH A HOB OF Ø22 OR LESS."], \
        gear_rows(18, 1.0, 10, mate="Planet-2, 27T (part 36)", centre="22.5")


def planet(f, s, C, z, m, which):
    t, d = fit(12, "N6")
    tip = z * m / 2 + m
    s.dim_h(s.zr(10, tip), s.zr(0, tip), "10", side="above", tier=1)
    s.leader(s.zr(5, 6), (-26, 22), [f"{t} {d[0]}/{d[1]}"])  # the value is longer than the bore
    s.leader(s.zr(0, -6), (10, -14), ["0.3 × 45° BOTH ENDS OF BORE"])
    C.d(12, "hole")
    C.z(0, 10)
    return ["MACHINE THE 3 PLANETS AS ONE SET (HOB AS ONE STACK).",
            "BORE Ø12 N6: FINE-BORE OR REAM, ROUNDNESS 0.004, Ra 0.8 µm. 0.3 × 45° LEAD-IN.",
            "TEETH COAXIAL WITH THE BORE WITHIN Ø0.015. FACES PARALLEL WITHIN 0.01 AND SQUARE TO THE BORE.",
            "NO HEAT TREATMENT."]


def sheet_24(f, s, C):
    n = planet(f, s, C, 36, 0.8, 1)
    return n, gear_rows(36, 0.8, 10, mate="Sun-1 18T (part 18), Ring-1 90T (part 16)", centre="21.6")


def sheet_36(f, s, C):
    n = planet(f, s, C, 27, 1.0, 2)
    return n, gear_rows(27, 1.0, 10, mate="Sun-2 18T (part 22), Ring-2 72T (part 49)", centre="22.5")


def sheet_32(f, s, C):
    """Carrier-2 rear half, rotated 90°: pin hole at 90, post at 270."""
    t, d = fit(65, "j5")
    s.dim_v(s.zr(0, -32.5), s.zr(0, 32.5), t, side="right", tier=1, tol=d)
    s.dim_h(s.zr(21, 34.5), s.zr(0, 32.5), "21", side="above", tier=2)
    s.dim_h(s.zr(10, 32.5), s.zr(0, 32.5), "10", side="above", tier=1)
    s.dim_across(s.zr(15, -11.5), s.zr(15, 11.5), "Ø23", text_pos=0.25)
    s.dim_h(s.zr(3, -29.5), s.zr(0, -29.5), "3", side="below", tier=1)
    s.dim_h(s.zr(21, -27), s.zr(13, -27), "8", side="below", tier=2)
    f.pcd(22.5)
    f.pcd(27)
    for a in (90, 210, 330):
        f.hole_mark(22.5, a)
    for a in (30, 150, 270):
        f.hole_mark(27, a)
    t, d = fit(8, "R7")
    f.leader(f.xy(26.5, 90), (26, 30), [f"3× {t} {d[0]}/{d[1]} ↓6 FROM HUB FRONT FACE", "EQ SP ON PCD Ø45 ±0.01",
                                        "+ Ø3 THRU THE 1.0 SHOULDER"])
    f.leader(f.xy(27, 150), (-4, 40), ["3× POST Ø15 ON PCD Ø54", "M4-6H ↓7, DRILL Ø3.3 ↓8"])
    f.leader(f.xy(25, 30), (24, 8), ["GROOVE Ø42–Ø59 × 3 DP", "IN REAR FACE"])
    f.dim_angle(40, 270, 330, "60°")
    f.ray(270, 0, 44)
    f.ray(330, 0, 44)
    C.d(65, "boss")
    C.d(23, "hole")
    C.z(0, 3, 4, 10, 21)
    C.pattern(3, 45, 8)
    C.pattern(3, 45, 3)
    C.pattern(3, 54, 4)
    return ["Ø65 j5: Ra 0.8 µm, ROUNDNESS 0.005. CORNER AT THE BEARING SHOULDER R0.6 MAX.",
            "POST REAR FACES (R32.5–R34.5) SQUARE TO Ø65 WITHIN 0.01.",
            "PIN HOLES TO MATCH PART 42: TRUE POSITION Ø0.02 TO Ø65. GROOVE MUST NOT BREAK INTO THE 1.0 PIN SHOULDER."]


def sheet_33(f, s, C):
    """Bearing cartridge. Cut at 90° goes through a flange screw hole."""
    t, d = fit(88, "h6")
    s.dim_v(s.zr(0, -44.0), s.zr(0, 44.0), t, side="right", tier=1, tol=d)
    s.dim_v(s.zr(31.5, -50), s.zr(31.5, 50), "Ø100", side="left", tier=1)
    s.dim_h(s.zr(31.5, 50), s.zr(0, 44.0), "31.5", side="above", tier=2)
    s.dim_h(s.zr(24, 50), s.zr(0, 44.0), "24", side="above", tier=1)
    s.dim_h(s.zr(16, -44.0), s.zr(0, -44.0), "16", side="below", tier=1)
    s.leader(s.zr(8, -42.5), (-24, -34), [f"Ø85 SELECTIVE, SEE NOTE {note_no(True, 1)}"])
    f.pcd(46.5)
    f.pcd(46.6)
    for a in range(0, 360, 45):
        f.hole_mark(46.5, a)
        f.hole_mark(46.6, a + 22.5)
    f.leader(f.xy(46.5, 45), (20, 22), ["8× Ø3.4 THRU", "CBORE Ø5.8 ↓3.2 (FRONT FACE)", "EQ SP ON PCD Ø93, FIRST AT 0°"])
    f.leader(f.xy(46.6, 157.5), (-16, 22), ["8× M2.5-6H ↓4, DRILL Ø2.05 ↓5", "FRONT FACE, EQ SP ON PCD Ø93.2", "FIRST AT 22.5°, ⌖ Ø0.05 TO Ø88"])
    t3, d3 = fit(4, "H7")
    f.hole_mark(47, 11.25)
    f.hole_mark(47, 191.25)
    f.leader(f.xy(47, 11.25), (16, -34), [f"2× {t3} {d3[0]}/{d3[1]} ↓4", "IN FLANGE REAR FACE, PCD Ø94", "AT 11.25° AND 191.25°"])
    f.leader(f.xy(43.5, 22.5), (8, -80), ["2× Ø3 H7 +0.010/0 RADIAL THRU WALL AT 22.5° AND 202.5°,",
                                                "16 FROM REAR FACE. DRILL AND REAM WITH",
                                                f"PART 49 FITTED (NOTE {note_no(True, 2)})"])
    f.ray(0, 30, 55)
    f.ray(22.5, 30, 55)
    f.dim_angle(60, 0, 22.5, "22.5°")  # arc and text past the ray ends
    C.d(88, "boss")
    C.d(100, "boss")
    C.d(85, "hole")
    C.z(0, 24, 31.5, 28.3)
    C.pattern(8, 93, 3.4)
    C.pattern(8, 93.2, 2.5)
    C.pattern(2, 94, 4)
    C.cyl(3, 2)
    return ["Ø85 BORE: MEASURE THE TWO 61813 BEARINGS (SUPPLIED), BORE TO THE LARGER OD +0.003/+0.010. "
            "Ra 0.8 µm, CYLINDRICITY 0.005.",
            "FIT PART 49 IN THE BORE 10.8–21.2 FROM THE REAR FACE, THEN DRILL AND REAM BOTH Ø3 H7 RADIAL HOLES "
            "THROUGH THE 1.5 WALL AND 3.6 DEEP INTO THE RING. CLEAN ALL CHIPS. KEEP THE PAIR TOGETHER.",
            "Ø88 h6 AND Ø85 COAXIAL WITHIN Ø0.01. FLANGE REAR FACE SQUARE TO Ø88 WITHIN 0.01.",
            "CORNER BETWEEN Ø88 AND THE FLANGE REAR FACE: R0.2 MAX OR A RELIEF GROOVE.", ANGLE_NOTE]


def sheet_42(f, s, C):
    """Carrier-2 front half and output flange, rotated 90°: pin hole and magnet at 90, post at 270."""
    t, d = fit(65, "j5")
    s.dim_v(s.zr(0, -32.5), s.zr(0, 32.5), t, side="right", tier=1, tol=d)
    s.dim_v(s.zr(14, -39), s.zr(14, 39), "Ø78", side="left", tier=2)
    t2, d2 = fit(40, "H7")
    s.dim_v(s.zr(14, -20), s.zr(14, 20), t2, side="left", tier=1, tol=d2)
    s.dim_h(s.zr(14, 39), s.zr(0, 32.5), "14", side="above", tier=2)
    s.dim_h(s.zr(10.5, 39), s.zr(0, 32.5), "10.5", side="above", tier=1)
    s.dim_h(s.zr(14, -20), s.zr(12, -20), "2", side="below", tier=1)
    s.dim_h(s.zr(14, -18), s.zr(7.5, -18), "6.5", side="below", tier=3)
    s.dim_h(s.zr(6, -9), s.zr(0, -9), "6", side="below", tier=2)
    s.leader(s.zr(10.5, -18), (-30, -28), ["Ø36"])
    s.leader(s.zr(3, 9), (-34, 26), ["Ø18"])
    s.leader(s.zr(12.25, 38.5), (-16, 20), ["Ø3 +0.05/0 RADIAL ↓2.2 AT 90°,", "1.75 FROM FRONT FACE"])
    f.pcd(22.5)
    f.pcd(26)
    f.pcd(27)
    for a in (90, 210, 330):
        f.hole_mark(22.5, a)
    for a in (30, 150, 270):
        f.hole_mark(27, a)
    for a in range(0, 360, 60):
        f.hole_mark(26, a)
    t3, d3 = fit(8, "H7")
    f.leader(f.xy(22.5, 330), (26, -26), [f"3× {t3} {d3[0]}/{d3[1]} THRU", "EQ SP ON PCD Ø45 ±0.01"])
    f.leader(f.xy(27, 150), (-16, 22), ["3× Ø4.5 THRU", "CBORE Ø8 ↓8.4 (FRONT FACE)", "EQ SP ON PCD Ø54"])
    f.leader(f.xy(26, 0), (30, 12), ["6× M5-6H ↓7, DRILL Ø4.2 ↓8", "FRONT FACE, EQ SP ON PCD Ø52", "FIRST AT 0°"])
    f.dim_angle(46, 0, 30, "30°")  # arc outside the d78 flange, so its text stays off the part
    f.ray(0, 0, 50)
    f.ray(30, 0, 50)
    C.d(65, "boss")
    C.d(78, "boss")
    C.d(40, "hole")
    C.d(36, "hole")
    C.d(18, "hole")
    C.z(0, 6, 7.5, 10.5, 12, 14)
    C.pattern(3, 45, 8)
    C.pattern(3, 54, 4.5)
    C.pattern(6, 52, 5)
    C.cyl(3, 1)
    return ["Ø65 j5: Ra 0.8 µm, ROUNDNESS 0.005. CORNER AT THE BEARING SHOULDER R0.6 MAX.",
            "ARM SCREWS IN THE M5 HOLES: AT MOST 7 MM OF THREAD.",
            "PILOT Ø40 H7: RUNOUT 0.02 TIR TO Ø65. FRONT FACE FLATNESS 0.03, SQUARE TO Ø65 WITHIN 0.02.",
            "PIN HOLES TO MATCH PART 32: TRUE POSITION Ø0.02 TO Ø65.", ANGLE_NOTE]


def sheet_45(f, s, C):
    """Front cover. Cut at 90° goes through an access hole (top) and the hall pocket (bottom)."""
    f.pcd(46.5)
    f.pcd(46.6)
    for a in range(0, 360, 45):
        f.hole_mark(46.5, a)
        f.hole_mark(46.6, a + 22.5)
    f.leader(f.xy(46.5, 45), (18, 20), ["8× Ø6.2 THRU", "EQ SP ON PCD Ø93, FIRST AT 0°"])
    f.leader(f.xy(46.6, 157.5), (-14, 22), ["8× Ø2.7 THRU", "CSK Ø5.4 × 90° ON FRONT FACE", "EQ SP ON PCD Ø93.2, FIRST AT 22.5°", "⌖ Ø0.05 TO Ø80"])
    f.leader(f.xy(40.8, 272), (30, -28), ["HALL POCKET AT 270°: 4 WIDE, R40 TO R41.6,", "2.5 DP FROM FRONT FACE.",
                                          "WIRE SLOT 1.2 WIDE × 1.2 DP, R41.5 TO OD"])
    s.dim_h(s.zr(3, 50), s.zr(0, 50), "3", side="above", tier=1)
    s.dim_v(s.zr(3, -40), s.zr(3, 40), "Ø80", side="left", tier=1)
    s.dim_v(s.zr(0, -50), s.zr(0, 50), "Ø100", side="right", tier=1)
    C.d(100, "boss")
    C.d(80, "hole")
    C.z(0, 3)
    C.pattern(8, 93, 6.2)
    C.pattern(8, 93.2, 2.7)
    return ["REAR FACE FLATNESS 0.03.", ANGLE_NOTE]


def sheet_49(f, s, C):
    """Ring-2, rotated so the radial dowel holes lie at 90° and 270°."""
    s.dim_v(s.zr(0, -42.5), s.zr(0, 42.5), f"Ø85 SELECTIVE, SEE NOTE {note_no(True, 2)}", side="right", tier=1)
    s.dim_h(s.zr(10.4, 42.5), s.zr(0, 42.5), "10.4", side="above", tier=1)
    s.dim_h(s.zr(5.2, -42.5), s.zr(0, -42.5), "5.2", side="below", tier=1)
    s.dim_across(s.zr(5.2, -35), s.zr(5.2, 35), "Ø70 TIP", text_pos=0.3)
    s.leader(s.zr(0.4, -35.4), (24, -12), ["TOOTH-END CHAMFER BOTH FACES:", "Ø72.4 AT THE FACE TO TIP Ø70, 45°"])
    f.leader(f.xy(42.5, 90), (18, 16), ["2× Ø3 H7 +0.010/0 RADIAL ↓3.6 AT MID-WIDTH, 180° APART", f"DRILL AND REAM WITH PART 33 (NOTE {note_no(True, 3)})"])
    C.d(85, "boss")
    C.z(0, 10.4)
    C.cyl(3, 2)
    return ["WIRE-EDM THE TEETH. NO HEAT TREATMENT.",
            "OD Ø85: TURN OR GRIND TO THE FINISHED BORE OF PART 33, 0/−0.005.",
            "RADIAL HOLES Ø3 H7: DRILL AND REAM THROUGH PART 33 WITH THIS RING FITTED. KEEP THE PAIR TOGETHER.",
            "TOOTH SPACES COAXIAL WITH OD Ø85 WITHIN Ø0.03. FACES PARALLEL WITHIN 0.02."], \
        gear_rows(72, 1.0, 10.4, internal=True, mate="Planet-2, 27T (part 36)", centre="22.5")


# no, model-name prefix, drawing name, qty, material, treatment, rotation (deg about Z), section cut, sheet function
PARTS = [
    ("01", "01 Encoder lid", "ENCODER LID", 1, AL, "NONE. NO ANODIZE", 0, "full", sheet_01),
    ("15", "15 Housing", "HOUSING", 1, AL, "NONE. NO ANODIZE", 0, "half", sheet_15),
    ("16", "16 Ring-1", "RING-1 (90T m0.8 INTERNAL)", 1, ST, "NONE", 45, "full", sheet_16),
    ("18", "18 Sun-1", "SUN-1 (18T m0.8)", 1, ST, "NONE", 0, "full", sheet_18),
    ("21", "21 Carrier-1 rear", "CARRIER-1 REAR", 1, ST, "NONE", 90, "full", sheet_21),
    ("22", "22 Carrier-1 front", "CARRIER-1 FRONT + SUN-2 (18T m1)", 1, ST, "NONE", 90, "full", sheet_22),
    ("24", "24.1 Planet-1", "PLANET-1 (36T m0.8)", 3, ST, "NONE", 0, "full", sheet_24),
    ("32", "32 Carrier-2 rear", "CARRIER-2 REAR HALF", 1, ST, "NONE", 90, "full", sheet_32),
    ("33", "33 Bearing cartridge", "BEARING CARTRIDGE", 1, ST, "NONE", 0, "full", sheet_33),
    ("36", "36.1 Planet-2", "PLANET-2 (27T m1)", 3, ST, "NONE", 0, "full", sheet_36),
    ("42", "42 Carrier-2 front", "CARRIER-2 FRONT + OUTPUT FLANGE", 1, ST, "NONE", 90, "full", sheet_42),
    ("45", "45 Front cover", "FRONT COVER", 1, AL, "NONE. NO ANODIZE", 0, "full", sheet_45),
    ("49", "49 Ring-2", "RING-2 (72T m1 INTERNAL)", 1, ST, "NONE", 67.5, "full", sheet_49),
]
GEARS = ("16", "24", "36", "49")  # section drawn as outline only: no tooth flanks behind the plane
# solids in the assembly step: base number -> count
COUNT = {"24": 3, "36": 3}
# per-sheet layout overrides: scale, x of the front view centre, x of the section centre, iso position and scale
LAYOUT = {
    "01": dict(scale=2, fx=110, sx=250, yc=192),
    "15": dict(fx=125, sx=262, iso_box=(335, 165, 406, 232)),
    "18": dict(scale=2, fx=95, sx=218),
    "22": dict(scale=2, fx=104, sx=243),
    "21": dict(scale=2, fx=150, sx=272, iso_box=(312, 150, 404, 250)),
    "32": dict(scale=2, fx=125, sx=272, iso_box=(318, 150, 406, 250)),
}


def slug(name):
    s = "".join(c if c.isalnum() else "_" for c in name.lower().split("(")[0].strip())
    return "_".join(w for w in s.split("_") if w)


def load(cache):
    """Milled solids from actuator.step: {base no: [(model name, shape)]}, cached as BREP files."""
    found = {p[0]: [] for p in PARTS}
    mates_file = os.path.join(cache, "mates.json") if cache else None
    if cache and os.path.isfile(mates_file) and os.path.getmtime(mates_file) > os.path.getmtime(STEP_IN):
        for fn in sorted(os.listdir(cache)):
            if fn.endswith(".brep"):
                tok = fn[:-5]
                base = tok.split(".")[0]
                if base in found:
                    found[base].append((tok, cq.Shape.importBrep(os.path.join(cache, fn))))
        with open(mates_file, encoding="utf-8") as fh:
            mates = {k: [(d, n) for d, n in v] for k, v in json.load(fh).items()}
    else:
        t0 = time.time()
        parts = stepio.load(STEP_IN)
        print(f"read {STEP_IN}: {len(parts)} solids in {time.time() - t0:.0f} s", flush=True)
        if cache:
            os.makedirs(cache, exist_ok=True)
        for p in parts:
            tok = p.name.split()[0]
            base = tok.split(".")[0]
            if base in found:
                found[base].append((tok, p.shape))
                if cache:
                    p.shape.exportBrep(os.path.join(cache, f"{tok}.brep"))
        t1 = time.time()
        mates = {}
        for no, *_ in PARTS:
            tok, shape = sorted(found[no])[0]
            mates[no] = features.mating_cylinders(shape, [(p.name, p.shape) for p in parts if p.name.split()[0] != tok])
        print(f"contact faces found in {time.time() - t1:.0f} s", flush=True)
        if cache:
            with open(mates_file, "w", encoding="utf-8") as fh:
                json.dump(mates, fh, indent=1)
    for no, *_ in PARTS:
        want = COUNT.get(no, 1)
        if len(found[no]) != want:
            raise RuntimeError(f"part {no}: {len(found[no])} solids in the step, expected {want}")
    return found, mates


def local(shape, rot, centre_xy):
    """Move a solid into its drawing frame: axis on Z, rear face at z = 0, turned by rot about Z."""
    bb = shape.BoundingBox()
    s = shape.translate(cq.Vector(-centre_xy[0], -centre_xy[1], -bb.zmin))
    return s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), rot) if rot else s


def layout(sh, f, s, iso, has_table, over):
    """Front view left, section A-A beside it on the same axis height, iso and gear table on the right."""
    right_w = 112 if has_table else 0
    x0, x1 = 24, 406 - right_w
    yc = over.get("yc", 186)
    fw, fh = f.size
    sw, shh = s.size
    if "scale" in over:
        sc = over["scale"]
    else:
        sc = dr.pick_scale(lambda k: k * (fw + sw) + 150, lambda k: k * max(fh, shh) + 60, x1 - x0, 184)
    free = (x1 - x0) - sc * (fw + sw)
    fx = over.get("fx", x0 + free * 0.28 + sc * fw / 2)
    sx = over.get("sx", fx + sc * fw / 2 + free * 0.4 + sc * sw / 2)
    f.place_axis(fx, yc, sc)
    s.place_axis(sx, yc, sc)
    f.label_drop = s.label_drop = 4.0
    # iso: bottom of the right column, or the gap to the right of the section
    iw, ih = iso.size
    box = over.get("iso_box") or ((406 - right_w + 4, 98, 406, 180) if has_table else (sx + sc * sw / 2 + 40, 110, 406, 270))
    bw, bh = box[2] - box[0], box[3] - box[1]
    isc = over.get("iso_scale") or min(sc, 0.85 * bw / iw, 0.8 * bh / ih)
    if bw > 30 and isc > 0:
        iso.place(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2 + 3), isc)
        iso.label = "ISOMETRIC VIEW"
        iso.label_drop = 4.0
    else:
        iso.scale = None
    return sc, right_w


def make_sheet(row, shape_model, centre, number, mass_g, idx, total, cache_lines, mates):
    no, model_name, title, qty, mat, treat, rot, cut, fn = row
    SHEET_TEXT.clear()
    shape = local(shape_model, rot, centre)
    steel = mat == ST
    sh = dr.Sheet(dict(company="VAYN  ·  PRIME HUMANOID", assembly=f"SHOULDER ACTUATOR REV {g.REV}", name=title,
                       number=number, material=mat, qty=qty, mass=f"{mass_g:.1f}", treatment=treat, scale="",
                       date=DATE, sheet=f"{idx} / {total}", rev="0", drawn=DRAWN, checked=CHECKED, approved=APPROVED))
    sh.frame()
    f = sh.view(shape, "front", label=["FRONT VIEW"])
    s = sh.view(shape, "section", cut=cut, background=no not in GEARS, label=["SECTION A-A" if cut == "full" else "HALF SECTION A-A"])
    iso = sh.view(shape, "iso")
    C = Checks(shape, no)
    over = LAYOUT.get(no, {})
    sc, right_w = layout(sh, f, s, iso, has_table=no in ("16", "18", "22", "24", "36", "49"), over=over)
    sh.info["scale"] = dr.scale_text(sc)
    for v in (f, s) + ((iso,) if iso.scale else ()):
        v.draw()
    f.centre_cross()
    f.cutting_plane()
    s.axis_line()
    res = fn(f, s, C)
    notes, table = (res if isinstance(res, tuple) else (res, None))
    # right column: gear data table
    if table:
        sh.table(406 - right_w + 2, 272, [50, 58], table, cap=2.0, row_h=4.4, head=True)
        SHEET_TEXT.extend((" ".join(r), False) for r in table)
    sh.revision_table([["0", DATE, "FIRST ISSUE", "—"]])
    sh.title_block()
    allnotes = common_notes(steel) + notes
    SHEET_TEXT.extend((n, False) for n in notes)
    C.toleranced(mates, list(SHEET_TEXT))
    for t, _ in SHEET_TEXT:
        for n in re.findall(r"NOTE (\d+)", t):
            C._rec(1 <= int(n) <= len(allnotes), f"'NOTE {n}' points at an existing note (sheet has {len(allnotes)})")
    y = sh.notes(24, 96, allnotes, 200)
    if y < 12:
        cache_lines.append(f"{no}: notes run below the frame (bottom at y {y:.0f})")
    C.lines.append(f"{no}: scale {dr.scale_text(sc)}, notes bottom y {y:.0f}")
    hits = sh.overlaps()
    for txt, what in hits:
        C._rec(False, f"text '{txt[:50]}' sits on a {what}")
    if not hits:
        C._rec(True, "no text sits on a part edge or section hatching")
    return sh, C


def write_step(found, centres_rot, path, parts_dir):
    """One assembly STEP (assembled position) and one STEP per part (drawing frame)."""
    col = {AL: "#B8BEC6", ST: "#8A6F4E"}
    rows = []
    for row in PARTS:
        no, model_name, title, qty, mat, *_ = row
        for tok, shape in sorted(found[no]):
            label = f"{tok} {title.title()} ({'6082-T6' if mat == AL else 'C45'})"
            rows.append((label, mat, shape))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    stepio.write(rows, path, assy_name=f"{PREFIX}_milled_parts_qty1", colors=col)
    os.makedirs(parts_dir, exist_ok=True)
    for row in PARTS:
        no, model_name, title, qty, mat, treat, rot, *_ = row
        tok, shape = sorted(found[no])[0]
        loc = local(shape, rot, centres_rot[no])
        number = f"{PREFIX}-{no}_{slug(title)}"
        stepio.write([(f"{PREFIX}-{no} {title.title()}", mat, loc)], os.path.join(parts_dir, number + ".step"),
                     assy_name=f"{PREFIX}-{no}", colors=col)
    return len(rows)


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # sheets carry Ø, ⌖ and µ
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=None, help="folder for per-part BREP files, so a rerun skips the 40 s STEP read")
    ap.add_argument("--only", default="", help="comma list of part numbers to draw")
    ap.add_argument("--no-step", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    found, mates = load(a.cache)
    centres = {}
    for no, *_ in PARTS:
        centres[no] = (0.0, 0.0)
        if no in ("24", "36"):
            # the planet axis is the Ø12 bore (a bounding box is off-axis for an odd tooth count)
            bore = [c for c in features.cylinders(sorted(found[no])[0][1]) if abs(c["d"] - 12) < 0.01]
            centres[no] = bore[0]["centre"][:2]
    os.makedirs(os.path.join(OUT, "drawing", "png"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "drawing", "dxf"), exist_ok=True)
    if not a.no_step:
        n = write_step(found, centres, os.path.join(OUT, "step", f"{PREFIX}_milling_assembly.step"),
                       os.path.join(OUT, "step", "parts"))
        print(f"wrote the milling step: {n} solids", flush=True)
    only = set(a.only.split(",")) if a.only else None
    log, bad, warn = [], [], []
    total = len(PARTS)
    for idx, row in enumerate(PARTS, 1):
        no, model_name, title, qty, mat = row[:5]
        if only and no not in only:
            continue
        t1 = time.time()
        tok, shape = sorted(found[no])[0]
        mass = shape.Volume() / 1000 * DENSITY[mat]
        number = f"{PREFIX}-{no}"
        sh, C = make_sheet(row, shape, centres[no], number, mass, idx, total, warn, mates[no])
        base = f"{number}_{slug(title)}"
        sh.save(os.path.join(OUT, "drawing", base + ".pdf"), os.path.join(OUT, "drawing", "png", base + ".png"),
                dxf=os.path.join(OUT, "drawing", "dxf", base + ".dxf"))
        log += C.lines
        bad += C.bad
        print(f"  {base}: {mass:.1f} g, {len(C.lines) - 1} checks, {len(C.bad)} missed, {time.time() - t1:.0f} s", flush=True)
    text = "\n".join(log + [""] + (["WARNINGS:"] + warn if warn else []) + (["", "MISSED:"] + bad if bad else ["all dimensions found on the solids"]))
    with open(os.path.join(OUT, "drawing_checks.txt"), "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    if bad:
        print("\n".join(["MISSED:"] + bad))
        return 1
    if not only:
        zp = os.path.join(OUT, f"{PREFIX}_milling_quotation.zip")
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as zf:
            for sub in ("step", "drawing"):
                for dp, _, files in os.walk(os.path.join(OUT, sub)):
                    for fn_ in files:
                        if fn_.endswith((".step", ".pdf", ".dxf")):
                            full = os.path.join(dp, fn_)
                            zf.write(full, os.path.relpath(full, OUT))
        print(f"wrote {zp} ({os.path.getsize(zp) / 1e6:.1f} MB)")
    print(f"total {time.time() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
