"""Joint model: clearance spread, push force, entry lip and hand feel of one fit, by Monte Carlo."""

from dataclasses import dataclass

import numpy as np

from cadkit import fits, gearcheck, materials
from cadkit.simbench import process as pr
from cadkit.simbench.verdict import load_limits


@dataclass(frozen=True)
class JointResult:
    """Outcome of one joint. Clearances are diametral mm (negative = interference)."""
    name: str
    c_q001: float
    c_median: float
    c_entry: float
    push_n_q999: float
    p_hand: float
    p_press: float
    p_hammer: float
    feel: str
    basis: str
    force_known: bool = True  # False: interference but no engaged length, so no push force was predicted


def _side(design, part_name, d, kind, code, band, store, n, rng):
    """As-made diameters (n draws), the part's material, its ProcessParams (None for iso/bought sides) and
    whether the side's spread is known (a machined or bought side needs an ISO code or a band)."""
    part = design.parts[part_name]
    if part.process.startswith("fdm:"):
        p = pr.params_for(part.process, store)
        return pr.sample(p, d, kind, n, rng), part.material, p, True
    pr.prior(part.process)  # raises for a process string that is neither cnc-iso nor bought
    lo, hi = gearcheck.deviation(d, code, band, hole=(kind == "hole"))
    mat = part.material if part.process == "cnc-iso" or part.material else "100Cr6"
    return d + rng.uniform(lo, hi, n), mat or "100Cr6", None, bool(code or band)


def simulate_joint(design, joint, store, n=4000, seed=0, press_capacity_n=None):
    """Sample a joint n times; returns a JointResult.

    Each side is drawn from its own part's process (FDM: process params; cnc-iso/bought: uniform in the ISO
    code or band). Interference becomes a push force by Lame pressure x area x mu. Feel classes: hand when
    force <= hand_n or there is clearance, hammer when force > 3 x hand_n (machined or bought sides: above
    press_capacity_n, default from the limits, 20000 N) (interference without an engaged length is scored press and flagged force_known=False),
    else press. push_n_q999 is None when the joint has no length. basis: "prior" when a machined or bought
    side has neither an ISO code nor a band; else "prior-iso" with no printed side, "measured" when every
    printed side has measured params, otherwise "prior". Raises ValueError for an unknown process string.
    """
    rng = np.random.default_rng(seed)
    h, hmat, hp, h_known = _side(design, joint.hole_part, joint.hole, "hole", joint.hole_code, joint.hole_band_um, store, n, rng)
    s, smat, sp, s_known = _side(design, joint.shaft_part, joint.shaft, "shaft", joint.shaft_code, joint.shaft_band_um, store, n, rng)
    c = h - s
    fdm = [p for p in (hp, sp) if p is not None]
    lip = 2 * ((hp.foot if hp and joint.hole_bed_entry else 0.0) + (sp.foot if sp and joint.shaft_bed_leads else 0.0))
    hand_n = fdm[0].hand_n if fdm else pr.prior("cnc-iso").hand_n
    mh, ms = materials.get(hmat), materials.get(smat)
    e_h = mh["E"] * (hp.e_eff if hp else 1.0)
    e_s = ms["E"] * (sp.e_eff if sp else 1.0)
    mu = joint.mu if getattr(joint, "mu", None) else (gearcheck.MU_PRESS if fdm else 0.15)
    interf = np.maximum(-c, 0.0)
    if press_capacity_n is None:
        press_capacity_n = load_limits(design).get("press_capacity_n", 20000.0)
    has_len = bool(joint.length and joint.hub_od)
    push = None
    if has_len:
        pmpa = fits.press_pressure(interf * 1000, joint.hole, joint.hub_od, joint.shaft_id,
                                   E_hub=e_h, E_shaft=e_s, nu_hub=mh["nu"], nu_shaft=ms["nu"])
        push = pmpa * np.pi * joint.hole * joint.length * mu
        hammer = push > (3 * hand_n if fdm else press_capacity_n)
        hand = (c >= 0) | (push <= hand_n)
    else:
        hammer = np.zeros(n, bool)  # unknown force is never called a hammer fit; see force_known
        hand = c >= 0
    press = ~hand & ~hammer
    probs = (hand.mean(), press.mean(), (hammer & ~hand).mean())
    feel = ("hand", "press", "hammer")[int(np.argmax(probs))]
    if not (h_known and s_known):
        basis = "prior"  # a machined or bought side drawn without a code or band has no known spread
    elif not fdm:
        basis = "prior-iso"
    else:
        basis = "measured" if all(p.basis == "measured" for p in fdm) else "prior"
    c001 = float(np.quantile(c, 0.001))
    return JointResult(joint.name, c001, float(np.median(c)), c001 - lip,
                       float(np.quantile(push, 0.999)) if push is not None else None,
                       float(probs[0]), float(probs[1]), float(probs[2]), feel, basis,
                       has_len or not bool((c < 0).any()))
