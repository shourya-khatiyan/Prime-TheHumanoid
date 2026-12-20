"""Hindcast suite and calibration loop: refit printed-part params from real builds and re-run the known builds.

The hindcast is the bench's own acceptance test. Every observed joint is predicted by a fit on the other
joints only (leave-one-out), so a match is never the fit repeating its own input.
"""

import itertools
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from . import ingest, thermal
from . import process as pr
from .assembly import score_assembly
from .design import load_spec
from .gearstack import gear_process, simulate_gears
from .joints import simulate_joint
from .ledger import DEFAULT_ROOT
from .verdict import load_limits

REPO = DEFAULT_ROOT.parents[2]
MATCH_MIN = 0.9  # acceptance threshold for joint feels; never loosened to make a case pass
TIGHT = 0.5      # a stage is tight when a mesh binds in more than half the draws
EFFORT_STATUS = "calibrated, not validated (1 build)"
GEARS_OWN_FLANK = "consistent, not validated"
CONSISTENT = "CONSISTENT (not validated)"  # verdict of a case judged only against itself
_RANK = {"hand": 0, "press": 1, "hammer": 2}
# fitted params with their bounds and grid; foot is left out because the joint feel never depends on it
_KEYS = ("a", "b", "e_eff", "hand_n")
_LO, _HI = np.array([0.0, 0.0, 0.1, 50.0]), np.array([0.3, 0.4, 1.0, 400.0])
_GRID = [np.linspace(lo, hi, k) for lo, hi, k in zip(_LO, _HI, (7, 5, 4, 4))]
_FLANKS = np.round(np.arange(0.0, 0.1001, 0.005), 3)


class _OneProcess:
    """Stand-in store that knows params p for one process key and nothing else."""

    def __init__(self, process, p):
        self.key, self.d = process, {k: v for k, v in asdict(p).items() if k != "basis"}

    def params(self, model, key):
        """The candidate params for ("process", our key), else None."""
        return self.d if (model, key) == ("process", self.key) else None


def _feels(design, joints, p, process, n, cap):
    """Feel class of each joint when `process` parts come out with params p."""
    st = _OneProcess(process, p)
    return [simulate_joint(design, j, st, n=n, press_capacity_n=cap).feel for j in joints]


def predict_feels(design, joints, p, process, n=4000):
    """Feel class (hand | press | hammer) of each joint, by the force-aware joint model, with params p for `process`."""
    return _feels(design, joints, p, process, n, load_limits(design).get("press_capacity_n", 20000.0))


def fit_process_with_joints(design, observations, process, n=600):
    """Fit a, b, e_eff and hand_n of `process` so the joint model reproduces the observed feels.

    observations: [{"joint": Joint, "feel": hand|press|hammer}]; other entries (coupons) are ignored here,
    process.fit handles those. Cost = feel mismatches, ties broken by the summed rank difference. Bounded
    grid (ties go to the centre of the best cells), then Nelder-Mead. foot is not fitted: the feel does not
    depend on it. Returns ProcessParams (basis "measured"), or the prior when there are no joints.
    """
    base = pr.prior(process)
    obs = [o for o in observations if "joint" in o]
    if not obs:
        return base
    joints, want = [o["joint"] for o in obs], np.array([_RANK[o["feel"]] for o in obs])
    cap = load_limits(design).get("press_capacity_n", 20000.0)

    def cost(x):
        p = replace(base, **dict(zip(_KEYS, np.clip(x, _LO, _HI).tolist())))
        got = np.array([_RANK[f] for f in _feels(design, joints, p, process, n, cap)])
        return float(np.sum(got != want) + np.sum(np.abs(got - want)) / (2 * len(want) + 1))

    cells = np.array(list(itertools.product(*_GRID)))
    costs = np.array([cost(c) for c in cells])
    best = cells[costs == costs.min()]
    start = best.mean(axis=0)
    if cost(start) > costs.min():  # the centre of separate best cells can fall outside them
        start = best[np.argmin(np.linalg.norm((best - start) / (_HI - _LO), axis=1))]
    res = minimize(cost, start, method="Nelder-Mead", options={"maxfev": 200})
    x = np.clip(res.x, _LO, _HI) if res.fun <= cost(start) else start
    return replace(base, **{k: float(v) for k, v in zip(_KEYS, x)}, basis="measured")


def leave_one_out(design, observations, process, n=600):
    """[(joint name, observed feel, predicted feel)], each joint predicted by a fit on all the other joints."""
    out = []
    for i, o in enumerate(observations):
        p = fit_process_with_joints(design, observations[:i] + observations[i + 1:], process, n)
        out.append((o["joint"].name, o["feel"], predict_feels(design, [o["joint"]], p, process)[0]))
    return out


def stage_bind(design, p, process):
    """{stage name: highest mesh binding probability} from the gear Monte Carlo with params p for `process`."""
    out = {}
    for m in simulate_gears(design, _OneProcess(process, p)).meshes:
        out[m.stage] = max(out.get(m.stage, 0.0), m.p_bind)
    return out


def _state(p_bind):
    return "tight" if p_bind > TIGHT else "free"


def evaluate(obs, design, n=600):
    """Hindcast of one observation on its design; returns the case dict (see run_hindcast).

    Joints: leave-one-out match rate and confusion {observed: {predicted: count}}; the final params are fitted
    on all joints. Gears: predicted with those params (prior params without joints), never with the gear
    observation itself. A case without joints also gets the flank range that reproduces its own gear
    observation ("consistent, not validated"). Effort per point comes from build_hours x people.
    process is the printed process the joints are fitted on (the observation's own when the design has it);
    with none, the observed joints are listed under unchecked_joints. A case that compares nothing (no joint
    hindcast and no observed stage found in the design) gets pass None and reason "nothing checked".
    """
    fdm = [p.process for p in design.parts.values() if p.process.startswith("fdm:")]
    process = obs.get("process") if obs.get("process") in fdm else (fdm[0] if fdm else None)
    jobs = ingest.to_process_observations({"joints": obs.get("joints", {})}, design)
    loo = leave_one_out(design, jobs, process, n) if jobs and process else []
    p = fit_process_with_joints(design, jobs, process, n) if jobs and process else pr.params_for(process or "cnc-iso", None)
    confusion = {}
    for _, seen, got in loo:
        row = confusion.setdefault(seen, {})
        row[got] = row.get(got, 0) + 1
    match = sum(s == g for _, s, g in loo) / len(loo) if loo else None
    seen_gears = obs.get("gears", {})
    bind = stage_bind(design, p, process) if design.stages else {}
    case = {"process": process, "params": p, "loo": loo, "match_rate": match, "confusion": confusion,
            "p_bind": bind, "gears": {s: _state(b) for s, b in bind.items()},
            "unchecked_joints": [o["joint"].name for o in jobs] if not process else []}
    if loo or not seen_gears or not bind:
        case["gears_match"] = all(case["gears"].get(s) == v for s, v in seen_gears.items())
        case["gears_status"] = "hindcast" if seen_gears else "no gear observation"
    else:  # nothing to fit the gears' process on: check only that some flank of its own explains them
        ok = [float(f) for f in _FLANKS
              if all(_state(b) == seen_gears.get(s, _state(b)) for s, b in stage_bind(design, replace(p, flank=f), process).items())]
        case["flank_mm"] = [min(ok), max(ok)] if ok else None
        case["gears_match"] = bool(ok)
        case["gears_status"] = GEARS_OWN_FLANK if ok else "inconsistent"
        if ok:
            case["gears"] = {s: _state(b) for s, b in stage_bind(design, replace(p, flank=ok[-1]), process).items()}
    if obs.get("build_hours") and obs.get("people") and design.steps:
        st = _OneProcess(process, p) if process else None
        asm = score_assembly(design, {j.name: simulate_joint(design, j, st) for j in design.joints})
        case["effort_h_per_point"] = obs["build_hours"] * obs["people"] / asm.effort
        case["effort_status"] = EFFORT_STATUS
    else:
        case["effort_h_per_point"], case["effort_status"] = None, "no build time recorded"
    if match is None and not any(s in bind for s in seen_gears):  # no quantity was compared: never a pass
        case["pass"], case["verdict"], case["reason"] = None, "NOTHING CHECKED", "nothing checked"
    elif match is None and "flank_mm" in case:  # explained only by a flank fitted to itself: never a pass
        case["pass"] = None if case["gears_match"] else False
        case["verdict"] = CONSISTENT if case["gears_match"] else "FAIL"
    else:
        case["pass"] = bool(case["gears_match"] and (match is None or match >= MATCH_MIN))
        case["verdict"] = "PASS" if case["pass"] else "FAIL"
    return case


def _path(p):
    """A path as given, else relative to the repo root; None when neither exists."""
    for q in (Path(p), REPO / p):
        if q.exists():
            return q
    return None


def load_design(path, process=None):
    """Design from a spec .json or a generator .py (process overrides the file's own); None when it cannot be read.

    A .json loads from anywhere. A .py is run, so it must sit inside the repository; one outside raises ValueError.
    """
    q = _path(path) if path else None
    if q is None:
        return None
    if q.suffix.lower() == ".json":
        return load_spec(str(q), process)
    if q.suffix.lower() == ".py":
        if not q.resolve().is_relative_to(REPO.resolve()):
            raise ValueError(f"{q}: generator outside the repository {REPO}; only repository generators are run")
        from .step_design import design_from_generator  # heavy import, only when needed
        return design_from_generator(q, process)
    return None


def _obs_design(store, obs):
    """Design of an observation: its own "design" key, else the design of the build with the same tag."""
    path = obs.get("design") or next((b["design"] for b in store.builds if b["tag"] == obs["tag"]), None)
    return load_design(path, obs.get("process"))


def run_hindcast(store, folder=None):
    """Re-run every hindcast case (an observation YAML in folder with a "design" key); returns {tag: case}.

    folder defaults to the "hindcast" folder beside the store (body parts/sim/hindcast for the real store);
    a missing folder gives no cases. case: process, params, loo, match_rate (None without joints), confusion,
    p_bind, gears, gears_match, gears_status, unchecked_joints, effort_h_per_point, effort_status, verdict and
    pass: PASS/True when match_rate >= 0.9 and gears_match, FAIL/False otherwise, "CONSISTENT (not validated)"/None
    for a case without joints whose gears are explained only by a flank fitted to itself (flank_mm), and
    "NOTHING CHECKED"/None (reason "nothing checked") when no joint or gear stage was compared. The only store
    write is the effort per point under ("assembly", design name), and only for a PASS case; otherwise any
    stored effort for that design is removed and effort_status says "withheld from the store". The cases never
    read fitted params from the store, so a past calibration cannot leak into them.
    """
    out = {}
    for f in sorted(Path(folder or Path(store.root).parent / "hindcast").glob("*.yaml")):
        obs = ingest.load_observation(f)
        design = load_design(obs.get("design"), obs.get("process"))
        if design is None:
            raise ValueError(f"{f.name}: design {obs.get('design')!r} not found")
        case = evaluate(obs, design)
        if case["effort_h_per_point"] is not None and case["pass"]:
            store.set_params("assembly", design.name, {"effort_h_per_point": case["effort_h_per_point"], "build": obs["tag"]})
        elif case["effort_h_per_point"] is not None:
            store.drop_params("assembly", design.name)
            case["effort_status"] += ", withheld from the store"
        out[obs["tag"]] = case
    return out


def _why(c):
    """Why a case's fit is withheld, e.g. "hindcast 0.40 < 0.90"."""
    if c.get("reason"):
        return f"hindcast {c['reason']}"
    if c["match_rate"] is not None and c["match_rate"] < MATCH_MIN:
        return f"hindcast {c['match_rate']:.2f} < {MATCH_MIN:.2f}"
    return f"hindcast {c['verdict']}: gears {'match' if c['gears_match'] else 'do not match'}"


def format_hindcast(result):
    """Plain-text lines for a run_hindcast result."""
    lines = []
    for tag, c in result.items():
        lines.append(f"hindcast {tag}: {c['verdict']}" + (f" ({c['reason']})" if c.get("reason") else ""))
        if c.get("unchecked_joints"):
            lines.append(f"  joints not checked (no printed process in the design): {', '.join(c['unchecked_joints'])}")
        if c["match_rate"] is not None:
            lines.append(f"  joints: {c['match_rate']:.0%} match leave-one-out ({len(c['loo'])} joints, need >= {MATCH_MIN:.0%})")
            for seen, row in c["confusion"].items():
                lines.append(f"    observed {seen}: " + ", ".join(f"predicted {k} {v}" for k, v in sorted(row.items())))
            for name, seen, got in c["loo"]:
                lines.append(f"    {'ok  ' if seen == got else 'MISS'} {name}: observed {seen}, predicted {got}")
            p = c["params"]
            lines.append(f"  fit on all joints: a {p.a:.3f}, b {p.b:.3f}, e_eff {p.e_eff:.2f}, hand_n {p.hand_n:.0f} N")
        for s, state in c["gears"].items():
            if c.get("flank_mm"):
                lines.append(f"  gears {s}: {state} with its own flank ({c['gears_status']}); "
                             f"with the process params p_bind {c['p_bind'][s]:.2f}")
            else:
                lines.append(f"  gears {s}: {state} (p_bind {c['p_bind'][s]:.2f}, {c['gears_status']})")
        if "flank_mm" in c:
            lines.append(f"  flank growth that reproduces it: {c['flank_mm']} mm")
        if c["effort_h_per_point"] is not None:
            lines.append(f"  effort: {c['effort_h_per_point']:.3f} h per point, {c['effort_status']}")
            if "withheld" in c["effort_status"]:
                lines.append(f"  effort withheld: {_why(c)}")
    return lines


def _peak_c(body, p):
    """Winding peak (deg C) the thermal model predicts for a report's constant current over its duration."""
    n = max(1, int(np.ceil(body["t"][-1] - body["t"][0])))
    temps = thermal.simulate_thermal(np.full(n, float(body["current_a"])), 1.0, p,
                                     t_amb=body.get("ambient_c", body["motor_c"][0]),
                                     motor_name=body.get("motor", thermal.DEFAULT_MOTOR))
    return float(np.max(temps))


def _fit_reports(store, design, reports, log, tag):
    """Store thermal params and friction from one build's odrive reports, under the design name, plus ledger pairs.

    Pairs (replacing this build's earlier ones): thermal reports -> ("thermal", "peak_c@<design>"), predicted by the
    params held before this refit (prior when none); backlash reports -> ("gears", "play_deg@<gear process>"),
    predicted output_play_deg_median vs the measured joint_deg.
    """
    store.drop_pairs(tag, ("peak_c", "play_deg"))
    stored = store.params("thermal", design.name)
    before = thermal.ThermalParams(**stored) if stored else thermal.prior_thermal()
    for r in reports:
        b = r["body"]
        if r["kind"].startswith("thermal") and b.get("t") and b.get("motor_c") and len(b["t"]) == len(b["motor_c"]) \
                and isinstance(b.get("current_a"), (int, float)):
            store.add_pair("thermal", f"peak_c@{design.name}", _peak_c(b, before), float(max(b["motor_c"])), tag)
    lash = [r["body"]["joint_deg"] for r in reports
            if r["kind"] == "backlash" and isinstance(r["body"].get("joint_deg"), (int, float))]
    if lash and design.stages:
        predicted = simulate_gears(design, store).output_play_deg_median
        for v in lash:
            store.add_pair("gears", f"play_deg@{gear_process(design)}", predicted, float(v), tag)
    therm = [r["body"] for r in reports if r["kind"].startswith("thermal")]
    if therm:
        try:
            p = thermal.fit_thermal(therm)
            store.set_params("thermal", design.name, {k: getattr(p, k) for k in ("r_wh", "r_ha", "c_w", "c_h", "basis")})
            log.append(f"  thermal fitted from {len(therm) - len(p.rejected)} reports")
        except ValueError as e:
            log.append(f"  thermal not fitted: {e}")
    fric = [r for r in reports if r["kind"] == "friction" and "coulomb_nm" in r["body"]]
    if fric:
        b = max(fric, key=lambda r: r["time"])["body"]
        store.set_params("friction", design.name, {"coulomb_nm": b["coulomb_nm"],
                                                   "viscous_nm_per_turn_s": b.get("viscous_nm_per_turn_s", 0.0)})
        log.append(f"  friction from {max(fric, key=lambda r: r['time'])['file']}")


def run(store, by_tag):
    """sim calibrate's fitting step: refit from observations and attributed reports, save, print the hindcast.

    Per stored observation: replace its ledger pairs (joints "feel_rank@<process>" from the leave-one-out, gears
    "p_bind@<gear process>" vs observed 1/0) and fit its process params on all joints; the params are stored only
    when that observation's own hindcast passes, so a model that cannot reproduce the build never becomes
    "measured". Per build with reports: thermal and friction params plus peak_c and play_deg pairs (_fit_reports).
    Returns 1 when any hindcast case fails (pass False), else 0; a
    "CONSISTENT (not validated)" case neither passes nor fails.
    """
    log = []
    for tag, obs in sorted(store.entries("observation").items()):
        design = _obs_design(store, obs)
        if design is None:
            log.append(f"{tag}: no design (add 'design:' to the observation or tag the build); not fitted")
            continue
        c = evaluate(obs, design)
        store.drop_pairs(tag, ("feel_rank", "p_bind"))
        if c["loo"] and c["pass"]:
            store.set_params("process", c["process"], {k: v for k, v in asdict(c["params"]).items() if k != "basis"})
            log.append(f"{tag}: {c['process']} fitted on {len(c['loo'])} joints")
        elif c["loo"]:
            log.append(f"{tag}: {c['process']} process params withheld: {_why(c)}")
        for _, seen, got in c["loo"]:
            store.add_pair("joints", f"feel_rank@{c['process']}", _RANK[got], _RANK[seen], tag)
        for s, state in obs.get("gears", {}).items():
            if s in c["p_bind"]:
                store.add_pair("gears", f"p_bind@{gear_process(design)}", c["p_bind"][s], 1.0 if state == "tight" else 0.0, tag)
    for tag, reports in sorted(by_tag.items()):
        b = next((b for b in store.builds if b["tag"] == tag), None)
        design = load_design(b["design"]) if b else None
        if design is None:
            log.append(f"{tag}: design {b['design'] if b else '?'} not readable; reports not used")
            continue
        log.append(f"{tag}: {len(reports)} reports")
        _fit_reports(store, design, reports, log, tag)
    store.save()
    result = run_hindcast(store)
    store.save()
    for line in log + format_hindcast(result):
        print(line)
    return 1 if any(c["pass"] is False for c in result.values()) else 0
