"""Party blaster v14.1: builds every part, checks it, and exports only when nothing fails.

Run: D:/VAYN-CAD-env/venv/Scripts/python.exe gen_gun.py [--export] [--force]
Writes checks.txt always; STEP, STL zip and 3MF with --export when there are no problems. --force exports a draft anyway.
"""
import json
import math
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations

import cadquery as cq

import parts as P
from lib import HERE, V, box, ex, rot_x, rot_z
from cadkit import env, export, occ, printing, stepio
from cadkit.report import Report

JOBS = 4
GROUPS = ["bought", "steel", "receiver", "cover", "handguard", "can_tube", "launcher", "grip", "trigger", "mode_switch", "stock", "front_end"]
CACHE = os.path.join(tempfile.gettempdir(), "party_blaster_brep")
COLORS = {"white": "#F2F2F0", "black": "#222326", "purple": "#8B3DF5", "steel": "#A9ADB3", "TPU": "#3A3B3F", "PTFE": "#DDDDDD", "can": "#C9C9C9", "brass": "#B48C4C",
          "copper": "#D9824B", "blue": "#4AA3FF", "violet": "#8A6CFF", "red": "#FF3B3B", "green": "#2AD4C4"}
# bought masses in g: weighed on listings or assumed; see audit.md
MASS = {"B01": 330, "B02": 180, "B03": 330, "B04": 25, "B05": 25, "B06": 150, "B07": 190, "B08": 30, "B09": 40, "B10": 20, "B11": 3, "B12": 8, "B13": 9, "B14": 5}
# pairs that touch on purpose (a part sitting on, or pressed in, the other)
FIT_OK = {("B01", "B02"), ("B02", "B04"), ("B03", "B04"), ("B03", "B05")}
# print side down (a direction in gun axes that points into the bed)
DOWN = {"P01": (0, 0, 1), "P02": (0, 0, -1), "P03": (-1, 0, 0), "P04": (-1, 0, 0), "P05": (-1, 0, 0), "P06": (-1, 0, 0), "P07": (1, 0, 0), "P08": (1, 0, 0), "P09": (-1, 0, 0),
        "P10": (-1, 0, 0), "P11": (-1, 0, 0), "P12": (-1, 0, 0), "P31": (-1, 0, 0), "P13": (1, 0, 0), "P14": (1, 0, 0), "P17": (0, 0, -1), "P18": (0, 0, -1), "P19": (0, 0, -1),
        "P20": (0, 0, -1), "P21": (0, 0, 1), "P22": (0, 0, -1), "P23": (0, 0, -1), "P24": (0, 0, -1), "P25": (1, 0, 0), "P26": (-1, 0, 0), "P27": (-1, 0, 0), "P28": (0, 0, -1), "P29": (0, 0, 1), "P30": (0, 0, -1)}
LETTERS = ("P28", "P29")                               # six loose letters each, glued into the engraving


def build_group(name):
    """Build one group and store it as BREP files; returns [(name, colour, file)]."""
    out = []
    for n, m, s in getattr(P, name)():
        f = os.path.join(CACHE, n[:3] + ".brep")
        s.exportBrep(f)
        out.append((n, m, f))
    return out


def load(f):
    return cq.Shape.importBrep(f)


def pair(job):
    """Overlap volume of two stored parts, and their gap when asked (slow between two printed parts)."""
    fa, fb, want_gap = job
    a, b = load(fa), load(fb)
    v = occ.overlap(a, b)
    return v, (occ.gap(a, b) if want_gap and v < 0.01 else 0.0)


def sweep(job):
    """Largest overlap of a moving part with fixed parts over its travel: (label, volume, worst step, other)."""
    label, files, fixed, steps = job
    worst = (0.0, None, "")
    movers = [load(f) for f in files]
    fix = [(f, load(f)) for f in fixed]
    boxes = [occ.bbox(s) for _, s in fix]
    for st in steps:
        for m in movers:
            s = m
            for op in st:
                s = {"rx": lambda q, a: rot_x(q, *a), "rz": lambda q, a: rot_z(q, *a), "t": lambda q, a: q.translate(V(*a))}[op[0]](s, op[1:])
            bb = occ.bbox(s)
            for (f, o), ob in zip(fix, boxes):
                if occ.boxes_near(bb, ob):
                    v = occ.overlap(s, o)
                    if v > worst[0]:
                        worst = (v, st, os.path.basename(f)[:3])
    return label, worst


def screw(job):
    """One screw shank against every part it comes near: (name, clash volume, clash with, needed parts it misses)."""
    i, files = job
    name, s, need = P.screws()[i]
    bb, hit, miss = occ.bbox(s), (0.0, ""), []
    for k, f in files.items():
        if k[0] == "B":
            continue
        q = load(f)
        near = occ.boxes_near(bb, occ.bbox(q), 0.8)
        if near:
            v = occ.overlap(s, q)
            hit = max(hit, (v, k))
        if k in need.split() and (not near or occ.gap(s, q) > 0.8):
            miss.append(k)
    return name, hit[0], hit[1], miss


def lean(job):
    """Area that needs support, printed the chosen way up (mm2)."""
    f, down = job
    return printing.overhang(load(f), down)["area"]


def seat(shape, down):
    """Turn a part so that its print side faces the bed."""
    d = V(*down)
    z = V(0, 0, -1)
    ax = d.cross(z)
    ang = math.degrees(math.acos(max(-1, min(1, d.dot(z)))))
    if ang < 0.01:
        return shape
    if ax.Length < 1e-6:
        ax = V(1, 0, 0)
    return shape.rotate(V(0, 0, 0), ax, ang)


def ground(k):
    """Print direction of a part; the grip parts stand on their own axis."""
    a = math.radians(P.GRIP_A)
    return (math.cos(a), math.sin(a), 0) if k in ("P15", "P16") else DOWN[k]


def tank_volume(files):
    """Confetti space in litres: the tank envelope minus every printed part, largest free piece."""
    env_ = ex(P.v_outline(P.LI - 0.01), 199, 489.8)
    free = env_.cut(*[load(files[k]) for k in ("P09", "P10", "P11")])
    return max(s.Volume() for s in free.Solids()) / 1e6


def main():
    os.makedirs(CACHE, exist_ok=True)
    r = Report("load: the shoulder and grip carry the receiver; the handguard, can tube and launcher hang from it by M3 and M4 screws")
    with ProcessPoolExecutor(JOBS) as ex_:
        items = [i for g in ex_.map(build_group, GROUPS) for i in g]
        files = {n[:3]: f for n, _, f in items}
        names = {n[:3]: n for n, _, _ in items}
        with open(os.path.join(HERE, "names.json"), "w", encoding="utf-8") as fh:
            json.dump({n[:3]: (n, m) for n, m, _ in items}, fh)
        shapes = {k: load(f) for k, f in files.items()}
        bb = {k: occ.bbox(s) for k, s in shapes.items()}

        r.section("printed parts")
        for n, m, _ in items:
            k = n[:3]
            if not k.startswith("P"):
                continue
            s = shapes[k]
            sz = occ.size(seat(s, ground(k)))
            r.want(f"{n} solids", occ.solid_count(s), lo=6 if k in LETTERS else 1, hi=6 if k in LETTERS else 1, digits=0)
            r.want(f"{n} largest side as printed", max(sz), hi=env.BED, unit="mm", digits=0)

        r.section("clashes between all parts, assembled")
        near = [(a, b) for a, b in combinations(files, 2) if occ.boxes_near(bb[a], bb[b], 1.0)]
        for (a, b), (v, g) in zip(near, ex_.map(pair, [(files[a], files[b], a[0] != b[0]) for a, b in near], chunksize=1)):
            if (a, b) in FIT_OK or (b, a) in FIT_OK:
                r.line(f"  fit {names[a]} / {names[b]}: overlap {v:.1f} mm3")
            else:
                if v > 1.0:
                    r.want(f"{names[a]} into {names[b]}", v, hi=1.0, unit="mm3", digits=0)
                elif a[0] != b[0]:
                    r.line(f"  gap {names[a]} / {names[b]}: {g:.2f} mm")

        r.section("screws pass their holes")
        for name, v, k, miss in ex_.map(screw, [(i, files) for i in range(len(P.screws()))]):
            r.want(name, v, hi=0.5, unit="mm3", digits=1, note=f"touches {k}" if v > 0.5 else "")
            for m in miss:
                r.problem(f"{name} does not reach {names[m]}")

        r.section("support needed when printing (information)")
        pk = [k for k in files if k[0] == "P" and k not in LETTERS]
        for k, a in zip(pk, ex_.map(lean, [(files[k], ground(k)) for k in pk])):
            r.line(f"  {names[k]}: {a:.0f} mm2 of steep faces")

        r.section("moving parts")
        fixed = lambda *skip: [f for k, f in files.items() if k not in skip]
        hy, hz = P.HINGE_C, 0.0
        ly, lz = P.HINGE_L
        jobs = [
            ("can door swing 0 to 110 deg", [files["P08"]], fixed("P08"), [[("rx", a, hy, hz)] for a in (15, 40, 70, 110)]),
            ("can pull back 12, then out to the left", [files["B01"]], fixed("B01", "B02", "P08"), [[("t", 12, 0, 0)]] + [[("t", 12, 0, d)] for d in (15, 35, 60, 90)]),
            ("fill door swing 0 to 110 deg", [files["P11"]], fixed("P11"), [[("rx", -a, ly, lz)] for a in (15, 40, 70, 110)]),
            ("trigger pull 8 deg", [files["P17"]], fixed("P17", "P19", "B11"), [[("rz", a, *P.PIV)] for a in (4, 8)]),
            ("mode cam to CONFETTI and FLAME", [files["P19"]], fixed("P19", "P20", "P21"), [[("rz", -a, *P.CAM)] for a in (30, 60, 90, 120)]),
            ("battery out of the grip base", [files["B07"]], [files["P15"]], [[("t", d * math.cos(math.radians(P.GRIP_A)), d * math.sin(math.radians(P.GRIP_A)), 0)] for d in (20, 60, 100)]),
            ("fan carrier, fan, servo out of the rear", [files[k] for k in ("P31", "B06", "B13", "P14")], [files["P12"]], [[("t", d, 0, 0)] for d in (30, 70, 110)]),
            ("burst shutter 0 to 75 deg", [files["P14"]], [files["P12"], files["P31"]], [[("rx", a, P.LY + 20, 0)] for a in (25, 50, 75)]),
        ]
        single = [(label, m, f, [s]) for label, m, f, steps in jobs for s in steps]                                   # one step per job keeps the pool busy
        worst = {}
        for label, w in ex_.map(sweep, single):
            worst[label] = max(worst.get(label, (0.0, None, "")), w, key=lambda q: q[0])
        for label, (v, st, other) in worst.items():
            r.want(label, v, hi=1.0, unit="mm3", digits=0, note=f"worst against {names.get(other, 'nothing')}" if st else "clear")

        blocked = occ.overlap(rot_z(shapes["P17"], 8, *P.PIV), shapes["P19"])
        r.want("SAFE: cam stops the trigger (overlap if forced)", blocked, lo=1.0, unit="mm3", digits=0)
        free = max(occ.overlap(rot_z(shapes["P17"], 8, *P.PIV), rot_z(shapes["P19"], -a, *P.CAM)) for a in (60, 120))
        r.want("CONFETTI and FLAME: trigger free", free, hi=0.5, unit="mm3", digits=1)

        r.section("confetti, air, weight")
        r.want("confetti tank", tank_volume(files), lo=0.74, unit="L", digits=3)
        r.want("fan intake slots", 2 * 6 * 5 * 28 + 7 * 4.4 * 40, lo=math.pi * P.FAN_R**2, unit="mm2", digits=0, note="side slots plus rear cap slots")
        r.want("room for a larger can", P.TI - P.CAN_R_MAX, lo=2.0, unit="mm", note="per side, 69 mm can")
        tot = mx = my = 0.0
        for n, m, _ in items:
            k = n[:3]
            c = occ.centroid(shapes[k])
            g = MASS.get(k) or (occ.volume(shapes[k]) / 1000 * 7.9 if m == "steel" else printing.grams(shapes[k], "PETG", infill=0.15)["infill_estimate"])
            tot, mx, my = tot + g, mx + g * c[0], my + g * c[1]
        r.line(f"  weight about {tot / 1000 + 0.05:.1f} kg with a full can and screws (estimate, 15% infill); balance x {mx / tot:.0f}, y {my / tot:.0f}")
    r.write(os.path.join(HERE, "checks.txt"))
    if "--export" in sys.argv and (not r.problems or "--force" in sys.argv):
        stepio.write([(n, m, shapes[n[:3]]) for n, m, _ in items], os.path.join(HERE, "party_blaster_v14.step"), "party_blaster_v14", colors=COLORS)
        pr = [(n, COLORS[m], seat(shapes[n[:3]], ground(n[:3]))) for n, m, _ in items if n.startswith("P")]
        export.write_stl_zip(pr, os.path.join(HERE, "party_blaster_v14_stl.zip"), lay=True)
        # small first print: door latch and hinge, launcher joint, insert holes, all cut from the real parts
        ends = [("P07", 440, 471), ("P08", 440, 471), ("P10", 474, 491), ("P12", 477, 501)]
        sample = [(f"fit sample {k}", COLORS["black"], seat(shapes[k].intersect(box(x0, x1, -200, 200, -80, 80)), (-1, 0, 0))) for k, x0, x1 in ends]
        export.write_stl_zip(sample, os.path.join(HERE, "fit_sample_stl.zip"), lay=True)
        export.write_3mf(pr, os.path.join(HERE, "party_blaster_v14.3mf"), lay=True)
    r.print()


if __name__ == "__main__":
    main()
