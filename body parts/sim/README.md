# simbench: approve a design before you build it

simbench is a headless design-approval simulator. It reads a design (spec JSON, generator or STEP), runs
the joint, gear, assembly, duty-cycle (MuJoCo) and winding-temperature models, and judges every result
against limits. It never opens a window. The models learn from your real builds: odrive reports and a short
observation file after each build. The hindcast suite re-runs past builds to show how far the bench can be
trusted.

The library is `body parts/cad-tools/cadkit/simbench/`. The command is `body parts/cad-tools/cli/sim.py`.
Run it with the CAD env python (CadQuery, OCP and MuJoCo are installed there):

```powershell
$py = "D:/VAYN-CAD-env/venv/Scripts/python.exe"
```

## The four commands

Run them from the repo root.

```powershell
& $py "body parts/cad-tools/cli/sim.py" approve "body parts/shoulder/shoulder rev1.7/cad/gen_actuator_3mf.py" --out approval/
& $py "body parts/cad-tools/cli/sim.py" build <design> --tag R17-A --axis 0
& $py "body parts/cad-tools/cli/sim.py" observe observation.yaml
& $py "body parts/cad-tools/cli/sim.py" calibrate [--reports DIR]
```

- **approve** takes a spec `.json`, a generator `.py` with `simbench_spec()`, or a `.step` (with
  `--spec x.yaml` for process, parts, motor and duty). It writes `approval.md` and `approval.json`. It exits 1
  when any check FAILs, so it can gate an export.
- **build** records "this design was just built and sits on odrive axis N". odrive reports that arrive
  afterwards on that axis belong to this build.
- **observe** stores a post-build observation YAML (see below) under its tag.
- **calibrate** reads the odrive reports (default `calibration/reports/`; without the folder it fits the
  observations alone). It refits the models, rewrites the gap ledger, saves the store and prints the hindcast.
  It exits 1 when any hindcast case FAILs (pass False); a CONSISTENT (not validated) case neither passes nor
  fails and does not force exit 1. It takes one to three minutes.

All store commands take `--store DIR`. The default store is `body parts/sim/calibration/`.

## Calibration flow

1. Approve the design: `sim approve`.
2. Build it, put it on the bench, and tag it: `sim build <design> --tag T --axis 0`.
3. Run the odrive jobs (friction, thermal, backlash). Their reports go to `calibration/reports/` with a
   `YYYYMMDD-HHMMSS_` name prefix.
4. Write an observation YAML and store it: `sim observe obs.yaml`.

   ```yaml
   tag: T                              # same tag as sim build
   design: body parts/sim/hindcast/x.json  # optional; else the design of build T
   process: fdm:p2s:pla                # the printer and material the printed parts came from
   joints: {"planet pin in rear carrier (R7)": hammer, "ring-1 in housing": hand}   # hand | press | hammer
   gears: {stage 1: tight, stage 2: free}                                          # free | tight
   build_hours: 5
   people: 3
   coupon: {"hole d8 +0.1": press}     # optional calibration coupon readings
   notes: anything else
   ```

   Joint names must be the spec's joint names.
5. `sim calibrate`. For every stored observation it:
   - fits the printed-part params `a`, `b`, `e_eff` and `hand_n` of that process so the force-aware joint
     model reproduces the observed feels (`foot` and `od` are not fitted). The fit is stored as
     `params.json` → `process` → `<process>` **only when that build's own leave-one-out hindcast passes**;
     from then on every design printed with that process uses it with basis "measured". When the hindcast
     fails, calibrate prints "process params withheld" and that process stays on its prior;
   - writes ledger pairs: each joint's feel rank (0 hand, 1 press, 2 hammer) as predicted by a fit **without
     that joint** (leave-one-out) against the observed rank (`joints` → `feel_rank@<process>`), and each gear
     stage's binding probability against the observation (1 tight, 0 free; `gears` → `p_bind@<ring process>`).
     The gap of a model is unknown below 3 pairs (no measured PASS from luck), the largest error with 3–4 pairs,
     else the 95th percentile. Running calibrate again
     replaces a build's pairs instead of adding them twice;
   - fits the thermal model from `thermal_*` reports and stores friction from `friction` reports, under the
     design name. Each thermal report also gives a pair `thermal` → `peak_c@<design>` (the peak predicted for
     its constant current over its duration with the params held before the refit, against its highest
     `motor_c`), and each `backlash` report a pair `gears` → `play_deg@<ring process>` (predicted median output
     play against `joint_deg`). Friction never changes a basis; it only fills the drag figure;
   - re-runs the hindcast suite and prints it. A case that compares nothing (its joints cannot be checked
     because the design has no printed process, and no observed gear stage is in the design) is
     `NOTHING CHECKED`: it neither passes nor fails, stores nothing, and lists the unchecked joints.

Gaps never cross processes: approve looks a gap up under the same `@<process>` (or `@<design>`) key as the
check, so a PLA ledger never vouches for a steel part. Tip clearance has no bench measurement, so its checks
stay on the prior (a "measured" gear basis is reported as "prior" for them). The assembly basis becomes
"measured" only from `assembly` → `grade_rank@<design>` pairs, which no step produces yet; a stored effort per
point alone does not change it.

The store has three files: `params.json` (stored observations, plus fitted process params and effort per
point only from builds whose hindcast passed), `ledger.json` (the predicted/measured pairs) and `builds.json` (build tags).

## approval.json fields

| field | meaning |
|---|---|
| `design` | design name |
| `generated` | local time of the run |
| `verdict` | overall: `FAIL` if any check fails, else `UNCERTAIN` if any is uncertain, else `PASS` when every check is a measured PASS, else `PASS_PRIOR` |
| `checks[]` | one row per check, fields below |
| `checks[].name` | `push: <joint>`, `bind: <stage> <mesh>`, `tip: <stage> <mesh>`, `output play`, `step: <label>` or `winding temperature` |
| `checks[].value` | the predicted value: a feel class (hand, press, hammer) at 99.9 % coverage, a probability, mm, degrees, a step grade (easy, moderate, hard, blocked) or °C |
| `checks[].limit` / `sense` | the limit from `limits_default.yaml`, overridden by the design's `requirements` and a `requirements.yaml` beside it; `max` means stay below, `min` stay above |
| `checks[].margin` | distance from value to limit, in the value's units (class steps for classes) |
| `checks[].gap` | the model's error from the ledger; `null` means no real data yet |
| `checks[].basis` | `measured` (fitted to your builds), `prior` (assumed values) or `prior-iso` (ISO band of a machined or bought part; a side with no ISO code or band, a STEP-derived joint, or a stage with guessed tolerances is `prior`) |
| `checks[].verdict` | `PASS` (measured, margin above twice the gap), `PASS_PRIOR` (passes on an ISO prior), `UNCERTAIN` or `FAIL` (the prediction itself crosses the limit) |
| `checks[].group` | `push`, `gears`, `assembly` or `thermal` |
| `results_summary.joints` | per joint: feel, clearance at the 0.1 % quantile (mm, negative = interference), push force at 99.9 % (N), basis |
| `results_summary.gears` | output play (median and 99.9 %, degrees), drag (N·m, null without friction data), basis, and per mesh `p_bind` and tip clearance |
| `results_summary.assembly` | total effort points, the hardest step, and each step's grade |
| `results_summary.duty` | peak and RMS output torque of the duty cycle (N·m) |
| `results_summary.thermal` | winding peak (°C), warning flag, basis, continuous torque (N·m) |
| `inferred` | what was guessed (STEP inputs) |
| `notes` | what was not checked, and why |

## Hindcast (the bench's acceptance test)

`body parts/sim/hindcast/` holds past builds: an observation YAML each, with a `design:` key pointing at the
spec. `cadkit.simbench.hindcast.run_hindcast(store)` re-runs the cases in the `hindcast` folder beside the
store. The acceptance is `sim calibrate`: it prints the result and exits 1 while any case fails (the unit test
suite only checks that the hindcast measures and reports correctly). A case is PASS when at least 90 % of joint
feels match leave-one-out and the gear states match, else FAIL. The 90 % is never lowered to make a case
pass. A case that can only be explained by something fitted to itself is CONSISTENT (not validated), which
is never counted as a pass.

- `shoulder-rev1.6-pla`: the rev 1.6 PLA print on the Bambu P2S (2026-12-19). 10 joints, both stages tight,
  5 h with 3 people. Its spec (`shoulder-rev1.6-pla.json`) is the rev 1.6 `gear_fit_spec.json` plus the rev 1.6
  assembly table. "ring-2 in cartridge" and "ring-1 dowel d3 in 3.0 slot" are left out: the report is
  ambiguous for them.
- `shoulder-rev1.4-print`: PETG-CF gears on another printer, both stages ran freely; no joint data. With no
  joints to fit its process on, the check is only whether some flank growth of its own explains free gears:
  CONSISTENT (not validated), never a pass.

Effort per point is computed from rev 1.6 (`build_hours × people / effort points`). With one timed build it
is "calibrated, not validated (1 build)": checking it on the build it was fitted to would be circular. It is
stored as `params.json` → `assembly` → `<design name>` only when the case passes; rev 1.6 fails, so it is
"calibrated, not validated (1 build), withheld from the store" and calibrate prints "effort withheld".

### Current result (2026-12-19)

From `sim calibrate` on the hindcast observations (store `calibration/`); it exits 1:

```
shoulder-rev1.6-pla: fdm:p2s:pla process params withheld: hindcast 0.40 < 0.90
hindcast shoulder-rev1.4-print: CONSISTENT (not validated)
  gears stage 1: free with its own flank (consistent, not validated); with the process params p_bind 1.00
  gears stage 2: free with its own flank (consistent, not validated); with the process params p_bind 1.00
  flank growth that reproduces it: [0.0, 0.01] mm
hindcast shoulder-rev1.6-pla: FAIL
  joints: 40% match leave-one-out (10 joints, need >= 90%)
    observed hammer: predicted hammer 3, predicted hand 2, predicted press 1
    observed hand: predicted hammer 2, predicted hand 1, predicted press 1
    ok   planet pin in rear carrier (R7): observed hammer, predicted hammer
    ok   carrier front half on pins (H7): observed hammer, predicted hammer
    MISS cartridge spigot in housing: observed hammer, predicted hand
    MISS cartridge dowel d4 in 4.0 slot: observed hammer, predicted press
    MISS plate plug in housing: observed hammer, predicted hand
    ok   ring-2 radial dowel d3: observed hammer, predicted hammer
    ok   61813 OD in cartridge bore: observed hand, predicted hand
    MISS 61813 bore on carrier-2 hubs: observed hand, predicted press
    MISS HK0810 cup in planet bore: observed hand, predicted hammer
    MISS ring-1 in housing: observed hand, predicted hammer
  fit on all joints: a 0.300, b 0.400, e_eff 0.10, hand_n 283 N
  gears stage 1: tight (p_bind 1.00, hindcast)
  gears stage 2: tight (p_bind 1.00, hindcast)
  effort: 0.266 h per point, calibrated, not validated (1 build), withheld from the store
  effort withheld: hindcast 0.40 < 0.90
```

**rev 1.6 fails the acceptance test: 4 of 10 joint feels (40 %) match leave-one-out, against the 90 % needed.**
Even the best fit on all 10 joints reproduces only 6 of them, also with much wider bounds on the fitted
params. Most misses come from the joint model's structure:

- `plate plug in housing` (hammer) vs `ring-1 in housing` (hand). The plug is drawn with 0.6 mm clearance,
  ring-1 with none, and both lose almost the same diameter (hole loss depends only on size). Any print
  error large enough to jam the plug jams ring-1 harder.
- `cartridge spigot in housing` (hammer) vs `ring-1 in housing` (hand): both are drawn line to line at
  almost the same diameter.
- `cartridge dowel d4 in 4.0 slot` (hammer): the spec gives it no engaged length, so its push force is
  unknown and the model never calls it a hammer fit.
- `HK0810 cup in planet bore` (hand) vs the 8 mm planet pins (hammer): small printed holes lose more
  diameter in the model, so the 12 mm cup bore comes out as tight as the pin bores.

One miss is a fitting choice, not structure: `61813 bore on carrier-2 hubs` (hand) is a printed hub in a
bought bearing, and its interference comes from `od` (outside growth), which the fit keeps at the prior
0.05 mm.

What the model lacks is likely the elephant-foot lip (it only enters the entry clearance, not the feel),
out-of-round or warped large rings, and the real engaged lengths.

What the store holds after this run: no process params (the P2S-PLA fit was withheld, so P2S-PLA prints stay
on the prior), no effort per point (withheld for the same reason), and the ledger pairs, keyed by process. The
pairs make the gaps honest: joints `feel_rank@fdm:p2s:pla` 2 feel classes (10 pairs). The gear pairs (2 per
process: rev 1.6 tight predicted tight, rev 1.4 free predicted tight) are below the 3 results a gap needs, so
the gear gap is still unknown. None of them applies to a cnc-iso design.

The gear model with the prior flank growth (0.05 mm) scored 1 of 2 builds: rev 1.6 tight (right), rev 1.4
tight (wrong: it ran freely). Only a flank growth of 0 to 0.01 mm reproduces rev 1.4, which is CONSISTENT
(not validated).

## Arm check (older, separate)

`check_arm.py` is a rigid-body check of the Rev 2 arm (shoulder pitch plus direct-drive elbow, no hand). It
answers whether the motors can hold or lift a mass, not whether a printed part breaks (that stays in
`arm/arm rev2/cad/calc.py`). The model is `arm.xml`; masses come from `arm/arm rev2/cad/mass.txt`, torques from
`arm/arm rev2/cad/calc.txt`. Joint friction is zero until a motor is measured.

```powershell
& $py "body parts/sim/check_arm.py"
& $py "body parts/sim/check_arm.py" --view --mass 0.15   # opens a window
```
