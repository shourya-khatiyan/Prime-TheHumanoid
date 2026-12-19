"""Two-node thermal model (winding + housing) for the shoulder motor.

Winding node:  C_w dT_w/dt = P(i, T_w) - (T_w - T_h)/r_wh
Housing node:  C_h dT_h/dt = (T_w - T_h)/r_wh - (T_h - T_amb)/r_ha
P is the motor copper loss, re-evaluated at the winding temperature every step.
"""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares

from .. import motor as motor_db

BLOCK_S = 1.0   # i^2 is averaged over blocks of this length (energy preserving)
STEP_S = 0.5    # sub-step length for accuracy (stability does not depend on it)
DEFAULT_MOTOR = "LA8308-KV90"


@dataclass
class ThermalParams:
    """Thermal resistances (K/W), capacitances (J/K) and where they came from ("prior" or "measured")."""
    r_wh: float
    r_ha: float
    c_w: float
    c_h: float
    basis: str = "prior"


def prior_thermal():
    """Return the default parameters, sized so the rev 1.6 calc's ~2.54 K/W total holds."""
    return ThermalParams(1.0, 1.5, 60.0, 400.0, "prior")


def _march(i2, h, p, mot, t_amb):
    """Backward Euler over mean-square currents `i2`, one entry per step of h seconds. Returns winding temp after each step.

    The 2x2 linear network is solved implicitly, so any positive parameters stay finite (unconditionally stable).
    Copper loss uses the winding temperature at the start of the step.
    """
    tw = th = t_amb
    gw, gh, ga = 1.0 / p.r_wh, p.c_h / h, 1.0 / p.r_ha
    a11, a12, a22 = p.c_w / h + gw, -gw, gh + gw + ga
    det = a11 * a22 - a12 * a12
    out = np.empty(len(i2))
    for k, v in enumerate(i2):
        b1 = p.c_w / h * tw + mot.copper_loss(1.0, tw) * v  # copper_loss is linear in i^2
        b2 = gh * th + t_amb * ga
        tw, th = (b1 * a22 - a12 * b2) / det, (a11 * b2 - a12 * b1) / det
        out[k] = tw
    return out


def simulate_thermal(current, dt, p, t_amb=25.0, motor_name=DEFAULT_MOTOR):
    """Winding temperature (deg C) for a phase-current series (A) sampled every dt seconds.

    The series is cut into 1 s blocks (the last may be shorter) and each block's mean i^2 drives the
    copper loss. Returns one value per block: the temperature at the END of that block.
    """
    i2 = np.asarray(current, float) ** 2
    per = max(1, int(round(BLOCK_S / dt)))
    edges = np.arange(0, len(i2), per)
    means = np.add.reduceat(i2, edges) / np.diff(np.append(edges, len(i2)))
    h = per * dt
    sub = max(1, int(np.ceil(h / STEP_S)))  # sub-steps per block for accuracy
    tw = _march(np.repeat(means, sub), h / sub, p, motor_db.get(motor_name), t_amb)
    return tw[sub - 1::sub]


def fit_thermal(reports):
    """Fit r_wh, r_ha, c_w, c_h to odrive thermal reports by least squares on winding temperature.

    Each report: {"t": [s], "motor_c": [deg C], "current_a": constant phase amps, optional "ambient_c", optional "motor"}.
    A report is skipped when motor_c is missing, lengths differ, or max-min < 2 K. Returns ThermalParams
    (basis "measured") with the skip reasons on `.rejected` (list of str). Raises ValueError if none is usable.
    """
    good, rejected = [], []
    for n, r in enumerate(reports):
        t, mc = r.get("t"), r.get("motor_c")
        if not mc:
            rejected.append(f"report {n}: motor_c missing")
        elif not t or len(t) != len(mc):
            rejected.append(f"report {n}: t and motor_c lengths differ")
        elif max(mc) - min(mc) < 2.0:
            rejected.append(f"report {n}: motor_c span {max(mc) - min(mc):.2f} K < 2 K (flat)")
        else:
            good.append(r)
    if not good:
        raise ValueError("no usable thermal report: " + "; ".join(rejected))

    def resid(x):
        p = ThermalParams(*np.exp(x))
        out = []
        for r in good:
            t = np.asarray(r["t"], float)
            amb = r.get("ambient_c", r["motor_c"][0])
            steps = int(np.ceil(t[-1] / STEP_S))
            sim = _march(np.full(steps, r["current_a"] ** 2), STEP_S, p, motor_db.get(r.get("motor", DEFAULT_MOTOR)), amb)
            out.append(np.interp(t, np.arange(1, steps + 1) * STEP_S, sim) - np.asarray(r["motor_c"], float))
        return np.concatenate(out)

    pr = prior_thermal()
    x0 = np.log([pr.r_wh, pr.r_ha, pr.c_w, pr.c_h])
    sol = least_squares(resid, x0, bounds=(np.log([0.01, 0.01, 1.0, 1.0]), np.log([50.0, 50.0, 1e4, 1e5])), x_scale=1.0)
    fit = ThermalParams(*np.exp(sol.x), basis="measured")
    fit.rejected = rejected
    return fit


def continuous_torque(design, p, t_limit=100.0):
    """Output torque (N.m) whose steady winding temperature equals t_limit at 25 deg C ambient."""
    m = motor_db.get(design.motor["name"])
    power = (t_limit - 25.0) / (p.r_wh + p.r_ha)
    i = (power / m.copper_loss(1.0, t_limit)) ** 0.5
    return i * m.kt * design.motor["ratio"] * design.motor["efficiency"]
