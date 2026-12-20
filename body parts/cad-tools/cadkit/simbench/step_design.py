"""Build a simbench Design from a generator script (simbench_spec) or from a STEP file (guesses are listed)."""

import importlib.util
import math
import os
import sys

import numpy as np
import yaml

from .design import DEFAULT_MOTOR, Design, Joint, Part, Stage, _kind, load_spec  # noqa: F401

STD_MODULES = (0.5, 0.6, 0.8, 1, 1.25, 1.5, 2, 2.5, 3)
BINS = 3600  # angular bins of the section profile
STAGE_TOL = {"grade": 8, "pin_tp": 0.02, "ring_coax": 0.03, "distortion_cases": [0.0]}  # rev 1.7 defaults
DEFAULT_MATERIAL = "C45"


def design_from_generator(py_path, process=None):
    """Import a generator file and build a Design from its simbench_spec() dict.

    process (e.g. an observation's) overrides the dict's own "process"; either is passed to load_spec.
    Raises ValueError when the file has no simbench_spec().
    """
    py_path = os.path.abspath(py_path)
    folder = os.path.dirname(py_path)
    sys.path.insert(0, folder)  # the generator imports its own neighbours
    try:
        spec = importlib.util.spec_from_file_location(os.path.splitext(os.path.basename(py_path))[0], py_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.path.remove(folder)
    if not hasattr(mod, "simbench_spec"):
        raise ValueError(f"{py_path} has no simbench_spec()")
    raw = mod.simbench_spec()
    return load_spec(raw, process or raw.get("process"))


# ---------- gear recognition ----------

def _bbox(shape):
    b = shape.BoundingBox()
    return np.array([b.xmin, b.ymin, b.zmin]), np.array([b.xmax, b.ymax, b.zmax])


def _section_points(shape, axis, level, step=0.01):
    """Points (n, 2) of the shape's section at `level` along `axis`, densified to about `step` mm."""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.GCPnts import GCPnts_QuasiUniformDeflection
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
    import cadquery as cq
    p, d = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]
    p[axis], d[axis] = level, 1.0
    sec = BRepAlgoAPI_Section(shape.wrapped, gp_Pln(gp_Pnt(*p), gp_Dir(*d)))
    sec.Build()
    keep = [i for i in range(3) if i != axis]
    pts = []
    for e in cq.Shape.cast(sec.Shape()).Edges():
        ad = BRepAdaptor_Curve(e.wrapped)
        q = GCPnts_QuasiUniformDeflection(ad, 0.005)
        if not q.IsDone():
            continue
        xyz = np.array([[q.Value(i).X(), q.Value(i).Y(), q.Value(i).Z()] for i in range(1, q.NbPoints() + 1)])
        for a, b in zip(xyz[:-1], xyz[1:]):
            n = max(1, int(np.linalg.norm(b - a) / step))
            pts.append(a + (b - a) * (np.arange(n + 1)[:, None] / n))
    if not pts:
        return np.zeros((0, 2))
    return np.vstack(pts)[:, keep]


def _envelope(pts, outer, centre):
    """Radius per angular bin (max for outer loop, min for inner) around centre, empty bins interpolated."""
    d = pts - centre
    ang = np.arctan2(d[:, 1], d[:, 0])
    r = np.hypot(d[:, 0], d[:, 1])
    idx = ((ang + math.pi) / (2 * math.pi) * BINS).astype(int) % BINS
    env = np.full(BINS, -np.inf if outer else np.inf)
    (np.maximum if outer else np.minimum).at(env, idx, r)
    ok = np.isfinite(env)
    if ok.sum() < BINS // 2:
        return None
    x = np.arange(BINS)
    return np.interp(x, x[ok], env[ok], period=BINS)


def _centred_envelope(pts, outer):
    """Envelope with the centre refined by its first harmonic (offset of the axis from the first guess)."""
    centre = (pts.min(0) + pts.max(0)) / 2
    th = (np.arange(BINS) + 0.5) / BINS * 2 * math.pi - math.pi
    env = None
    for _ in range(3):
        env = _envelope(pts, outer, centre)
        if env is None:
            return None, centre
        centre = centre + 2 * np.array([np.mean(env * np.cos(th)), np.mean(env * np.sin(th))])
    return _envelope(pts, outer, centre), centre


def _lobes(env):
    """Number of teeth: upward crossings of the mid radius, with hysteresis against noise."""
    lo, hi = env.min(), env.max()
    if hi - lo < 1e-6:
        return 0
    a, b = lo + 0.4 * (hi - lo), lo + 0.6 * (hi - lo)
    state, n = False, 0
    for v in np.roll(env, -int(np.argmin(env))):  # start at the lowest point, so we begin below the band
        if not state and v > b:
            state, n = True, n + 1
        elif state and v < a:
            state = False
    return n


LEVELS = (0.5, 0.2, 0.8, 0.35, 0.65, 0.08, 0.92)  # section heights tried, as a fraction of the solid's height


def _classify(shape):
    """Gear data for a solid with its axis along global x, y or z, else None.

    The section is taken at mid-height first, then at other heights, because a flanged pinion or a sun that is
    one piece with a carrier plate only shows teeth away from the middle.
    """
    lo, hi = _bbox(shape)
    ext = hi - lo
    for axis in range(3):
        perp = [ext[i] for i in range(3) if i != axis]
        if max(perp) < 5.0 or abs(perp[0] - perp[1]) > 0.02 * max(perp):
            continue
        for frac in LEVELS:
            level = lo[axis] + frac * ext[axis]
            pts = _section_points(shape, axis, level)
            if len(pts) < 100:
                continue
            for ring in (False, True):
                env, centre = _centred_envelope(pts, outer=not ring)
                if env is None:
                    continue
                z = _lobes(env)
                if z < 8:
                    continue
                tip, root = (env.min(), env.max()) if ring else (env.max(), env.min())
                m = 2 * tip / (z - 2 if ring else z + 2)
                std = next((s for s in STD_MODULES if abs(m / s - 1) <= 0.02), None)
                if std is None or not 1.8 * std <= abs(tip - root) <= 2.6 * std:
                    continue
                return dict(z=z, m=std, ring=ring, r_tip=float(tip), r_root=float(root), axis=axis,
                            centre=[float(c) for c in centre], z0=float(lo[axis]), z1=float(hi[axis]),
                            zl=float(level), od=float(max(perp)))
    return None


def _mesh_pairs(gears):
    """Pairs of gears whose centre distance equals m(z1 +- z2)/2 within 0.05 mm."""
    out = []
    for i, a in enumerate(gears):
        for b in gears[i + 1:]:
            if a["axis"] != b["axis"] or abs(a["m"] - b["m"]) > 1e-9 or a["ring"] and b["ring"]:
                continue
            if not (b["z0"] <= a["zl"] <= b["z1"] and a["z0"] <= b["zl"] <= a["z1"]):  # teeth not at the same height
                continue
            dist = float(np.hypot(*(np.array(a["centre"]) - np.array(b["centre"]))))
            if a["ring"] or b["ring"]:
                ring, ext = (a, b) if a["ring"] else (b, a)
                want = a["m"] * (ring["z"] - ext["z"]) / 2
            else:
                want = a["m"] * (a["z"] + b["z"]) / 2
            if abs(dist - want) <= 0.05:
                out.append(dict(a=a["name"], b=b["name"], z1=a["z"], z2=b["z"], m=a["m"],
                                centre_distance=dist, internal=a["ring"] or b["ring"]))
    return out


def gears_in_parts(parts):
    """Recognise spur and planetary gears in stepio parts. Returns (gears, meshes); each gear is a dict."""
    gears = []
    for p in parts:
        if len(p.shape.Faces()) < 16:  # eight teeth have at least sixteen flanks
            continue
        g = _classify(p.shape)
        if g:
            g.update(name=_key(p), part=p.name)
            gears.append(g)
    return gears, _mesh_pairs(gears)


def find_gears(step_path):
    """Recognise gears in a STEP file: returns (gears, meshes). Spur and planetary only; axes along x, y or z."""
    from cadkit import stepio
    return gears_in_parts(stepio.load(step_path))


def _key(p):
    """Unique name of a stepio part."""
    return f"{p.name} #{p.idx}"


def _stages(gears, meshes, by_name):
    """Group sun, planets and ring into Stage records. Returns (stage dicts, list of leftover notes)."""
    stages = []
    rings = [g for g in gears if g["ring"]]
    for ring in rings:
        planets = [by_name[x] for m in meshes if m["internal"] for x in (m["a"], m["b"])
                   if ring["name"] in (m["a"], m["b"]) and x != ring["name"]]
        for sun in (g for g in gears if not g["ring"] and g not in planets):
            zp = {p["z"] for p in planets}
            if len(zp) != 1 or ring["z"] != sun["z"] + 2 * next(iter(zp)):
                continue
            if abs(np.hypot(*(np.array(sun["centre"]) - np.array(ring["centre"])))) > 0.05:
                continue
            fed = [p for p in planets if any({m["a"], m["b"]} == {p["name"], sun["name"]} for m in meshes)]
            if fed:
                stages.append(dict(ring=ring, sun=sun, planets=fed))
    return stages


# ---------- design from STEP ----------

def _near(a, b, pad=0.2):
    """True when two (lo, hi) boxes overlap, with padding."""
    return bool(np.all(a[0] - pad <= b[1]) and np.all(b[0] - pad <= a[1]))


def _process_for(name, spec):
    """(process, material) of a part from the spec yaml: longest matching name prefix, else the defaults."""
    proc, mat = spec.get("process", "cnc-iso"), spec.get("material", DEFAULT_MATERIAL)
    best = ""
    for prefix, v in (spec.get("parts") or {}).items():
        if name.lower().startswith(str(prefix).lower()) and len(str(prefix)) >= len(best):
            best = str(prefix)
            proc, mat = (v, mat) if isinstance(v, str) else (v.get("process", proc), v.get("material", mat))
    return proc, mat


def _joints_from_step(parts, inferred):
    """One Joint per coaxial equal-diameter cylinder pair with overlapping length (the hole side is the part with the bore)."""
    from cadkit import features
    boxes = {p.idx: _bbox(p.shape) for p in parts}
    seen, joints = set(), []
    for i, p in enumerate(parts):
        near = [(_key(q), q.shape) for q in parts[i + 1:] if _near(boxes[p.idx], boxes[q.idx])]
        if not near:
            continue
        holes = {round(c["d"], 2) for c in features.cylinders(p.shape, min_span_deg=20) if c["kind"] == "hole"}
        for d, partners in features.mating_cylinders(p.shape, near):
            for other in partners:
                a_name, b_name = _key(p), other
                hole_p, shaft_p = (a_name, b_name) if round(d, 2) in holes else (b_name, a_name)
                jname = f"{hole_p.split(' #')[0]} / {shaft_p.split(' #')[0]} d{d:g}"
                if jname in seen:
                    continue
                seen.add(jname)
                joints.append(Joint(name=jname, hole=d, shaft=d, hole_part=hole_p, shaft_part=shaft_p,
                                    kind=_kind(jname)))
    if joints:
        inferred.append("fit codes unknown from a STEP: every joint is drawn line to line (no ISO deviation, "
                        "no length), so push feel is not meaningful until real fits are given")
    return joints


def design_from_step(step_path, spec_yaml=None):
    """Build a Design from a STEP file; every guess is listed in design.requirements["inferred"].

    spec_yaml (optional): process, material, parts {name prefix: process or {process, material}}, motor, duty,
    requirements. Joints come from coaxial equal-diameter cylinders; gears from the mid-height section of each
    solid (spur and planetary only); a stage is made only when a sun, planets and ring fit together.
    """
    from cadkit import stepio
    spec = {}
    if spec_yaml:
        with open(spec_yaml, encoding="utf-8") as f:
            spec = yaml.safe_load(f) or {}
    inferred = []
    parts_in = stepio.load(step_path)
    if not spec.get("process"):
        inferred.append("process: every part treated as cnc-iso (no spec given)")
    if not spec.get("material"):
        inferred.append(f"material: every part treated as {DEFAULT_MATERIAL} (no spec given)")
    parts = {}
    for p in parts_in:
        proc, mat = _process_for(p.name, spec)
        parts[_key(p)] = Part(_key(p), mat, proc)
    joints = _joints_from_step(parts_in, inferred)
    gears, meshes = gears_in_parts(parts_in)
    by_name = {g["name"]: g for g in gears}
    stages = []
    for k, s in enumerate(_stages(gears, meshes, by_name), 1):
        ring, sun, planets = s["ring"], s["sun"], s["planets"]
        rj = next((j for j in joints if j.shaft_part == ring["name"]), None)
        if rj is None:
            hp = f"housing of {ring['name']}"
            parts.setdefault(hp, Part(hp, DEFAULT_MATERIAL, spec.get("process", "cnc-iso")))
            rj = Joint(name=f"{ring['name']} in housing", hole=ring["od"], shaft=ring["od"],
                       hole_part=hp, shaft_part=ring["name"], shaft_id=2 * ring["r_root"])
            joints.append(rj)
            inferred.append(f"stage {k}: ring seat not found in the STEP; assumed the ring's outside diameter")
        housing = next((q for q in parts_in if _key(q) == rj.hole_part), None)
        hod = _bbox(housing.shape)[1] - _bbox(housing.shape)[0] if housing is not None else None
        stages.append(Stage(f"stage {k}", sun["z"], planets[0]["z"], ring["z"], ring["m"], len(planets), 0.04,
                            rj.name, 2 * ring["r_root"], float(max(hod[:2])) if hod is not None else ring["od"] * 1.2,
                            dict(STAGE_TOL, inferred=True)))  # guessed tolerances: gearstack keeps the stage "prior"
        inferred.append(f"stage {k}: {sun['z']}T sun, {len(planets)} x {planets[0]['z']}T planets, {ring['z']}T ring, "
                        f"m{ring['m']}; backlash allowance 0.04 per gear and ISO 1328 grade 8 assumed (rev 1.7 values)")
    if not stages and meshes:
        for m in meshes:
            inferred.append(f"gear mesh {m['a']} ({m['z1']}T) with {m['b']} ({m['z2']}T), m{m['m']}, "
                            f"centre distance {m['centre_distance']:.2f} mm; not part of a planetary stage, not simulated")
    req = dict(spec.get("requirements") or {})
    req["inferred"] = inferred
    req["gears_found"] = len(gears)
    req["meshes_found"] = len(meshes)
    return Design(os.path.splitext(os.path.basename(step_path))[0], parts, joints, stages, [],
                  spec.get("motor") or {}, spec.get("duty") or {}, req)
