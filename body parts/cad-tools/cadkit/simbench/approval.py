"""Run every simbench model on a design, judge the results against limits, and write the approval report."""

import json
import time
from pathlib import Path

import numpy as np

from . import dynamics, thermal
from .assembly import score_assembly
from .gearstack import gear_process, simulate_gears
from .joints import simulate_joint
from .verdict import judge, load_limits

_FEEL_ORDER = ("hand", "press", "hammer")
_GROUPS = (("push", "Joints (push class)"), ("gears", "Gears"), ("assembly", "Assembly"), ("thermal", "Thermal"))


def _gap(store, model, quantity):
    """Model gap for a quantity ("<name>@<process or design>"), None without a store, a gap method or pairs."""
    gap = getattr(store, "gap", None)
    return gap(model, quantity) if gap is not None else None


def _is_fdm(design, part):
    """True when the part is printed."""
    p = design.parts.get(part)
    return bool(p and p.process.startswith("fdm:"))


def joint_process(design, joint):
    """Process key of a joint's gap: its printed sides' processes, else all its sides', joined by "+"."""
    procs = {design.parts[n].process for n in (joint.hole_part, joint.shaft_part)}
    return "+".join(sorted({p for p in procs if p.startswith("fdm:")} or procs))


def _worst_push(jr):
    """Worst push class whose probability is above 0.001 (99.9 % coverage)."""
    probs = {"hand": jr.p_hand, "press": jr.p_press, "hammer": jr.p_hammer}
    return next((c for c in reversed(_FEEL_ORDER) if probs[c] > 0.001), "hand")


def approve(design, store, design_dir=None):
    """Run joints, gears, assembly, duty and thermal on a design; returns (checks, results).

    results = {"joints", "gears", "assembly", "duty", "thermal", "notes"}. Nothing is skipped silently: a design
    without joints, meshes, motor or duty says so in results["notes"].
    """
    lim = load_limits(design, design_dir)
    checks, notes = [], []
    results = {"joints": {}, "gears": None, "assembly": None, "duty": None, "thermal": {}, "notes": notes}

    if not design.joints:
        notes.append("no joints found")
    for j in design.joints:
        jr = simulate_joint(design, j, store, press_capacity_n=lim["press_capacity_n"])
        results["joints"][j.name] = jr
        printed = _is_fdm(design, j.hole_part) or _is_fdm(design, j.shaft_part)
        limit = lim["push_printed"] if printed else lim["push_bought"]
        c = judge(f"push: {j.name}", _worst_push(jr), limit, "max",
                  _gap(store, "joints", f"feel_rank@{joint_process(design, j)}"), jr.basis)
        if not jr.force_known:  # no push force exists to judge, so this check can never PASS or FAIL
            c.verdict = "UNCERTAIN"
            notes.append(f"push: {j.name}: interference but no engaged length; add an engaged length to judge")
        checks.append(c)

    if design.stages:
        gr = simulate_gears(design, store)
        results["gears"] = gr
        gp = gear_process(design)
        for m in gr.meshes:
            checks.append(judge(f"bind: {m.stage} {m.mesh}", m.p_bind, lim["bind_prob"], "max",
                                _gap(store, "gears", f"p_bind@{gp}"), m.basis))
            # no bench measures tip clearance, so its basis never becomes measured
            checks.append(judge(f"tip: {m.stage} {m.mesh}", m.c_q001, lim["tip_clearance_min"], "min",
                                _gap(store, "gears", f"tip_mm@{gp}"), "prior" if m.basis == "measured" else m.basis))
        notes.append("tip clearance stays on its prior: no bench report measures it")
        play = max(gr.output_play_deg_q999, 0.0)  # negative means locked; the bind checks carry that
        checks.append(judge("output play", play, lim["output_play_deg"], "max",
                            _gap(store, "gears", f"play_deg@{gp}"), gr.basis))
    else:
        notes.append("no gear meshes found")

    if design.steps:
        asm = score_assembly(design, results["joints"])
        results["assembly"] = asm
        gap = _gap(store, "assembly", f"grade_rank@{design.name}")  # effort per point alone is not a measurement
        for s in asm.steps:
            checks.append(judge(f"step: {s.label}", s.grade, lim["step_grade_max"], "max",
                                gap, "prior" if gap is None else "measured"))
    else:
        notes.append("no assembly steps given")

    _thermal(design, store, lim, checks, results, notes)
    return checks, results


def _thermal(design, store, lim, checks, results, notes):
    """Duty run and winding temperature check; records a note instead when there is no motor or duty."""
    if not design.motor or not design.duty:
        notes.append("no motor or duty given: winding temperature not checked")
        results["thermal"] = {"skipped": "no motor or duty"}
        return
    duty = dynamics.run_duty(design, store)
    results["duty"] = duty
    stored = store.params("thermal", design.name) if store is not None else None
    p = thermal.ThermalParams(**stored) if stored else thermal.prior_thermal()
    temps = thermal.simulate_thermal(duty.current, duty.t[1] - duty.t[0], p)
    peak = float(np.max(temps))
    results["thermal"] = {"peak_c": peak, "warn": peak > lim["winding_warn_c"], "basis": p.basis,
                          "continuous_torque_nm": float(thermal.continuous_torque(design, p))}
    checks.append(judge("winding temperature", peak, lim["winding_fail_c"], "max",
                        _gap(store, "thermal", f"peak_c@{design.name}"), p.basis))


def _plain(x):
    """Convert numpy values and dataclasses to plain JSON types."""
    if isinstance(x, dict):
        return {str(k): _plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plain(v) for v in x]
    if isinstance(x, np.generic):
        return x.item()
    if isinstance(x, np.ndarray):
        return x.tolist()
    return x


def _summary(results):
    """Short JSON-safe summary of the model results."""
    s = {"joints": {n: {"feel": r.feel, "clearance_q001_mm": r.c_q001, "push_n_q999": r.push_n_q999,
                        "basis": r.basis} for n, r in results["joints"].items()}}
    g = results["gears"]
    s["gears"] = None if g is None else {
        "output_play_deg_median": g.output_play_deg_median, "output_play_deg_q999": g.output_play_deg_q999,
        "drag_nm": g.drag_nm, "basis": g.basis,
        "meshes": [{"stage": m.stage, "mesh": m.mesh, "p_bind": m.p_bind, "tip_clearance_q001_mm": m.c_q001}
                   for m in g.meshes]}
    a = results["assembly"]
    s["assembly"] = None if a is None else {"effort": a.effort, "hardest": a.hardest,
                                            "steps": {r.label: r.grade for r in a.steps}}
    d = results["duty"]
    s["duty"] = None if d is None else {"peak_torque_nm": d.peak_torque, "rms_torque_nm": d.rms_torque}
    s["thermal"] = results["thermal"]
    return _plain(s)


def overall_verdict(checks):
    """FAIL beats UNCERTAIN beats PASS_PRIOR; PASS only when every check is a measured PASS."""
    vs = {c.verdict for c in checks}
    if not vs:
        return "NO CHECKS"
    return "FAIL" if "FAIL" in vs else "UNCERTAIN" if "UNCERTAIN" in vs else "PASS" if vs == {"PASS"} else "PASS_PRIOR"


def _group(name):
    """Report group of a check."""
    if name.startswith("push:"):
        return "push"
    if name.startswith("step:"):
        return "assembly"
    if name.startswith("winding"):
        return "thermal"
    return "gears"


def _fmt(x):
    """Format a table cell."""
    return "-" if x is None else f"{x:.4g}" if isinstance(x, float) else str(x)


def write_approval(design, checks, results, out_dir):
    """Write approval.json and approval.md into out_dir (created if needed); returns both paths.

    The overall verdict is FAIL if any check fails, else UNCERTAIN if any is uncertain, else PASS when every
    check is a measured PASS, else PASS_PRIOR. Checks on a "prior" basis and checks with no measured gap are
    labelled as such in the report.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    verdict = overall_verdict(checks)
    inferred = list(design.requirements.get("inferred", []))
    notes = list(results.get("notes", []))
    rows = [{**c.__dict__, "group": _group(c.name)} for c in checks]
    data = {"design": design.name, "generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "verdict": verdict,
            "checks": _plain(rows), "results_summary": _summary(results), "inferred": inferred, "notes": notes}
    jp = out / "approval.json"
    jp.write_text(json.dumps(data, indent=2), encoding="utf-8")

    md = [f"# Approval report: {design.name}", "", f"**Overall verdict: {verdict}**", ""]
    if any(c.basis != "measured" for c in checks):
        md += ["Some checks rest on priors (ISO limits or assumed values), not on measurements of your own builds. "
               "PASS needs a measured basis and a margin of twice the model gap; until then the best result is "
               "PASS_PRIOR or UNCERTAIN.", ""]
    for key, title in _GROUPS:
        sel = [c for c in checks if _group(c.name) == key]
        if not sel:
            continue
        md += [f"## {title}", "", "| check | value | limit | margin | gap | basis | verdict |",
               "|---|---|---|---|---|---|---|"]
        md += [f"| {c.name} | {_fmt(c.value)} | {_fmt(c.limit)} | {_fmt(c.margin)} | "
               f"{'unknown' if c.gap is None else _fmt(c.gap)} | {c.basis} | {c.verdict} |" for c in sel]
        md.append("")
    md += ["## Inferred", ""] + ([f"- {i}" for i in inferred] or ["- nothing was guessed"]) + [""]
    md += ["## Notes", ""] + ([f"- {n}" for n in notes] or ["- none"]) + [""]
    t = results.get("thermal") or {}
    if "peak_c" in t:
        md.append(f"- winding peak {t['peak_c']:.1f} C ({'above' if t['warn'] else 'below'} the warning level), "
                  f"continuous torque {t['continuous_torque_nm']:.2f} N.m, thermal basis {t['basis']}")
        md.append("")
    mp = out / "approval.md"
    mp.write_text("\n".join(md), encoding="utf-8")
    return mp, jp
