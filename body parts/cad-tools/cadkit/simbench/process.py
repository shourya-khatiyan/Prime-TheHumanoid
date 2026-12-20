"""How parts come out of each making process: printed hole loss, as-made sizes, and fitting to hand feel."""

from dataclasses import dataclass, replace

import numpy as np
from scipy.optimize import minimize


@dataclass(frozen=True)
class ProcessParams:
    """Printed-part behaviour, all lengths in mm. basis: "prior", "prior-iso" or "measured"."""
    a: float        # hole loss that does not depend on size
    b: float        # extra hole loss, scaled by 8/d (small holes lose more)
    od: float       # outside diameter growth
    flank: float    # thread flank growth
    foot: float     # first-layer foot growth
    sd: float       # random spread of one printed size
    e_eff: float    # stiffness factor for the later joint model
    hand_n: float   # push force a hand can give, N
    basis: str


_FDM = dict(a=0.05, b=0.15, od=0.05, flank=0.05, foot=0.15, sd=0.05, e_eff=0.5, hand_n=200.0)
_ZERO = dict(a=0.0, b=0.0, od=0.0, flank=0.0, foot=0.0, sd=0.0, e_eff=1.0, hand_n=200.0)


def prior(process):
    """Starting guess for a process string. fdm gets the printer prior; cnc-iso and bought get zero deviation.

    Raises ValueError, naming the string, for anything that is not "fdm:...", "cnc-iso" or "bought".
    """
    if process.startswith("fdm:"):
        return ProcessParams(**_FDM, basis="prior")
    if process not in ("cnc-iso", "bought"):
        raise ValueError(f"unknown process {process!r}: expected cnc-iso, bought or fdm:<printer>:<material>")
    return ProcessParams(**_ZERO, basis="prior-iso")


def hole_loss(p, d):
    """Diameter lost by a printed hole of drawn size d: small holes lose more."""
    return p.a + p.b * 8.0 / d


def sample(p, d, kind, n, rng):
    """As-made diameters (n values) for drawn size d; kind is "hole" or "shaft".

    Only FDM sizes get deviations. cnc-iso gets zero here, because the ISO band is
    sampled at joint level (Task 3), where the fit code and band are known.
    """
    nominal = d - hole_loss(p, d) if kind == "hole" else d + p.od
    return nominal + rng.normal(0.0, p.sd, n)


def params_for(process, store):
    """Fitted params for this exact process key, else the prior. store may be None or have params(model, key)."""
    got = store.params("process", process) if store is not None else None
    if got is None:
        return prior(process)
    return ProcessParams(**{k: got[k] for k in ("a", "b", "od", "flank", "foot", "sd", "e_eff", "hand_n")}, basis="measured")


_FEELS = ("hand", "press", "hammer")


def _feel(p, j):
    """Private predictor: hand, press or hammer, from printed hole and shaft sizes (diameter, mm)."""
    hole = j.hole - hole_loss(p, j.hole) - (p.foot if j.hole_bed_entry else 0.0)
    shaft = j.shaft + p.od + (p.foot if j.shaft_bed_leads else 0.0)
    return _class(hole - shaft)


def _class(clear):
    """Feel class from diametral clearance (negative = interference), mm."""
    return "hand" if clear >= 0 else "press" if -clear <= 0.10 else "hammer"


def _cost(p, obs):
    """Feel mismatches plus squared coupon residuals (coupons with a "measured" printed diameter)."""
    c = 0.0
    for o in obs:
        if "joint" in o:
            c += _feel(p, o["joint"]) != o["feel"]
        else:
            if o.get("feel") in _FEELS:  # hole: gauge of nominal size; boss: grows by od inside a nominal bore
                off = o.get("offset", 0.0)
                clear = -(off + p.od) if o.get("kind") == "boss" else off - hole_loss(p, o["d"])
                c += _class(clear) != o["feel"]
            if "measured" in o:
                c += (o["d"] - hole_loss(p, o["d"]) - o["measured"]) ** 2
    return c


def fit(observations, process):
    """Fit a, b (and foot when bed flags are used) to observed feels; returns ProcessParams with basis "measured".

    Each observation is {"joint": Joint, "feel": ...} or {"coupon": str, "d": float, "feel": str}
    with an optional "measured" printed diameter, "kind" ("hole" default or "boss") and "offset"
    (default 0; d is the drawn size). A hole coupon holds a gauge pin of the nominal size, so its
    clearance is offset - hole_loss(d); a boss coupon sits in a nominal bore and grows by od, so its
    clearance is -(offset + od). A coupon with neither a valid feel nor "measured" raises ValueError; with no
    observations at all the prior is returned unchanged (basis "prior", never "measured"). Grid search (ties go to the centre of the best
    cells), then Nelder-Mead polish. e_eff and hand_n stay at the prior: this predictor cannot see them.
    """
    base = prior(process)
    for o in observations:
        if "joint" not in o and o.get("feel") not in _FEELS and "measured" not in o:
            raise ValueError(f"coupon {o.get('coupon')!r} has no valid feel or measured diameter")
    if not observations:
        return base
    use_foot = any(("joint" in o) and (o["joint"].hole_bed_entry or o["joint"].shaft_bed_leads) for o in observations)
    cells = [(a, b, f) for a in np.linspace(0, 0.3, 16) for b in np.linspace(0, 0.4, 17)
             for f in (np.linspace(0, 0.4, 9) if use_foot else [base.foot])]
    costs = [_cost(replace(base, a=a, b=b, foot=f), observations) for a, b, f in cells]
    best = np.array([c for c, k in zip(cells, costs) if k == min(costs)]).mean(axis=0)
    lo, hi = np.array([0, 0, 0.0]), np.array([0.3, 0.4, 0.4])

    def f(x):
        x = np.clip(x, lo, hi)
        return _cost(replace(base, a=x[0], b=x[1], foot=x[2] if use_foot else base.foot), observations)

    x = np.clip(minimize(f, best, method="Nelder-Mead").x, lo, hi)
    return replace(base, a=float(x[0]), b=float(x[1]), foot=float(x[2]) if use_foot else base.foot, basis="measured")
