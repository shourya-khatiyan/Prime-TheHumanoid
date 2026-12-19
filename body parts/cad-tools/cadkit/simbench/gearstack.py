"""Gear-stack Monte Carlo: backlash, tip clearance, binding, output play and drag of every planetary mesh."""

import math
from dataclasses import dataclass

import numpy as np

from cadkit import gearcheck
from cadkit.simbench import process as pr
from cadkit.simbench.joints import simulate_joint

PLAY_DEG_PER_MM = 0.154 / 0.05  # rev 1.6 calc: output play (deg) per mm of circular backlash per mesh


@dataclass(frozen=True)
class MeshResult:
    """One mesh over all draws. j = circular backlash (mm), c = tip clearance (mm)."""
    stage: str
    mesh: str
    j_q001: float
    j_median: float
    c_q001: float
    p_bind: float
    basis: str


@dataclass(frozen=True)
class GearResult:
    """All meshes, output play in degrees, drag torque (N m, None without friction data) and basis."""
    meshes: list
    output_play_deg_median: float
    output_play_deg_q999: float
    drag_nm: float
    basis: str


def _ecc(rng, n, fr):
    """Radial error of a tooth set along the mesh line: eccentricity up to fr/2 at a random phase."""
    return rng.uniform(0, fr / 2, n) * np.cos(rng.uniform(0, 2 * math.pi, n))


def _ring_shrink(design, st, store, n):
    """Inward ring move per draw (mm) from the ring joint's interference (zero when it has clearance)."""
    joint = next(j for j in design.joints if j.name == st.ring_joint)
    interf = max(-simulate_joint(design, joint, store).c_median, 0.0)
    if interf == 0.0:
        return np.zeros(n)
    ring, housing = design.parts[joint.shaft_part], design.parts[joint.hole_part]
    _, move = gearcheck.ring_press_shrink(interf, joint.shaft, st.ring_root_d, st.housing_od, ring.material, housing.material)
    return np.full(n, move)


def _closing(st, internal, closing, shrink, flank):
    """gearcheck.mesh over arrays: closing = radial error that brings the teeth closer (mm, signed). Returns dict with j, c."""
    z1, z2 = (st.zp, st.zr) if internal else (st.zs, st.zp)
    a0 = st.m * (z2 - z1) / 2 if internal else st.m * (z1 + z2) / 2
    a = a0 + closing if internal else a0 - closing
    return gearcheck.mesh(z1, z2, st.m, internal=internal, ds1=st.ds, ds2=st.ds, a_built=a, ring_shrink=shrink, process=flank)


def simulate_gears(design, store, n=20000, seed=0):
    """Sample every mesh n times; returns a GearResult.

    Per draw each mesh's radial approach sums gear eccentricities (ISO 1328 Fr), pin position (+-TP/2),
    ring coaxiality / 2 and ring press shrink; flank growth comes from the ring part's process. The
    backlash and tip clearance themselves come from gearcheck.mesh. Runout, pin and coaxiality use the
    stage's steel_tol values, which are optimistic for prints until calibrated.
    """
    rng = np.random.default_rng(seed)
    rows, mean_j, medians, measured, fdm = [], np.zeros(n), [], True, False
    for st in design.stages:
        tol = st.steel_tol
        shrink = _ring_shrink(design, st, store, n)
        proc = design.parts[next(j for j in design.joints if j.name == st.ring_joint).shaft_part].process
        p = pr.params_for(proc, store) if proc.startswith("fdm:") else None
        fdm |= p is not None
        measured &= bool(p and p.basis == "measured")
        flank = {"flank": p.flank if p else 0.0}
        fr = {z: gearcheck.iso1328_fr(st.m, z * st.m, tol.get("grade", 8)) for z in (st.zs, st.zp, st.zr)}
        tp, cx = tol.get("pin_tp", 0.0) / 2, tol.get("ring_coax", 0.0) / 2
        pin, coax = rng.uniform(-tp, tp, n), rng.uniform(-cx, cx, n)
        for label, internal, closing in (
                ("sun-planet", False, _ecc(rng, n, fr[st.zs]) + _ecc(rng, n, fr[st.zp]) + pin),
                ("planet-ring", True, _ecc(rng, n, fr[st.zp]) + _ecc(rng, n, fr[st.zr]) + pin + coax)):
            m = _closing(st, internal, closing, shrink if internal else 0.0, flank)
            j, c = m["j"], m["c"]
            mean_j += j / (2 * len(design.stages))
            medians.append(float(np.median(j)))
            rows.append((st.name, label, float(np.quantile(j, 0.001)), float(np.median(j)),
                         float(np.quantile(c, 0.001)), float(np.mean((j <= 0) | (c <= 0)))))
    fric = store.params("friction", design.name) if store is not None else None
    drag = fric.get("coulomb_nm") if fric else None
    basis = "measured" if measured and drag is not None else ("prior-iso" if not fdm and drag is None else "prior")
    return GearResult([MeshResult(*r, basis) for r in rows], PLAY_DEG_PER_MM * float(np.median(medians)),
                      PLAY_DEG_PER_MM * float(np.quantile(mean_j, 0.999)), drag, basis)
