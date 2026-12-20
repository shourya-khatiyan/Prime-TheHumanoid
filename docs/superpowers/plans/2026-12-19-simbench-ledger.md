# SDD ledger — plan: docs/superpowers/plans/2026-12-19-simbench.md

Spec: docs/superpowers/specs/2026-12-19-design-approval-sim-design.md (reachable, binding).
Worktree: F:/Projects/Prime-TheHumanoid/.claude/worktrees/simbench, branch `simbench` (from shoulder-rev1.7-metal @5ab7498, spec+plan committed @40316f2).
Python: D:/VAYN-CAD-env/venv/Scripts/python.exe ($py). Baseline smoke.py: 17 ok, 0 FAIL.

## Pre-flight scan

| Pair / task | Produces vs consumes | Finding |
|---|---|---|
| T1 → T2..T11 | `Design`, `Joint`, `load_spec` | Existing spec JSONs have no `parts`, `motor`, `duty`, `assembly`. T1 must default them. |
| T2 ↔ T8 | `params_for(process, store)` uses Store (built in T8, later) | Order conflict |
| T2 ↔ T9/T11 | `fit(observations, process)` vs observation YAML | The observation shape is not pinned |
| T3/T4/T5 ↔ T11 | Tests use the "rev 1.6 PLA spec, see Task 11", which T11 creates later | Order conflict |
| T5 ↔ T1/T11 | Needs rev 1.6 assembly steps; the rev 1.6 spec has none | Order conflict |
| T1 ↔ T8 | `limits_default.yaml` (T1) keys vs `load_limits` and the test key `output_play_deg`, `winding_fail_c` (T8) | Key names not pinned in T1 |
| T6 ↔ cadkit.motor | Plan says motor "LA8308"; the toolkit key is `LA8308-KV90` | Name mismatch |
| T10 ↔ rev1.7 pack | Moves `mating_cylinders` into `features`; the pack must import it | OK; the pack re-run is in T10 Step 3 |
| T1 self | Step 6 `git switch -c simbench` | Already on `simbench` (worktree) |
| T2..T11 self | Each task's test matches its code; files created match files touched | OK |
| Spec path | Spec cites `arm/arm rev2/cad/mass.txt`; this branch has `body parts/arm/cad/mass.txt` (the rename is only staged in the main checkout) | T6 reads `body parts/sim/arm.xml` only; no conflict |

## Rulings

- Ruling: `load_spec(path, process=None)`. When `parts` is absent, each joint side's process is `"bought"` if flagged bought, else `process` if given, else derived from the material (steel or aluminium → `cnc-iso`, PLA/PETG → `fdm:unknown:<mat>`). `motor` defaults to `{"name": "LA8308-KV90", "ratio": 30, "efficiency": 0.9}`, `duty` to `{"kind": "default-arm"}`, and `assembly` to `[]` — because the existing spec files must load unchanged — costs: a wrong default process if the spec omits materials.
- Ruling: every model takes `store` duck-typed (any object with `params(model, key) -> dict | None`, or `None` = prior only). T2–T7 tests use `None` or a stub; T8's `Store` implements the method — because T8 comes after T2 — costs nothing if T8 keeps that signature.
- Ruling: `fit(observations: list[dict], process)`, where each item is `{"joint": Joint, "feel": "hand"|"press"|"hammer"}` or `{"coupon": str, "d": float, "feel": str}`. T9's `load_observation` and T11 produce this shape — because the plan leaves the shape open — costs a rename later if wrong.
- Ruling: T3/T4 tests build rev 1.6 PLA as `load_spec("body parts/shoulder/shoulder rev1.6/print-feedback/gear_fit_spec.json", process="fdm:p2s:pla")` (the steel overrides are ignored for FDM). T5's test builds a minimal inline `Design` with a cartridge `Step(aligns=6, blind=True, joints=["cartridge spigot in housing", "cartridge dowel d4 in 4.0 slot"], tool="")`. T11 still creates the full hindcast JSON — because the T11 files don't exist yet — costs nothing.
- Ruling: `limits_default.yaml` keys:
  - `push_printed: hand`;
  - `push_bought: press`;
  - `output_play_deg: 0.3`;
  - `bind_prob: 0.001`;
  - `tip_clearance_min: 0.0`;
  - `winding_warn_c: 80`;
  - `winding_fail_c: 100`;
  - `step_grade_max: hard`.

  Because T8's test uses the first two numeric names — costs nothing.
- Ruling: the motor key is `LA8308-KV90` (cadkit.motor), j_rotor = 0.150 × 0.043² — because that's the existing toolkit name — costs nothing.
- Ruling: T1 skips `git switch -c simbench` (already on the branch); commits use `git commit -- <paths>` anyway.

## Tasks
Task 1: dispatched (base 40316f2, implementer a4da254)
SCA (controller): mujoco 4.2.0 (DeepMind, Apache-2.0). No CVE or GHSA found; the only scanner entry is a race-condition fix in 2.3.4 (Safety PVE-2023-59731); Snyk shows 0 vulnerabilities. The GitHub Security tab was not viewed directly.
Ruling: the rev 1.7 spec's top-level "material" is PLA (copied from rev 1.6), so later tests and the T10 generator hook load rev 1.7 with process="cnc-iso" — because the spec file's material only governs printed runs — costs: a test that forgets the argument gets FDM priors for steel.
Ruling: MuJoCo 4.2.0 accepted over the 3.15 named in the spec — latest release, same MJCF; T6's static-hold test is the check — costs: an API change found in T6.
Task 1: complete (commits 40316f2..ce0e7d1, review clean). The reviewer's ⚠️ items are closed: the advisory check was done by the controller (see SCA), the MuJoCo version was verified by the controller, and the skipped RED run is noted as a process deviation.
Minor (for the final review): `_default_process` maps any unknown material (ABS, PLA+) to cnc-iso silently; the substring "pin" matches "pinion"; a malformed spec raises a raw TypeError; tests are thin on bought/kind/defaults.
Task 2: dispatched (base ce0e7d1, implementer ad239d7)
Ruling: process.fit leaves e_eff and hand_n at the prior (its private clearance predictor cannot see force). Task 11's calibration must refit them through Task 3's simulate_joint (force-aware) — because only the joint model knows push force — costs: hindcast feel classes stay prior-driven until T11.
Task 2: minor (deferred): prior() gives any non-fdm key (typo, "sla:...") prior-iso zero deviation; restrict to cnc-iso and bought.
Task 2: minor (deferred): Nelder-Mead after the grid is mostly a no-op on a piecewise-constant cost (plan-mandated); document that the grid result is what fit returns.
Task 2: minor (deferred): a partial store dict raises a bare KeyError; hole_loss(d=0) divides by zero.
Task 2: minor (deferred): sample() untested; the fit test never produces "hammer"; use_foot is never exercised.
Task 2: fix round 1/5 dispatched: fit labels empty or unusable data "measured"; coupon "feel" without "measured" is silently ignored.
Task 2: fix round 1/5 (2 addressed, 0 open; commits fc9f4d1..79ab9a7)
Task 2: minor (deferred): an overlong docstring line in fit
Task 2: complete (commits ce0e7d1..79ab9a7, review clean after round 1)
Task 3: dispatched (base 79ab9a7, implementer a7db10d)
Note (for T5/T8 and the final review): temperature-assisted fits (ring-1 K6 into a warm housing) are not modelled; the joint model judges them cold.
Task 3: the reviewer's ⚠️ items are closed: gearcheck.deviation returns (0.0, 0.0) with no code or band (controller wrote it); the missing mu falls back to the ruled default.
Task 3: minor (deferred): push_n_q999 annotation should be float|None; a redundant material expression (joints.py:33-34); a bought bearing in PLA gets mu 0.3; comment p_hammer = hammer & ~hand; no tests for a measured store, a joint with no length, or c_entry on a bed-face joint.
Task 3: complete (commits 79ab9a7..eb10866, review clean)
Task 4: dispatched (base eb10866, implementer a5a2ed7)
Ruling: Task 4's one-token edit to gearcheck.mesh() (lock = (j <= 0) | (c <= 0)) is accepted — it lets the Monte Carlo reuse the shared formulas instead of copying them; scalar behaviour and smoke.py are unchanged — costs: a numpy bool where a Python bool was returned (both are truthy, and gear_check sums them).
Ruling: ring press shrink is one value per design (-c_median of the ring joint) — JointResult exposes no samples — costs: understates the spread on interference-fitted rings.
Task 4: the reviewer's ⚠️ items are closed: the gearcheck.mesh edit was verified by the controller (lock line only); store.params returns None when there is no data (the T8 Store contract, per ruling).
Task 4: minor (deferred, for the final review): one planet is modelled per stage, its two meshes drawn independently (no worst-of-n planets) — mildly optimistic p_bind; a cnc-iso design with measured friction stays "prior"; the measured path is untested; drag_nm should be Optional; output-play q999 is negative for locked designs.
Task 4: complete (commits eb10866..bab96d7, review clean)
Task 5: dispatched (base bab96d7, implementer a3a1e7e)
Task 5: minor (deferred): weights keys are not validated (a typo is ignored); an unknown feel raises a bare KeyError; no boundary-grade tests; empty steps gives hardest "" (untested).
Task 5: complete (commits bab96d7..23c86cb, review clean; controller re-ran 14/14 ok)
Ruling: the default duty cycle (spec §3b, "hand payload" unspecified) is payload 0.5 kg at the hand (design.duty["payload_kg"] overrides). One period: elbow straight; hold the shoulder forward-horizontal (q = -pi/2) 1.0 s; 180 deg move to q = +pi/2 in 0.25 s (minimum-jerk); hold 1.0 s; move back in 0.25 s. Repeated for 30 min — because check_arm.py has no fixed payload and the spec names "180 deg in 0.25 s" — costs: the thermal verdict scales with this guess until the user sets a payload.
Ruling: the actuator torque limit in the dynamics is the motor's (i_peak × Kt × ratio × efficiency), not arm.xml's 10 N·m printed-arm limit — the bench judges the actuator; arm strength is phase 2 — costs: none for v1.
Task 6: dispatched (base 23c86cb)
Ruling (spec defect, controller's error): the default duty was mis-specified as "180 deg move in 0.25 s". check_arm.py ALPHA = 12.57 rad/s² means 180 deg/s reached in 0.25 s. Corrected in the spec and plan (commit above). The new default period: hold -pi/2 1.0 s; trapezoid move to +pi/2 with a = 12.57 rad/s² and v_max = pi rad/s (0.25 s accel, 0.75 s cruise, 0.25 s decel); hold 1.0 s; move back the same way (period 4.5 s) — because the old duty saturated the motor at 40 A through the reflected inertia (0.25 kg·m²), an artefact of the spec error, not the design — costs: none; it matches the source.
Task 6: implementer resumed with the duty correction before review.
Task 6: the reviewer's ⚠️ items are closed: viscous_nm_per_turn_s matches the odrive friction report key (characterize.py:65, seen by the controller); the payload body was checked by the reviewer at arm.xml:23; the controller re-ran the tests.
Task 6: minor (deferred): lash_reversal returns silently if the stop is not reached; the friction path is untested (stub store); one tiled period includes the start-up transient; the duty profile has thin assertions (speed/endpoint); untuned KP/KD and an inline elbow PD.
Task 6: complete (commits 23c86cb..f3c4087 incl. the controller docs fix 0dfe890, review clean)
Task 7: dispatched (base f3c4087)
Task 7: the implementer skipped the RED run (process deviation; the module was new, so the tests would have failed on import).
Task 7: minor (deferred): fit.rejected is added after construction (declare it as a field); `if not mc` fails on numpy arrays; np.interp clamps samples before 0.5 s; the last short block is advanced by the full h; no guard in continuous_torque for t_limit <= 25; no tests for a length mismatch or the ambient_c default.
Task 7: fix round 1/5 dispatched: explicit Euler at 0.5 s is unstable for small c_w·r_wh in fit bounds and user params (thermal.py:35-45, :59, :98).
Task 7: fix round 1/5 (2 addressed, 0 open; commits c9574fd..ac95682)
Task 7: complete (commits f3c4087..ac95682, review clean after round 1; controller re-ran the tests)
Ruling (T8): Store(root) exposes params/set_params/add_pair/gap/save plus `builds: list[dict]` persisted to builds.json (T9 uses it). params() returns None when absent (the duck-type contract used by T2–T7). judge: margin = limit − value for sense "max", value − limit for "min"; FAIL if margin < 0; PASS only if basis == "measured" and gap is not None and margin > 2·gap; PASS_PRIOR if basis == "prior-iso" and margin > 0; else UNCERTAIN. Design has no source path, so load_limits(design, design_dir=None) reads design_dir/requirements.yaml when given — costs: callers must pass the folder.
Task 8: dispatched (base ac95682)
Task 8: minor (deferred): `sense` is not validated (a typo flips the sign); an unknown class gives a bare KeyError; save() is not atomic; test gaps at margin = 0 / = 2·gap, min PASS_PRIOR, the requirements layer alone.
Task 8: FINAL-REVIEW FLAG: a measured basis with 1 exact-match pair gives gap 0, so any margin > 0 passes — the spec rule as written; small-n confidence is thin (consider requiring ≥ 2 pairs, or flagging small n in the report).
Task 8: complete (commits ac95682..8a6a7bc, review clean; controller re-ran 28/28)
Ruling (cross-task, T2 defect found while planning T9): process._cost scores a coupon as clearance = −hole_loss(d), ignoring the coupon's drawn offset (fit_coupon 51.3: Ø8/Ø12 holes drawn at −0.1/0/+0.1/+0.2 holding a nominal gauge). T9 adds an "offset" key to coupon observations and amends process._cost to clearance = offset − hole_loss(d), where d is the drawn hole size — because otherwise coupon feels calibrate the wrong quantity — costs: a one-line change in process.py inside T9's diff, reviewed with T9.
Task 9: dispatched (base 8a6a7bc)
Task 9: minor (deferred): body["axis"] not coerced to int (a string axis never matches); a signed offset is required in coupon keys ("hole d8 0" raises); `tag: 0` rejected; no test for a malformed coupon key in to_process_observations; temp dirs not cleaned; a loose (0, 0.2] fit bracket and an untested boss branch.
Task 9: NOTE for T10/T11: read_reports returns (reports, log); each report {kind, axis, time, body, file}.
Task 9: complete (commits 8a6a7bc..a49735a, review clean; controller re-ran 32/32)
Task 10: dispatched (base a49735a), rulings in task-10-rulings.md
Ruling (T3 model defect found in T10 integration): the joint feel threshold "hammer > 3 × hand_n" is for hand assembly of printed parts. For joints where both sides are cnc-iso or bought (machined press fits), the classes become: hand ≤ hand_n; press ≤ press_capacity_n (a new limit key, default 20000 N — a bench arbor press); hammer above that. With it, rev 1.7's intentional R7/N6/j5/K6 press fits read "press" and meet push_bought = press — because the user's limit says "press tool allowed, never hammer" for bearings, pins and dowels, and a 7 kN arbor press is a press tool — costs: a wrong press capacity misclassifies; it is in limits_default.yaml and overridable. Fixed in the T10 fix round (joints.py plus limits_default.yaml), with a test.
Ruling: gen_milling_pack.py hard-codes the main checkout's cad-tools path in sys.path; resolve it relative to the file instead (in the T10 fix round) — because the worktree import otherwise silently uses the main checkout's cadkit — costs: none.
Task 10: minor (deferred): an unused DEFAULT_MOTOR import; design_from_generator does not register the module in sys.modules; the O(n²) joint search (~72 s, acceptable).
Task 10: smoke.py --cad cannot run in the worktree (the hip STEP is not in git) — the brief step is unmet for an environment reason; the controller will run it in the main checkout after the merge.
Ruling: the overall verdict must be "PASS" only when every check is a measured PASS; any PASS_PRIOR (with no FAIL or UNCERTAIN) gives "PASS_PRIOR" — because the spec forbids a bare PASS from unmeasured models — costs: none. Joins the fix round.
Ruling: the tautological assert at simbench_test.py:446 (`A == B or name`) is fixed in the fix round — a test that asserts nothing is a defect.
Task 10: fix round 1/5 dispatched: (1) ring-seat fallback ValueError (step_design.py:292-299) plus a test; (2) machined press-fit threshold (press_capacity_n) per ruling; (3) pack sys.path file-relative; (4) tests for sim build/observe/calibrate; (5) overall-verdict PASS_PRIOR ruling; (6) the tautological assert.
Ruling (conflicts with plan T3 text "hammer when … interference with no length"; the spec governs): a joint with interference but no engaged length has an unknown force. Its push check is UNCERTAIN with the note "add an engaged length to judge", never FAIL; in assembly scoring such a joint counts as "press" with that reason — because the spec says FAIL only when the prediction crosses the limit, and here there is no prediction — costs: a real hammer fit without a length is reported UNCERTAIN, not FAIL (the note asks for the data). Added to T10 fix round 1 as item 7.
Finding (kept, not tuned): rev 1.7 step "cartridge sub-assembly from the front: sun-2 finds planet-2" grades "blocked" (6 alignments + blind) on uncalibrated prior weights. It is the step the earlier review called hardest. T11 fits the weights; report it to the user as a design finding.
Task 10: fix round 1/5 (7 addressed, 0 open; commits a2648d2..25da3f7)
Task 10: minor (deferred): the no-length reason says "scored as press" even when feel comes out "hand"; load_limits is re-read on every simulate_joint call.
Task 10: complete (commits a49735a..25da3f7, review clean after round 1; controller re-ran 43/43)
Ruling (T11): with one real build, "effort within ±50 %" cannot be validated — fitting effort_h_per_point to rev 1.6 and checking it on rev 1.6 is circular. Report it as "calibrated, not validated (1 build)", not as passed; acceptance is then judged on the joint feel match (leave-one-out) and the gear states only. The rev 1.4 gear check is likewise circular (its flank is fitted to its own "free") and is reported as "consistent", not as validation.
Task 11: dispatched (base 25da3f7), rulings in task-11-rulings.md
Task 11: implementer DONE_WITH_CONCERNS. Hindcast rev 1.6 leave-one-out match 0.40 (4/10) vs 0.90 — acceptance NOT met, threshold unchanged. Gears match (both tight). Effort 0.266 h/point, "calibrated, not validated". Rev 1.4 is consistent only with flank 0–0.01. Structural cause: the elephant foot does not enter feel; plug (+0.6 clearance) hammer vs ring-1 (line-to-line) hand cannot both be fitted; the HK bore is as tight as the Ø8 bores through the 8/d term; the no-length dowel can never be hammer.
Ruling: revert commit 69b7e55 (the real calibration store with fdm:p2s:pla params "measured" at their bounds, 6/10 in-sample). A fit that fails its own acceptance must not be labelled measured; the store stays empty, so approvals keep basis "prior" — costs: none for honesty; P2S approvals stay UNCERTAIN until the model passes.
Ruling: the acceptance test stays in the suite with the 0.90 threshold unchanged (red is the honest state); it is reported to the user as the finding. `sim calibrate` must exit non-zero when the hindcast fails — added to the fix round.
Task 11 review: leave-one-out verified leak-free; 4/10 confirmed as a structural model cap (in-sample ≤ 6/10, ≤ 7/10 with wider a): plug +0.6 clearance can never jam; the no-length dowel can never be hammer; the spigot/ring-1 push ratio ≤ ~1.6 < 3; the HK cup / Ø8 pin ratio ≤ ~1.2.
Task 11: minor (deferred): LOO fits with n=600 but predicts with n=4000; the 61813 hub miss is due to od fixed at the prior (a fit choice) — say so in the README; the suite takes ~3 min (the hindcast runs in 4 tests).
Task 11: fix round 1/5 dispatched: (1) calibrate exit != 0 on hindcast failure + tests updated; (2) a failing case does not store process params (logged as withheld); (3) revert the 69b7e55 store; (4) rev 1.4 CONSISTENT (not validated), not PASS; (5) README lines citing the store rewritten; gear model "1 of 2" stated.
Ruling: calibrate exits 1 when any case's pass is False; a CONSISTENT case (pass None) is informational and does not force exit 1 — because a case with no joint data could otherwise never let calibrate succeed — costs: none while rev 1.6 fails.
Ruling: effort_h_per_point is withheld on a failing case too (it flips assembly basis to "measured" from an unvalidated value). Added to fix round 1 as item 6.
Task 11: fix round 1/5 (6 addressed, 0 open; commits 69b7e55..07284a6 incl. the revert 799bf4a)
Task 11: minor (deferred): drop_params mutates the live dict (works); _why wording when match_rate is None.
Task 11: complete (commits 25da3f7..07284a6, review clean after round 1; controller full-suite run: 47 ok, 1 FAIL = test_hindcast_rev16, the acceptance finding, red by design)
ALL TASKS COMPLETE -> final review.
FINAL REVIEW: ready with fixes. Critical 1 (STEP/no-tolerance -> PASS_PRIOR); Important 2–7 (unknown process -> machined; vacuous hindcast pass; generator process override; press_capacity_n per design ignored; gear basis mixing; gap ledger incomplete and global); Minor 8–11.
Ruling: the FINAL-REVIEW FLAG (1 exact pair -> gap 0 -> any positive margin passes) stays per the approved spec in code; it is surfaced to the user as a decision (minimum n or a resolution floor) — because it changes approved spec semantics — costs: until decided, one lucky exact match can give a measured PASS.
Ruling: tip clearance cannot be measured on a bench (no report gives it), so tip checks stay prior by design — documented; play_deg pairs come from odrive backlash reports (joint_deg) and peak_c pairs from thermal reports.
Final fix wave dispatched (one subagent, the complete list).
Final fix wave: commits 07284a6..1b22039 (76a3d64, 02dd5bf, 88faa04, 1b22039). Suite 61 ok, 1 FAIL (acceptance, red by design). Rev 1.7 approve: 13 PASS_PRIOR, 48 UNCERTAIN, 1 FAIL (blocked cartridge step), 0 PASS. calibrate exits 1, no params, ledger process-keyed.
Parked — the controller's fix-list wording sent titanium, bronze and brass (cadkit.materials metals) to fdm:unknown — Ruling: real but nothing downstream uses them; it only errs toward prior/UNCERTAIN; fix later by mapping every metal in cadkit.materials to cnc-iso — costs: a titanium or bronze design is judged as printed until fixed.
Parked — the rev 1.7 HK0810 cup joint is now "prior" (its bought cup side has no ISO code or band) — Ruling: correct per the honesty rule; add the HK0810 OD band to the spec to restore prior-iso — costs: one UNCERTAIN check.
Parked — a design .py outside the repo now stops sim calibrate (raises) instead of skipping that build — Ruling: acceptable fail-loud behaviour for a local tool — costs: one bad observation blocks calibration until fixed.
Final re-review: all findings addressed, no new Critical/Important.
Parked — hindcast.evaluate fits a .json design under the design's own process when it differs from the observation's (params and pairs keyed there) — Ruling: minor; normal loads pass the override — costs: a mis-keyed fit for .json specs that list their own parts.
Parked — gearstack reads only the ring joint's parts (printed sun/planets don't affect the basis or flank) — Ruling: matches the stated minimum; extend when a spec names printed gears — costs: a mixed gear set with a steel ring and printed planets reads prior-iso.
