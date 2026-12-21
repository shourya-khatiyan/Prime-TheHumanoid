"""simbench tests: plain functions named test_*, run with the CAD env python: python tests/simbench_test.py"""

import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from cadkit.simbench.design import load_spec, Joint  # noqa: E402
from cadkit.simbench import process as pr  # noqa: E402

SPEC = os.path.join(HERE, "..", "..", "shoulder", "shoulder rev1.7", "checks", "gear_fit_spec.json")


def test_load_spec_rev17():
    """The rev 1.7 spec loads with its gear and spigot numbers."""
    d = load_spec(SPEC)
    assert len(d.stages) == 2
    s = d.stages[0]
    assert (s.zs, s.zp, s.zr, s.m) == (18, 36, 90, 0.8)
    assert s.ds == 0.04
    j = next(j for j in d.joints if j.name == "cartridge spigot in housing")
    assert j.hole == 88.0
    assert d.duty["kind"] == "default-arm"


def test_load_spec_steel_process():
    """cnc-iso applies the steel override; the default FDM process ignores it."""
    j = next(j for j in load_spec(SPEC, "cnc-iso").joints if j.name == "ring-2 in cartridge")
    assert j.shaft == 85.0 and j.shaft_band_um == [-5, 0]
    j = next(j for j in load_spec(SPEC).joints if j.name == "ring-2 in cartridge")
    assert j.shaft == 84.4


def test_hole_loss_size_dependent():
    """Small printed holes lose more diameter than big ones."""
    p = pr.prior("fdm:p2s:petg")
    assert pr.hole_loss(p, 3) > pr.hole_loss(p, 8) > pr.hole_loss(p, 85)
    assert pr.hole_loss(p, 85) < 0.08


def test_unknown_process_falls_back_to_prior():
    """A printer with no stored fit must not borrow another printer's fit."""
    class Store:
        def params(self, model, key):
            return dict(a=0.2, b=0.3, od=0.05, flank=0.05, foot=0.15, sd=0.05, e_eff=0.5, hand_n=200) if key == "fdm:p2s:petg" else None
    assert pr.params_for("fdm:newprinter:pla", Store()).basis == "prior"
    assert pr.params_for("fdm:p2s:petg", Store()).basis == "measured"
    assert pr.params_for("cnc-iso", None).basis == "prior-iso"
    assert pr.params_for("bought", None).basis == "prior-iso"


def test_fit_recovers_synthetic():
    """fit finds a=0.1, b=0.2 from hand/press feels over 12 joints."""
    truth = pr.ProcessParams(a=0.1, b=0.2, od=0.05, flank=0.05, foot=0.15, sd=0.05, e_eff=0.5, hand_n=200, basis="x")
    obs = []
    for i, d in enumerate([3, 4, 5, 6, 8, 10, 12, 16, 25, 40, 60, 85]):
        eps = 0.02 if i % 2 else -0.02
        j = Joint("j", d, d - pr.hole_loss(truth, d) - truth.od + eps, "h", "s")
        obs.append({"joint": j, "feel": pr._feel(truth, j)})
    p = pr.fit(obs, "fdm:p2s:petg")
    assert abs(p.a - 0.1) <= 0.04 and abs(p.b - 0.2) <= 0.04, (p.a, p.b)
    assert p.basis == "measured"


def test_fit_empty_returns_prior():
    """No observations must not read as measured."""
    assert pr.fit([], "fdm:p2s:petg") == pr.prior("fdm:p2s:petg")


def test_fit_coupon_feel_used_or_rejected():
    """Coupon feels count; a coupon with nothing scorable is rejected."""
    p = pr.fit([{"coupon": "c", "d": 8.0, "feel": "hammer"}, {"coupon": "c", "d": 85.0, "feel": "press"}], "fdm:p2s:petg")
    assert p.basis == "measured" and pr.hole_loss(p, 8.0) > 0.10 >= pr.hole_loss(p, 85.0)
    try:
        pr.fit([{"coupon": "c", "d": 8.0}], "fdm:p2s:petg")
    except ValueError:
        return
    raise AssertionError("malformed coupon accepted")


SPEC16 = os.path.join(HERE, "..", "..", "shoulder", "shoulder rev1.6", "print-feedback", "gear_fit_spec.json")


def _joint(design, name):
    return next(j for j in design.joints if j.name == name)


def test_rev16_pin_is_hammer():
    """The rev 1.6 PLA planet pin in the rear carrier needs a hammer."""
    from cadkit.simbench.joints import simulate_joint
    d = load_spec(SPEC16, process="fdm:p2s:pla")
    r = simulate_joint(d, _joint(d, "planet pin in rear carrier (R7)"), None)
    assert r.feel == "hammer", r


def test_rev17_spigot_slides_steel():
    """The rev 1.7 steel spigot always has clearance and is prior-iso."""
    from cadkit.simbench.joints import simulate_joint
    d = load_spec(SPEC, process="cnc-iso")
    r = simulate_joint(d, _joint(d, "cartridge spigot in housing"), None)
    assert r.c_q001 > 0 and r.basis == "prior-iso", r


def test_rev16_print_locks():
    """Rev 1.6 PLA gears lock: flank growth eats the backlash in both stages."""
    from cadkit.simbench.gearstack import simulate_gears
    r = simulate_gears(load_spec(SPEC16, process="fdm:p2s:pla"), None)
    assert all(m.p_bind > 0.5 for m in r.meshes), r
    assert r.basis == "prior" and r.drag_nm is None


def test_rev17_steel_free():
    """Rev 1.7 steel gears never bind and keep backlash on the planet-ring meshes."""
    from cadkit.simbench.gearstack import simulate_gears
    r = simulate_gears(load_spec(SPEC, process="cnc-iso"), None)
    assert all(m.p_bind < 0.001 for m in r.meshes), r
    assert all(m.j_q001 > 0.02 for m in r.meshes if "ring" in m.mesh), r
    assert r.basis == "prior-iso"


def test_play_rev17():
    """Output play of rev 1.7 matches the 0.08 mm per mesh calc (about 0.25 deg)."""
    from cadkit.simbench.gearstack import simulate_gears
    r = simulate_gears(load_spec(SPEC, process="cnc-iso"), None)
    assert 0.2 < r.output_play_deg_median < 0.3, r
    assert r.output_play_deg_q999 >= r.output_play_deg_median


def test_rev16_cartridge_step_hard():
    """In rev 1.6 PLA the cartridge-onto-housing step grades hard or worse and is the hardest."""
    from cadkit.simbench.design import Step
    from cadkit.simbench.joints import simulate_joint
    from cadkit.simbench.assembly import score_assembly
    d = load_spec(SPEC16, process="fdm:p2s:pla")
    d.steps = [
        Step(label="washer onto face", moves=["washer"], aligns=1, blind=False, joints=[], tool="hand"),
        Step(label="cartridge onto housing", moves=["cartridge"], aligns=6, blind=True,
             joints=["cartridge spigot in housing", "cartridge dowel d4 in 4.0 slot"], tool=""),
    ]
    jr = {j.name: simulate_joint(d, j, None) for j in d.joints}
    r = score_assembly(d, jr)
    assert r.steps[0].grade == "easy", r
    assert r.steps[1].grade in ("hard", "blocked"), r
    assert r.hardest == "cartridge onto housing", r
    assert abs(r.effort - sum(s.score for s in r.steps)) < 1e-9


def test_unknown_joint_listed():
    """A named joint missing from joint_results is reported and treated as hand."""
    from cadkit.simbench.design import Step
    from cadkit.simbench.assembly import score_assembly
    d = load_spec(SPEC16, process="fdm:p2s:pla")
    d.steps = [Step(label="x", aligns=1, joints=["nope"])]
    r = score_assembly(d, {}, weights={"tool": 0.0})
    assert "unknown joint: nope" in r.steps[0].reasons and r.steps[0].score == 1.0, r


def test_static_hold_matches_gravity():
    """Arm horizontal, no payload, no motion: hold torque is the 2.43 N*m of check_arm.py."""
    import math
    from cadkit.simbench.dynamics import run_duty
    d = load_spec(SPEC)
    d.duty = {"kind": "hold", "q": -math.pi / 2, "payload_kg": 0.0, "seconds": 1.0}
    r = run_duty(d, None, play_deg=0.0, minutes=1)
    hold = float(abs(r.torque_out[-200:]).mean())
    assert abs(hold - 2.43) / 2.43 < 0.02, hold


def test_lash_dead_band():
    """With 1 deg of play a torque reversal moves the motor >= 0.9 deg while the output stays within 0.1 deg."""
    from cadkit.simbench.dynamics import lash_reversal
    motor_deg, out_deg = lash_reversal(load_spec(SPEC), None, play_deg=1.0)
    assert motor_deg >= 0.9 and out_deg <= 0.1, (motor_deg, out_deg)


def test_default_duty_runs_and_tiles():
    """The default arm duty gives bounded torque and tiles one 4.5 s period over the minutes asked."""
    from cadkit.simbench.dynamics import run_duty
    r = run_duty(load_spec(SPEC), None, play_deg=0.0, minutes=1)
    assert abs(r.t[-1] - 60.0) < 0.01 and len(r.t) == len(r.current)
    assert 0 < r.rms_torque <= r.peak_torque <= 40.0, (r.rms_torque, r.peak_torque)


def test_thermal_steady_state():
    """Constant 10 A reaches the solved steady temperature within 0.5 K after 5 slow time constants."""
    import numpy as np
    from cadkit import motor
    from cadkit.simbench.thermal import prior_thermal, simulate_thermal
    p, m = prior_thermal(), motor.get("LA8308-KV90")
    rt = p.r_wh + p.r_ha
    t = 25.0
    for _ in range(200):
        t = 25.0 + m.copper_loss(10.0, t) * rt  # fixed point: T = Tamb + P(I,T) (r_wh + r_ha)
    n = int(5 * p.c_h * rt)
    temp = simulate_thermal(np.full(n * 10, 10.0), 0.1, p)
    assert abs(temp[-1] - t) < 0.5, (temp[-1], t)


def test_thermal_stable_small_constants():
    """Tiny c_w and r_wh stay finite and reach the fixed-point steady state."""
    import numpy as np
    from cadkit import motor
    from cadkit.simbench.thermal import ThermalParams, simulate_thermal
    p = ThermalParams(0.01, 1.5, 1.0, 400.0)
    m = motor.get("LA8308-KV90")
    t = 25.0
    for _ in range(200):
        t = 25.0 + m.copper_loss(10.0, t) * (p.r_wh + p.r_ha)
    temp = simulate_thermal(np.full(600, 10.0), 1.0, p)
    assert np.isfinite(temp).all()
    # slow node (c_h=400, r_ha=1.5 -> 600 s) is not settled at 600 s: compare against a long run
    temp = simulate_thermal(np.full(4000, 10.0), 1.0, p)
    assert np.isfinite(temp).all() and abs(temp[-1] - t) < 0.5, (temp[-1], t)


def test_fit_recovers():
    """A synthetic report made from known parameters gives them back within 5 %."""
    import numpy as np
    from cadkit.simbench.thermal import ThermalParams, fit_thermal, simulate_thermal
    true = ThermalParams(1.3, 1.1, 80.0, 300.0)
    n = 2400
    temp = simulate_thermal(np.full(n, 25.0), 1.0, true)
    got = fit_thermal([{"t": list(range(1, n + 1)), "motor_c": list(temp), "current_a": 25.0, "ambient_c": 25.0}])
    assert got.basis == "measured"
    for k in ("r_wh", "r_ha", "c_w", "c_h"):
        assert abs(getattr(got, k) / getattr(true, k) - 1) < 0.05, (k, getattr(got, k))


def test_flat_report_rejected():
    """A flat report is rejected with a reason; with nothing left, fit_thermal raises."""
    from cadkit.simbench.thermal import fit_thermal
    flat = {"t": [0, 1, 2], "motor_c": [30.0, 30.5, 30.2], "current_a": 5.0}
    try:
        fit_thermal([flat, {"t": [0, 1], "current_a": 5.0}])
    except ValueError as e:
        assert "flat" in str(e) and "missing" in str(e), e
    else:
        raise AssertionError("expected ValueError")


def test_continuous_torque_hits_limit():
    """At the continuous torque the steady winding temperature is the limit."""
    from cadkit import motor
    from cadkit.simbench.thermal import continuous_torque, prior_thermal
    d = load_spec(SPEC)
    p = prior_thermal()
    tq = continuous_torque(d, p)
    m = motor.get(d.motor["name"])
    i = tq / (m.kt * d.motor["ratio"] * d.motor["efficiency"])
    assert abs(25 + m.copper_loss(i, 100.0) * (p.r_wh + p.r_ha) - 100.0) < 1e-6 and tq > 0


def test_gap_needs_three_results():
    """Below 3 real results the gap is unknown, even when the results match exactly (no measured PASS from luck)."""
    import tempfile
    from cadkit.simbench.ledger import Store
    st = Store(tempfile.mkdtemp())
    st.add_pair("m", "q", 1.0, 1.0, "b1")
    st.add_pair("m", "q", 0.0, 0.0, "b2")
    assert st.gap("m", "q") is None
    st.add_pair("m", "q", 1.0, 1.0, "b3")
    assert st.gap("m", "q") == 0.0


def test_gap_small_n_uses_max():
    """With 3 or 4 pairs the gap is the largest absolute error."""
    import tempfile
    from cadkit.simbench.ledger import Store
    st = Store(tempfile.mkdtemp())
    assert st.gap("m", "q") is None
    for p, m in [(1.0, 1.01), (1.0, 0.97), (1.0, 1.02)]:
        st.add_pair("m", "q", p, m, "b1")
    assert abs(st.gap("m", "q") - 0.03) < 1e-12


def test_gap_large_n_uses_p95():
    """With 5 or more pairs the gap is the 95th percentile of |error|."""
    import tempfile
    import numpy as np
    from cadkit.simbench.ledger import Store
    st = Store(tempfile.mkdtemp())
    errs = [0.01, 0.02, 0.03, 0.04, 0.5]
    for e in errs:
        st.add_pair("m", "q", 1.0, 1.0 + e, "b")
    assert abs(st.gap("m", "q") - np.percentile(errs, 95)) < 1e-9


def test_store_roundtrip_and_lazy_create():
    """Nothing is written until save(); a reloaded store sees params, pairs and builds."""
    import tempfile
    from pathlib import Path
    from cadkit.simbench.ledger import Store
    root = Path(tempfile.mkdtemp()) / "cal"
    st = Store(root)
    assert st.params("m", "k") is None and not root.exists()
    st.set_params("m", "k", {"a": 1.5})
    for b in ("b1", "b2", "b3"):  # a gap needs at least 3 results
        st.add_pair("m", "q", 1.0, 1.1, b)
    st.builds.append({"tag": "b1"})
    st.save()
    s2 = Store(root)
    assert s2.params("m", "k") == {"a": 1.5}
    assert abs(s2.gap("m", "q") - 0.1) < 1e-12 and s2.builds == [{"tag": "b1"}]


def test_judge_rules():
    """The verdict rules: measured needs margin > 2*gap; prior-iso needs margin > 0."""
    from cadkit.simbench.verdict import judge
    assert judge("x", 0.95, 1.0, "max", 0.01, "measured").verdict == "PASS"
    assert judge("x", 0.99, 1.0, "max", 0.01, "measured").verdict == "UNCERTAIN"
    assert judge("x", 1.1, 1.0, "max", 0.01, "measured").verdict == "FAIL"
    assert judge("x", 3.0, 2.0, "min", 0.01, "prior").verdict == "UNCERTAIN"
    assert judge("x", 2.0, 1.0, "min", 0.01, "measured").verdict == "PASS"
    assert judge("x", 0.5, 1.0, "min", 0.01, "measured").verdict == "FAIL"
    assert judge("x", 1.0, 2.0, "max", None, "prior-iso").verdict == "PASS_PRIOR"
    assert judge("x", 0.9, 1.0, "max", None, "measured").verdict == "UNCERTAIN"
    c = judge("x", 0.25, 1.0, "max", None, "prior-iso")
    assert abs(c.margin - 0.75) < 1e-12


def test_judge_ordered_scales():
    """Class limits compare by rank: hand < press < hammer; easy < moderate < hard < blocked."""
    from cadkit.simbench.verdict import judge
    assert judge("push", "hand", "press", "max", None, "prior-iso").verdict == "PASS_PRIOR"
    assert judge("push", "hammer", "press", "max", None, "prior-iso").verdict == "FAIL"
    assert judge("grade", "blocked", "hard", "max", None, "prior-iso").verdict == "FAIL"
    assert judge("grade", "moderate", "hard", "max", None, "prior-iso").margin == 1


def test_requirements_override_one():
    """A requirements.yaml with one key overrides it and keeps the other defaults."""
    import tempfile
    from cadkit.simbench.verdict import load_limits
    d = load_spec(SPEC)
    base = load_limits(d)
    assert base["winding_fail_c"] == 100 and base["output_play_deg"] == 0.3
    tmp = tempfile.mkdtemp()
    with open(os.path.join(tmp, "requirements.yaml"), "w") as f:
        f.write("output_play_deg: 0.5\nextra_key: 7\n")
    lim = load_limits(d, tmp)
    assert lim["output_play_deg"] == 0.5 and lim["winding_fail_c"] == 100 and lim["extra_key"] == 7


def _reports_dir(files):
    """Temp folder with {name: json body} files."""
    import json
    import tempfile
    d = tempfile.mkdtemp()
    for n, body in files.items():
        with open(os.path.join(d, n), "w") as f:
            f.write(body if isinstance(body, str) else json.dumps(body))
    return d


def _stamp(s):
    """Local-time epoch of a YYYYMMDD-HHMMSS stamp."""
    import time
    return time.mktime(time.strptime(s, "%Y%m%d-%H%M%S"))


def test_attribution_by_time_and_axis():
    """Reports go to the latest earlier tag on the same axis; others are logged and skipped."""
    import tempfile
    from cadkit.simbench import ingest, ledger
    st = ledger.Store(tempfile.mkdtemp())
    ingest.tag_build(st, "b1", "d1.json", 0, _stamp("20261010-100000"))
    ingest.tag_build(st, "b2", "d2.json", 0, _stamp("20261012-100000"))
    try:
        ingest.tag_build(st, "b1", "d1.json")
    except ValueError:
        pass
    else:
        raise AssertionError("duplicate tag accepted")
    assert [b["tag"] for b in ledger.Store(st.root).builds] == ["b1", "b2"]
    d = _reports_dir({
        "20261011-090000_friction_axis0.json": {"kind": "friction"},
        "20261013-090000_backlash.json": {"axis": 0},
        "20261011-090000_friction_axis1.json": {"kind": "friction"},
        "20261009-090000_friction_axis0.json": {},
        "bad.json": "{",
        "20261011-090000_note.txt": "x",
    })
    reps, rlog = ingest.read_reports(d)
    assert len(reps) == 4 and len(rlog) == 1 and "bad.json" in rlog[0]
    by, log = ingest.attribute(st, reps)
    assert [r["kind"] for r in by["b1"]] == ["friction"] and [r["kind"] for r in by["b2"]] == ["backlash"]
    assert len(log) == 2


def test_health_reports_skipped():
    """Health reports are never attributed."""
    import tempfile
    from cadkit.simbench import ingest, ledger
    st = ledger.Store(tempfile.mkdtemp())
    ingest.tag_build(st, "b1", "d.json", 0, _stamp("20261010-100000"))
    reps, _ = ingest.read_reports(_reports_dir({"20261011-090000_health_axis0.json": {"kind": "health_check", "axis": 0}}))
    by, log = ingest.attribute(st, reps)
    assert not by and "health" in log[0]


def test_observation_load_and_convert():
    """YAML observation validates; joints and coupons convert to fit() shapes."""
    from cadkit.simbench import ingest
    d = load_spec(SPEC)
    y = _reports_dir({"o.yaml": "tag: b1\njoints: {cartridge spigot in housing: press}\ncoupon: {hole d8 +0.1: loose, boss d65 -0.15: hammer}\ngears: {s1: free}\n"})
    o = ingest.load_observation(os.path.join(y, "o.yaml"))
    out = ingest.to_process_observations(o, d)
    assert out[0]["joint"].name == "cartridge spigot in housing" and out[0]["feel"] == "press"
    c = {x["coupon"]: x for x in out[1:]}
    assert c["hole d8 +0.1"]["feel"] == "hand" and abs(c["hole d8 +0.1"]["d"] - 8.1) < 1e-9
    assert c["boss d65 -0.15"]["kind"] == "boss" and abs(c["boss d65 -0.15"]["d"] - 64.85) < 1e-9
    for bad in ("tag: b\njoints: {x: tight}\n", "joints: {}\n", "tag: b\ngears: {s1: loose}\n", "tag: b\ncoupon: {k: fine}\n"):
        open(os.path.join(y, "b.yaml"), "w").write(bad)
        try:
            ingest.load_observation(os.path.join(y, "b.yaml"))
        except ValueError:
            continue
        raise AssertionError("bad observation accepted: " + bad)
    o["joints"] = {"nope": "hand"}
    try:
        ingest.to_process_observations(o, d)
    except ValueError:
        return
    raise AssertionError("unknown joint accepted")


def test_fit_offset_coupons_shift_fit():
    """A tight -0.1 hole and a free +0.2 hole bracket the hole loss to (0, 0.2]."""
    obs = [{"coupon": "hole d8 -0.1", "kind": "hole", "d": 7.9, "offset": -0.1, "feel": "hammer"},
           {"coupon": "hole d8 +0.2", "kind": "hole", "d": 8.2, "offset": 0.2, "feel": "hand"}]
    p = pr.fit(obs, "fdm:p2s:petg")
    loss = pr.hole_loss(p, 8.0)
    assert 0 < loss <= 0.2 + 1e-6, loss
    assert pr._cost(p, obs) == 0


ROOT = os.path.join(HERE, "..", "..")
GEN = os.path.join(ROOT, "shoulder", "shoulder rev1.7", "cad", "gen_actuator_3mf.py")
STEP17 = os.path.join(ROOT, "shoulder", "shoulder rev1.7", "cad", "actuator.step")
CAD_PY = "D:/VAYN-CAD-env/venv/Scripts/python.exe" if os.path.exists("D:/VAYN-CAD-env/venv/Scripts/python.exe") else sys.executable
SIM_CLI = os.path.join(HERE, "..", "cli", "sim.py")


def _two_blocks_step(path):
    """Write a STEP of two plain, separate blocks."""
    import cadquery as cq
    from cadkit import stepio
    a = cq.Workplane().box(20, 20, 10).val()
    b = cq.Workplane().box(10, 10, 10).translate((50, 0, 0)).val()
    stepio.write([stepio.Part(0, "block a", a), stepio.Part(1, "block b", b)], path)


def test_load_spec_accepts_dict():
    """load_spec takes a dict as well as a path, with the same result."""
    import json
    raw = json.load(open(SPEC, encoding="utf-8"))
    assert load_spec(raw).stages[0].zr == 90
    assert len(load_spec(raw).joints) == len(load_spec(SPEC).joints)


def test_generator_spec_has_assembly_hints():
    """The rev 1.7 generator hook returns steps and every hint matches an ASSEMBLY label."""
    from cadkit.simbench.step_design import design_from_generator
    d = design_from_generator(GEN)
    assert d.name == "shoulder rev1.7" and len(d.steps) > 30
    hard = next(s for s in d.steps if s.label.startswith("cartridge sub-assembly from the front"))
    assert hard.aligns == 6 and hard.blind and "cartridge spigot in housing" in hard.joints
    press = next(s for s in d.steps if s.label.startswith("planet-2 pins pressed"))
    assert press.tool == "press"
    assert all(j.hole_part and j.shaft_part for j in d.joints)


def test_generator_without_hook_errors():
    """A python file with no simbench_spec() raises a clear ValueError."""
    from cadkit.simbench.step_design import design_from_generator
    try:
        design_from_generator(__file__)
    except ValueError as e:
        assert "simbench_spec" in str(e)
    else:
        raise AssertionError("expected ValueError")


def test_step_without_gears_reports_none():
    """Two plain blocks: no meshes, a note saying so, and the CLI exits 0."""
    import subprocess
    import tempfile
    from cadkit.simbench.approval import approve
    from cadkit.simbench.ledger import Store
    from cadkit.simbench.step_design import design_from_step
    with tempfile.TemporaryDirectory() as tmp:
        step = os.path.join(tmp, "blocks.step")
        _two_blocks_step(step)
        d = design_from_step(step)
        assert d.stages == []
        checks, results = approve(d, Store(os.path.join(tmp, "cal")))
        assert any("no gear meshes found" in n for n in results["notes"])
        r = subprocess.run([CAD_PY, SIM_CLI, "approve", step, "--out", os.path.join(tmp, "out"),
                            "--store", os.path.join(tmp, "cal")], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        assert "no gear meshes found" in open(os.path.join(tmp, "out", "approval.md"), encoding="utf-8").read()


def test_step_recognises_rev17_stage1():
    """actuator.step gives a 90T m0.8 ring and 36T planets meshing at 21.6 mm."""
    from cadkit.simbench.step_design import find_gears
    gears, meshes = find_gears(STEP17)
    assert any(g["z"] == 90 and g["m"] == 0.8 and g["ring"] for g in gears)
    assert any(g["z"] == 36 and g["m"] == 0.8 and not g["ring"] for g in gears)
    assert any(abs(m["centre_distance"] - 21.6) < 0.05 and {m["z1"], m["z2"]} == {90, 36} for m in meshes)


def test_approve_rev17_cli():
    """sim approve on the rev 1.7 generator writes both files; nothing is a bare PASS."""
    import json
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([CAD_PY, SIM_CLI, "approve", GEN, "--out", tmp, "--store", os.path.join(tmp, "cal")],
                           capture_output=True, text=True)
        assert r.returncode in (0, 1), r.stdout + r.stderr
        assert os.path.exists(os.path.join(tmp, "approval.md"))
        j = json.load(open(os.path.join(tmp, "approval.json"), encoding="utf-8"))
        assert j["verdict"] != "PASS"
        assert j["checks"] and all(c["verdict"] != "PASS" for c in j["checks"])
        assert all(c["basis"] in ("prior-iso", "prior") for c in j["checks"])


def test_machined_press_fit_is_press_not_hammer():
    """Rev 1.7 steel pin R7 is a press; the rev 1.6 PLA pin is still a hammer."""
    from cadkit.simbench.joints import simulate_joint
    d = load_spec(SPEC, process="cnc-iso")
    assert simulate_joint(d, _joint(d, "planet pin in rear carrier (R7)"), None).feel == "press"
    d6 = load_spec(SPEC16, process="fdm:p2s:pla")
    assert simulate_joint(d6, _joint(d6, "planet pin in rear carrier (R7)"), None).feel == "hammer"


def test_joint_without_length_is_uncertain_not_fail():
    """Interference with no engaged length is scored press and UNCERTAIN; a PLA joint with length can still FAIL."""
    from cadkit.simbench.approval import approve
    d = load_spec(SPEC, process="cnc-iso")
    checks, results = approve(d, None)
    c = next(c for c in checks if c.name == "push: cartridge dowel d4 in 4.0 slot")
    assert c.verdict == "UNCERTAIN" and not results["joints"]["cartridge dowel d4 in 4.0 slot"].force_known
    assert any("add an engaged length" in n and "cartridge dowel" in n for n in results["notes"])
    d6 = load_spec(SPEC16, process="fdm:p2s:pla")
    checks6, _ = approve(d6, None)
    pin = next(c for c in checks6 if c.name == "push: planet pin in rear carrier (R7)")
    assert pin.value == "hammer" and pin.verdict == "FAIL"


def test_overall_verdict_pass_needs_measured():
    """PASS only when every check is a measured PASS; FAIL beats UNCERTAIN beats PASS_PRIOR."""
    from cadkit.simbench.approval import overall_verdict
    from cadkit.simbench.verdict import Check

    def c(v):
        return Check("x", 0, 1, "max", 1, 0.1, "measured", v)
    assert overall_verdict([c("PASS"), c("PASS")]) == "PASS"
    assert overall_verdict([c("PASS"), c("PASS_PRIOR")]) == "PASS_PRIOR"
    assert overall_verdict([c("PASS_PRIOR"), c("UNCERTAIN")]) == "UNCERTAIN"
    assert overall_verdict([c("UNCERTAIN"), c("FAIL")]) == "FAIL"


def _toothed(z, tip, root, ring=False, h=5.0):
    """A trapezoid-tooth spur gear, or (ring) a cylinder with that profile cut inside it."""
    import math
    import cadquery as cq
    p = 2 * math.pi / z
    pts = []
    for i in range(z):
        for da, r in ((-0.30, root), (-0.15, tip), (0.15, tip), (0.30, root)):
            a = (i + da) * p
            pts.append((r * math.cos(a), r * math.sin(a)))
    prof = cq.Workplane().polyline(pts).close().extrude(h)
    return cq.Workplane().circle(20).extrude(h).cut(prof) if ring else prof


def _ring_stage_design():
    """Design from a STEP of a 24T ring, an 8T sun and three 8T planets (no ring seat, no fit codes)."""
    import math
    import tempfile
    from cadkit import stepio
    from cadkit.simbench.step_design import design_from_step
    shapes = [("ring", _toothed(24, 11.0, 13.0, ring=True).val()), ("sun", _toothed(8, 5.0, 3.0).val())]
    for k in range(3):
        a = 2.094395 * k
        shapes.append((f"planet {k}", _toothed(8, 5.0, 3.0).translate((8 * math.cos(a), 8 * math.sin(a), 0)).val()))
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "ring.step")
        stepio.write([stepio.Part(i, n, sh) for i, (n, sh) in enumerate(shapes)], path)
        return design_from_step(path)


def test_ring_without_seat_does_not_crash():
    """A recognised ring with no mating cylinder gets a stage, an assumed seat and an inferred note."""
    d = _ring_stage_design()
    assert len(d.stages) == 1 and d.stages[0].zr == 24 and d.stages[0].n == 3
    assert any("ring seat not found" in i for i in d.requirements["inferred"])


def test_step_design_never_pass_prior():
    """A STEP design has no fit codes and guessed stage tolerances: every check is prior, none PASS_PRIOR."""
    from cadkit.simbench.approval import approve
    d = _ring_stage_design()
    assert d.stages[0].steel_tol["inferred"] is True
    checks, _ = approve(d, None)
    assert checks and all(c.verdict != "PASS_PRIOR" and c.basis == "prior" for c in checks), \
        [(c.name, c.basis, c.verdict) for c in checks]


def test_iso_basis_needs_a_known_spread():
    """A machined side with an ISO code or band is prior-iso; one with neither (or a bare drawn cup) is prior."""
    from cadkit.simbench.joints import simulate_joint
    d = load_spec(SPEC, process="cnc-iso")
    for name in ("cartridge spigot in housing", "ring-1 radial dowel d3", "planet pin in rear carrier (R7)"):
        assert simulate_joint(d, _joint(d, name), None).basis == "prior-iso", name
    assert simulate_joint(d, _joint(d, "HK0810 cup in planet bore"), None).basis == "prior"
    bare = load_spec({"process": "cnc-iso", "joints": [{"name": "bare fit", "hole": 10.0, "shaft": 10.0},
                                                       {"name": "coded fit", "hole": 10.0, "shaft": 10.0,
                                                        "hole_code": "H7", "shaft_code": "g6"}]})
    assert simulate_joint(bare, _joint(bare, "bare fit"), None).basis == "prior"
    assert simulate_joint(bare, _joint(bare, "coded fit"), None).basis == "prior-iso"


def test_unknown_material_defaults_to_fdm():
    """Only steels and aluminium default to cnc-iso; any other material is an unknown printer's FDM."""
    from cadkit.simbench.design import _default_process
    for m in ("PETG-CF", "ABS", "PA", "TPU", "PLA"):
        assert _default_process(m) == f"fdm:unknown:{m.lower()}", m
    for m in ("C45", "steel", "6082-T6", "Al", "100Cr6", "42CrMo4"):
        assert _default_process(m) == "cnc-iso", m
    d = load_spec({"material": "PETG-CF", "joints": [{"name": "a", "hole": 5.0, "shaft": 5.0}]})
    assert {p.process for p in d.parts.values()} == {"fdm:unknown:petg-cf"}


def test_unknown_process_string_raises():
    """Only cnc-iso and bought are non-FDM processes; any other string is an error that names it."""
    from cadkit.simbench.joints import simulate_joint
    for bad in ("cnc", "laser:steel"):
        try:
            pr.prior(bad)
        except ValueError as e:
            assert bad in str(e)
        else:
            raise AssertionError(f"{bad} accepted")
    assert pr.prior("bought").basis == "prior-iso" and pr.prior("cnc-iso").basis == "prior-iso"
    d = load_spec({"process": "cnc", "joints": [{"name": "a", "hole": 5.0, "shaft": 5.0, "hole_code": "H7"}]})
    try:
        simulate_joint(d, d.joints[0], None)
    except ValueError as e:
        assert "cnc" in str(e)
    else:
        raise AssertionError("joint on process 'cnc' simulated")


def test_hindcast_nothing_checked_is_not_pass():
    """A case whose joints cannot be checked (no printed process) and has no gear observation passes nothing."""
    import tempfile
    from cadkit.simbench.hindcast import format_hindcast, run_hindcast
    from cadkit.simbench.ledger import Store
    with tempfile.TemporaryDirectory() as tmp:
        hc = os.path.join(tmp, "hindcast")
        os.makedirs(hc)
        with open(os.path.join(hc, "t0.yaml"), "w") as f:
            f.write("tag: T0\ndesign: body parts/sim/hindcast/shoulder-rev1.6-pla.json\nprocess: cnc-iso\n"
                    "joints:\n  ring-1 in housing: hand\nbuild_hours: 3\npeople: 1\n")
        st = Store(os.path.join(tmp, "cal"))
        r = run_hindcast(st, hc)["T0"]
        assert r["pass"] is None and r["reason"] == "nothing checked" and r["verdict"] != "PASS", r
        assert r["unchecked_joints"] == ["ring-1 in housing"], r
        assert st.params("assembly", "shoulder rev1.6 pla") is None and st.entries("process") == {}
        lines = format_hindcast({"T0": r})
    assert any("nothing checked" in ln for ln in lines) and any("ring-1 in housing" in ln for ln in lines), lines


def test_generator_process_override():
    """An observation's process overrides the generator's own cnc-iso: the rev 1.7 joints become FDM."""
    from cadkit.simbench.hindcast import load_design
    d = load_design(GEN, "fdm:p2s:pla")
    procs = {p.process for p in d.parts.values()}
    assert "fdm:p2s:pla" in procs and procs <= {"fdm:p2s:pla", "bought"}, procs


def test_press_capacity_from_requirements():
    """press_capacity_n from the design's requirements.yaml is used: 5000 N turns the ~7 kN R7 pin into hammer."""
    import tempfile
    from cadkit.simbench.approval import approve
    d = load_spec(SPEC, process="cnc-iso")
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "requirements.yaml"), "w") as f:
            f.write("press_capacity_n: 5000\n")
        checks, _ = approve(d, None, tmp)
    pin = next(c for c in checks if c.name == "push: planet pin in rear carrier (R7)")
    assert pin.value == "hammer" and pin.verdict == "FAIL", pin


def test_gear_basis_ignores_friction_and_sees_mixed_parts():
    """Friction data never changes the gear basis; a printed housing seat makes a steel stage not prior-iso."""
    from cadkit.simbench.design import Part
    from cadkit.simbench.gearstack import simulate_gears

    class Fric:
        def params(self, model, key):
            return {"coulomb_nm": 0.2} if model == "friction" else None
    d = load_spec(SPEC, process="cnc-iso")
    r = simulate_gears(d, Fric())
    assert r.basis == "prior-iso" and r.drag_nm == 0.2, r.basis
    hp = _joint(d, "ring-1 in housing").hole_part
    d.parts[hp] = Part(hp, d.parts[hp].material, "fdm:p2s:pla")
    r = simulate_gears(d, Fric())
    assert r.basis == "prior" and r.meshes[0].basis == "prior" and r.meshes[-1].basis == "prior-iso", r


def test_approval_gap_keyed_by_process():
    """A gap measured on fdm:p2s:pla is used for that process only, never for a cnc-iso design; tip stays prior."""
    import tempfile
    from cadkit.simbench.approval import approve
    from cadkit.simbench.ledger import Store
    with tempfile.TemporaryDirectory() as tmp:
        st = Store(tmp)
        for b in ("b1", "b2", "b3"):  # a gap needs at least 3 results
            st.add_pair("joints", "feel_rank@fdm:p2s:pla", 1, 1, b)
            st.add_pair("gears", "p_bind@fdm:p2s:pla", 1.0, 1.0, b)
        pla, _ = approve(load_spec(SPEC16, "fdm:p2s:pla"), st)
        steel, res = approve(load_spec(SPEC, "cnc-iso"), st)
    assert all(c.gap == 0 for c in pla if c.name.startswith(("push:", "bind:"))), [(c.name, c.gap) for c in pla]
    assert all(c.gap is None for c in steel), [(c.name, c.gap) for c in steel if c.gap is not None]
    assert any("tip clearance" in n for n in res["notes"]), res["notes"]


def test_fit_reports_records_thermal_and_play_pairs():
    """Thermal reports give peak_c@<design> pairs and backlash reports play_deg@<process>; a refit replaces them."""
    import tempfile
    import numpy as np
    from cadkit.simbench import thermal
    from cadkit.simbench.gearstack import simulate_gears
    from cadkit.simbench.hindcast import _fit_reports
    from cadkit.simbench.ledger import Store
    d = load_spec(SPEC, "cnc-iso")
    t = list(range(0, 601, 10))
    mc = [25 + 15 * (1 - np.exp(-x / 300)) for x in t]
    reports = [{"kind": "thermal_step", "time": 1, "file": "a", "body": {"t": t, "motor_c": mc, "current_a": 8.0}},
               {"kind": "backlash", "time": 2, "file": "b", "body": {"joint_deg": 0.31}}]
    with tempfile.TemporaryDirectory() as tmp:
        st = Store(tmp)
        _fit_reports(st, d, reports, [], "B1")
        th = st._pairs["thermal"][f"peak_c@{d.name}"]
        want = float(np.max(thermal.simulate_thermal(np.full(600, 8.0), 1.0, thermal.prior_thermal(), t_amb=25.0)))
        assert len(th) == 1 and abs(th[0]["predicted"] - want) < 1e-9 and th[0]["measured"] == max(mc), th
        play = st._pairs["gears"]["play_deg@cnc-iso"]
        assert len(play) == 1 and play[0]["measured"] == 0.31
        assert abs(play[0]["predicted"] - simulate_gears(d, st).output_play_deg_median) < 1e-12
        _fit_reports(st, d, reports, [], "B1")
        assert len(st._pairs["thermal"][f"peak_c@{d.name}"]) == 1 and len(st._pairs["gears"]["play_deg@cnc-iso"]) == 1


def test_assembly_measured_only_with_grade_pairs():
    """Effort per point alone never makes assembly measured; grade_rank pairs do."""
    import tempfile
    from cadkit.simbench.approval import approve
    from cadkit.simbench.ledger import Store
    d = load_spec({"name": "asm", "joints": [], "motor": {}, "assembly": [{"label": "put it in", "moves": ["a"]}]})
    with tempfile.TemporaryDirectory() as tmp:
        st = Store(tmp)
        st.set_params("assembly", "asm", {"effort_h_per_point": 0.3})
        assert approve(d, st)[0][0].basis == "prior"
        for b in ("b1", "b2", "b3"):  # a gap needs at least 3 results
            st.add_pair("assembly", "grade_rank@asm", 0, 0, b)
        c = approve(d, st)[0][0]
    assert c.basis == "measured" and c.gap == 0, c


def test_load_design_py_only_inside_repo():
    """A generator .py outside the repository is refused; a spec .json loads from anywhere."""
    import shutil
    import tempfile
    from cadkit.simbench.hindcast import load_design
    with tempfile.TemporaryDirectory() as tmp:
        py = os.path.join(tmp, "gen.py")
        with open(py, "w") as f:
            f.write("def simbench_spec():\n    return {'joints': []}\n")
        try:
            load_design(py)
        except ValueError as e:
            assert "outside" in str(e)
        else:
            raise AssertionError("generator outside the repo was run")
        assert load_design(shutil.copy(SPEC, tmp)) is not None


def test_approve_store_without_gap_method():
    """A duck-typed store with params() only gives unknown gaps instead of crashing."""
    from cadkit.simbench.approval import approve

    class ParamsOnly:
        def params(self, model, key):
            return None
    d = load_spec({"name": "g", "process": "cnc-iso", "motor": {}, "assembly": [{"label": "s", "joints": ["f"]}],
                   "joints": [{"name": "f", "hole": 10.0, "shaft": 10.0, "hole_code": "H7", "shaft_code": "g6"}]})
    checks, _ = approve(d, ParamsOnly())
    assert checks and all(c.gap is None for c in checks)


def test_judge_boundaries():
    """margin 0 never passes; margin exactly 2*gap is not PASS (strict >); min-sense PASS_PRIOR."""
    from cadkit.simbench.verdict import judge
    assert judge("x", 1.0, 1.0, "max", 0.0, "measured").verdict == "UNCERTAIN"
    assert judge("x", 1.0, 1.0, "max", None, "prior-iso").verdict == "UNCERTAIN"
    assert judge("x", 0.5, 1.0, "max", 0.25, "measured").verdict == "UNCERTAIN"
    assert judge("x", 0.25, 1.0, "max", 0.25, "measured").verdict == "PASS"
    assert judge("x", 3.0, 2.0, "min", None, "prior-iso").verdict == "PASS_PRIOR"


def test_cli_build_observe_calibrate():
    """build tags a design, observe stores a YAML, calibrate attributes a report to the tag."""
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        store, reports = os.path.join(tmp, "cal"), os.path.join(tmp, "reports")
        os.makedirs(reports)
        with open(os.path.join(reports, "20990101-000000_friction_axis0.json"), "w") as f:
            f.write('{"kind": "friction"}')
        obs = os.path.join(tmp, "obs.yaml")
        with open(obs, "w") as f:
            f.write("tag: T1\nnotes: fitted fine\n")

        def run(*a):
            r = subprocess.run([CAD_PY, SIM_CLI, *a, "--store", store], capture_output=True, text=True)
            assert r.returncode == 0, r.stdout + r.stderr
            return r.stdout
        assert "tagged build T1" in run("build", "x.json", "--tag", "T1", "--axis", "0")
        assert "stored observation for build T1" in run("observe", obs)
        out = run("calibrate", "--reports", reports)
        assert "1 reports, 1 builds with data" in out and "hindcast" not in out, out  # no hindcast folder beside this store
        import json
        assert json.load(open(os.path.join(store, "builds.json")))[0]["tag"] == "T1"
        assert json.load(open(os.path.join(store, "params.json")))["observation"]["T1"]["tag"] == "T1"


HINDCAST = os.path.join(HERE, "..", "..", "sim", "hindcast")
_HC = {}


def _hindcast():
    """run_hindcast on a temp store, computed once for the tests below; returns (result, stored effort params)."""
    if not _HC:
        import tempfile
        from cadkit.simbench.hindcast import run_hindcast
        from cadkit.simbench.ledger import Store
        with tempfile.TemporaryDirectory() as tmp:
            st = Store(tmp)
            st.set_params("assembly", "shoulder rev1.6 pla", {"effort_h_per_point": 1.0})  # stale: must be dropped
            _HC["r"] = run_hindcast(st, HINDCAST)
            _HC["effort"] = st.params("assembly", "shoulder rev1.6 pla")
    return _HC["r"], _HC["effort"]


def test_hindcast_rev16_reports_honestly():
    """The rev 1.6 hindcast scores all 10 observed joints and both gear stages, and only passes at >= 90 %.

    The acceptance itself (>= 0.90 leave-one-out) lives in `sim calibrate`, which exits 1 while it fails;
    this test checks the hindcast measures and reports it correctly, whatever the current match rate.
    """
    r = _hindcast()[0]["shoulder-rev1.6-pla"]
    assert sum(sum(row.values()) for row in r["confusion"].values()) == 10, r["confusion"]
    assert r["gears_match"] is True, r["gears"]
    assert (r["pass"] is True) == (r["match_rate"] >= 0.9)
    assert r["verdict"] == ("PASS" if r["pass"] else "FAIL")


def test_hindcast_rev16_effort_calibrated_not_validated():
    """Effort per point is computed from the one timed build, never called validated, and withheld while the case fails."""
    r, stored = _hindcast()
    r = r["shoulder-rev1.6-pla"]
    assert r["effort_h_per_point"] > 0
    assert r["effort_status"] == "calibrated, not validated (1 build), withheld from the store"
    assert stored is None


def test_hindcast_rev14_consistent_never_pass():
    """Rev 1.4 PETG-CF gears ran freely: a flank of its own explains that, which is CONSISTENT, never a pass."""
    r = _hindcast()[0]["shoulder-rev1.4-print"]
    assert r["gears_match"] is True and r["gears_status"] == "consistent, not validated"
    assert all(s == "free" for s in r["gears"].values()), r["gears"]
    assert r["match_rate"] is None and r["pass"] is None and r["verdict"] == "CONSISTENT (not validated)"
    assert all(b > 0.5 for b in r["p_bind"].values()), r["p_bind"]  # the bench's own params still say tight


def test_fit_process_with_joints_recovers_feels():
    """The force-aware fit reproduces feels made by known params on rev 1.6 joints (cost 0)."""
    from dataclasses import replace
    from cadkit.simbench.hindcast import fit_process_with_joints, predict_feels
    d = load_spec(SPEC16, process="fdm:p2s:pla")
    truth = replace(pr.prior("fdm:p2s:pla"), a=0.15, hand_n=300.0)
    joints = [j for j in d.joints if j.length and j.hub_od]
    obs = [{"joint": j, "feel": f} for j, f in zip(joints, predict_feels(d, joints, truth, "fdm:p2s:pla", n=600))]
    p = fit_process_with_joints(d, obs, "fdm:p2s:pla", n=600)
    assert p.basis == "measured"
    assert predict_feels(d, joints, p, "fdm:p2s:pla", n=600) == [o["feel"] for o in obs]


def test_cli_calibrate_fits_observation():
    """calibrate without a reports folder: a failing hindcast exits 1, withholds the process params, keeps the ledger."""
    import json
    import shutil
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        store, hc = os.path.join(tmp, "cal"), os.path.join(tmp, "hindcast")
        os.makedirs(hc)
        shutil.copy(os.path.join(HINDCAST, "shoulder-rev1.6-pla.yaml"), hc)  # its design: key still points at the repo spec

        def run(*a):
            return subprocess.run([CAD_PY, SIM_CLI, *a, "--store", store], capture_output=True, text=True,
                                  cwd=os.path.join(HERE, "..", "..", ".."))
        r = run("observe", os.path.join(hc, "shoulder-rev1.6-pla.yaml"))
        assert r.returncode == 0, r.stdout + r.stderr
        r = run("calibrate")
        assert r.returncode == 1, r.stdout + r.stderr
        assert "hindcast shoulder-rev1.6-pla: FAIL" in r.stdout and "process params withheld" in r.stdout, r.stdout
        params = json.load(open(os.path.join(store, "params.json")))
        assert "process" not in params and "assembly" not in params, params
        assert "effort withheld: hindcast 0.40 < 0.90" in r.stdout, r.stdout
        ledger = json.load(open(os.path.join(store, "ledger.json")))
        assert len(ledger["joints"]["feel_rank@fdm:p2s:pla"]) == 10 and len(ledger["gears"]["p_bind@fdm:p2s:pla"]) == 2


def main():
    """Run every test_* function; exit 1 if any fail."""
    bad = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok", name)
            except Exception:
                bad += 1
                print("FAIL", name)
                traceback.print_exc()
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
