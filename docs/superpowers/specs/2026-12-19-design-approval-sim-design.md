# Design-approval simulator ("simbench"): design

Date: 2026-12-19. Status: draft for approval (builder check done, the user's answers folded in).

## 1. Intent and the why

The user wants one universal, reusable test bench for every body-part design: shoulder, elbow, hip, hand, and whole arms. It must tell them, before a part is machined or printed, how the design will really behave. Its predictions must sit very close to what the real build later shows.

**Why now.** The shoulder rev 1.6 PLA print passed every model check ("all 40 assembly steps clear"). The real build still:
- needed a hammer at several joints;
- locked both gear stages;
- took 5+ hours with three people.

The checks tested ideal geometry only. They ignored:
- how parts are actually made (process deviations);
- how they go together (force, blind alignment, order);
- how far the models are from reality.

A metal build (rev 1.7) is next, and every surprise costs machining money.

**What success looks like.** For a new design, one command gives a pass, fail or "uncertain" verdict per check. Each verdict carries a margin, and the measured model error (the real-to-sim gap) sits next to that margin. The verdict is right when the part is built. On known past builds, the bench reproduces what actually happened.

## 2. Goals, non-goals, anti-goals

**Goals (v1).** Catch these three classes of failure before build:

1. **Fit and assembly**, per making process (FDM per printer and material, or CNC to ISO tolerances):
   - each joint's clearance as made;
   - push force, sorted into hand / press tool / hammer;
   - elephant-foot entry lip;
   - whether the assembly order works;
   - how many features must align at once;
   - blind steps;
   - tool reach;
   - a predicted build effort.
2. **Motion and gears:**
   - backlash and tip clearance over the full tolerance stack, plus the chance of binding;
   - run-out;
   - friction, breakaway and efficiency;
   - output play;
   - whether it turns freely.
3. **Thermal and motor:**
   - copper loss and winding temperature over a duty cycle;
   - torque, speed and current limits from the motor and driver;
   - continuous torque at a temperature limit.

Two further goals cover how the bench works:
- **Measured real-to-sim gap.** Every model keeps a ledger of prediction-versus-measurement pairs and reports its error.
- **Convenience.** No measuring sessions. The bench learns from what the user already does.

**Non-goals (v1):**
- strength, FEA and fatigue: part stress and deflection, gear tooth stress life, bearing life (phase 2);
- control or policy training;
- real-time running;
- any user interface.

**Anti-goals.** v1 fails, even if it runs, if it does any of these:
- shows "pass" from a model that has no calibration data, without saying so;
- needs a dedicated measuring session or a UI to feed it;
- takes more than about 10 minutes for one actuator;
- hides its assumptions;
- duplicates tools that already exist in `body parts/cad-tools` instead of reusing them.

## 3. Constraints (user decisions)

- **Fully headless.** Command line in, report files out. No UI at any point.
- **Stack:** MuJoCo plus `body parts/cad-tools` only. No other physics engine.
- **Two kinds of input:**
  - our Python generators, which carry exact intent (fits, gear data, materials, assembly table);
  - any STEP from outside, plus a short spec. Gears, fits and assembly are inferred from the geometry, and every inference is listed.
- **Convenience comes first** (§7).
- **Toolkit rule:** reusable code goes in `cad-tools` (`cadkit/` library and `cli/` commands). No one-off scripts.

## 3b. Limits and duty cycle (user decisions)

- **Limits: project defaults, plus a per-design override.** Each design may carry a small `requirements.yaml` that overrides any default. Starting defaults, all to be confirmed by the user when reading this document:

| Limit | Default |
|---|---|
| Push class, printed joints | hand push |
| Push class, bearings, pins and dowels | press tool allowed, hammer never |
| Output play | ≤ 0.3° |
| Binding probability | < 0.1 % (gear stack, 99.9 % quantile) |
| Tip clearance | > 0 at the 99.9 % quantile |
| Winding temperature | 80 °C warn, 100 °C fail (the odrive `profile.yaml` limits) |
| Required torque | from the duty cycle below |
| Build effort | no step above "hard"; total effort reported, no ceiling in v1 |

- **Duty cycle: the arm demand from the existing calcs.** Hold the arm horizontal with the hand payload, plus 180° moves at up to 180°/s, reaching that speed in 0.25 s (12.57 rad/s², `check_arm.py` ALPHA), repeated for 30 minutes. The masses and the demand come from `body parts/sim/check_arm.py` and `arm/arm rev2/cad/mass.txt`. A design may replace this with its own motion profile.
- **Thermistor:** the 10 kΩ winding NTC is fitted and wired to the ODrive. Thermal reports therefore log winding temperature directly, and the RC network is fitted against it.
- **One Python environment:** MuJoCo is installed into `D:/VAYN-CAD-env` (pip `mujoco`, checked against advisories first). The bench is one process and one command.

## 4. Approaches considered

| | A. Layered, calibrated bench (**chosen**) | B. High-fidelity contact engine | C. One MuJoCo model per design |
|---|---|---|---|
| Idea | Fast semi-analytical models, one per physics, on top of `cad-tools`. MuJoCo for joint and arm dynamics. Every model is fitted to measured data | Meshed 3D contact and FEA (Chrono, Ansys, Adams) | Everything as one MuJoCo model (friction, backlash and motor as joint models) |
| Fits and tolerances | Exact; thousands of Monte Carlo draws in seconds | Clearances of hundredths of a millimetre need very fine contact meshes; tolerance stacks are impractical | No notion of fits, press force or assembly |
| Speed | Seconds to minutes | Hours | Fast |
| Gap | Measured per model | Needs the same calibration, with more knobs | Dynamics only |

**Chosen: A.** The three must-catch classes are about tolerances, mesh clearance and heat. Those are better served by fast models fitted to data than by raw contact physics. B was rejected for speed and for its tolerance-stack cost, and the user excluded other engines. C was rejected because it cannot see fits or assembly. Strength and FEA may bring in another solver in phase 2, which would be a new decision.

## 5. Architecture

```
design (generator or STEP + spec)
   └─► design model: parts, materials, process per part, joints (fits), gear meshes,
       assembly table, motor + duty cycle
          ├─► process model ── per-part deviations (calibrated per printer/material or ISO grade)
          ├─► fit model ────── clearance distribution, push force, entry lip, feel class
          ├─► assembly model ─ sweep (existing), effort score per step, predicted effort
          ├─► gear model ───── backlash / tip clearance / binding Monte Carlo, friction, output play
          ├─► dynamics ─────── MuJoCo: actuator + arm, reflected inertia, friction, backlash, limits
          └─► thermal/motor ── Kt, R(T), lumped RC network, fed by the dynamics duty cycle
                    │
calibration store ◄─┴─► gap ledger (prediction vs measurement per model)
                    │
verdict: PASS / FAIL / UNCERTAIN per check  →  approval.md + approval.json (+ exit code)
```

### 5.1 Design model (the input contract)

One `Design` object, built either from a generator or from a STEP.

- **From a generator:** the generator exposes a small function or table. It gives:
  - parts, each with its material and process (`cnc-iso`, `fdm:<printer>:<material>`, `bought`);
  - joints: hole part, shaft part, drawn sizes, ISO codes or bands, engaged length, bed-face flags;
  - meshes;
  - the `ASSEMBLY` table (it already exists in `gen_actuator_3mf.py`);
  - the motor and the duty cycle.

  The existing `gear_fit_spec.json` format (`cli/gear_check.py`) is the starting point and gets extended, not replaced.
- **From a STEP:** the solids are read with `cadkit.stepio`.
  - Joints are found by matching coaxial, equal cylinders whose lengths overlap. This is `mating_cylinders`, already proven on the rev 1.7 drawing pack.
  - Gears are recognised from tooth patterns. In v1 that covers spur and internal-spur planetaries. Cycloid stages (hip, elbow) come in through the spec and use the existing `cadkit.cycloid`.
  - Fits default to line-to-line. Anything inferred is listed in the report as "inferred".
  - A small spec file fills the gaps: material, process, motor, duty cycle.

### 5.2 Models (v1)

| Model | Physics | Starts from (prior) | Calibrated by | Reuses |
|---|---|---|---|---|
| Process | Hole, outer-diameter and flank deviation as a function of size (and of hole orientation), elephant foot; distributions, not single numbers. CNC uses ISO bands | Published FDM ranges; ISO 286 | Fit coupons and post-build reports | `gearcheck.FDM`, `fits` |
| Fit | Clearance distribution per joint, Lamé push force with an effective modulus for FDM parts, entry lip, feel class | Lamé, μ assumptions | "hand / press / hammer" reports per joint | `gearcheck.joint` |
| Assembly | Existing collision sweep and key reach, plus a per-step effort score (simultaneous alignments, blind, force class, hands, tools). Predicted build effort | Weights chosen by hand | Reported build time and hard steps | `ASSEMBLY`, `check_assembly` |
| Gear | Backlash and tip-clearance Monte Carlo over process deviations, run-out, pin position, ring coaxiality and press-fit ring shrink; binding probability; mesh plus bearing plus seal drag; output play | ISO 1328 formulas | odrive `friction`, `backlash`, `kt_efficiency` reports | `gearcheck.steel_backlash`, `mesh` |
| Dynamics | MuJoCo model of actuator plus arm: reflected inertia, Coulomb and viscous friction, backlash as a dead band between motor and output, torque and speed limits; runs the duty-cycle motion | Masses and inertias from the CAD | Step-response and push-test reports | `body parts/sim/arm.xml`, `cadkit.motor` |
| Thermal and motor | Kt, R(T), copper loss, lumped RC network (winding → stator → housing → air) driven by the dynamics current | Measured R and L; catalogue | odrive `thermal_*` reports | `cadkit.motor` |

### 5.3 Real-to-sim gap and verdicts

- Each model keeps a **gap ledger**. Every time a real result arrives, it stores the prediction made for that build and the measured value.
- The gap is the model's error statistic. My proposal: the 95th percentile of the absolute error, per quantity (for example backlash in mm, push class right or wrong, peak temperature in K).
- **Verdict per check:** distributions are judged at the **99.9 % quantile** (binding, backlash, tip clearance). The worst case is also printed.
  - **PASS** when the margin to the limit is more than twice the gap.
  - **FAIL** when the prediction itself crosses the limit.
  - **UNCERTAIN** otherwise.

  A model with no ledger entries yet reports "prior only, gap unknown". It never gives a bare PASS.

  **Machined parts before any metal data:** the prior for a CNC part is its ISO band, which the vendor inspects, so its uncertainty is known. Those checks may report **"PASS on prior (ISO)"**. That is always kept apart from **"PASS on measured"**. FDM priors carry no such guarantee and stay UNCERTAIN until calibrated. With fewer than 3 ledger points the gap is unknown (no measured PASS, even from exact matches); with 3–4 it is the largest observed error; from 5 on, the 95th percentile (user decision, 2026-12-21).
- **Hindcast pass criteria (my call):**
  - at least 90 % of joint feel classes match;
  - the gear free/locked state matches per stage;
  - build effort is within ±50 % of the reported time.

  Each joint is predicted with its own observation held out of the fit (leave-one-out), so the test is not circular. Rev 1.4 has little on record, so its only hindcast check is "gears ran freely".
- **Hindcast suite: the bench's own acceptance test.** Known builds are re-run on every change to the bench. The bench must reproduce:
  - **shoulder rev 1.6 PLA print:** hammer at the pins and carrier halves, cartridge, ring-2 and its dowels, and the plug. Hand-press at the bearings, needle cups and ring-1. Both gear stages tight. 5+ hours to build;
  - **shoulder rev 1.4 print:** gears ran freely;
  - **shoulder rev 1.7 steel:** predicted only, until it is built.

### 5.4 Outputs

`approval.md` (human report) and `approval.json` (machine-readable), written next to the design. They contain:
- each check, with its value, margin, gap and verdict;
- the inputs and every assumption or inference;
- which calibration data was used.

The exit code is non-zero on any FAIL, so it can gate the generators' exports, as `checks.txt` already does.

## 6. Commands (headless)

- `sim approve <generator.py | design.step --spec spec.yaml>` writes the report.
- `sim build <design> --tag <name> [--axis 0]` marks "this design was just built, and is on this ODrive axis". odrive reports for that axis that arrive afterwards are attributed to it. One actuator is assumed on the bench per axis.
- `sim observe <tag>` records post-build observations from a small YAML file, or from answers I collect in chat as option questions.
- `sim calibrate` imports new odrive reports and observations, refits the parameters, updates the gap ledgers, and re-runs the hindcast suite.

All commands live under `body parts/cad-tools/cli/`, with the library in `cadkit/`.

## 7. Convenience (how calibration data arrives)

- **Zero effort:** the odrive app's jobs already save JSON reports (`odrive/backend/data/reports/<time>_<kind>.json`, kinds `friction`, `kt_efficiency`, `push_test`, `backlash`, `thermal_*`). `sim calibrate` imports them. They are attributed to the build tagged most recently before each report's time.
- **About one minute per build:** observations in plain words become a short YAML record:
  - which joints needed force;
  - whether the gears were free or tight;
  - build time;
  - anything that broke.
- **Free with every print:** the print exporter adds a small calibration coupon to each plate. It is measured only when a prediction and reality disagree, and the report then says which coupon to measure.

## 8. Decided vs left to the builder

**Decided by the user:**
- approach A;
- headless;
- MuJoCo plus `cad-tools` only;
- both input kinds;
- v1 scope (fit and assembly, motion and gears, thermal and motor);
- convenience first.

**Also decided by the user (builder-check round):**
- limits: defaults plus a per-design override;
- the arm duty cycle;
- thermistor wired;
- one Python environment.

**My calls** (marked for the user to check):
- the verdict rule (2 × gap; 99.9 % quantile for distributions);
- the gap statistic (95th percentile; the largest error below 5 points);
- "PASS on prior (ISO)" for machined parts, never for FDM;
- the hindcast pass criteria and leave-one-out;
- v1 STEP gear recognition limited to spur and planetary (cycloids via the spec);
- one actuator per ODrive axis;
- the default limit values in §3b;
- the command names;
- attributing reports by time to the most recent tag;
- extending `gear_fit_spec.json`;
- the hindcast suite as the bench's acceptance test;
- report files next to the design.

**Left to the builder:**
- the internal module layout under `cadkit/`;
- the Monte Carlo sample counts;
- the fitting methods (least squares or Bayesian);
- MuJoCo modelling details within §5.2.

## 9. Known gaps and risks

- **Calibration data is thin today.** The odrive data folder holds health reports only. Friction, backlash and thermal reports start when the actuator is bench-tested. Until then, most models report "prior only".
- **The rev 1.6 "third planet hit its neighbour" report** contradicts the geometry (a 7.08 mm gap). The hindcast must not be tuned to force-fit it.
- **One environment:** MuJoCo goes into the CAD environment (decided). The old `body parts/sim/.venv` becomes unused.

## 10. Open for the user

Nothing. The default limits in §3b and the calls in §8 are for the user to check while reading.
